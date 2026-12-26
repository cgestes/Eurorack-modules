#include <initializer_list>
// Rastouille S7.2 hardware bring-up firmware (D1-Compact 18-jack + LED keys + 74HC165/595 + I2C0).
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/structs/io_bank0.h"
#include "hardware/i2c.h"
#include "hardware/spi.h"
#include "hardware/pwm.h"
#include "hardware/clocks.h"
#include "pico/util/queue.h"
#include "lcd.h"
#include "panel.h"
#include <atomic>
#include <cmath>

using namespace s7;
constexpr unsigned srLatch=6, srData=7, adcCS=14, dacCS=17, muxS0=20, timerSlice=7;
static int16_t sineTable[1024];
static queue_t reports;
static std::atomic<uint8_t> i2cDevice{0};

static void output(unsigned pin,bool v) {
    gpio_init(pin); gpio_put(pin,v); gpio_set_dir(pin,GPIO_OUT);
}

struct SPI {
    static uint16_t transfer(unsigned cs,uint8_t op,uint8_t mid,uint8_t tail,unsigned n) {
        uint8_t x[4]={op,mid,tail,0}, y[4]{};
        gpio_put(cs,false);
        busy_wait_at_least_cycles(8);
        spi_write_read_blocking(spi0,x,y,n);
        gpio_put(cs,true);
        busy_wait_at_least_cycles(16);
        return (uint16_t(y[n-2])<<8)|y[n-1];
    }
    static void shiftOut(uint8_t byte) {
        spi_write_blocking(spi0,&byte,1);
        gpio_put(srLatch,false);
        busy_wait_at_least_cycles(10); // ~67 ns load pulse for 74HC165 + rising latch for 74HC595
        gpio_put(srLatch,true);
    }
    void dac(unsigned reg,uint16_t data) { transfer(dacCS,reg,data>>8,data,3); }
    uint16_t read(unsigned reg) { dac(reg|0x80,0); return transfer(dacCS,0,0,0,3); }
    uint16_t adc(uint16_t command,unsigned bytes) { return transfer(adcCS,command>>8,command,0,bytes); }
    void delay(unsigned ms) { sleep_ms(ms); }
};

// Read 16 bits from 2x 74HC165 using S0 (GP20) as clock after a fresh srLatch pulse.
static uint16_t readShift16() {
    uint16_t word=0;
    for (int bit=15;bit>=0;--bit) {
        if (gpio_get(srData)) word |= uint16_t(1u<<bit);
        if (bit>0) {
            gpio_put(muxS0,true);
            busy_wait_at_least_cycles(8);
            gpio_put(muxS0,false);
            busy_wait_at_least_cycles(8);
        }
    }
    return word;
}

static uint8_t probeI2C() {
    uint8_t dummy=0;
    for (uint8_t addr=0x08; addr<=0x77; ++addr) {
        if (i2c_read_timeout_us(i2c0,addr,&dummy,1,false,1500)>=0) return addr;
    }
    return 0;
}

static void display() {
    using namespace rastouille;
    // Run I2C0 on Core 1 so external Gliss / Trill traffic never stalls Core 0's 32 kHz loop.
    i2c_init(i2c0,100000);
    gpio_set_function(4,GPIO_FUNC_I2C);
    gpio_set_function(5,GPIO_FUNC_I2C);
    gpio_disable_pulls(4);
    gpio_disable_pulls(5);
    lcd::init();
    Frame f;
    bool first=true;
    unsigned scanCount=0;
    for (;;) {
        queue_remove_blocking(&reports,&f);
        if ((scanCount++ % 20)==0) i2cDevice.store(probeI2C(),std::memory_order_relaxed);
        f.i2cFound=i2cDevice.load(std::memory_order_relaxed);
        paint(lcd::screen,f);
        lcd::send();
        if (first) {lcd::command(0x29); first=false;}
    }
}

static uint16_t pot(unsigned channel) {
    adc_select_input(channel);
    adc_read();
    return adc_read();
}

