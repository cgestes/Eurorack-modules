// Dedicated Rastouille J1 application on the S7.5 main module.
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/pwm.h"
#include "hardware/spi.h"
#include "hardware/clocks.h"
#include "hardware/flash.h"
#include "pico/flash.h"
#include "pico/util/queue.h"
#include "lcd.h"
#include "patch.h"
#include "controls.h"
#include "slots.h"
#include "display.h"
#include <initializer_list>
using namespace s7;
using namespace gesture;
constexpr unsigned srLatch = 6, srData = 7, adcCS = 14, dacCS = 17, muxS0 = 20, timerSlice = 7;
static queue_t reports;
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
        SPI::dac(reg, data);
    }
};
#endif
struct Flash {
    static_assert(PICO_FLASH_SIZE_BYTES == 4194304 && FLASH_SECTOR_SIZE == 4096 && FLASH_PAGE_SIZE == Page);
    static constexpr uint32_t Base = PICO_FLASH_SIZE_BYTES - Blocks * Block;
    const uint8_t *read(unsigned b) const {
        return reinterpret_cast<const uint8_t *>(XIP_BASE + Base + b * Block);
    }
    struct Op {
        unsigned offset, n;
        const uint8_t *src;
    };
    static void execute(void *param) {
        Op &a = *static_cast<Op *>(param);
        if (a.src)
            flash_range_program(a.offset, a.src, a.n);
        else
            flash_range_erase(a.offset, a.n);
    }
    bool erase(unsigned b) {
        Op op{Base + b * Block, Block, nullptr};
        return b < Blocks && flash_safe_execute(execute, &op, 2000) == PICO_OK;
    }
    bool write(unsigned b, unsigned off, const uint8_t *data, unsigned n) {
        Op op{Base + b * Block + off, n, data};
        return b < Blocks && off + n <= Block && flash_safe_execute(execute, &op, 2000) == PICO_OK;
    }
};
static Flash flash;
static Bank<Flash> bank{flash};
static Loop loop;
static Ramp ramp;
static SPI io;
static int knobs[4]{2048, 2048, 2048, 0};
static uint16_t cv[8]{};
static Calibration cal, learn;
static Point hand{}, heldPoint{}, volts{};
static Inputs buttons;
static Capture capture;
static Cap cap;
static ui::View view;
static rastouille::Quadrature dial;
static bool held = false, external = false, editing = false, calibrating = false;
static unsigned bars = 0, slot = 0, field = 0, overdub = 4, late = 0, notice = 0, beat = 0, prevEdge = 0,
                internal = 0;
