// Pico 2 on Core S7.5 with Controls S7.5.1. Same bus timing as J1.
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/structs/io_bank0.h"
#include "hardware/pwm.h"
#include "hardware/spi.h"
#include "hardware/clocks.h"
#include "instrument.h"
#include "lcd.h"
#include <initializer_list>
#include <cstdio>
using namespace s7;
constexpr unsigned srLatch = 6, srData = 7, adcCS = 14, dacCS = 17, muxS0 = 20, timerSlice = 7;

static void output(unsigned pin, bool v) {
    gpio_init(pin);
    gpio_put(pin, v);
    gpio_set_dir(pin, GPIO_OUT);
}

struct SPI {
    static uint16_t transfer(unsigned cs, uint8_t op, uint8_t mid, uint8_t tail, unsigned n) {
        uint8_t x[4] = {op, mid, tail, 0}, y[4]{};
        gpio_put(cs, false);
        busy_wait_at_least_cycles(8);
        spi_write_read_blocking(spi0, x, y, n);
        gpio_put(cs, true);
        busy_wait_at_least_cycles(16);
        return (uint16_t(y[n - 2]) << 8) | y[n - 1];
    }
    static void shiftOut(uint8_t byte) {
        spi_write_blocking(spi0, &byte, 1);
        gpio_put(srLatch, false);
        busy_wait_at_least_cycles(10); // ~67 ns load pulse for 74HCS165 + rising latch for 74HC595
        gpio_put(srLatch, true);
    }
    void dac(unsigned reg, uint16_t data) { transfer(dacCS, reg, data >> 8, data, 3); }
    uint16_t read(unsigned reg) {
        dac(reg | 0x80, 0);
        return transfer(dacCS, 0, 0, 0, 3);
    }
    uint16_t adc(uint16_t command, unsigned bytes) {
        return transfer(adcCS, command >> 8, command, 0, bytes);
    }
    void delay(unsigned ms) { sleep_ms(ms); }
};

// /PL has just risen. U108 holds the pot address while GP20 shifts.
// Read Q7 before each positive edge. At 150 MHz the 8-cycle waits
// exceed the HCS165 minimum high and low times. Keep the loop in SRAM.
static uint32_t __not_in_flash_func(readChain)(bool full) {
    struct {
        void settle() const { busy_wait_at_least_cycles(8); }
        void clock(bool high) const { gpio_put(muxS0, high); }
        bool data() const { return gpio_get(srData); }
    } bus;
    return shiftIn(bus, full);
}

#ifdef RASTOUILLE_ECO
using Startup = SPI;
#else
// S7.5 converter startup with all four outputs initially muted and bipolar.
// Intercept only the initial range and zero writes while the channels are down.
struct Startup : SPI {
    void dac(unsigned reg, uint16_t data) {
        if (reg == 10)
            data = ranges(0);
        if (reg >= 16 && reg <= 19)
            data = 32768;
        // Keep all channels powered down if the bipolar range write did not stick.
        // start() reads the power register and retries the complete sequence.
        if (reg == 9 && data == 0xfff0 && SPI::read(10) != ranges(0))
            return;
        SPI::dac(reg, data);
    }
};
#endif

static performance::Instrument synth;
static Patch patch;
static std::atomic<unsigned> status{0};
#ifdef METER
static std::atomic<int> readings[8], requested;
static performance::Average average[8];
#endif
static void display() {
    using namespace rastouille;
    lcd::init();
    bool first = true;
    static Snapshot s;
    for (;;) {
        bool changed = false;
        while (lcd::consume(s)) {
            lcd::screen.push(s);
            changed = true;
        }
        if (!changed && !first) {
            sleep_ms(1);
            continue;
        }
        unsigned flags = status.load();
#ifdef METER
        lcd::screen.rect(0, 0, width, height, ink);
        char line[52];
        snprintf(line, sizeof(line), "METER   OUT %d V", requested.load());
        lcd::screen.text(4, 17, line, 2, white);
        for (int i = 0; i < 8; i++) {
            snprintf(line, sizeof(line), "ADC%d %d MV", i, readings[i].load());
            lcd::screen.text(4, 36 + 16 * i, line, 2, white);
        }
#else
        if (changed)
            lcd::screen.draw(s);
#endif
        if (!(flags & 2) || flags & 4) {
            const char *msg = !(flags & 1) ? "WAIT SPI"
                            : flags & 4    ? (flags & 2 ? "LIVE   LATE   CHECK TIMING"
                                                        : "MUTED   LATE   CHECK TIMING")
                                           : "MUTED   HOLD EDIT TO ARM";
#ifndef METER
            const bool overview = !s.pinned && !s.editor.inMenu() && s.focus < 0;
            if (!overview) {
                if (!(flags & 4) && (flags & 1))
                    msg = "MUTED   HOLD EDIT FOR HOME";
                lcd::screen.rect(0, 0, 320, 12, ink);
                lcd::screen.text(4, 3, msg, 1, flags & 4 ? colors[Envelope] : colors[Random]);
            } else {
                // On the 4-channel overview, draw a centred banner instead of
                // cropping channel 1's badge and trace at the top edge.
                lcd::screen.rect(18, 72, 284, 28, flags & 4 ? colors[Envelope] : colors[Random]);
                lcd::screen.rect(20, 74, 280, 24, ink);
                lcd::screen.center(160, 82, msg, 1, white);
            }
#else
            lcd::screen.rect(0, 0, 320, 13, ink);
            lcd::screen.text(4, 3, msg, 1, white);
#endif
        }
        lcd::send();
        if (first) {
            lcd::command(0x29);
            first = false;
        }
    }
}

