#pragma once
#include <stdint.h>
#ifdef __wasm__
extern "C" float exp2f(float);
#else
#include <math.h>
#endif

#include "pitch.h"
#include "shapes.h"
namespace rastouille {
enum Link { Jack, EndRise, EndFall };
enum Mode { Wave, Envelope, Random, Ping, Processor, ModeCount };
inline bool isEnvelope(Mode mode) { return mode == Envelope || mode == Ping; }
// Only the opt-in S7.8 player has 0..10 V AD and PING. Other builds
// keep the signed level control and the original bipolar output range.
#ifdef RASTOUILLE_ENV10
constexpr bool unipolarEnvelopes = true;
#else
constexpr bool unipolarEnvelopes = false;
#endif
inline bool tenVolt(Mode mode) { return unipolarEnvelopes && isEnvelope(mode); }
enum Target { Rate, Shape, Level };
constexpr float ratios[] = {0.125f, 0.25f, 0.5f, 1, 2, 3, 4};
constexpr float full = 4294967296.0f;

inline float clip(float x, float lo = 0, float hi = 1) {
    return x < lo ? lo : (x > hi ? hi : x);
}
inline float mix(float a, float b, float t) { return a + (b-a)*t; }
inline float randomStep(float from,float to,float phase,float glide) {
    float t=glide>0 ? clip(phase/glide) : 1;
    return mix(from,to,t*t*(3-2*t));
}

// The firmware can feed this from the committed CV5/6 bits and calibrated
// channel voltages. The browser simulates those contacts independently.
struct Expander {
    enum Source { Auto, Five, Six, Reference };
    bool enabled=false;
    unsigned plugs=0;
    float volts[2]{};
    float gain[4]{};
    int source[4]{};
    int selected(unsigned i) const {
        if (!enabled) return 0;
        int s=source[i];
        if (s==Reference) return s;
        if (s==Auto) {
            if (plugs==3) return i<2 ? Five : Six;
            return plugs==1 ? Five : plugs==2 ? Six : 0;
        }
        return (s==Five || s==Six) && (plugs & (1u<<(s-1))) ? s : 0;
    }
    float contribution(unsigned i) const {
        int s=selected(i);
        return gain[i]*(s==Reference ? 1.f : s ? volts[s-1] : 0.f);
    }
};

struct Controls {
    float pot[3];              // clockwise 0..1
    float cv;                  // volts
    Mode mode;
    Target target;
    Link link = Jack;
    int source = -1;           // -1 is the local CV input
    int amount = 100;          // signed percent
    int phaseDegrees = 0;
    int curve = 0;             // -100..+100
    bool resetOnly = false;    // LFO and random ignore tempo when true
    int input = -1;            // CV mode only. Jacks 0..3, previous outputs 4..7
    int offset = 0;            // tenths of a volt
    bool hold = false;         // sample on rising edge
    int loop = 0;              // zero free, otherwise 1..16 steps
    ShapeSet osc{}, ad{}, timed{};
    Pitch pitch{};
    bool muted = false;
#ifdef RASTOUILLE_ENV10
    bool wide = false;
#endif
    bool canWiden() const {
        return unipolarEnvelopes && !pitch.scale && (mode==Wave || mode==Random);
    }
    bool wideModulation() const {
#ifdef RASTOUILLE_ENV10
        return wide && canWiden();
#else
        return false;
#endif
    }
    bool hasShapes() const { return mode==Wave || isEnvelope(mode); }
    ShapeSet &bank() { return mode==Wave ? osc : mode==Ping ? timed : ad; }
    const ShapeSet &bank() const { return mode==Wave ? osc : mode==Ping ? timed : ad; }
    int model() const { return hasShapes() ? bank().index : 0; }
    const char *shortName() const { return (mode==Wave ? oscShort : envShort)[model()]; }
    const char *modelName() const { return (mode==Wave ? oscNames : envNames)[model()]; }
};

inline int sourceFor(int i, const Controls &c) {
    int selection=c.mode==Processor ? c.input : c.source;
    return selection<0 ? i : selection;
}

// Snapshot sources before generating any outputs. Internal connections
// then have one sample of delay in either direction, including in a loop.
inline void routeInputs(Controls *channels, const float *jackVolts, const float *lastOut,
                        const Expander *extra=nullptr) {
    for (int i=0; i<4; ++i) {
        int src=sourceFor(i,channels[i]);
        channels[i].cv=src<4 ? jackVolts[src] : lastOut[src-4];
        if (extra && extra->enabled) channels[i].cv+=extra->contribution(i);
    }
}

inline unsigned slewMs(float pot) {
    return pot<.02f ? 0u : unsigned(2000*pot*pot+.5f);
}

inline bool canLink(const Controls *c, int i) {
    return i>0 && isEnvelope(c[i-1].mode) && isEnvelope(c[i].mode);
}

// Effective knob positions are shared by the signal path and display.
struct Parameters { float rate, shape, level; };
inline Parameters effective(const Controls &c) {
    float v = c.mode==Processor ? 0.f : clip(c.cv * .2f, -1, 1) * (c.amount * .01f);
    float rate = clip(c.pot[Rate] + (c.target == Rate ? v*.5f : 0));
    float shape = clip(c.pot[Shape] + (c.target == Shape ? v*.5f : 0));
    if (tenVolt(c.mode))
        return {rate,shape,clip(c.pot[Level] + (c.target == Level ? .5f*v : 0))};
    float level = clip(c.pot[Level]*2-1 + (c.target == Level ? v : 0), -1, 1);
    if (__builtin_fabsf(level) < .02f) level = 0;
    return {rate,shape,level};
}

struct Voice {
    uint32_t seed, phase = 0, age = 0, period = 0;
    float previous = 0, next = 0;
    Motion motion;
    EnvelopeShape contour;
    int division = -1;
    unsigned beat = 0, subcycle = 0;
    Mode last = Wave;
    PingClock ping;
    Link lastLink = Jack;
    unsigned shotAge = 0, shotLength = 0;
    bool resetting = false;
    Link event = Jack;  // no stage event
    bool passedPeak = false, completed = false;
    bool running = false, haveEdge = false;

