#pragma once
#include "protocol.h"

namespace s7 {
// Pure digital debounce for 2x 74HC165 inputs.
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

// 16-bit 74HC165 chain bit map (active-low on hardware: 0 = active/plugged):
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
        if(!enabled) {if(first || !high) clear();return false;}
        unsigned dt=now-last;
        if(first && dt>(period?period*5/2:128000u)) {
            first=locked=false;
            period=0;
        }
        // An isolated pulse can start and finish between two level reads.
        // Suppress a held gate on insertion and count a sampled edge only once.
        bool edge=!high && (level || pulse);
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

// Source codes: 0..3 = TRIG1..4, 4 = global CLK, 5 = silent, 6 = settling.
// Unlike S6.1, CV1..4 no longer auto-hijack unclocked channels because S7 has a dedicated CLK jack.
// One RP2350 IO_BANK0 INTR0 snapshot. TRIG receivers are active low.
// Each nibble holds low level, high level, falling edge, rising edge.
constexpr unsigned triggerEdgeMask=0x4444u;
inline unsigned triggerBits(unsigned raw) {
    return (raw&1u)|((raw>>3)&2u)|((raw>>6)&4u)|((raw>>9)&8u);
}
struct Patch {
    Inputs in{};
    Tracker trig[4]{}, globalClk{}, globalRst{};
    unsigned source[4]={6,6,6,6};
    unsigned width[4]{};
    unsigned physical=0, routed=0; // bits 0..3 TRIG, bit 4 CLK, bit 5 RST
    bool rstFlash=false;
    unsigned eorMask() const {
        unsigned m=0;
        for(unsigned i=0;i<4;i++) if(width[i]) m|=1u<<i;
        return m;
    }
    void tick(unsigned now,unsigned gates,unsigned adcCh,uint16_t raw,unsigned pulses=0) {
        unsigned edges=0;
        for(unsigned i=0;i<4;i++)
            if(trig[i].observe(in.gate[i].on(),(gates&(1u<<i))!=0,now,(pulses&(1u<<i))!=0)) edges|=1u<<i;
        if(adcCh==4) {
            int mv=milliVolts(4,raw);
            if(globalClk.observe(in.clk.on(),mv>=(globalClk.high?800:2000),now))
                edges|=1u<<4;
        } else if(adcCh==5) {
            int mv=milliVolts(5,raw);
            if(globalRst.observe(in.rst.on(),mv>=(globalRst.high?800:2000),now)) {
                edges|=1u<<5;
                rstFlash=true;
            }
        }
        physical|=edges;
        unsigned selected = !in.clk.known ? 6 : (in.clk.on() ? 4 : 5);
        for(unsigned i=0;i<4;i++) {
            if(!in.gate[i].known) selected=6;
            else if(in.gate[i].on()) selected=i;
            if(source[i]!=selected) {width[i]=0; routed&=~(1u<<i);}
            source[i]=selected;
            if(selected<5 && (edges&(1u<<selected))) {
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
    unsigned source[4]={6,6,6,6};
    void read(const Patch &p) {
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
