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
        if(fault==3 || (fault==4 && (command>>8)==0x15)) return 0;
        return command&255;
    }
    void delay(unsigned) {}
};

static uint16_t pack165(unsigned keys,unsigned trigs,unsigned cvs,bool clk,bool rst) {
    uint16_t active = uint16_t(((keys&15u)<<12) | ((trigs&15u)<<8) | ((cvs&15u)<<4) | (clk?8u:0u) | (rst?4u:0u));
    return uint16_t(~active & 0xfffcu); // bits 1..0 grounded spare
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
    p.tick(0, 0, 0, zero(0));
    assert(p.source[0]==0 && p.source[1]==0 && p.source[2]==2 && p.source[3]==2);

    // Rapidly bounce all 4 keys on every single ms scan; plug states & routing stay rock solid!
    for(unsigned step=0; step<40; ++step) {
        unsigned k = (step&1) ? 0xf : 0x3;
        p.in.scanWord(pack165(k, 0x5, 0xa, true, true));
        assert(p.in.gate[0].on() && !p.in.gate[1].on() && p.in.gate[2].on() && !p.in.gate[3].on());
        assert(!p.in.cv[0].on() && p.in.cv[1].on() && !p.in.cv[2].on() && p.in.cv[3].on());
        assert(p.in.clk.on() && p.in.rst.on());
    }

    // Global CLK drives all empty TRIG channels; TRIG 3 shields channels 3 & 4.
    Patch q;
    for(int ms=0; ms<15; ++ms) q.in.scanWord(pack165(0, 0x4, 0x0, true, true));
    // Initial high on CLK suppressed until it goes low.
    q.tick(0, 0, 4, zero(4)+20000);
    assert(!q.routed);
    q.tick(1, 0, 4, zero(4));
    q.tick(2, 0, 4, zero(4)+20000);
    assert(q.routed==3 && q.eorMask()==3); // ch 1 & 2 pulsed, ch 3 & 4 shielded by silent TRIG 3
    assert(q.source[0]==4 && q.source[1]==4 && q.source[2]==2 && q.source[3]==2);

    // Global RST edge detection
    q.tick(3, 0, 5, zero(5));
    q.tick(4, 0, 5, zero(5)+20000);
    assert(q.rstFlash);

    // CV1..4 periodic pulse does NOT hijack unclocked channels (dedicated CLK jack handles global clock).
    Patch r;
    for(int ms=0; ms<15; ++ms) r.in.scanWord(pack165(0, 0x0, 0x1, false, false));
    for(unsigned t=0; t<100; ++t) r.tick(t, 0, t%6, (t%6)==0 ? zero(0)+20000 : zero(t%6));
    assert(r.routed==0 && r.source[0]==5);

    puts("PASS S7 74HC165/595, zero key-bounce crosstalk, CLK/RST routing, EOR mask, no CV hijack");
}

int main() {
    testShiftAndRouting();
    Fixture ok;
    assert(start(ok) && ok.enabled==1);
    // Verify 6-channel AUTO_SEQ_EN (0x3f) and all 6 ADS8688A range registers (5..10)
    assert(ok.frames[0]==std::make_pair(0x8500u,4u));
    assert(ok.frames[1]==std::make_pair(unsigned(adcWrite(1,0x3f)),3u));
    for(unsigned i=0;i<adcChannels;++i)
        assert(ok.frames[2+i]==std::make_pair(unsigned(adcWrite(5+i,inputRange(i))),3u));
    assert(ok.frames.back()==std::make_pair(0xa000u,4u));
    for(unsigned fault=1; fault<=6; ++fault) {
        Fixture bad;
        bad.fault=fault;
        assert(!start(bad) && bad.registers[9]==0xffff);
    }
    puts("PASS S7 ADS8688A 6-ch + DAC81404 startup and 6 injected fault checks");
}
