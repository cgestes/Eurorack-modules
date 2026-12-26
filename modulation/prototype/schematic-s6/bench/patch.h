#pragma once
#include "protocol.h"

namespace s6 {
// Bits 0 and 1 are independent mechanical contacts. Bit 2 is the momentary key.
// Reject ambiguous codes instead of rounding to the nearest state.
constexpr int centers[8]={3723,3275,2920,2637,2402,2207,2040,1898};
constexpr int decode(int adc) {
    for(int k=0;k<8;++k)
        if(adc>=centers[k]-55 && adc<=centers[k]+55) return k;
    return -1;
}

struct Contact {
    bool candidate=false, committed=false;
    unsigned count=0;
    void scan(bool value) {
        if(value!=candidate) {candidate=value;count=0;}
        if(count<15) ++count;
        if(count==15) committed=candidate;
    }
    bool stable() const {return count==15;}
    bool on() const {return committed;}
};

struct Row {
    Contact cv,gate,key;
    int code=-1;
    unsigned badStreak=0;
    void scan(int adc) {
        code=decode(adc);
        if(code<0) {
            // Brief out-of-window samples (e.g., mechanical key bounce across ladder codes)
            // invalidate the key immediately, but only drop committed plug states after
            // 15 consecutive invalid scans so pressing a key never breaks clock routing.
            key=Contact{};
            if(badStreak<15) ++badStreak;
            if(badStreak==15) cv=gate=Contact{};
            return;
        }
        badStreak=0;
        cv.scan(code&1);
        gate.scan(code&2);
        key.scan(code&4);
    }
};

// Clock time is in 32 kHz ticks, including CV channels read every fourth tick.
// Require a low after attachment. Use unsigned differences across timer wrap.
struct Tracker {
    unsigned last=0, period=0;
    bool high=true, first=false, locked=false;
    void clear() {*this=Tracker{};}
    bool observe(bool enabled,bool level,unsigned now) {
        if(!enabled) {if(first || !high) clear();return false;}
        unsigned dt=now-last;
        if(first && dt>(period?period*5/2:128000u)) {
            first=locked=false;
            period=0;
        }
        bool edge=!high && level;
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

// 0..3 physical TRIG, 4..7 physical CV, 8 silent, 9 contact settling.
// One quiet patched TRIG breaks the chain even if another source is clocking.
struct Patch {
    Row row[4]{};
    Tracker sensor[8]{};
    unsigned source[4]={9,9,9,9}, automatic=8;
    unsigned width[4]{};
    unsigned physical=0, routed=0;
    bool canArm() const {
        for(const auto &r:row)
            if(!r.cv.stable() || !r.gate.stable() || !r.key.stable() || r.key.on()) return false;
        return true;
    }
    void tick(unsigned now,unsigned gates,unsigned cvIndex,uint16_t raw) {
        unsigned edges=0;
        for(unsigned i=0;i<4;i++)
            if(sensor[i].observe(row[i].gate.on(),gates&(1u<<i),now)) edges|=1u<<i;
        auto &c=sensor[4+cvIndex];
        int delta=int(raw)-zero(cvIndex);
        // Approx. 2 V rising, 0.8 V falling at a low-impedance source.
        if(c.observe(row[cvIndex].cv.on(),delta>=(c.high?5098:12744),now))
            edges|=16u<<cvIndex;
        if(automatic>=8 || !sensor[automatic].locked || !row[automatic-4].cv.on()) {
            automatic=8;
            for(unsigned j=4;j<8;j++)
                if(sensor[j].locked && row[j-4].cv.on()) {automatic=j;break;}
        }
        unsigned selected=automatic;
        physical|=edges;
        for(unsigned i=0;i<4;i++) {
            if(!row[i].gate.stable()) selected=9;
            else if(row[i].gate.on()) selected=i;
            if(source[i]!=selected) {width[i]=0; routed&=~(1u<<i);}
            source[i]=selected;
            if(edges&(1u<<selected)) {
                routed|=1u<<i;
                width[i]=160; // 5 ms
            } else if(width[i]) --width[i];
        }
    }
    void clearFlashes() {physical=routed=0;}
};

struct Indicators {
    unsigned mask=0, known=0, clocks=0, flashes=0, routed=0, bad=0;
    unsigned source[4]={9,9,9,9};
    void read(const Patch &p) {
        mask=known=clocks=bad=0;
        flashes=p.physical;
        routed=p.routed;
        for(unsigned i=0;i<4;i++) {
            source[i]=p.source[i];
            if(p.row[i].code<0) bad|=1u<<i;
            if(p.row[i].gate.stable()) known|=1u<<i;
            if(p.row[i].gate.on()) mask|=1u<<i;
            if(p.row[i].cv.stable()) known|=16u<<i;
            if(p.row[i].cv.on()) mask|=16u<<i;
        }
        for(unsigned i=0;i<8;i++) if(p.sensor[i].locked) clocks|=1u<<i;
        clocks&=mask;
        flashes&=mask;
    }
};
}
