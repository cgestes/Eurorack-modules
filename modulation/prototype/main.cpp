// Rastouille S5 bench firmware. See README for the required analogue front end.
#include "pico/stdlib.h"
#include "hardware/adc.h"
#include "hardware/spi.h"
#include "hardware/pwm.h"
#include "monitor.h"
#include "lcd.h"

using namespace rastouille;
constexpr unsigned cs[] = {17,16}, trigger = 0, led = 4, select0 = 20;
constexpr unsigned encoderA = 12, keyMux = 14, encoderPush = 15;
constexpr unsigned frameUs = 1000000 / sampleRate;
static Calibration trim[4];
static Voice voices[] = {Voice(123), Voice(794), Voice(1465), Voice(2136)};
static Controls control[4];
static float jackVolts[4], lastOut[4];
static bool keys[4];
static volatile uint32_t overruns;   // debugger counter, also latches the onboard LED

static void output(unsigned pin, bool value) {
    gpio_init(pin);
    gpio_put(pin,value);
    gpio_set_dir(pin, GPIO_OUT);
}
static void dac(unsigned ch, float volts) {
    unsigned pin = cs[ch/2];
    uint16_t word = ((ch&1) ? 0xb000 : 0x3000) | code(volts,trim[ch]);
    gpio_put(pin, false);
    spi_write16_blocking(spi0, &word, 1);
    gpio_put(pin, true);
}

static void setup() {
    output(cs[0],true);
    output(cs[1],true);
    spi_init(spi0, 12500000);
    spi_set_format(spi0, 16, SPI_CPOL_0, SPI_CPHA_0, SPI_MSB_FIRST);
    gpio_set_function(18,GPIO_FUNC_SPI);
    gpio_set_function(19,GPIO_FUNC_SPI);
    for (unsigned i=0; i<4; ++i) dac(i,0);
    output(25,false);
    output(23,true);
    for (unsigned i=0; i<3; ++i) output(select0+i,false);
    adc_init();
    adc_gpio_init(26);
    adc_gpio_init(27);
    for (unsigned i=0; i<4; ++i) {
        gpio_init(trigger+i);
        gpio_pull_up(trigger+i);
        gpio_init(encoderA+i);  // A, B, key mux and push use external pull-ups
        gpio_disable_pulls(encoderA+i);
        gpio_set_function(led+i,GPIO_FUNC_PWM);
        unsigned slice = pwm_gpio_to_slice_num(led+i);
        pwm_set_wrap(slice,4095);
        pwm_set_gpio_level(led+i,0);
        pwm_set_enabled(slice,true);
    }
    control[1].mode = Envelope;
    control[2].mode = Random;
}

static float read(unsigned input) {
    adc_select_input(input);
    adc_read();  // throw away first conversion after switching ADC channel
    return adc_read() / 4095.f;
}

// Same address for all three 4051s. Rows run from 0 to 3, then repeat for
// the second bank of four sources. Each physical input gets 1 kS/s.
static void scan(unsigned address, bool first) {
    gpio_put_masked(7u<<select0, address<<select0);
    busy_wait_us_32(8);
    float a = read(0), b = read(1);
    auto &c = control[address & 3];
    float k = first ? 1.f : .15f;
    if (address < 4) {
        keys[address] = !gpio_get(keyMux);
        c.pot[Rate] = mix(c.pot[Rate],a,k);
        c.pot[Shape] = mix(c.pot[Shape],b,k);
    } else {
        c.pot[Level] = mix(c.pot[Level],a,k);
        float cv = (1.5f-3*b)/.27f;
        auto &input = jackVolts[address & 3];
        input = mix(input, __builtin_fabsf(cv)<.03f ? 0 : cv, first ? 1.f : .55f);
    }
}

int main() {
    setup();
    for (unsigned i=0; i<8; ++i) scan(i,true);
    Press presses[4];
    Quadrature encoder;
    EncoderSwitch push;
    Monitor monitor;
    Snapshot block;
    unsigned samples = 0;
    for (int i=0; i<4; ++i) monitor.poll(i,control[i],true);
    multicore_launch_core1(lcd::task);
    unsigned address = 0;
    uint32_t previous = gpio_get_all();
    uint32_t deadline = time_us_32();
    while (true) {
        deadline += frameUs;
        uint32_t pins = gpio_get_all(), edges = previous & ~pins;
        previous = pins;
        int detents = encoder.read(pins>>encoderA);
        scan(address,false);
        int tap=-1;
        if (!address) {
            monitor.tick();
            for (int i=0; i<4; ++i) {
                monitor.poll(i,control[i]);
                presses[i].poll(i,control[i],keys[i],monitor);
            }
            updateLinks(presses,control,monitor);
            auto event = push.poll(!(pins & (1u<<encoderPush)));
            if (event == EncoderSwitch::Click) {
                tap=tapChannel(presses,control,monitor);
                if (tap<0) monitor.click(control);
            }
            if (event == EncoderSwitch::Home) monitor.home();
        }
        turnEncoder(presses,control,monitor,detents);
        routeInputs(control,jackVolts,lastOut);
        for (unsigned i=0; i<4; ++i) {
            bool jack = int(i)==tap || (edges & (1u<<(trigger+i)));
            bool edge = inputEdge(i,control,voices,jack);
            float v = voices[i].tick(control[i],edge,jack);
            lastOut[i]=v;
            dac(i,v);
            block.traces[i].add(v,edge);
            if (!address) pwm_set_gpio_level(led+i,100 + int(560*__builtin_fabsf(v)));
        }
        if (++samples == samplesPerColumn) {
            samples = 0;
            for (int i=0; i<4; ++i) block.meta(i,control[i],voices[i]);
            monitor.report(block);
            lcd::publish(block);
            for (auto &t : block.traces) t = Trace{};
        }
        address = (address+1)%8;
        if (int32_t(time_us_32()-deadline) >= 0) {
            ++overruns;
            gpio_put(25,true);
            deadline = time_us_32();
        }
        while (int32_t(time_us_32()-deadline) < 0) tight_loop_contents();
    }
}
