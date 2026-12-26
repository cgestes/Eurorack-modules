#include "patch.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <utility>
using namespace s7;

struct Fixture {
    std::vector<std::pair<unsigned,unsigned>> writes,frames;
    uint16_t registers[32]{};
    unsigned fault=0, enabled=0;
    void dac(unsigned reg,uint16_t value) {
        assert(reg<32);
        writes.emplace_back(reg,value);
        registers[reg]=value;
        if(reg==9 && !(value&15)) ++enabled;
    }
    uint16_t read(unsigned reg) const {
        if(reg==1) return fault==1 || (fault==5 && enabled) ? 0x0920 : 0x0a61;
        if(reg==2 && fault==6) return 1;
        if(reg==6 && fault==2) return 0;
        return registers[reg];
    }
    uint16_t adc(uint16_t command,unsigned bytes) {
        frames.emplace_back(command,bytes);
        if(fault==3) return 0;
        if(fault==4 && (command>>8)==0x19) return 1; // last range register stuck narrow
        return command&255;
    }
    void delay(unsigned) {}
};

static uint16_t pack165(unsigned keys,unsigned trigs,unsigned cvs,bool clk,bool rst) {
    uint16_t active = uint16_t(((keys&15u)<<12) | ((trigs&15u)<<8) | ((cvs&15u)<<4) | (clk?8u:0u) | (rst?4u:0u));
    return uint16_t(~(active|((cvs>>4)&3)));
}

static void testShiftAndRouting() {
    assert(shiftByte(0x5,0xa)==0xa5);
    assert(shiftByte(0xf,0x0)==0x0f);
    assert(shiftByte(0x0,0xf)==0xf0);

    // Exhaustive check: pressing/bouncing any key combination NEVER disturbs TR/CV/CLK/RST plug states.
    Patch p;
    uint16_t baseWord = pack165(0, 0x5, 0xa, true, true);
    for(int ms=0; ms<15; ++ms) p.in.scanWord(baseWord);
    assert(p.in.canArm());
    p.tick(0, 0, 0, 32768);
    assert(p.source[0]==0 && p.source[1]==0 && p.source[2]==2 && p.source[3]==2);

    // Rapidly bounce all 4 keys on every single ms scan; plug states & routing stay rock solid!
    for(unsigned step=0; step<64; ++step) {
        unsigned k = step&15;
        p.in.scanWord(pack165(k, 0x5, 0xa, true, true));
        assert(p.in.gate[0].on() && !p.in.gate[1].on() && p.in.gate[2].on() && !p.in.gate[3].on());
        assert(!p.in.cv[0].on() && p.in.cv[1].on() && !p.in.cv[2].on() && p.in.cv[3].on());
        assert(p.in.clk.on() && p.in.rst.on());
    }

    // Global CLK drives all empty TRIG channels; TRIG 3 shields channels 3 & 4.
    Patch q;
    for(int ms=0; ms<15; ++ms) q.in.scanWord(pack165(0, 0x4, 0x0, true, true));
    // Initial high on CLK suppressed until it goes low.
    q.tick(0, 0, 4, 32768+20000);
    assert(!q.routed);
    q.tick(1, 0, 4, 32768);
    q.tick(2, 0, 4, 32768+20000);
    assert(q.routed==3 && q.eorMask()==3); // ch 1 & 2 pulsed, ch 3 & 4 shielded by silent TRIG 3
    assert(q.source[0]==4 && q.source[1]==4 && q.source[2]==2 && q.source[3]==2);

    // Global RST edge detection
    q.tick(3, 0, 5, 32768);
    q.tick(4, 0, 5, 32768+20000);
    assert(q.rstFlash);

    // CV1..4 periodic pulse does NOT hijack unclocked channels (dedicated CLK jack handles global clock).
    Patch r;
    for(int ms=0; ms<15; ++ms) r.in.scanWord(pack165(0, 0x0, 0x1, false, false));
    for(unsigned t=0; t<100; ++t) r.tick(t, 0, t%8, (t%8)==0 ? 32768+20000 : 32768);
    assert(r.routed==0 && r.source[0]==5);

    puts("PASS S7.4 74HC165/595, zero key-bounce crosstalk, CLK/RST routing, EOR mask, no CV hijack");
}

static void testTransients() {
    Patch p;
    auto word=pack165(0,1,0,false,false);
    for(int i=0;i<15;i++)p.in.scanWord(word);
    // One corrupt plug scan immediately before every edge, including global clock.
    for(unsigned i=0;i<96;i++){
        p.tick(i*640,0,4,32800);
        p.routed=0;
        p.in.scanWord(word ^ (1u<<8) ^ 8u);
        p.tick(i*640+1,1,4,32800);
        assert(p.routed==15 && !p.in.canArm());
        for(int t=0;t<19;t++)p.in.scanWord(word);
        assert(p.in.canArm());
    }
    for(int i=0;i<14;i++)p.in.scanWord(pack165(0,0,0,false,false));
    assert(p.in.gate[0].on());
    p.in.scanWord(pack165(0,0,0,false,false));
    p.tick(62000,0,4,32800);
    assert(!p.in.gate[0].on() && p.source[3]==5);
    for(unsigned i=0;i<6;i++) {
        assert(inputRange(i)==0 && milliVolts(i,i<4?32784:32800)==0);
        assert(milliVolts(i,32768)==(i<4?-5:-10));
        assert(milliVolts(i,i<4?64713:64659)==10000);
        assert(milliVolts(i,i<4?854:941)==-10000);
    }
    puts("PASS 96/96 edges across all four channels with glitches, 15 ms unplug, wide ADC");
}