static bool fileOperation = false;
static unsigned previous = 0;
static ArmSwitch arm;
static Contact edit;
static void display() {
    flash_safe_execute_core_init();
    lcd::init();
    ui::View f;
    bool first = true;
    for (;;) {
        queue_remove_blocking(&reports, &f);
        ui::paint(lcd::screen, f);
        lcd::send();
        if (first) {
            lcd::command(0x29);
            first = false;
        }
    }
}
static void message(ui::Message code, unsigned ms = 2500) {
    view.msg = code;
    notice = ms;
}
static void report() {
    bool rec = loop.mode == Record || loop.mode == Armed;
    unsigned total = rec ? loop.target : loop.count;
    unsigned pos = loop.mode == Play ? loop.index() : loop.count;
    view.progress = total ? (pos >= total ? 308 : pos * 308 / total) : 0;
    view.seconds10 = pos / 25;
    view.mode = loop.mode;
    view.armed = arm.armed;
    view.held = held || loop.frozen;
    view.ext = external;
    view.bpm = loop.bpm;
    view.bars = loop.mode == Live ? bars : loop.bars;
    view.bar = total && view.bars ? 1 + ((pos >= total ? total - 1 : pos) * view.bars) / total : 0;
    view.mask = field == ui::Dub && editing ? overdub : loop.mask;
    view.offset = loop.offset;
    view.field = field;
    view.edit = editing;
    view.slot = slot + 1;
    view.dir = loop.dir;
    view.speed = loop.speed;
    view.late = late;
    view.full = bank.found[slot] >= 0;
    view.x = int(loop.out.v[0] * 47);
    view.y = int(loop.out.v[1] * 47);
    view.z = int(loop.out.v[2] * 47);
    queue_try_add(&reports, &view);
}
static unsigned wrap(int v, unsigned n) {
    return unsigned((v + int(n)) % int(n));
}
static void turn(int n) {
    if (calibrating)
        return;
    message(ui::Normal);
    if (!editing) {
        field = wrap(int(field) + n, ui::Fields);
        return;
    }
    switch (field) {
    case ui::Map:
        view.vector = !view.vector;
        break;
    case ui::Length:
        bars = wrap(int(bars) + n, 65);
        break;
    case ui::Tempo:
        loop.configure(loop.dir, loop.speed, 30 + wrap(int(loop.bpm) - 30 + n, 271));
        break;
    case ui::Clock:
        external = !external;
        prevEdge = 0;
        loop.external = external && loop.bars;
        break;
    case ui::Direction:
        loop.configure(wrap(int(loop.dir) + n, 3), loop.speed, loop.bpm);
        break;
    case ui::Speed:
        loop.configure(loop.dir, wrap(int(loop.speed) + n, 5), loop.bpm);
        break;
    case ui::Dub:
        overdub = 1 + wrap(int(overdub) - 1 + n, 7);
        break;
    case ui::Slot:
        slot = wrap(int(slot) + n, 12);
        break;
    }
}
static void tap() {
    if (calibrating) {
        calibrating = false;
        if (learn.good()) {
            cal = learn;
            message(ui::CalOK);
        } else
            message(ui::BadCal);
        return;
    }
    if (field >= ui::Save) {
        if (arm.armed || loop.mode != Live) {
            message(ui::MustStop);
            return;
        }
        if (field == ui::Calibrate) {
            learn.begin(knobs);
            calibrating = true;
            message(ui::Learn, 0);
            return;
        }
        if (field == ui::Save && !loop.count) {
            message(ui::NoSlot);
            return;
        }
        if (view.msg != ui::Confirm) {
            message(ui::Confirm, 3000);
            return;
        }
        fileOperation = true;
        return;
    }
    if (loop.mode == Record || loop.mode == Armed) {
        message(ui::MustStop);
        return;
    }
    editing = !editing;
}
static void freeze() {
    if (loop.mode == Play) {
        loop.frozen = !loop.frozen;
        return;
    }
    if (!held)
        heldPoint = cal.read(knobs);
    held = !held;
}
static void keys(unsigned rises) {
    if (calibrating || !rises)
        return;
    editing = false;
    message(ui::Normal);
    if (rises & 1) {
        if (loop.mode == Live) {
            prevEdge = 0;
            internal = 0;
            if (!loop.record(bars, false, external))
                message(ui::TooLong);
        } else if (loop.mode == Record && !loop.bars && loop.count) {
            loop.play();
            held = false;
        } else if (loop.mode == Play)
            loop.stop();
        else
            loop.clear();
    } else if (rises & 2) {
        if (loop.mode == Live && loop.count) {
            loop.external = external && loop.bars;
            loop.play();
            held = false;
        } else
            freeze();
    } else if (loop.mode == Play) {
        if (rises & 4)
            loop.mask = loop.mask ? 0 : overdub;
        if (rises & 8)
            loop.offset = !loop.offset;
    }
}
static void uiTick() {
    if (notice && !--notice)
        view.msg = ui::Normal;
    if (calibrating)
        learn.move(knobs);
    if (cap.press(knobs[3]) && !calibrating)
        freeze();
    unsigned state = 0;
    for (unsigned i = 0; i < 4; i++)
        state |= buttons.key[i].on() << i;
    keys(state & ~previous);
    previous = state;
    bool down = edit.on();
    edit.scan(!gpio_get(15));
    static bool longPress = false, clear = false;
    if (!edit.on() && edit.stable())
        clear = true;
    if (clear) {
        bool was = arm.armed;
        arm.update(edit.on(), state || calibrating);
        if (was != arm.armed) {
            longPress = true;
            message(ui::Normal);
            editing = false;
            ramp.mute();
        }
        if (down && !edit.on()) {
            if (!longPress)
                tap();
            longPress = false;
        }
    }
}
static void clockTick(uint16_t word) {
    unsigned flags = (buttons.clk.on() ? 16 : 0) | (buttons.rst.on() ? 32 : 0);
    unsigned rise = capture.read(word, flags);
    if ((rise & 32) && loop.mode == Play)
        loop.rewind();
    if (external && (rise & 16)) {
        unsigned dt = beat - prevEdge;
        if (prevEdge && dt < 6400)
            return;
        if (prevEdge && dt <= 64000)
            loop.configure(loop.dir, loop.speed, (1920000 + dt / 2) / dt);
        prevEdge = beat;
        if (loop.external)
            loop.pulse();
    }
    if (!external && loop.mode == Armed) {
        internal += loop.bpm;
        if (internal >= 60000)
            loop.pulse();
    }
}
static void storage() {
    // This is the only blocking path. It runs only with gate and DAC outputs muted.
    fileOperation = false;
    if (arm.armed || loop.mode != Live) {
        message(ui::MustStop);
        return;
    }
    pwm_set_enabled(timerSlice, false);
    if (field == ui::Save) {
        bool ok = bank.save(slot, loop);
        bank.scan();
        message(ok ? ui::Stored : ui::Failed);
    } else if (bank.load(slot, loop)) {
        bars = loop.bars;
        external = false;
        held = false;
        message(ui::Loaded);
    } else
        message(ui::NoSlot);
    capture = {};
    prevEdge = 0;
    pwm_set_counter(timerSlice, 0);
    pwm_clear_irq(timerSlice);
    pwm_set_enabled(timerSlice, true);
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
    adc_gpio_init(27);
    spi_init(spi0, 3125000);
    spi_set_format(spi0, 8, SPI_CPOL_0, SPI_CPHA_1, SPI_MSB_FIRST);
    for (unsigned pin : {16u, 18u, 19u})
        gpio_set_function(pin, GPIO_FUNC_SPI);
    io.shiftOut(0);
    bank.scan();
    queue_init(&reports, sizeof(view), 2);
    multicore_launch_core1(display);
    sleep_ms(600);
    Startup boot;
    while (clock_get_hz(clk_sys) != 150000000 || !start(boot)) {
        message(ui::WaitSPI);
        report();
        sleep_ms(750);
    }
    message(ui::Normal);
    spi_set_baudrate(spi0, 12500000);
    auto cfg = pwm_get_default_config();
    pwm_config_set_clkdiv(&cfg, 1.25f);
    pwm_config_set_wrap(&cfg, 3749);
    pwm_init(timerSlice, &cfg, false);
    pwm_clear_irq(timerSlice);
    pwm_set_irq_enabled(timerSlice, true);
    pwm_set_enabled(timerSlice, true);
    uint16_t raw = 0;
    unsigned adcIndex = 0;
    float scaleA = 5, scaleB = 5;
    while (true) {
        while (!(pwm_get_irq_status_mask() & (1u << timerSlice)))
            tight_loop_contents();
        pwm_clear_irq(timerSlice);
        unsigned i = beat & 31, address = (i >> 2) & 3;
        for (unsigned n = 0; n < 4; n++)
            stageOutput(io, n, arm.armed ? ramp.get(n) : 32768);
        latchOutputs(io);
        if (i < 16 && !(i & 3)) {
            gpio_put_masked(7u << 20, (4 + address) << 20);
            io.shiftOut(shiftByte((arm.armed ? 8 : 0) | (loop.mode == Record ? 1 : 0) |
                                      (loop.mode == Play ? 2 : 0) | (loop.mask ? 4 : 0),
                                  0));
            if (i == 0) {
                uint32_t w = readChain(true);
                buttons.scanWord(w);
                raw = w >> 16;
            }
        }
        if (i < 16 && (i & 3) == 2) {
            adc_select_input(1);
            adc_read();
            knobs[address] = adc_read();
        }
        if ((i & 3) == 1) {
            cv[adcIndex] = io.adc(0, 4);
            adcIndex = (adcIndex + 1) & 7;
        }
        if ((i & 3) == 3) {
            int n = dial.read(gpio_get_all() >> 12);
            if (n)
                turn(n);
        }
        if (i == 16)
            clockTick(raw);
        if (i == 18)
            uiTick();
        // Distribute 250 Hz processing across separate 31.25 us DAC frames.
        switch (beat & 127) {
        case 20:
            hand = held ? heldPoint : cal.read(knobs);
            break;
        case 24: {
            bool playing = loop.mode == Play;
            loop.tick(hand, held);
            if (!playing && loop.mode == Play)
                held = false;
            break;
        }
        case 32 + 20: {
            bool a = buttons.cv[4].on(), b = buttons.cv[5].on();
            float left = milliVolts(6, cv[6]) * .001f, right = milliVolts(7, cv[7]) * .001f;
            scaleA = a ? left : b ? right : 5;
            scaleB = b ? right : scaleA;
            break;
        }
        case 64 + 20:
            volts = map(loop.out, view.vector, scaleA, scaleB);
            break;
        case 96 + 20:
            if (arm.armed)
                ramp.aim(volts);
            break;
        }
        if (beat % 1600 == 28)
            report();
        if (fileOperation)
            storage();
        if (pwm_get_irq_status_mask() & (1u << timerSlice)) {
            ++late;
            gpio_put(25, true);
        }
        ++beat;
    }
}
