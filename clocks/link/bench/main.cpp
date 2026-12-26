// LINK bench: one program for two Pico 2 boards. GP22 to ground makes a board the receiver.
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/pio.h"
#include "link.pio.h"
#include "bench.h"
#include <cstdio>
using namespace bench;

namespace pin {
constexpr uint Role=22, Led=PICO_DEFAULT_LED_PIN;
constexpr uint Data=0, Clk=2, Ref=3;                    // sender. Ref must follow Clk
constexpr uint DataIn=1, ClkIn=6, RefIn=7, TrigIn=8;    // receiver
}
static const PIO P=pio0;
static bool talking() { return stdio_usb_connected(); }

static void sender() {
    static Sender s; const double cyclesPerUs=clock_get_hz(clk_sys)/1e6;
    uint clk=0, out=1, at=pio_add_program(P,&link_clock_program);
    auto c=link_clock_program_get_default_config(at);
    sm_config_set_set_pins(&c,pin::Clk,2); sm_config_set_fifo_join(&c,PIO_FIFO_JOIN_TX);
    pio_gpio_init(P,pin::Clk); pio_gpio_init(P,pin::Ref); pio_gpio_init(P,pin::Data);
    pio_sm_set_consecutive_pindirs(P,clk,pin::Clk,2,true); pio_sm_set_consecutive_pindirs(P,out,pin::Data,1,true);
    pio_sm_init(P,clk,at,&c);
    at=pio_add_program(P,&link_burst_program);
    auto b=link_burst_program_get_default_config(at);
    sm_config_set_set_pins(&b,pin::Data,1); sm_config_set_out_pins(&b,pin::Data,1); sm_config_set_in_pins(&b,pin::Clk);
    sm_config_set_out_shift(&b,true,false,32); sm_config_set_fifo_join(&b,PIO_FIFO_JOIN_TX);
    auto speed=[&]{ sm_config_set_clkdiv(&b,float(clock_get_hz(clk_sys)/(8.*Rates[s.rate]))); pio_sm_init(P,out,at,&b); pio_sm_set_enabled(P,out,true); };
    speed(); pio_sm_set_enabled(P,clk,true);
    int dma=dma_claim_unused_channel(true); auto d=dma_channel_get_default_config(dma);
    channel_config_set_dreq(&d,pio_get_dreq(P,out,true));
    static uint32_t words[130]; double carry=0; bool ready=true; int want=-1; unsigned missed=0; absolute_time_t dark=get_absolute_time();

    auto help=[&]{ printf("\nLINK sender. a: jump 70/140 at the next bar, announced. l: jump now, too late to announce.\n"
                          "d: data on or off. 1 2 3 4: 62.5, 125, 250, 500 kbit/s. Set the receiver to the same.\n"); };
    for (bool told=false, first=true;;) {
        if (ready || pio_interrupt_get(P,0)) {          // CLK has just fallen: prepare the next pulse
            pio_interrupt_clear(P,0); ready=false;
            bool stuck=dma_channel_is_busy(dma) || !pio_sm_is_tx_fifo_empty(P,out);   // a burst that missed its pulse
            if (stuck) { dma_channel_abort(dma); ++missed; }
            if (stuck || want>=0) { if (want>=0) s.rate=want; want=-1; speed(); }
            double us=s.pulse();
            if (s.bytes) {
                words[0]=uint32_t(GuardUs*8*Rates[s.rate]/1e6); words[1]=s.bytes-1;
                for (unsigned i=0;i<s.bytes;++i) words[2+i]=uint8_t(~s.burst[i]);
                dma_channel_configure(dma,&d,&P->txf[out],words,s.bytes+2,true);
            }
            if (first) { first=false; sleep_us(200); }     // the burst must be waiting before the first edge
            carry+=us*cyclesPerUs; uint32_t whole=uint32_t(carry), high=uint32_t(HighUs*cyclesPerUs); carry-=whole;
            pio_sm_put(P,clk,high-2); pio_sm_put(P,clk,whole-high-7);
            if (s.pos%24==0) { gpio_put(pin::Led,true); dark=make_timeout_time_ms(60); }
            if (talking() && !told) { told=true; help(); }
            if (!talking()) told=false;
        }
        if (time_reached(dark)) gpio_put(pin::Led,false);
        int k=getchar_timeout_us(0);
        if (k=='a' || k=='l') { s.jump(k=='a'); printf("%s jump to %.0f BPM\n",k=='a'?"announced":"late",s.next); }
        else if (k=='d') { s.data=!s.data; printf("data %s\n",s.data?"on":"off"); }
        else if (k>='1' && k<='4') { want=k-'1'; printf("%lu bit/s\n",(unsigned long)Rates[want]); }
        else if (k>' ') { help(); printf("Bursts that missed their pulse: %u\n",missed); }
    }
}