    float history[16] = {};
    unsigned cursor = 0;
    float captured = 0, slewed = 0;

    Quantizer quant{};
    unsigned captureIn=0;
    float processCV(const Controls &c, float gain, bool edge) {
        if (c.pitch.scale) {
            if (edge) captureIn=c.pitch.delayMs*(sampleRate/1000)+1;
            if (!c.hold) captureIn=0;
            if (!c.hold || (captureIn && --captureIn==0)) captured=c.cv;
            return clip(captured*gain+.1f*c.offset+transposeSteps(c.pot[Shape])/12.f,-5,5);
        }
        captureIn=0;
        if (!c.hold || edge) captured = clip(c.cv,-5,5);
        float delta = captured-slewed;
        unsigned ms = slewMs(c.pot[delta>0 ? Rate : Shape]);
        // Slew time is specified for a 5 V excursion before gain and bias.
        if (ms && delta!=0) {
            float limit=5.f/(ms*(sampleRate/1000));
            slewed+=clip(delta,-limit,limit);
        } else slewed=captured;
        return clip(slewed*gain+.1f*c.offset,-5,5);
    }

    explicit Voice(uint32_t s) : seed(s), motion{s^0x9e3779b9u}, contour{s^0x859d14f7u} {
        motion.to=2*nextUnit(motion.seed)-1;
        // Pre-fill so a loop is usable even on the first beat.
        for (int i=0; i<16; ++i) draw();
    }
    void draw(int loop=0) {
        seed ^= seed << 13;
        seed ^= seed >> 17;
        seed ^= seed << 5;
        previous = next;
        next = loop ? history[(cursor-unsigned(loop)) & 15u]
                    : (seed >> 8) * (1.f / 8388608) - 1;
        history[cursor++ & 15u] = next;
    }

    // One edge means reset. Two give a tempo. Re-anchor divided cycles
    // on every Nth edge, leaving the intervening beats uninterrupted.
    bool clock(bool edge, float rate) {
        if (haveEdge) {
            ++age;
            if (age > (period ? period*5/2 : sampleRate*4)) {
                haveEdge = false;
                period = 0;
            }
        }
        if (!edge || (haveEdge && age < sampleRate/50)) return false;
        // Apply division changes only on a beat. Hysteresis spans ±1% of travel.
        float slot = rate*7;
        bool changed = division < 0 || slot < division-.07f || slot > division+1.07f;
        if (changed) division = slot >= 7 ? 6 : int(slot);
        period = haveEdge && age <= 4*sampleRate ? age : 0;
        unsigned beats = division < 3 ? 8u >> division : 1;
        beat = !period || changed ? 0 : (beat+1) % beats;
        haveEdge = true;
        subcycle = age = 0;
        return beat == 0;
    }

    // Stop just short of the next beat if the clock is late. This avoids
    // double triggers and extra random draws at the extrapolated boundary.
    void syncPhase(const Controls &c) {
        float cycles = (beat + clip(float(age)/period,0,.999999f))*ratios[division];
        unsigned index = unsigned(cycles);
        if (index != subcycle && c.mode == Random) draw(c.loop);
        subcycle = index;
        phase = uint32_t((cycles - index)*full);
    }

