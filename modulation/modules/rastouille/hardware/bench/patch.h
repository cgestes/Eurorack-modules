#pragma once
#include "protocol.h"

namespace s7 {
// Read MSB before clocking. /PL has already risen with the pot address valid.
// 15 clocks return both Core bytes. 31 clocks also return both Panel bytes.
template<class IO>
inline __attribute__((always_inline)) uint32_t shiftIn(IO& io,bool full) {
    io.settle();
    io.clock(false);
    io.settle();
    uint32_t word=io.data();
    for(unsigned n=full?31:15;n;--n) {
        io.clock(true);
        io.settle();
        io.clock(false);
        io.settle();
        word=(word<<1)|unsigned(io.data());
    }
    return word;
}

// Pure digital debounce for 2x 74HCS165 inputs.
// Zero analog-ladder crosstalk: pressing/releasing any key never disturbs plug states.
struct Contact {
    bool candidate=false, committed=false, known=false;
    unsigned count=0;
    void scan(bool value) {
        if(value!=candidate) {candidate=value;count=0;}
        if(count<15) ++count;
        if(count==15) {committed=candidate;known=true;}
    }
    bool stable() const {return count==15;}
    bool on() const {return committed;}
};

// 16-bit 74HCS165 chain bit map (active-low on hardware: 0 = active/plugged):
//   Bit 15..12 : KEY4..KEY1
//   Bit 11..8  : TR4..TR1 plug
//   Bit  7..4  : CV4..CV1 plug
//   Bit  3     : CLK plug
//   Bit  2     : RST plug
//   Bit  1..0  : X CV6..CV5 plug (both high without X)
struct Inputs {
    Contact key[4]{}, gate[4]{}, cv[6]{}, clk{}, rst{};
    void scanWord(uint16_t raw) {
        uint16_t active = ~raw;
        for(unsigned i=0;i<4;i++) {
            key[i].scan((active>>(12+i))&1u);
            gate[i].scan((active>>(8+i))&1u);
            cv[i].scan((active>>(4+i))&1u);
        }
        cv[4].scan(active&1u);
        cv[5].scan((active>>1)&1u);
        clk.scan((active>>3)&1u);
        rst.scan((active>>2)&1u);
    }
    bool canArm() const {
        for(unsigned i=0;i<4;i++)
            if(!key[i].stable() || key[i].on() || !gate[i].stable() || !cv[i].stable()) return false;
        return clk.stable() && rst.stable() && cv[4].stable() && cv[5].stable();
    }
};

struct Tracker {
    unsigned last=0, period=0;
    bool high=true, first=false, locked=false;
    void clear() {*this=Tracker{};}
    bool observe(bool enabled,bool level,unsigned now,bool pulse=false) {
        return update(enabled,level,now,!high && (level || pulse));
    }
    bool update(bool enabled,bool level,unsigned now,bool edge) {
        if(!enabled) {if(first || !high) clear();return false;}
        unsigned dt=now-last;
        if(first && dt>(period?period*5/2:128000u)) {
            first=locked=false;
            period=0;
        }
        high=level;
        if(!edge) return false;
        if(first && dt>=640 && dt<=128000) {
            unsigned diff=dt>period?dt-period:period-dt;
            locked=period && diff*20<=period;
            period=dt;
        } else {
            period=0;
            locked=false;
        }
        first=true;
        last=now;
        return true;
    }
};

// U23 reads the parity of rising edges. U24 reads the instantaneous level.
// Both bytes follow the ADC order CV1..4, CLK, RST, CV5..6.
// Never use the level as a second edge source. A transition at /PL may
// appear in adjacent snapshots on the direct and flip-flop paths.
struct Capture {
    uint8_t previous=0, armed=0, levels=0;
    uint8_t read(uint16_t word,uint8_t plugged) {
        uint8_t parity=word>>8;
        levels=word & plugged;
        uint8_t rises=(parity ^ previous) & armed & plugged;
        previous=parity;
        // Initial parity is arbitrary. Require an observed low after insertion.
        armed=(armed | ~levels) & plugged;
        return rises;
    }
};

// Physical edge bits and source identifiers. AUTO follows the normal chain.
enum Source : unsigned { Clock=4, Reset=5, Cv1=6, Silent=12, Settling=13 };
constexpr unsigned fastBit(unsigned jack) {
    return jack<4 ? jack : jack+2;
}
constexpr unsigned cvEdges(unsigned adcBits) {
    return (adcBits&15u) | ((adcBits>>2)&48u);
}
// One RP2350 IO_BANK0 INTR0 snapshot. TRIG receivers are active low.
// Each nibble holds low level, high level, falling edge, rising edge.
constexpr unsigned triggerEdgeMask=0x4444u;
inline unsigned triggerBits(unsigned raw) {
    return (raw&1u)|((raw>>3)&2u)|((raw>>6)&4u)|((raw>>9)&8u);
}
struct Patch {
    Inputs in{};
    Tracker trig[4]{}, dual[8]{};
    Capture capture{};
    unsigned assignment[4]{}; // 0 auto, 1..6 CV, 7 CLK, 8 RST
    unsigned counts[4]{};
    void turn(unsigned lane,int steps) {
        assignment[lane]=(int(assignment[lane])+steps%9+9)%9;
    }
    unsigned source[4]={Settling,Settling,Settling,Settling};
    unsigned width[4]{};
    unsigned physical=0, routed=0; // bits 0..3 TRIG, bit 4 CLK, bit 5 RST, 6..11 CV
    bool rstFlash=false;
    unsigned eorMask() const {
        unsigned m=0;
        for(unsigned i=0;i<4;i++) if(width[i]) m|=1u<<i;
        return m;
    }
    void tick(unsigned now,unsigned gates,uint16_t frame,unsigned pulses=0) {
        unsigned edges=0;
        for(unsigned i=0;i<4;i++)
            if(trig[i].observe(in.gate[i].on(),(gates&(1u<<i))!=0,now,(pulses&(1u<<i))!=0)) edges|=1u<<i;
        unsigned plugs=(in.clk.on()?16u:0u)|(in.rst.on()?32u:0u);
        for(unsigned j=0;j<6;++j) plugs|=unsigned(in.cv[j].on())<<fastBit(j);
        unsigned rises=capture.read(frame,plugs);
        for(unsigned j=0;j<8;++j)
            dual[j].update(plugs&(1u<<j),capture.levels&(1u<<j),now,rises&(1u<<j));
        edges|=(rises&48u) | (cvEdges(rises)<<Cv1);
        rstFlash|=(edges&(1u<<Reset))!=0;
        physical|=edges;
        unsigned normal = !in.clk.known ? Settling : (in.clk.on() ? Clock : Silent);
        for(unsigned i=0;i<4;i++) {
            if(!in.gate[i].known) normal=Settling;
            else if(in.gate[i].on()) normal=i;
            // Each manual override affects only its own output. A missing
            // assigned jack stays silent and cannot steal a neighbouring clock.
            const unsigned a=assignment[i];
            unsigned selected=!a ? normal : a<=6 ? Cv1+a-1 : Clock+a-7;
            if(source[i]!=selected) {
                counts[i]=width[i]=0;
                routed&=~(1u<<i);
            }
            source[i]=selected;
            if(edges&(1u<<selected)) {
                if(++counts[i]==100000000u) counts[i]=0;
                routed|=1u<<i;
                width[i]=160; // 5 ms EOR/OUT pulse @ 32 kHz
            } else if(width[i]) --width[i];
        }
    }
    void clearFlashes() {physical=routed=0; rstFlash=false;}
};

struct Indicators {
    unsigned trMask=0, cvMask=0, known=0, flashes=0, routed=0, eor=0;
    bool clkPlug=false, rstPlug=false, clkFlash=false, rstFlash=false;
    unsigned source[4]={Settling,Settling,Settling,Settling};
    unsigned counts[4]{}, manual=0, levels=0;
    void read(const Patch &p) {
        manual=0;
        levels=(p.capture.levels&48u) | (cvEdges(p.capture.levels)<<Cv1);
        trMask=cvMask=known=0;
        flashes=p.physical;
        routed=p.routed;
        eor=p.eorMask();
        clkPlug=p.in.clk.on();
        rstPlug=p.in.rst.on();
        clkFlash=(p.physical&(1u<<4))!=0;
        rstFlash=p.rstFlash;
        for(unsigned i=0;i<4;i++) {
            source[i]=p.source[i];
            counts[i]=p.counts[i];
            if(p.assignment[i]) manual|=1u<<i;
            if(p.trig[i].high && p.in.gate[i].on()) levels|=1u<<i;
            if(p.in.gate[i].known) known|=1u<<i;
            if(p.in.gate[i].on()) trMask|=1u<<i;
        }
        for(unsigned i=0;i<6;i++) {
            if(p.in.cv[i].known) known|=16u<<i;
            if(p.in.cv[i].on()) cvMask|=16u<<i;
        }
    }
};
}
