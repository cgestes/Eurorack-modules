#include <initializer_list>
// Hardware bring-up only. S6.1 mixed ranges. No nonvolatile writes.
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/spi.h"
#include "hardware/pwm.h"
#include "hardware/clocks.h"
#include "pico/util/queue.h"
#include "lcd.h"
#include "panel.h"
#include <cmath>

using namespace s6;
constexpr unsigned adcCS=14, dacCS=17, timerSlice=7;
static int16_t sineTable[1024];
static queue_t reports;

static void output(unsigned pin,bool v) {
    gpio_init(pin);gpio_put(pin,v);gpio_set_dir(pin,GPIO_OUT);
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
    void dac(unsigned reg,uint16_t data) { transfer(dacCS,reg,data>>8,data,3); }
    uint16_t read(unsigned reg) {
        dac(reg|0x80,0);
        return transfer(dacCS,0,0,0,3);
    }
    uint16_t adc(uint16_t command,unsigned bytes) {
        return transfer(adcCS,command>>8,command,0,bytes);
    }
    void delay(unsigned ms) { sleep_ms(ms); }
};

static void display() {
    using namespace rastouille;
    lcd::init();
    Frame f;
    bool first=true;
    for (;;) {
        queue_remove_blocking(&reports,&f);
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
    output(adcCS,true);output(dacCS,true);output(25,false);output(23,true);
    for (unsigned i=0;i<4;i++) {
        gpio_init(i);gpio_pull_up(i);
        output(4+i,false);
    }
    for (unsigned i=12;i<=15;i++) if (i!=adcCS) {gpio_init(i);gpio_disable_pulls(i);}
    for (unsigned i=20;i<=22;i++) output(i,false);
    adc_init();adc_gpio_init(26);adc_gpio_init(27);
    spi_init(spi0,3125000); // Extra margin for DAC readback through both buffers.
    spi_set_format(spi0,8,SPI_CPOL_0,SPI_CPHA_1,SPI_MSB_FIRST);
    for (unsigned pin:{16u,18u,19u}) gpio_set_function(pin,GPIO_FUNC_SPI);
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

    // 150 MHz / 1.25 / 3750. Poll the wrap event, with no PWM output on GP14/15.
    auto cfg=pwm_get_default_config();
    pwm_config_set_clkdiv(&cfg,1.25f);
    pwm_config_set_wrap(&cfg,3749);
    pwm_init(timerSlice,&cfg,false);
    pwm_clear_irq(timerSlice);
    pwm_set_irq_enabled(timerSlice,true);
    pwm_set_enabled(timerSlice,true);
    uint32_t beat=0,phase=0;
    Patch patch;
    ArmSwitch arm;
    // Poll A and B at 8 kHz, matching the panel decoder.
    rastouille::Quadrature encoder;
    while (true) {
        while (!(pwm_get_irq_status_mask()&(1u<<timerSlice))) tight_loop_contents();
        pwm_clear_irq(timerSlice);
        uint32_t pins=gpio_get_all();
        const int16_t sine=sineTable[phase>>22];
        for (unsigned i=0;i<4;i++) {
            io.dac(16+i,sample(i,f.test,sine,f.armed && f.held[i],patch.width[i]!=0));
        }
        io.dac(14,0x10);
        f.input[beat&3]=io.adc(0,4);
        patch.tick(beat,(~pins)&15,beat&3,f.input[beat&3]);
        phase+=f.test==Sine1024?137438953u:14763950u;
        unsigned address=(beat>>2)&7, i=address&3;
        switch (beat&3) {
        case 0: {
            gpio_put_masked(7u<<20,address<<20);
            int steps=encoder.read(pins>>12);
            if (steps && !f.armed) f.test=Test((int(f.test)+steps+int(Tests))%int(Tests));
            break;
        }
        case 1:f.knobs[address<4?0:2][i]=pot(0);break;
        case 2: {
            auto val=pot(1);
            if (address<4) f.knobs[1][i]=val;
            else {
                auto &r=patch.row[i];
                r.scan(val);
                f.held[i]=r.key.on();
                gpio_put(4+i,f.held[i]);
            }
            break;
        }
        case 3:
            if (address==7) {
                f.armed=arm.update(!(pins&(1u<<15)),!patch.canArm());
            }
            if (beat%1600==1599) {
                f.plugs.read(patch);
                if(queue_try_add(&reports,&f)) patch.clearFlashes();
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