static void receiver() {
    constexpr uint TicksEvery=4;
    static Meter m(clock_get_hz(clk_sys)/1e6/TicksEvery);
    const uint pins[]={pin::RefIn,pin::ClkIn,pin::TrigIn}; uint edges=pio_add_program(P,&link_edges_program), rx=pio_add_program(P,&link_rx_program);
    for (uint i=0;i<3;++i) {
        pio_gpio_init(P,pins[i]);
        if (i) { gpio_pull_up(pins[i]); gpio_set_inover(pins[i],GPIO_OVERRIDE_INVERT); }   // both circuits invert
        else gpio_disable_pulls(pins[i]);
        pio_sm_set_consecutive_pindirs(P,i,pins[i],1,false);
        auto c=link_edges_program_get_default_config(edges);
        sm_config_set_jmp_pin(&c,pins[i]); sm_config_set_in_shift(&c,false,false,32); sm_config_set_fifo_join(&c,PIO_FIFO_JOIN_RX);
        pio_sm_init(P,i,edges,&c); pio_sm_exec(P,i,pio_encode_set(pio_x,0)); pio_sm_exec(P,i,pio_encode_set(pio_y,1));
    }
    gpio_pull_down(pin::RefIn);                          // no REF wire: stays low
    pio_gpio_init(P,pin::DataIn); gpio_pull_up(pin::DataIn); pio_sm_set_consecutive_pindirs(P,3,pin::DataIn,1,false);
    auto c=link_rx_program_get_default_config(rx);
    sm_config_set_in_pins(&c,pin::DataIn); sm_config_set_jmp_pin(&c,pin::DataIn); sm_config_set_in_shift(&c,true,false,32); sm_config_set_fifo_join(&c,PIO_FIFO_JOIN_RX);
    auto speed=[&]{ sm_config_set_clkdiv(&c,float(clock_get_hz(clk_sys)/(8.*Rates[m.rate]))); pio_sm_init(P,3,rx,&c); pio_sm_set_enabled(P,3,true); };
    speed(); pio_enable_sm_mask_in_sync(P,7);

    absolute_time_t dark=get_absolute_time(); uint64_t last=time_us_64(); bool clear=false;
    for (;;) {
        auto now=[]{ return double(time_us_64()); };
        auto stamp=[](uint32_t v){ return uint32_t(-(v>>1))&0x7fffffff; };     // the counters run down
        while (!pio_sm_is_rx_fifo_empty(P,0)) { uint32_t v=pio_sm_get(P,0); m.ref(v&1,stamp(v)); }
        while (!pio_sm_is_rx_fifo_empty(P,1)) {
            uint32_t v=pio_sm_get(P,1); m.link(v&1,stamp(v),now());
            if ((v&1) && m.synced && m.pos%24==0) { gpio_put(pin::Led,true); dark=make_timeout_time_ms(60); }
        }
        while (!pio_sm_is_rx_fifo_empty(P,2)) m.trig(pio_sm_get(P,2)&1);
        while (!pio_sm_is_rx_fifo_empty(P,3)) m.byte(uint8_t(pio_sm_get(P,3)>>24),now());
        if (time_reached(dark)) gpio_put(pin::Led,false);
        int k=getchar_timeout_us(0);
        if (k>='1' && k<='4') { m.rate=k-'1'; speed(); clear=true; printf("%lu bit/s\n",(unsigned long)Rates[m.rate]); }
        else if (k=='r') { clear=true; printf("counters cleared\n"); }
        else if (k>' ') printf("\nLINK receiver. 1 2 3 4: 62.5, 125, 250, 500 kbit/s. r: clear the counters.\n");
        if (m.inPulse) continue;                         // print and clear only between pulses
        if (clear) { clear=false; m.clear(); }
        if (m.jump.ready) {
            m.jump.ready=false; auto &j=m.jump;
            if (talking()) {
                printf("JUMP %.2f to %.2f BPM. Worst timing: plain clock %.2f ms, LINK ",j.from,j.to,j.plain);
                if (j.told) printf("%.3f ms (%s)\n",j.link,j.announced?"announced":"late"); else printf("was not told\n");
            }
        }
        if (time_us_64()-last<1000000) continue;
        last=time_us_64();
        if (!talking()) continue;
        auto &c=m.c;
        printf("%6.2f BPM | pulses %lu, TRIG %lu",m.synced?m.bpm:0.,(unsigned long)c.link,(unsigned long)c.trig);
        if (c.ref) printf(", sent %lu",(unsigned long)c.ref); else printf(", no REF wire");
        printf(" | data: %lu good, %lu damaged, %lu empty, %lu patterns",(unsigned long)c.clean,(unsigned long)c.damaged,(unsigned long)c.empty,(unsigned long)m.rx.complete);
        if (c.edge.any()) printf(" | edge %.2f to %.2f us late",c.edge.lo,c.edge.hi);
        if (c.width.any()) printf(" | length %+.2f to %+.2f us",c.width.lo,c.width.hi);
        printf("\n");
    }
}

int main() {
    gpio_init(pin::Role); gpio_pull_up(pin::Role);
    gpio_init(pin::Led); gpio_set_dir(pin::Led,GPIO_OUT);
    stdio_init_all(); sleep_ms(10);
    if (gpio_get(pin::Role)) sender(); else receiver();
}
