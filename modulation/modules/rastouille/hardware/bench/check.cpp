#include "panel.h"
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
    p.tick(0, 0, 0);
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
    q.tick(0, 0, 0x1010);
    assert(!q.routed);
    q.tick(1, 0, 0x1000);
    q.tick(2, 0, 0x0010);
    assert(q.routed==3 && q.eorMask()==3); // ch 1 & 2 pulsed, ch 3 & 4 shielded by silent TRIG 3
    assert(q.source[0]==4 && q.source[1]==4 && q.source[2]==2 && q.source[3]==2);

    // Global RST edge detection
    q.tick(3, 0, 0x0000);
    q.tick(4, 0, 0x2020);
    assert(q.rstFlash);

    // CV1..4 periodic pulse does NOT hijack unclocked channels (dedicated CLK jack handles global clock).
    Patch r;
    for(int ms=0; ms<15; ++ms) r.in.scanWord(pack165(0, 0x0, 0x1, false, false));
    for(unsigned t=0; t<100; ++t) r.tick(t, 0, ((t/8)&1)*256 + (t%8==0));
    assert(r.routed==0 && r.source[0]==Silent);

    puts("PASS S7.5 74HCS165 + HC595, zero key-bounce crosstalk, CLK/RST routing, EOR mask, no CV hijack");
}

