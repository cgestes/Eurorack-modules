#pragma once
#include <stdint.h>
#include "mods.h"

#ifndef BB_RATE
#define BB_RATE 44100
#endif

namespace bb {
constexpr int rate = BB_RATE;
constexpr int os = 4;
constexpr int batchFrames = 128;
constexpr int fs = rate * os;
constexpr int maxFrames = rate * 60 / 100;
constexpr int half = (rate + 40) / 80; // 12.5 ms
static_assert(rate == 44100 || rate == 48000, "Generate matching FIR coefficients first");

struct Channel {
    int shape, voices, stack, cents, pan, fold, widen, sideDrive, clip, drive, anchor;
    int color, mode, target, time;
    float start, end;
    int dry, send, grind;
};
struct Patch {
    const char* name;
    int bpm;
    struct {
        float hz, sweep, fall, length, level;
    } punch;
    struct {
        float hz;
        int gap;
        float rise, length, level;
    } bass;
    struct {
        float hz, noise, delay, length, level;
    } texture;
    Channel channel[3];
    struct {
        int gain, motion, bias, focus, drive, level;
    } fold;
    struct {
        int push, rectify, peak, resonance, cut, level;
    } grind;
    struct {
        int width, cents;
    } stereo;
};
extern const Patch patches[];
extern const int patchCount;
Mods factoryMods(int index);
void linkFracasPots(Patch& patch, Mods& mods, const int* edited = nullptr);
bool demo(int id, int& index, Patch& patch, Mods& mods);

// TPT state variable filter. Same responses as the editor's RBJ sections, with
// well-conditioned states even at 14 Hz at the oversampled rate.
struct Filter {
    float a, b, c, k, z1, z2;
    void tune(float hz, float q = .70710678f);
    template <int mode> float step(float x) {
        const float u = x - z2;
        const float band = a * z1 + b * u;
        const float low = z2 + c * band;
        z1 = 2 * band - z1;
        z2 = 2 * low - z2;
        return mode == 0 ? low : mode == 1 ? k * band : x - low - k * band;
    }
    float hp(float x) { return step<2>(x); }
    float lp(float x) { return step<0>(x); }
    float bp(float x) { return step<1>(x); }
};

struct Frame {
    float mid, side;
};
struct Head {
    uint32_t phase[3], step[3];
    float ratio, pan;
    int32_t sideQ31;
};
struct Program;
struct Layer {
    Channel q;
    Head head[9];
    int first, last, voices;
    float delay, invLength, invRise, decay, gain, amount, norm, mix, hot, warm, pre;
    float scanStep, dry, send, grind, widen, sideDrive, noiseMix;
    float partial[3], shift[4];
    int32_t weightQ28[3], gainQ31;
    bool sineStack;
    template <int I> void stack(Frame* block, const float* steps, int n);
    Filter hp1, hp2;
    void prepare(int index, const Channel& channel, float hz, float level, float onset, float length,
                 float rise);
    template <int I> void shape(Frame* block, const float* level, int n) const;
    float side(float x);
    template <int I> Frame oscillators(float age, float step);
    template <int I> void render(Frame* block, Program& p, int base, int count);
};

// Prepared outside the audio ISR. Playback copies these initial oscillator,
// envelope and filter states. There are no transcendental calls per sample.
struct Track {
    float env, progress, dt;
    void follow(float amplitude, float elapsed, float pitch) {
        if (amplitude > env) { env = amplitude; progress = elapsed; dt = pitch; }
    }
};
// Shared control values, independent audio history on F and G.
struct SagFollower {
    float peak, env;
    int held;
};
struct Program {
    SagFollower sagF, sagG;
    float sagAmount, sagFall, sagCeiling;
    float sag(float input, SagFollower& state);
    float emphasis(float folded, float boost);
    Track* tracks;
    Filter notch;
    float ramp, rampWet, slope, preBoost, postCut, secondMix, secondGain;
    float crossover, body, teeth, lowBand;
    float reanimate(float input, const Track& track);
    float splitGrind(float input);
    int frames, beat, cycle, echoLength;
    Mods x;
    bool split;
    float invMetal, invTail, ringDecay, airDecay, rise, invAttack, airGain, ringGain;
    float shut, chokeStep, intensity, nextImpact;
    uint32_t impacts;
    float glideStep, bendRatio, noteStep, noteRatio, targetRatio, noteStart, noteLength, lastChange;
    int event;
    float* fundamental;
    bool keyed;
    float vRate, damping, formMix;
    Filter first, second, sendLP1, sendLP2;
    float echoHP, echoLP;
    void bend(float ratio, float onset);
    float vocal(float sample, float age);
    bool dynamic() const { return x.slide || split || echoLength || frames != cycle || frames > maxFrames; }
    Layer layer[3];
    float base, bassStep, sweep, snap, sweepDelta, snapDelta;
    float depth, bias, move, focusGain, ret, grindGain, blend, push, invWindow;
    float width, down, up, subDelta;
    bool useGrind, useFold, useSide, anchor, panOrWiden;
    Filter sub1, sub2, bp, tone, bass1, bass2, dc, low1, low2;
    Filter grit, hissHP, hissLP, rectHP, peak, cut, lo1, lo2;
    Filter wet1, wet2, side1, side2;
    float pole[11], weight[11], state[11];
    uint32_t seed;
    void prepare(const Patch& p, Mods mods = {});
    float noise();
    float fold(float input, float progress);
    float grind(float input);
};

class Engine {
    Program p{};
    int pos = 0;
    // Up to 3 s of detune and read offsets fit in the 2048-frame history. Mirroring the FIR ring
    // removes two masked indices per symmetric pair.
    static constexpr int ring = 1024, radius = half - 96;
    static_assert(half <= 2 * radius && 2 * radius < ring);
    float wet[2048], raw[2 * ring], grid[12];
    float* line = nullptr;
    float dark = 0, dc = 0;
    int head = 0, valid = 0;
    float repeat(float x);
    float spread(float fx, float local);
    void renderBatch(Frame* output, int frames);

public:
    void start(const Program& program, bool loop = false);
    void connect(float* delay) { line = delay; }
    void clearDelay() { head = valid = 0; dark = dc = 0; }
    void choke();
    void note(float ratio);

    bool active() const { return pos < p.frames; }
    void render(Frame* output, int frames);
};
} // namespace bb