int main() {
    SPI io;
    output(adcCS,true); output(dacCS,true); output(srLatch,true);
    output(25,false); output(23,true);
    for (unsigned i=0;i<4;i++) { gpio_init(i); gpio_pull_up(i); }
    gpio_init(srData); gpio_disable_pulls(srData);
    for (unsigned pin:{12u,13u,15u}) { gpio_init(pin); gpio_disable_pulls(pin); }
    for (unsigned i=20;i<=22;i++) output(i,false);
    adc_init(); adc_gpio_init(26); adc_gpio_init(27);
    spi_init(spi0,3125000);
    spi_set_format(spi0,8,SPI_CPOL_0,SPI_CPHA_1,SPI_MSB_FIRST);
    for (unsigned pin:{16u,18u,19u}) gpio_set_function(pin,GPIO_FUNC_SPI);
    io.shiftOut(0);
    for (unsigned i=0;i<1024;i++) sineTable[i]=int16_t(std::lround(32767*std::sin(i*(6.283185307179586/1024))));
    queue_init(&reports,sizeof(Frame),2);
    multicore_launch_core1(display);
    Frame f;
    sleep_ms(600);
    while (clock_get_hz(clk_sys)!=150000000 || !start(io)) {
        queue_try_add(&reports,&f);
        sleep_ms(750);
    }
    spi_set_baudrate(spi0,12500000);
    f.ready=true;

    auto cfg=pwm_get_default_config();
    pwm_config_set_clkdiv(&cfg,1.25f);
    pwm_config_set_wrap(&cfg,3749);
    pwm_init(timerSlice,&cfg,false);
    pwm_clear_irq(timerSlice);
    pwm_set_irq_enabled(timerSlice,true);
    pwm_set_enabled(timerSlice,true);

    uint32_t beat=0, phase=0;
    unsigned adcIdx=0;
    Patch patch;
    ArmSwitch arm;
    rastouille::Quadrature encoder;
    while (true) {
        while (!(pwm_get_irq_status_mask()&(1u<<timerSlice))) tight_loop_contents();
        pwm_clear_irq(timerSlice);
        // Poll the raw edge latches without an interrupt handler. Only clear
        // observed falls on GP0..3, leaving other GPIO events untouched.
        static_assert(GPIO_IRQ_EDGE_FALL==4 && GPIO_IRQ_LEVEL_LOW==1);
        uint32_t inputs=io_bank0_hw->intr[0];
        io_bank0_hw->intr[0]=inputs & triggerEdgeMask;
        uint32_t pins=gpio_get_all();
        const int16_t sine=sineTable[phase>>22];
        unsigned ledMask=0, eorMask=0;
        for (unsigned i=0;i<4;i++) {
            bool active = f.armed && f.held[i];
            io.dac(16+i,sample(i,f.test,sine,active,patch.width[i]!=0));
            if (f.held[i] || patch.width[i]) ledMask |= 1u<<i;
            if (f.armed && (f.test==ClockTest ? patch.width[i]!=0 : f.held[i])) eorMask |= 1u<<i;
        }
        io.dac(14,0x10);
        f.input[adcIdx]=io.adc(0,4);
        patch.tick(beat,triggerBits(inputs),adcIdx,f.input[adcIdx],triggerBits(inputs>>2));
        if (++adcIdx==adcChannels) adcIdx=0;
        phase+=f.test==Sine1024?137438953u:14763950u;

        // Ensure S0 is low before 74HC165 load on the 1 kHz shift-read tick.
        if ((beat&31)==3) gpio_put(muxS0,false);
        io.shiftOut(shiftByte(ledMask,eorMask));

        unsigned address=(beat>>2)&7, i=address&3;
        switch (beat&3) {
        case 0: {
            gpio_put_masked(7u<<20,address<<20);
            int steps=encoder.read(pins>>12);
            if (steps && !f.armed) f.test=Test((int(f.test)+steps+int(Tests))%int(Tests));
            break;
        }
        case 1: f.knobs[address<4?0:2][i]=pot(0); break;
        case 2: if (address<4) f.knobs[1][i]=pot(1); break;
        case 3:
            if ((beat&31)==3) {
                patch.in.scanWord(readShift16());
                for (unsigned k=0;k<4;k++) f.held[k]=patch.in.key[k].on();
                f.armed=arm.update(!(pins&(1u<<15)),!patch.in.canArm());
            }
            if (beat%1600==1599) {
                f.plugs.read(patch);
                if (queue_try_add(&reports,&f)) patch.clearFlashes();
            }
            break;
        }
        if (pwm_get_irq_status_mask()&(1u<<timerSlice)) {
            ++f.missed;
            gpio_put(25,true);
        }
        ++beat;
    }
}
