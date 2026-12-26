#pragma once
#include <stdint.h>

namespace rastouille {
// Each family remembers its settings, including when another mode is playing.
enum EnvShape { Plain, Bend, Double, Ratchet, Bounce, Vary };
enum OscShape { Basic, Fold, Steps, FM, Morph, Drift };
constexpr int shapeCount=6;
struct ShapeSet {
    uint8_t index=0;
    uint8_t amount[shapeCount]={0,80,65,60,75,80};
    int value() const { return amount[index]; }
};
constexpr const char *envNames[]={"CLASSIC","BEND","DOUBLE","RATCHET","BOUNCE","VARY"};
constexpr const char *envShort[]={"AD","BEND","DBL","RAT","BNCE","VARY"};
constexpr const char *oscShort[]={"LFO","FOLD","STEP","FM","MRPH","DRFT"};
constexpr const char *oscNames[]={"CLASSIC","FOLD","STEPS","FM","MORPH","DRIFT"};
inline int repeats(int amount) { return 2+(amount*6+50)/100; }
inline int levels(int amount) { return 16-((amount>5 ? amount-5 : 0)*14+47)/95; }
inline float between(float a, float b, float t) { return a+(b-a)*t; }
inline float unit(float x) { return x<0 ? 0 : x>1 ? 1 : x; }
inline float wrapUnit(float x) {
    float frac=x-int(x);
    return frac<0 ? frac+1 : frac;
}
// Smooth, periodic sine approximation, no lookup table or trig library on the Pico.
inline float sine(float phase) {
    float x=wrapUnit(phase+.5f)*2-1;
    float y=4*x*(1-__builtin_fabsf(x));
    return y*(.775f+.225f*__builtin_fabsf(y));
}
inline float wave(float p,float shape) {
    float ramp=2*p-1, triangle=1-2*__builtin_fabsf(ramp);
    float s=shape*3;
    if (s<1) return between(ramp,triangle,s);
    if (s<2) return between(triangle,-ramp,s-1);
    return between(-ramp,p<.5f ? 1.f : -1.f,s-2);
}
inline float nextUnit(uint32_t &seed) {
    seed ^= seed<<13;
    seed ^= seed>>17;
    seed ^= seed<<5;
    return (seed>>8)*(1.f/16777216);
}

struct Motion {
    uint32_t seed;
    unsigned cycle=0;
    float lastPhase=0, from=0, to=0;
    void restart() { cycle=0; lastPhase=0; }
    float tick(float p,float shape,int degrees,const ShapeSet &set,bool reset) {
        if (reset) restart();
        if (p<lastPhase) {
            cycle=(cycle+1)&3;
            from=to;
            to=2*nextUnit(seed)-1;
        }
        lastPhase=p;
        float q=wrapUnit(p+degrees*(1.f/360));
        float a=set.value()*.01f;
        if (!set.index || !set.value()) return wave(q,shape);
        switch (set.index) {
        case Fold: {
            // Reflect at both rails. Increasing drive creates extra peaks.
            float high=wave(q,shape)*(1+4*a);
            return 1-4*__builtin_fabsf(wrapUnit(.25f*(high+1))-.5f);
        }
        case Steps: {
            int n=levels(set.value());
            float x=.5f*(1+wave(q,shape));
            return 2.f*int(x*(n-1)+.5f)/(n-1)-1;
        }
        case FM:
            // Periodic phase modulation gives a three-lobe speed change with
            // zero net phase error over a full beat, even at a high index.
            q=wrapUnit(q+.15f*a*sine(3*p));
            break;
        case Morph:
            shape=unit(shape+.65f*a*sine(.25f*(cycle+p)));
            break;
        case Drift: {
            float d=between(from,to,p*p*(3-2*p));
            shape=unit(shape+.7f*a*d);
            break;
        }
        }
        return wave(q,shape);
    }
};

// A packet of attacks fits into one normalised envelope. firstPeak is the
// fraction that sends EOR downstream. All later peaks are internal.
struct EnvelopeShape {
    uint32_t seed;
    float weight=1, skew=0;
    void trigger() {
        weight=nextUnit(seed);
        skew=2*nextUnit(seed)-1;
    }
    float firstPeak(float shape,const ShapeSet &s) const {
        float peak=between(.05f,.95f,shape);
        float a=.01f*s.value();
        switch (s.index) {
        case Double: return peak*.43f;
        case Ratchet: return peak/repeats(s.value());
        case Bounce: {
            float r=.36f+.54f*a;
            float r2=r*r;
            return peak/(1+r+r2+r*r2+r2*r2+r*r2*r2);
        }
        case Vary: return .05f+.90f*unit(shape+.42f*skew*a);
        default: return peak;
        }
    }
    float render(float p,float shape,int curve,const ShapeSet &s) const {
        float peak=between(.05f,.95f,shape);
        float a=.01f*s.value(), gain=1, bend=.01f*curve;
        switch (s.index) {
        case Bend:
            // At the two extremes the two stages bend in opposite directions.
            bend=between(bend,(p<peak)==(a>=.5f) ? 1.f : -1.f,__builtin_fabsf(2*a-1));
            break;
        case Double:
            if (p<.43f) p/=.43f;
            else { p=(p-.43f)/.57f; gain=a; }
            break;
        case Ratchet: {
            int n=repeats(s.value());
            float pos=p*n;
            int k=int(pos);
            if (k>=n) return 0;
            gain=1-.70f*k/(n-1);
            p=pos-k;
            break;
        }
        case Bounce: {
            // With fixed gravity, flight times scale by restitution, heights
            // by its square. Six arcs share the same total length.
            float r=.36f+.54f*a;
            float duration=firstPeak(shape,s)/peak;
            for (int j=0;j<5 && p>=duration;++j) {
                p-=duration;
                duration*=r;
                gain*=r*r;
            }
            p=unit(p/duration);
            break;
        }
        case Vary:
            peak=firstPeak(shape,s);
            gain=1-.72f*weight*a;
            break;
        }
        float x=unit(p<peak ? p/peak : (1-p)/(1-peak));
        if (s.index==Bounce) x=x*(2-x);
        return gain*unit(x+bend*x*(x-1));
    }
};
}