int main() {
    output(adcCS, true);
    output(dacCS, true);
    output(srLatch, true);
    output(25, false);
    output(23, true);
    for (unsigned pin : {12u, 13u, 15u}) {
        gpio_init(pin);
        gpio_pull_up(pin);
    }
    gpio_init(srData);
    gpio_disable_pulls(srData);
    for (unsigned k = 20; k <= 22; k++)
        output(k, false);
    adc_init();
    adc_gpio_init(26);
    adc_gpio_init(27);
    for (unsigned i = 0; i < 4; i++) {
        gpio_init(i);
        gpio_pull_up(i);
    }
    spi_init(spi0, 3125000);
    spi_set_format(spi0, 8, SPI_CPOL_0, SPI_CPHA_1, SPI_MSB_FIRST);
    for (unsigned pin : {16u, 18u, 19u})
        gpio_set_function(pin, GPIO_FUNC_SPI);
    SPI::shiftOut(0);

    multicore_launch_core1(display);
    sleep_ms(600);
    Startup boot;
    while (clock_get_hz(clk_sys) != 150000000 || !start(boot))
        sleep_ms(750);
    SPI io;
    spi_set_baudrate(spi0, 12500000);
    auto cfg = pwm_get_default_config();
    pwm_config_set_clkdiv(&cfg, 1.25f);
    pwm_config_set_wrap(&cfg, 3749);
    pwm_init(timerSlice, &cfg, false);
    pwm_clear_irq(timerSlice);
    pwm_set_irq_enabled(timerSlice, true);
    pwm_set_enabled(timerSlice, true);
    uint8_t lights = 0;
    for (uint32_t t = 0;; ++t) {
        while (!(pwm_get_irq_status_mask() & (1u << timerSlice)))
            tight_loop_contents();
        pwm_clear_irq(timerSlice);
        unsigned i = t & 3, address = (t >> 2) & 7;
        unsigned edges = io_bank0_hw->intr[0];
        io_bank0_hw->intr[0] = edges & triggerEdgeMask;
        unsigned pins = gpio_get_all();
        gpio_put_masked(7u << 20, address << 20);
        SPI::shiftOut(lights);
        bool full = (t & 31) == 31;
        uint32_t word = readChain(full);
        if (full)
            patch.in.scanWord(uint16_t(word));
        patch.tick(t, triggerBits(edges), uint16_t(word >> (full ? 16 : 0)),
                   triggerBits(edges >> 2));
        uint16_t raw = io.adc(0, 4);
#ifdef METER
        int mv;
        if (average[t & 7].add(milliVolts(t & 7, raw), mv))
            readings[t & 7].store(mv);
#else
        synth.input(t & 7, raw);
#endif
        if (i == 0)
            synth.begin(patch, pins);
        if (i == 1 || i == 2) {
            adc_select_input(i - 1);
            adc_read();
            synth.knob(address, i - 1, adc_read());
        }
        synth.lane(i);
        // Startup overrides data writes only during initialization.
        synth.stage(io, i);
        if (i == 3) {
            latchOutputs(io);
            if (full)
                synth.controls(patch.in, !(pins & (1u << 15)));
            lights = synth.indicators();
#ifdef METER
            requested.store(synth.target());
            lights &= 15;
#endif
            if (++synth.frames == rastouille::samplesPerColumn) {
                synth.frames = 0;
                synth.monitor.report(synth.block);
                status.store(1u | (synth.arm.armed ? 2u : 0u) | (synth.late ? 4u : 0u));
                lcd::publish(synth.block);
                for (auto &tr : synth.block.traces)
                    tr = {};
            }
        }
        if (pwm_get_irq_status_mask() & (1u << timerSlice)) {
            ++synth.late;
            gpio_put(25, true);
        }
    }
}