    float envelope(float p, float shape, const Controls &c) {
        if (!passedPeak && p>=contour.firstPeak(shape,c.bank())) {
            event=EndRise;
            passedPeak=true;
        }
        return contour.render(p,shape,c.curve,c.bank());
    }

    // PING always measures its own jack. The link replaces only the start
    // of an envelope. A fired one-shot keeps its original duration.
    float pingSample(const Controls &c, bool jack, bool fire, Parameters params) {
        bool wrap = ping.tick(jack,params.rate);
        if (lastLink != c.link) {
            lastLink=c.link;
            running=passedPeak=false;
        }
        if (!ping.span) return 0;
        float p;
        if (c.link == Jack) {
            if (wrap || !running) {
                if (running) event=EndFall;
                running=true;
                passedPeak=false;
                contour.trigger();
            }
            p=float(ping.position)/ping.span;
        } else {
            if (running && shotAge >= shotLength) {
                running=false;
                event=EndFall;
            }
            if (fire) {
                shotAge=0;
                shotLength=ping.duration();
                passedPeak=false;
                contour.trigger();
                running=true;
            }
            if (!running) return 0;
            p=float(shotAge++)/shotLength;
        }
        return clip(envelope(p,params.shape,c))*params.level*5;
    }

    float tick(const Controls &c, bool edge, bool jack = false) {
        if (c.mode!=last || c.resetOnly!=resetting) {
            quant=Quantizer{};
            captureIn=0;
        }
        float generated=generate(c,edge,jack);
        // Keep quantized notes and the CV processor at their original scale.
        if (c.wideModulation()) generated *= 2;
        if (tenVolt(c.mode)) {
            // The contour generator returns 0..5. Scale before pitch processing
            // and internal routing. Silence stays at zero even with transpose.
            if (generated<=0) {
                quant=Quantizer{};
                return 0;
            }
            return quant.run(2*generated,c.pitch,0,0);
        }
        return quant.run(generated,c.pitch,c.mode==Processor ? glideTime(c.pot[Rate]) : 0);
    }

    float generate(const Controls &c, bool edge, bool jack) {
        event = Jack;
        auto [rate,shape,level] = effective(c);
        if (c.mode != last || c.resetOnly != resetting) {
            motion.restart();
            captured=slewed=0;
            resetting=c.resetOnly;
            ping=PingClock{};
            division=-1;
            lastLink=Jack;
            phase = period = age = beat = 0;
            haveEdge = running = false;
            passedPeak = completed = false;
            last = c.mode;
        }
        if (c.mode == Processor) return processCV(c,level,edge);
        if (c.mode == Ping) return pingSample(c, c.link==Jack ? edge : jack, edge, {rate,shape,level});
        if (completed) { event = EndFall; completed = false; }
        bool reset = (c.mode == Envelope || c.resetOnly) ? edge : clock(edge, rate);
        if (reset) {
            phase = 0;
            running = true;
            passedPeak = false;
            if (c.mode == Envelope) contour.trigger();
            if (c.mode == Random) draw(c.loop);
        }
        if (period) syncPhase(c);
        float p = phase / full;
        float value, step;
        if (c.mode == Envelope) {
            if (!running) return 0;
            value = envelope(p,shape,c);
            step = exp2f(rate*10-3) / sampleRate; // 8 s .. 7.8125 ms
        } else {
            step = period ? 0 : exp2f(rate*10-6)/sampleRate;
            if (c.mode == Wave) {
                value = motion.tick(p,shape,c.phaseDegrees,c.osc,reset && c.resetOnly);
            } else {
                value = randomStep(previous,next,p,shape);
            }
        }
        uint32_t before = phase;
        phase += uint32_t(step*full + .5f);
        if (phase < before) {
            if (c.mode == Envelope) { running = false; completed = true; }
            if (c.mode == Random) draw(c.loop);
        }
        return clip(value,-1,1)*level*5;
    }
};

// Evaluate channels in order so links have no extra frame of latency.
inline bool inputEdge(int i, const Controls *c, const Voice *v, bool jack) {
    return c[i].link != Jack && canLink(c,i)
        ? v[i-1].event == c[i].link : jack;
}

// A0 output stage, unloaded. Override with measured intercept and slope.
struct Calibration { float zero = (3.f*10/34.3f)*7.04f/.00302f, codesPerVolt = 1/.00302f; };
inline uint16_t code(float volts, Calibration cal = {}) {
    return uint16_t(clip(cal.zero - volts * cal.codesPerVolt + .5f, 0, 4095));
}
}