static void testPulseCapture() {
    // All four lines carry the same 5 us pulse. Sweep its phase in 0.25 us
    // increments over one 31.25 us tick at the GPIO, after the NPN receiver.
    unsigned levelHits=0, captureHits=0;
    for(int phase=0; phase<125; ++phase) {
        Patch polled, latched;
        for(int i=0;i<15;++i) {
            uint16_t w=pack165(0,15,0,false,false);
            polled.in.scanWord(w);
            latched.in.scanWord(w);
        }
        for(int i=0;i<5;++i) {
            int age=(i-1)*125-phase;
            bool high=age>=0 && age<20;
            bool falling=age>=0 && age<125;
            unsigned raw=(high?0x1111:0x2222) | (falling?0x4444:0) | 0xaaaa0000;
            unsigned level=triggerBits(raw);
            polled.tick(i,level,i,32768);
            latched.tick(i,level,i,32768,triggerBits(raw>>2));
            if(polled.routed==15) ++levelHits;
            if(latched.routed==15) ++captureHits;
            polled.clearFlashes();
            latched.clearFlashes();
        }
    }
    assert(levelHits==20 && captureHits==125);
    for(unsigned i=0;i<4;i++) {
        Patch p;
        for(int ms=0;ms<15;++ms) p.in.scanWord(pack165(0,15,0,false,false));
        unsigned level=triggerBits(1u<<(4*i)), edge=triggerBits((4u<<(4*i))>>2);
        assert(level==1u<<i && edge==level);
        p.tick(0,level,0,32768,edge); // held during plug-in
        assert(!p.routed);
        p.tick(1,0,1,32768);
        p.tick(2,level,2,32768,edge);
        assert(p.routed==level);
        p.clearFlashes();
        p.tick(3,level,3,32768);
        p.tick(4,0,4,32768);
        assert(!p.routed);
        p.tick(5,0,5,32768,edge);
        assert(p.routed==level);
    }
    puts("PASS 5 us digital TRIG on all four GPIOs, 20/125 phases by level, 125/125 with falling-edge latch");
}

static void testX() {
    static_assert(adcChannels==8);
    for(unsigned raw=0; raw<65536; ++raw) {
        Patch p;
        for(int ms=0;ms<15;ms++) p.in.scanWord(raw);
        Indicators view;
        view.read(p);
        assert((view.cvMask>>4)==(((~raw>>4)&15)|((~raw&3)<<4)));
        assert((view.known&0x3ff)==0x3ff);
        assert(view.clkPlug==!(raw&8) && view.rstPlug==!(raw&4));
        for(unsigned i=0;i<4;i++)assert(p.in.key[i].on()==!(raw&(1<<(12+i))));
    }
    for(unsigned i=6;i<8;i++) {
        for(int mv=-10000;mv<=10000;mv++) {
            double node=mv*2200000./2202210.;
            auto raw=uint16_t(32768.5+(node*1000000+2250.*2210)/1002210*3.2);
            assert(milliVolts(i,raw)==mv);
        }
    }
    Patch p;
    for(int ms=0;ms<15;ms++) p.in.scanWord(0xffff);
    for(int ms=0;ms<14;ms++) p.in.scanWord(0xfffc);
    assert(!p.in.canArm() && !p.in.cv[4].on() && !p.in.cv[5].on());
    p.in.scanWord(0xfffc);
    assert(p.in.canArm() && p.in.cv[4].on() && p.in.cv[5].on());
    for(unsigned t=0;t<4096;t++) p.tick(t,0,6+(t%2),t&2?65535:0);
    assert(!p.routed && !p.physical && !p.rstFlash);
    for(int ms=0;ms<15;ms++) p.in.scanWord(0xfffe);
    assert(p.in.cv[4].on() && !p.in.cv[5].on());
    puts("PASS all 65536 contact words, two debounced X inputs, 40002 nominal mV checks, no clock/reset hijack");
}
int main() {
    testX();
    testPulseCapture();
    testTransients();
    testShiftAndRouting();
    Fixture ok;
    assert(start(ok) && ok.enabled==1);
    // Verify 8-channel AUTO_SEQ_EN (0xff) and all 8 ADS8688A range registers (5..12)
    assert(ok.frames[0]==std::make_pair(0x8500u,4u));
    assert(ok.frames[1]==std::make_pair(unsigned(adcWrite(1,0xff)),3u));
    for(unsigned i=0;i<adcChannels;++i)
        assert(ok.frames[2+i]==std::make_pair(unsigned(adcWrite(5+i,inputRange(i))),3u));
    assert(ok.frames.back()==std::make_pair(0xa000u,4u));
    for(unsigned fault=1; fault<=6; ++fault) {
        Fixture bad;
        bad.fault=fault;
        assert(!start(bad) && bad.registers[9]==0xffff);
    }
    puts("PASS S7.4 ADS8688A 8-ch + DAC81404 startup and 6 injected fault checks");
}