static void testTransients() {
    Patch p;
    auto word=pack165(0,1,0,false,false);
    for(int i=0;i<15;i++)p.in.scanWord(word);
    // One corrupt plug scan immediately before every edge, including global clock.
    for(unsigned i=0;i<96;i++){
        p.tick(i*640,0,0);
        p.routed=0;
        p.in.scanWord(word ^ (1u<<8) ^ 8u);
        p.tick(i*640+1,1,0);
        assert(p.routed==15 && !p.in.canArm());
        for(int t=0;t<19;t++)p.in.scanWord(word);
        assert(p.in.canArm());
    }
    for(int i=0;i<14;i++)p.in.scanWord(pack165(0,0,0,false,false));
    assert(p.in.gate[0].on());
    p.in.scanWord(pack165(0,0,0,false,false));
    p.tick(62000,0,0);
    assert(!p.in.gate[0].on() && p.source[3]==Silent);
    for(unsigned i=0;i<6;i++) {
        assert(inputRange(i)==0 && milliVolts(i,32784)==0);
        assert(milliVolts(i,32768)==-5);
        assert(milliVolts(i,64713)==10000);
        assert(milliVolts(i,854)==-10000);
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
            polled.tick(i,level,0);
            latched.tick(i,level,0,triggerBits(raw>>2));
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
        p.tick(0,level,0,edge); // held during plug-in
        assert(!p.routed);
        p.tick(1,0,0);
        p.tick(2,level,0,edge);
        assert(p.routed==level);
        p.clearFlashes();
        p.tick(3,level,0);
        p.tick(4,0,0);
        assert(!p.routed);
        p.tick(5,0,0,edge);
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
    for(unsigned t=0;t<4096;t++) p.tick(t,0,t&2?0xc0:0);
    assert(!p.routed && !p.physical && !p.rstFlash);
    for(int ms=0;ms<15;ms++) p.in.scanWord(0xfffe);
    assert(p.in.cv[4].on() && !p.in.cv[5].on());
    puts("PASS all 65536 contact words, two debounced X inputs, 40002 nominal mV checks, no clock/reset hijack");
}
static void testScan() {
    struct Bus {
        uint32_t bits;
        bool cp;
        unsigned edges=0,waits=0;
        void clock(bool high) {
            assert(waits>0);
            if(high && !cp) {bits<<=1; ++edges;}
            cp=high;
            waits=0;
        }
        void settle() {++waits;}
        bool data() const {assert(!cp && waits>0);return bits>>31;}
    };
    for(unsigned bit=0;bit<32;++bit) for(unsigned opts=0;opts<8;++opts) {
        uint32_t bits=(1u<<bit) ^ ((opts&1)?0xffffffffu:0);
        bool full=opts&2;
        Bus bus{bits,bool(opts&4)};
        auto word=shiftIn(bus,full);
        assert(word==(full?bits:bits>>16));
        assert(bus.edges==(full?31u:15u) && !bus.cp);
    }
    puts("PASS 256 serial reads, both S0 start levels, walking zeros and ones, 15/31 clocks");
}

static void testDual() {
    // All possible start parities and simultaneous changes, including high
    // levels that lead/lag parity by a frame. Only parity creates events.
    for(unsigned base=0;base<256;++base) for(unsigned mask=0;mask<256;++mask) {
        Capture x;
        assert(!x.read(base<<8,255));
        assert(!x.read((base<<8)|mask,255));
        assert(x.read((base^mask)<<8,255)==mask);
        assert(!x.read(((base^mask)<<8)|mask,255));
        assert(!x.read(0,0));
        assert(!x.read(0xffff,255));
        assert(!x.read(0,255)); // learn after held insertion
        assert(x.read(mask<<8,255)==mask);
    }
    puts("PASS 65536 parity/edge combinations, skew, boot, removal, held insertion");

    for(unsigned a=1;a<=8;++a) for(unsigned lane=0;lane<4;++lane) {
        Patch p;
        auto raw=pack165(0,15,63,true,true);
        for(unsigned j=0;j<15;++j) p.in.scanWord(raw);
        p.turn(lane,a);
        unsigned src=a<=6?Cv1+a-1:Clock+a-7;
        unsigned pin=a<=4?a-1:a<=6?a+1:a-3; // expected Q bit
        unsigned bit=1u<<pin;
        p.tick(0,0,0xffff);
        assert(!p.physical && !p.routed);
        p.tick(1,0,0xff00);
        for(unsigned j=1;j<=1000;j++) {
            // Gate entirely between polls. One bad TN scan periodically.
            if(j%4==0) p.in.scanWord(0xffff);
            else p.in.scanWord(raw);
            p.tick(1+640*j,0,(255^(j%2?bit:0))<<8);
            assert(p.routed==(1u<<lane) && p.physical==(1u<<src));
            assert(p.source[lane]==src && p.counts[lane]==j);
            for(unsigned k=0;k<4;k++)if(k!=lane) assert(p.source[k]==k);
            p.clearFlashes();
        }
        assert(p.dual[pin].locked && p.dual[pin].period==640);
        p.turn(lane,-int(a));
        p.tick(650000,0,0xff00);
        assert(!p.counts[lane] && !p.eorMask() && p.source[lane]==lane);
    }
    puts("PASS 32000 isolated events across 8 sources x 4 lanes, clock lock, routing and key/plug noise");
    for(unsigned missing=0;missing<8;missing++) {
        Patch p;
        unsigned plugs=missing<6 ? 63^(1u<<missing) : 63;
        for(int j=0;j<15;j++)p.in.scanWord(pack165(0,0,plugs,missing!=6,missing!=7));
        p.turn(1,missing+1);
        p.tick(0,0,0);
        p.tick(1,0,0xffff);
        assert(!(p.routed&2));
    }
    Patch p;
    for(int j=0;j<15;j++)p.in.scanWord(pack165(0,15,63,true,true));
    p.tick(0,0,0);
    p.tick(1,15,0xffff,15);
    assert(p.physical==4095 && p.routed==15 && p.rstFlash);
    Frame f;
    f.ready=true;
    rastouille::Screen screen;
    for(unsigned n=0;n<9;n++) {
        for(int j=0;j<4;j++)p.turn(j,1);
        p.tick(2+n,0,0);
        f.plugs.read(p);
        for(auto& c:f.plugs.counts)c=99999999;
        for(auto& v:f.input)v=0;
        for(auto test:{ClockTest,Mid}) {
            f.test=test;
            f.peakCycles=3749;
            for(unsigned a=0;a<2;a++) {
                f.armed=a;
                paint(screen,f);
            }
        }
    }
    puts("PASS unplugged overrides silent, 12 simultaneous inputs, CLOCK and normal LCD screens");
}

int main() {
    testScan();
    testDual();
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
        assert(!start(bad));
        if (fault==1) assert(bad.writes.empty());
        else assert(bad.registers[9]==0xffff);
    }
    puts("PASS S7.5 ADS8688A 8-ch + DAC81404 startup and 6 injected fault checks");
}
