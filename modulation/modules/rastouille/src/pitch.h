#pragma once
#include <stdint.h>
#include "ping.h"

namespace rastouille {
// 12-TET. Bit zero is always relative to the selected root.
enum Scale { Bypass, Chromatic, Major, Minor, Dorian, Phrygian, Lydian, Mixolydian,
             MajorPent, MinorPent, HarmonicMinor, WholeTone, Custom, ScaleCount };
constexpr const char *scaleNames[] = {"OFF","CHROMATIC","MAJOR","MINOR","DORIAN","PHRYGIAN",
    "LYDIAN","MIXOLYDIAN","MAJ PENT","MIN PENT","HARM MIN","WHOLE TONE","CUSTOM"};
constexpr const char *noteNames[]={"C","C#","D","D#","E","F","F#","G","G#","A","A#","B"};
constexpr unsigned masks[] = {0,0xfff,0xab5,0x5ad,0x6ad,0x5ab,0xad5,0x6b5,
                              0x295,0x4a9,0x9ad,0x555};
static_assert(sizeof(masks)/sizeof(*masks)==Custom);
inline int chroma(int n) { return (n%12+12)%12; }
inline int transposeSteps(float knob) { return int(knob*24+.5f)-12; }
inline int glideTime(float knob) { return int(500*knob*knob+.5f); }

struct Pitch {
    int scale=Bypass, root=0, octave=0, degree=0, hysteresis=4, delayMs=1;
    unsigned custom=masks[Major];
    int savedScale=Chromatic;
    void setScale(int next) {
        if (!next && scale) savedScale=scale;
        scale=next;
    }
    unsigned mask() const { return scale==Custom ? custom : masks[scale]; }
    bool allows(int n) const { return (mask() >> chroma(n-root)) & 1; }
    void toggle(int n) {
        unsigned changed=(scale ? mask() : custom) ^ (1u<<chroma(n-root));
        if (changed) {custom=changed;scale=Custom;}
    }
};

struct Quantizer {
    static constexpr int none=-128;
    int snapped=none, note=none;
    unsigned gate=0;
    float input=0, volts=0;
    bool changed=false;

    // Find the two adjacent legal pitches, including across zero and at the rails.
    // Once a note is playing, require passage beyond the midpoint by h cents.
    int nearest(float semis,const Pitch &q,int first=-60) const {
        const int last=first+120;
        int low=int(semis);
        if (low>semis) --low;
        int high=low+1;
        while (low>=first && !q.allows(low)) --low;
        while (high<=last && !q.allows(high)) ++high;
        if (low < first) return high;
        if (high > last) return low;
        float middle=.5f*(low+high), h=.01f*q.hysteresis;
        if (snapped==low) middle+=h;
        if (snapped==high) middle-=h;
        return semis>=middle ? high : low;
    }

    // A ten-octave window, normally -5..+5 V. Unipolar lanes start at 0 V.
    float run(float in, const Pitch &q, int glide=0, int first=-60) {
        const int last=first+120;
        input=in;
        changed=false;
        if (!q.scale) {
            snapped=note=none;
            gate=0;
            return volts=in;
        }
        int base=nearest(in*12,q,first);
        // Keep harmony in key. Stop at the last scale degree in range.
        int n=base,dir=q.degree<0?-1:1;
        for(int i=0;i!=q.degree;i+=dir) {
            int k=n+dir;
            while(k>=first && k<=last && !q.allows(k)) k+=dir;
            if (k < first || k > last) break;
            n=k;
        }
        n+=12*q.octave;
        if(n>last) {n=last; while(!q.allows(n)) --n;}
        if(n<first) {n=first; while(!q.allows(n)) ++n;}
        bool start=note==none;
        changed=n!=note;
        snapped=base;
        note=n;
        if(changed) gate=sampleRate/200; // 5 ms note-change pulse
        else if(gate) --gate;
        float target=n/12.f;
        if(!start && glide) {
            float step=1000.f/(glide*sampleRate); // milliseconds per volt
            if(target>volts+step) return volts+=step;
            if(target<volts-step) return volts-=step;
        }
        return volts=target;
    }
};
}
