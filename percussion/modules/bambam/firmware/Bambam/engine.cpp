#include "engine.h"
#include <math.h>
#include <string.h>

#if defined(__IMXRT1062__)
#define BB_FLASH __attribute__((section(".progmem.bank"), aligned(32)))
#else
#define BB_FLASH
#endif

namespace bb {
struct Segment { float offset, slope; };
struct SineKnot { int32_t value, slope; };
// Convert only on patch load or pot movement, outside the audio interrupt.
// Switching reads the other scale without rounding a position back and forth.
struct Pot {
    int& value;
    int low, high;
    bool logarithmic;
};
static void linkPot(const int* edited, bool alternate, Pot a, Pot b) {
    if (edited && edited != &a.value && edited != &b.value) return;
    const bool reverse = edited ? edited == &b.value : alternate;
    const Pot src = reverse ? b : a, dst = reverse ? a : b;
    if (src.low == dst.low && src.high == dst.high && src.logarithmic == dst.logarithmic) {
        dst.value = src.value;
        return;
    }
    const float pos = src.logarithmic ? logf(float(src.value) / src.low) / logf(float(src.high) / src.low)
                                      : float(src.value - src.low) / (src.high - src.low);
    const float mapped = dst.logarithmic ? dst.low * expf(logf(float(dst.high) / dst.low) * pos)
                                         : dst.low + (dst.high - dst.low) * pos;
    dst.value = int(floorf(mapped + .5f));
}
#include "generated.h"
constexpr float pi = 3.14159265358979323846f;
constexpr float turn = 4294967296.0f;
static inline float sat(float x) {
    return fminf(1, fmaxf(0, x));
}
static inline float clip(float x) {
    return fminf(1, fmaxf(-1, x));
}
static inline float smooth(float x) {
    return x * x * (3 - 2 * x);
}
static inline float lerp(float a, float b, float t) {
    return a + t * (b - a);
}
static inline float tanhFast(float x) {
    // Each segment stores its affine equation in the original x domain.
    // The two end segments are flat, so saturation only clamps the index.
    const int k = int(fmaxf(0.f, fminf(4097.f, x * 256.f + 2049.f)));
    return soft[k].offset + soft[k].slope * x;
}
static inline float wave(uint32_t phase, int shape = 0) {
    const uint32_t k = (phase >> 21) + shape * 2049;
    return lerp(waves[k], waves[k + 1], (phase & 0x1fffff) * (1.f / 2097152));
}
static inline float edge(float x, float dt) {
    if (x < dt) {
        float t = x / dt - 1;
        return -t * t;
    }
    if (x > 1 - dt) {
        float t = (x - 1) / dt + 1;
        return t * t;
    }
    return 0;
}
static inline float pitched(int shape, uint32_t phase, float dt) {
    if (!shape) return wave(phase);
    const float x = phase * (1.f / turn);
    if (shape == 1) return 1 - 4 * fabsf(x - .5f);
    if (shape == 2) return 2 * x - 1 - edge(x, dt);
    if (shape == 3) return (x < .35f ? 1.3f : -.7f) + edge(x, dt) - edge(x < .35f ? x + .65f : x - .35f, dt);
    return wave(phase, shape - 3);
}
static inline float brownAt(int level, uint32_t phase, float pos) {
    const float f = 64 * pos;
    const int j = f >= 64 ? 63 : int(f);
    const int size = 2048 >> level;
    const int k = phase >> (21 + level);
    const float u = (phase << (11 - level)) * (1.f / turn);
    const int16_t* a = brown + offsets[level] + (size + 1) * j + k;
    const int16_t* b = a + size + 1;
    return lerp(lerp(a[0], a[1], u), lerp(b[0], b[1], u), f - j) * (1.f / 32767);
}
static inline float brownSample(uint32_t phase, float dt, float pos) {
    float band = dt * 512;
    int l = 0;
    while (band > .5f && l < 4) {
        ++l;
        band *= .5f;
    }
    const float x = brownAt(l, phase, pos);
    return band <= .25f ? x : lerp(x, brownAt(l + 1, phase, pos), sat(4 * band - 1));
}

void Filter::tune(float hz, float q) {
    const float g = tanf(pi * hz / fs);
    k = 1 / q;
    a = 1 / (1 + g * (g + k));
    b = g * a;
    c = g;
    z1 = z2 = 0;
}

static uint32_t initial(float cycles) {
    return uint32_t(int64_t(cycles * turn));
}

constexpr float ms = fs * .001f;

void Layer::prepare(int i, const Channel& channel, float hz, float level, float onset, float length,
                    float rise) {
    constexpr float dryGain[] = {.93f, .84f, .52f};
    constexpr float offsets0[] = {0, .14f, -.18f, .39f, -.39f, -.11f, .26f, -.32f, .095f};
    constexpr float spread[][4] = {{0}, {1}, {.39f, 1}, {.23f, .59f, 1}, {.16f, .41f, .69f, 1}};
    constexpr float partials[][3] = {
        {1, 1.467f, 0}, {1, 2.01f, 3.76f}, {1, 1.59f, 2.71f}, {1, 1.071f, 2.49f}};
    constexpr float weights[][3] = {
        {.69f, .46f, 0}, {.62f, .36f, .21f}, {.51f, .38f, .33f}, {.52f, .43f, .29f}};
    q = channel;
    delay = onset;
    first = int(ceilf(delay));
    last = level ? int(ceilf(delay + length)) : 0;
    invLength = 1 / length;
    invRise = 1 / rise;
    decay = expm1f(-(i == 0 ? 2.8f : 3.9f) / length);
    gain = .01f * level;
    amount = .008f * q.stack;
    voices = q.stack ? q.voices : 1;
    norm = 1 / sqrtf(1 + (voices - 1) * amount * amount);
    mix = sqrtf(.01f * q.drive);
    hot = 1 + .1f * q.drive;
    warm = 1 + 1 / hot;
    pre = 1 + .06f * q.fold;
    scanStep = 1 / (q.time * ms);
    dry = dryGain[i] * q.dry * .01f;
    send = q.send * .01f;
    grind = q.grind * .01f;
    widen = dry ? .0065f * q.widen : 0;
    sideDrive = .01f * q.sideDrive;
    hp1.tune(150, .5412f);
    hp2.tune(150, 1.3066f);
    if (i == 2) memcpy(partial, weights[q.shape], sizeof partial);
    sineStack = voices > 1 && (i == 2 || (!q.shape && !q.mode && !q.start));
    // With pre <= 7 and amount <= 0.8 these fit signed Q28 and Q31.
    for (int k = 0; k < 3; ++k)
        weightQ28[k] = int32_t((i == 2 ? partial[k] : 1.f) * pre * 268435456.f);
    gainQ31 = int32_t(amount * 2147483648.f);
    for (int j = 0; j < voices; j++) {
        Head& h = head[j];
        const int pair = (j - 1) / 2;
        const float f = j ? spread[voices / 2][pair] : 0;
        const float sign = j & 1 ? -1.f : 1.f;
        h.ratio = exp2f(sign * f * q.cents / 1200);
        h.pan = j ? sign * (pair % 2 ? -1 : 1) * (.36f + .64f * f) * .01f * q.pan : 0;
        h.sideQ31 = int32_t(amount * h.pan * 2147483648.f);
        const float off = offsets0[j] * (i == 0 ? .34f : 1);
        // Preserve fractional onset and independent phases for inharmonic partials.
        const float dt = hz * h.ratio / fs;
        for (int k = 0; k < (i == 2 ? 3 : 1); k++) {
            const float r = i == 2 ? partials[q.shape][k] : 1;
            h.phase[k] = initial(((first - delay) * dt + off) * r);
            h.step[k] = uint32_t(dt * r * turn + .5f);
        }
    }
}

void Program::prepare(const Patch& patch, Mods mods) {
    *this = {};
    frames = (60 * rate + patch.bpm / 2) / patch.bpm;
    const auto& a = patch.punch;
    const auto& b = patch.bass;
    const auto& c = patch.texture;
    x = mods;
    beat = frames;
    if (!b.level) x.slide = 0;
    cycle = x.slide ? 4 * beat : beat;
    frames = cycle;
    const float period = beat * os;
    const float gap = period * (b.gap * .01f);
    const float lengthB = x.slide ? cycle * os - gap : fminf(ms * b.length, period - gap);
    layer[0].prepare(0, patch.channel[0], a.hz, a.level, 0, ms * a.length, .28f * ms);
    layer[1].prepare(1, patch.channel[1], b.hz, b.level, gap, lengthB, fminf(.82f * lengthB, b.rise * ms));
    layer[2].prepare(2, patch.channel[2], c.hz, c.level, ms * c.delay, ms * c.length, .16f * ms);
    layer[2].noiseMix = c.noise * .01f;
    if (x.slide) {
        noteStep = 0;
        noteRatio = 1;
        noteStart = lastChange = gap;
        noteLength = ms * b.length;
        glideStep = 1 / (ms * x.glide);
        bendRatio = exp2f(x.interval / 12.f);
    }
    split = c.level && (x.closeat || (c.noise < 100 && x.metal != 100) ||
                        (c.noise > 0 && (x.tail != 100 || x.attack || x.rattle)));
    shut = x.closeat ? ms * x.closeat : 1e12f;
    chokeStep = 1 / (ms * x.choke);
    if (split) {
        const float metal = c.length * ms * x.metal * .01f;
        const float tail = c.length * ms * x.tail * .01f;
        rise = ms * x.attack;
        invAttack = 1 / fmaxf(rise, .16f * ms);
        invMetal = 1 / metal; invTail = 1 / tail;
        ringDecay = expf(-3.9f / metal); airDecay = expf(-3.9f / tail);
        ringGain = airGain = 1;
        impacts = 139;
        const float duration = fminf(fmaxf(c.noise < 100 ? metal : 0, c.noise > 0 ? rise + tail : 0), shut + ms * x.choke);
        layer[2].last = int(ceilf(layer[2].delay + duration));
    }
    if (c.level) {
        frames = int(fmaxf(frames, ceilf(float(layer[2].last) / os)));
        if (!a.level && !b.level) cycle = ((frames + beat - 1) / beat) * beat;
    }
    vRate = 1 / (ms * x.vtime);
    damping = 1 / (3 + .13f * x.resonance);
    formMix = x.formant * .01f;
    if (x.echo && (x.sendA || x.sendB || x.sendC)) {
        echoLength = (beat * (1 + x.division) + 2) / 4;
        echoHP = -expm1f(-2 * pi * x.highpass / rate);
        echoLP = -expm1f(-2 * pi * x.lowpass / rate);
        sendLP1.tune(15800, .5412f); sendLP2.tune(15800, 1.3066f);
    }
    base = a.hz / fs;
    bassStep = b.hz * (1.f / fs);
    sweepDelta = expm1f(-1 / (ms * a.fall));
    snapDelta = expm1f(-1 / (ms * 1.3f));
    sweep = -a.sweep * (.001f * a.fall) * sweepDelta;
    snap = -1.16f * snapDelta;
    invWindow = 1 / fminf(period, ms * fmaxf(a.level ? a.length : 1, c.level ? c.length + c.delay : 1));
    for (const Layer& l : layer) {
        useFold |= l.send != 0;
        useGrind |= l.grind != 0;
        panOrWiden |= l.dry && (l.widen || (l.voices > 1 && l.q.pan));
    }
    // In the stock single-sine bass path the sub correction is identically zero.
    const Layer& bass = layer[1];
    const Channel& q = bass.q;
    const bool plainSine = bass.voices == 1 && q.shape == 0 && !q.drive && !q.fold && q.start == 0 && !q.mode;
    subDelta = q.anchor && x.sub >= 0 ? .0084f * (x.sub - q.dry) : 0;
    anchor = subDelta || (q.anchor && bass.dry && !plainSine);
    sub1.tune(155);
    sub2 = sub1;
    const auto& fx = patch.fold;
    depth = .5f + .075f * fx.gain;
    move = .01f * fx.motion;
    bias = .005f * fx.bias;
    bp.tune(fx.focus, 2.1f);
    tone.tune(6800);
    focusGain = .65f + .058f * fx.drive;
    ret = .0088f * fx.level;
    bass1.tune(120);
    bass2 = bass1;
    const auto& g = patch.grind;
    grindGain = .0075f * g.level;
    blend = .01f * g.rectify;
    push = .85f + .077f * g.push;
    rectHP.tune(82);
    peak.tune(g.peak, .65f + .082f * g.resonance);
    cut.tune(g.cut);
    lo1.tune(145);
    lo2 = lo1;
    useGrind &= grindGain != 0;
    useFold &= ret != 0;
    if (x.sag) {
        sagAmount = x.sag * .01f;
        sagFall = sat(1e6f/(float(x.sagUs)*fs));
        sagCeiling = exp2f(4.f + 2.f*fmaxf(1.f,sagAmount));
    }
    if (useFold && x.reanim) {
        const float* profile = profiles[x.profile];
        const auto db = [](float d) { return exp2f(.166096405f*d); };
        depth = .031f * x.rfold;
        rampWet = sat(.125f * x.rfold);
        slope = 2.f * x.slope;
        move = .01f * x.motion;
        focusGain = db(x.heat);
        preBoost = db(profile[0] * sat(x.heat / 6.f)) - 1;
        postCut = 1 - db(x.cut);
        secondMix = sat((x.heat - 12) / 6.f);
        secondGain = db(x.heat - 10);
        bp.tune(x.bite, profile[1]);
        notch = bp;
        tone.tune(profile[2]);
    }
    if (useGrind && x.grind) {
        rectHP.tune(52);
        crossover = -expm1f(-2*pi*x.split/fs);
        push = exp2f(.0465069933f*x.push);
        body = .01f*x.body;
        teeth = .01f*x.teeth;
        cut.tune(x.tone);
    }
    dc.tune(14);
    low1.tune(15800, .5412f);
    low2.tune(15800, 1.3066f);
    wet1 = side1 = low1;
    wet2 = side2 = low2;
    width = .01f * patch.stereo.width;
    up = exp2f(patch.stereo.cents / 1200.f);
    down = 1 / up;
    useSide = width != 0 && (panOrWiden || useFold || useGrind);
    seed = 127;
    grit.tune(fminf(8000, c.hz * 2.7f), .9f);
    hissHP.tune(38);
    hissLP.tune(16500);
    for (int k = 0; k < (layer[2].q.color == 2 ? 11 : 1); k++) {
        pole[k] = -expm1f(-2 * pi * (24 << k) / fs);
        weight[k] = sqrtf((2 - pole[k]) / pole[k]);
    }
}

inline float Program::noise() {
    seed = 1664525u * seed + 1013904223u;
    const float x = seed * (1.f / 2147483648.f) - 1;
    const int color = layer[2].q.color;
    if (!color) return 3.1f * grit.bp(x);
    if (color == 1) return 1.65f * hissHP.hp(hissLP.lp(x));
    float sum = 0;
    for (int i = 0; i < (color == 2 ? 11 : 1); i++) {
        state[i] += pole[i] * (x - state[i]);
        sum += state[i] * weight[i];
    }
    return (color == 2 ? .094f : 1.04f) * hissHP.hp(sum);
}

// Select the transfer curve and panning mode once per active layer.
template <int I> void Layer::shape(Frame* block, const float* level, int n) const {
    if (n <= 0) return;
    auto clean = [](float x) { return I == 1 ? x : tanhFast(x * (I == 0 ? 2.4f : 1.7f)); };
    auto apply = [&](auto curve) {
        if (voices == 1 || !q.pan) {
            for (int i = 0; i < n; ++i)
                block[i].mid = level[i] * curve(block[i].mid);
        } else {
            for (int i = 0; i < n; ++i) {
                const float m = block[i].mid, s = block[i].side;
                block[i].mid = level[i] * curve(m);
                block[i].side = level[i] * .5f * (curve(m + s) - curve(m - s));
            }
        }
    };
    if (!q.drive) return apply(clean);
    auto blend = [&](auto drive) {
        apply([&](float x) { return lerp(clean(x), drive(x * hot), mix); });
    };
    switch (q.clip) {
    case 0:
        return blend(clip);
    case 1:
        return blend([](float v) { return v > 0 ? .66f * tanhFast(1.55f * v) : tanhFast(.77f * v); });
    case 2: {
        const float d = .0085f * q.drive;
        return blend([d](float v) { return tanhFast(5 * (v - fminf(d, fmaxf(-d, v)))); });
    }
    default:
        return blend([this](float v) { return v / (1 + fabsf(v)) * warm; });
    }
}

inline float Layer::side(float x) {
    // Allpass coefficients are constants at either supported sample rate.
    static const float poles[] = {(tanf(pi * 250 / fs) - 1) / (tanf(pi * 250 / fs) + 1),
                                  (tanf(pi * 700 / fs) - 1) / (tanf(pi * 700 / fs) + 1),
                                  (tanf(pi * 2000 / fs) - 1) / (tanf(pi * 2000 / fs) + 1),
                                  (tanf(pi * 5600 / fs) - 1) / (tanf(pi * 5600 / fs) + 1)};
    x = hp2.hp(hp1.hp(x));
    for (int i = 0; i < 4; i++) {
        float y = poles[i] * x + shift[i];
        shift[i] = x - poles[i] * y;
        x = y;
    }
    return widen * lerp(x, tanhFast((1 + 9 * sideDrive) * x), sideDrive);
}

// Signed high word of a 32 x 32 multiply (SMMUL / SMMLA on Cortex-M7).
static inline int32_t mac(int32_t sum, int32_t a, int32_t b) {
#if defined(__IMXRT1062__)
    int32_t result;
    if (__builtin_constant_p(sum) && sum == 0)
        asm("smmul %0, %1, %2" : "=r"(result) : "r"(a), "r"(b));
    else
        asm("smmla %0, %1, %2, %3" : "=r"(result) : "r"(a), "r"(b), "r"(sum));
    return result;
#else
    return sum + int32_t((int64_t(a) * b) >> 32);
#endif
}
static inline int32_t sineQ30(uint32_t phase) {
    const auto& knot = sineKnots[(phase + (1u << 20)) >> 21];
    return mac(knot.value, knot.slope, int32_t(phase << 11));
}

// Process stacked sine oscillators in Q26 through the per-voice fold.
// The folded signal repeats every four units. Wrap to [-2,2) by sign
// extending the low 28 bits, then reflect about the peaks at +/-1.
// Keep each head's phases and increments in registers across the batch.
template <int I> void Layer::stack(Frame* block, const float* steps, int n) {
    struct Sum { int32_t mid, side; };
    Sum sum[batchFrames * os];
    for (int j = 0; j < voices; ++j) {
        Head& h = head[j];
        const float phaseScale = h.ratio * turn;
        uint32_t ph = h.phase[0], ph1 = h.phase[1], ph2 = h.phase[2];
        for (int i = 0; i < n; ++i) {
            int32_t x = mac(0, sineQ30(ph), weightQ28[0]);
            ph += I == 0 ? uint32_t(steps[i] * phaseScale + .5f) : h.step[0];
            if (I == 2) {
                x = mac(x, sineQ30(ph1), weightQ28[1]);
                x = mac(x, sineQ30(ph2), weightQ28[2]);
                ph1 += h.step[1];
                ph2 += h.step[2];
            }
            if (q.fold) {
                constexpr int one = 1 << 26;
                int32_t z = int32_t(uint32_t(x - one) << 4) >> 4;
                x = one - (z < 0 ? -z : z);
            }
            if (j == 0) {
                sum[i] = {x / 2, 0};
            } else {
                sum[i].mid = mac(sum[i].mid, x, gainQ31);
                sum[i].side = mac(sum[i].side, x, h.sideQ31);
            }
        }
        h.phase[0] = ph;
        if (I == 2) {
            h.phase[1] = ph1;
            h.phase[2] = ph2;
        }
    }
    constexpr float scale = 1.f / (1 << 25);
    for (int i = 0; i < n; ++i)
        block[i] = {sum[i].mid * scale, sum[i].side * scale};
}

template <int I> inline Frame Layer::oscillators(float age, float step) {
    float m = 0, s = 0;
    float pos = q.start;
    if (I != 2 && q.mode) {
        float r = sat(age * scanStep);
        if (q.mode == 2) r = 1 - fabsf(2 * r - 1);
        pos = lerp(q.start, q.end, r);
    }
    for (int j = 0; j < voices; j++) {
        Head& h = head[j];
        const uint32_t ph = h.phase[0];
        float v;
        if (I == 2) {
            v = partial[0] * wave(ph) + partial[1] * wave(h.phase[1]);
            h.phase[1] += h.step[1];
            if (q.shape) {
                v += partial[2] * wave(h.phase[2]);
                h.phase[2] += h.step[2];
            }
            h.phase[0] += h.step[0];
        } else {
            const float dt = step * h.ratio;
            h.phase[0] += I == 0 ? uint32_t(dt * turn + .5f) : h.step[0];
            if (q.shape == 9)
                v = brownSample(ph, dt, pos);
            else {
                v = pitched(q.shape, ph, dt);
                if (pos) v = lerp(v, pitched(q.target, ph, dt), pos);
            }
        }
        if (q.fold) {
            const float a = v * pre + 13;
            v = 1 - fabsf(a - 4 * int(a * .25f) - 2);
        }
        if (j) {
            v *= amount;
            s += v * h.pan;
        }
        m += v;
    }
    return {m, s};
}

void Program::bend(float ratio, float onset) {
    noteStep = (ratio - noteRatio) * glideStep;
    lastChange = noteStart = onset;
    targetRatio = ratio;
}
inline float Program::vocal(float input, float age) {
    constexpr float f1[] = {285, 460, 870, 540, 310};
    constexpr float f2[] = {750, 900, 1250, 1850, 2320};
    // Follow the moving vowel continuously. Stepping both resonances every
    // 16 samples is audible when the result drives a high-gain clipper.
    const float v = .04f * lerp(x.vstart, x.vend, sat(age * vRate));
    const int i = int(fminf(v, 3));
    auto pass = [&](Filter& f, const float* hz) {
        const float g = (pi / fs) * lerp(hz[i], hz[i+1], v - i);
        f.k = damping;
        f.c = g;
        f.a = 1 / (1 + g * (g + damping));
        f.b = g * f.a;
    };
    pass(first, f1);
    pass(second, f2);
    float y = first.bp(input) + 1.35f * second.bp(input);
    return lerp(input, .85f * tanhFast(5*y), formMix);
}
template <int I> void Layer::render(Frame* block, Program& p, int base, int count) {
    const int begin = first <= base ? 0 : first - base;
    const int end = last < base + count ? last - base : count;
    // The texture noise generator starts at the hit, even for delayed layers.
    if (I == 2)
        for (int i = 0; i < begin && i < end; ++i)
            p.noise();
    const int n = end - begin;
    if (n <= 0) {
        memset(block, 0, count * sizeof(Frame));
        return;
    }
    if (begin) memset(block, 0, begin * sizeof(Frame));
    if (end < count) memset(block + end, 0, (count - end) * sizeof(Frame));
    block += begin;
    float steps[batchFrames * os], level[batchFrames * os];
    if (I == 0) {
        for (int i = 0; i < n; ++i) {
            steps[i] = p.base + p.sweep + p.snap;
            p.sweep += p.sweepDelta * p.sweep;
            p.snap += p.snapDelta * p.snap;
        }
    }
    if (I == 1 && p.x.slide) {
        const float onset[3] = {float(p.beat*os), 2.5f*p.beat*os, float(p.cycle*os)};
        uint32_t center = head[0].phase[0];
        float invSpan = invLength, invRamp = invRise;
        if (p.x.slide == 1) {
            invSpan = 1 / fminf(p.noteLength, onset[p.event] - p.noteStart);
            invRamp = fmaxf(invRise, invSpan / .82f);
        }
        // Produce one pitch trajectory per batch. The optimized variable-step
        // sine kernel can then keep a head in registers for the entire block.
        for (int i=0; i<n; ++i) {
            const float t = base + begin + i;
            if (!p.keyed && p.event < 2 && t >= onset[p.event]) {
                p.bend(p.event ? 1 : p.bendRatio, onset[p.event]);
                ++p.event;
                if (p.x.slide == 1) {
                    invSpan = 1 / fminf(p.noteLength, onset[p.event] - p.noteStart);
                    invRamp = fmaxf(invRise, invSpan / .82f);
                }
            }
            const float age = t - (p.x.slide == 1 ? p.noteStart : delay);
            if (p.noteStep != 0 && (t - p.lastChange)*p.glideStep >= 1) {
                p.noteRatio = p.targetRatio;
                p.noteStep = 0;
            }
            const float dt = steps[i] = p.bassStep * p.noteRatio;
            const float u = sat(age * invSpan);
            level[i] = gain * sat(age*invRamp) * (.99f - .28f*u) * sat((1-u)*6);
            if (p.tracks && send) p.tracks[begin+i].follow(level[i]*send, u, dt);
            if (p.anchor) {
                p.fundamental[begin+i] = level[i]*wave(center);
                center += uint32_t(dt*turn + .5f);
            }
            if (!sineStack) block[i] = oscillators<0>(age,dt);
            p.noteRatio += p.noteStep;
        }
        if (sineStack) stack<0>(block,steps,n);
        for (int i=0; i<n; ++i) {
            block[i].mid *= norm;
            block[i].side *= norm;
        }
        shape<1>(block, level, n);
        if (p.formMix) for (int i=0; i<n; ++i)
            block[i].mid = p.vocal(block[i].mid, base + begin + i - delay);
        return;
    }
    if (sineStack) {
        stack<I>(block, steps, n);
    } else {
        for (int i = 0; i < n; ++i)
            block[i] = oscillators<I>(base + begin + i - delay, I == 0 ? steps[i] : p.bassStep);
    }
    for (int i = 0; i < n; ++i) {
        const float age = base + begin + i - delay, u = age * invLength;
        if (I == 2 && p.split) {
            const float metal = p.ringGain * sat(age*invRise) * sat((1-age*p.invMetal)*8);
            float attack = sat(age*p.invAttack);
            const float rise = attack;
            for (int j = 1; j < p.x.curve && p.rise; j++) attack *= rise;
            float air = p.airGain * attack * sat((1-(age-p.rise)*p.invTail)*8);
            p.ringGain *= p.ringDecay;
            if (age >= p.rise) p.airGain *= p.airDecay;
            if (p.x.rattle) {
                if (age >= p.nextImpact) {
                    p.impacts = p.impacts * 1664525u + 1013904223u;
                    p.nextImpact = age + ms * (4 + p.impacts * (16.f/4294967296.f));
                    p.intensity = 1;
                }
                air *= 1 + .01f * p.x.rattle * (1.9f*p.intensity-1);
                p.intensity *= 1 - 240.f/fs;
            }
            const float envelope = fmaxf(noiseMix < 1 ? metal : 0, noiseMix > 0 ? air : 0);
            const float scale = envelope ? 1 / envelope : 0;
            const float ring = norm*(1-noiseMix)*metal*scale;
            block[i].mid = block[i].mid*ring + noiseMix*p.noise()*air*scale;
            block[i].side *= ring;
            level[i] = gain*envelope*sat(1 - (age-p.shut)*p.chokeStep);
            continue;
        }
        const float env = sat(age * invRise) * sat((1 - u) * (I == 0 ? 7 : I == 1 ? 6 : 8));
        level[i] = env * gain;
        if (I == 2 && p.shut < 1e11f) level[i] *= sat(1 - (age-p.shut)*p.chokeStep);
        if (I == 1)
            level[i] *= .99f - .28f * u;
        else
            gain += decay * gain;
        const float noise = I == 2 ? p.noise() : 0;
        block[i].mid = norm * block[i].mid * (1 - noiseMix) + noiseMix * noise;
        block[i].side *= norm * (1 - noiseMix);
    }
    if (p.tracks && send) {
        // Use the loudest routed envelope at each sample. Reuse the actual
        // oscillator steps so snap, glide, delayed hits and choke stay in sync.
        const float hz = I == 2 ? head[0].step[0] / turn : p.bassStep;
        for (int i = 0; i < n; ++i) {
            const float u = sat((base + begin + i - delay)*invLength);
            p.tracks[begin+i].follow(level[i]*send, u, I == 0 ? steps[i] : hz);
        }
    }
    shape<I>(block, level, n);
}

void Engine::start(const Program& program, bool loop) {
    if (!program.echoLength || p.echoLength != program.echoLength) clearDelay();
    p = program;
    if (loop) p.frames = p.cycle;
    if (p.formMix && p.layer[1].q.anchor && p.layer[1].dry) p.anchor = true;
    pos = 0;
    memset(grid, 0, sizeof grid);
    // Only the preceding 2*radius raw samples can be read before being overwritten.
    memset(raw + ring - 2 * radius, 0, sizeof(float) * 2 * radius);
}

void Engine::choke() {
    // A close arriving during C Delay cancels the pending articulation.
    p.shut = fminf(p.shut, pos * os - p.layer[2].delay);
    if (p.shut < 0) p.layer[2].last = 0;
}
void Engine::note(float ratio) {
    if (!p.x.slide) return;
    if (!p.keyed) p.noteRatio = ratio;
    p.keyed = true;
    p.event = 2;
    p.bend(ratio, fmaxf(pos*os, p.layer[1].delay));
}
inline float Engine::repeat(float x) {
    if (!line) return 0;
    const float tap = valid < p.echoLength ? 0 : line[head];
    if (valid < p.echoLength) ++valid;
    dark += p.echoLP*(tap-dark);
    dc += p.echoHP*(dark-dc);
    const float wetSignal = dark-dc;
    line[head] = clip(x + wetSignal*(.01f*p.x.feedback));
    if (++head == p.echoLength) head = 0;
    return wetSignal*(.01f*p.x.echo);
}

inline float Engine::spread(float fx, float local) {
    wet[pos & 2047] = fx;
    auto read = [this](float t) {
        if (t < 0) return 0.f;
        const int i = int(t);
        if (i >= pos) return wet[pos & 2047];
        return lerp(wet[i & 2047], wet[(i + 1) & 2047], t - i);
    };
    const float a = read(pos * p.down);
    const float b = read((pos - fmaxf(.008f * rate, .012f * p.frames)) * p.up);
    const float fade = smooth(sat((p.frames - 2 * half - 1 - pos) * (1.f / (.006f * rate))));
    const int w = pos & (ring - 1);
    raw[w] = raw[w + ring] = (.6f * (a - b) + local) * fade;

    // Complementary FIR high-pass. Only the slow, low-passed component
    // needs convolution. Calculate once every 16 frames and interpolate.
    static_assert(sizeof(low) / sizeof(float) == radius + 1, "wrong kernel");
    const int phase = pos & 15;
    if (!phase) {
        const float* center = raw + ring + w - radius;
        // Independent chains give the M7 work while a previous MAC finishes.
        float s0 = center[0] * low[0], s1 = 0, s2 = 0, s3 = 0;
        int k = 1;
        for (; k + 3 <= radius; k += 4) {
            s0 += low[k] * (center[-k] + center[k]);
            s1 += low[k + 1] * (center[-k - 1] + center[k + 1]);
            s2 += low[k + 2] * (center[-k - 2] + center[k + 2]);
            s3 += low[k + 3] * (center[-k - 3] + center[k + 3]);
        }
        float sum = (s0 + s1) + (s2 + s3);
        for (; k <= radius; k++)
            sum += low[k] * (center[-k] + center[k]);
        for (int k = 11; k > 0; k--)
            grid[k] = grid[k - 1];
        grid[0] = sum;
    }
    float bass = 0;
    for (int k = 0; k < 12; k++)
        bass += grid[k] * interp[phase * 12 + k];
    return p.width * (raw[ring + w - half] - bass);
}

// Eurozic drive SAG. Each trigger starts fresh. Time is measured at
// the shapers' oversampled rate, including a fixed two-second peak hold.
inline float Program::sag(float input, SagFollower& s) {
    if (!x.sag) return input;
    const float a = fabsf(input);
    if (a > s.peak) {
        s.peak = a;
        s.held = 2*fs;
    } else if (s.held) {
        --s.held;
    } else {
        s.peak += (a - s.peak) * (.5f/fs);
    }
    s.env = a > s.env ? a : s.env + (a-s.env)*sagFall;
    const float top = fmaxf(s.peak, 1e-4f);
    if (sagAmount > 0) {
        const float boost = fmaxf(1.f, fminf(sagCeiling, top/fmaxf(s.env,top/sagCeiling)));
        return input * (1.f + sagAmount*(boost-1.f));
    }
    const float gate = fminf(1.f, 4.f*s.env/top);
    return input * fmaxf(0.f, 1.f + sagAmount*(1.f-gate*gate));
}

// F uses a single detector. Move it before Fold (0), after Fold (1),
// or onto the Focus / Bite band only (2). G is independent.
inline float Program::emphasis(float folded, float boost) {
    if (x.sagRoute == 1) folded = sag(folded, sagF);
    float band = bp.bp(folded);
    if (x.sagRoute == 2) band = sag(band, sagF);
    return folded + boost * band;
}

inline float Program::fold(float input, float progress) {
    if (x.sagRoute == 0) input = sag(input, sagF);
    const float motion = move * (2 * progress - 1);
    const float driven = depth * input + bias;
    const float z = fabsf(driven);
    const float y = z - 2 * fmaxf(0, z - (1 + .32f * motion)) + 2 * fmaxf(0, z - (3 - .60f * motion)) -
                    2 * fmaxf(0, z - (5 + .70f * motion));
    const float folded = (driven < 0 ? -y : y) - bias;
    const float hot = tanhFast(focusGain * emphasis(folded, 3.6f));
    return bass2.hp(bass1.hp(tone.lp(hot)));
}

inline float Program::reanimate(float input, const Track& track) {
    if (x.sagRoute == 0) input = sag(input, sagF);
    const float u = track.progress, m = move*(2*u-1);
    const float a = fabsf(input)*(.9f + depth*(1-u));
    const int count = (a > .35f*(1+.25f*m)) + (a > 1.3f*(1-.18f*m)) +
                      (a > 2.2f*(1+.15f*m)) + (a > 3.1f*(1-.12f*m));
    const float aim = count ? (input < 0 ? -1.f : 1.f) * (count & 1 ? 1.f : -1.f) : input;
    const float step = slope * track.dt;
    ramp += fminf(step, fmaxf(-step, aim-ramp));
    const float v = lerp(input, ramp*track.env, rampWet);
    float z = tanhFast(focusGain * emphasis(v, preBoost));
    z -= postCut*notch.bp(z);
    if (secondMix) z = lerp(z, tanhFast(secondGain*z), secondMix);
    return bass2.hp(bass1.hp(tone.lp(z)));
}

inline float Program::splitGrind(float input) {
    const float clean = rectHP.hp(sag(input, sagG));
    lowBand += crossover*(clean-lowBand);
    const float warm = tanhFast(lowBand*push*(.5f+1.5f*body));
    const float top = tanhFast((clean-lowBand)*push*(1+2*teeth));
    const float grit = lerp(top, wave(initial((.25f+teeth)*top)), teeth);
    const float sum = (.45f+.55f*body)*warm*(1+.36f*body*warm)+.83f*grit;
    return lo2.hp(lo1.hp(cut.lp(sum)));
}

inline float Program::grind(float input) {
    input = sag(input, sagG);
    const float y = rectHP.hp(lerp(input, fabsf(input), blend));
    const float hot = clip(push * (y + 4.4f * peak.bp(y)));
    return lo2.hp(lo1.hp(cut.lp(hot)));
}

// Keep each stage's coefficients and state hot for a run of samples.
// The caller splits the batch at every hit and never renders ahead.
void Engine::render(Frame* output, int frames) {
    while (frames > 0) {
        const int n = frames < batchFrames ? frames : batchFrames;
        renderBatch(output, n);
        output += n;
        frames -= n;
    }
}

void Engine::renderBatch(Frame* output, int frames) {
    constexpr int size = batchFrames * os;
    const int base = pos * os, n = frames * os;
    Layer &A = p.layer[0], &B = p.layer[1], &C = p.layer[2];
    Frame a[size], b[size], c[size];
    float dryB[size], returns[size], mono[size];

    Track tracks[size];
    p.tracks = p.useFold && p.x.reanim ? tracks : nullptr;
    if (p.tracks) memset(tracks, 0, n*sizeof(Track));
    A.render<0>(a, p, base, n);
    // The dry sub anchor follows the center oscillator before each phase advance.
    uint32_t phase = B.head[0].phase[0];
    p.fundamental = dryB;
    if (p.x.slide && p.anchor) memset(dryB,0,n*sizeof(float));
    B.render<1>(b, p, base, n);
    // The formant filters ring after the oscillator envelope ends. Feed
    // zeros through the same filter up to the end of the hit, including
    // blocks in which the source is entirely silent.
    if (p.formMix && !p.x.slide) {
        const int begin = B.first > base ? B.first - base : 0;
        for (int i = begin; i < n; ++i)
            b[i].mid = p.vocal(b[i].mid, base + i - B.delay);
    }
    C.render<2>(c, p, base, n);
    for (int i = 0; i < n; ++i) {
        const int t = base + i;
        // Keep the clean-sine correction out of sends and widening. Reuse
        // the Mid scratch space until both nonlinear returns are ready.
        mono[i] = 0;
        if (p.x.slide && p.anchor) {
            const float tone = dryB[i];
            mono[i] = p.subDelta * tone;
            dryB[i] = tone + p.sub2.hp(p.sub1.hp(b[i].mid-tone));
            continue;
        }
        dryB[i] = b[i].mid;
        if (p.anchor && t >= B.first) {
            const float age = t - B.delay;
            const float v = sat(age * B.invLength);
            const float sine =
                B.gain * sat(age * B.invRise) * (.99f - .28f * v) * sat((1 - v) * 6) * wave(phase);
            dryB[i] = sine + p.sub2.hp(p.sub1.hp(b[i].mid - sine));
            mono[i] = p.subDelta * sine;
            phase += B.head[0].step[0];
        }
    }
    if (p.tracks) {
        for (int i = 0; i < n; ++i)
            returns[i] = p.ret * p.reanimate(A.send*a[i].mid+B.send*b[i].mid+C.send*c[i].mid, tracks[i]);
        p.tracks = nullptr;
    } else if (p.useFold) {
        for (int i = 0; i < n; ++i) {
            const int t = base + i;
            const float progress = B.gain && B.send ? sat((t - B.delay) * B.invLength) : sat(t * p.invWindow);
            returns[i] = p.ret * p.fold(A.send * a[i].mid + B.send * b[i].mid + C.send * c[i].mid, progress);
        }
    } else {
        memset(returns, 0, n * sizeof(float));
    }
    if (p.useGrind && p.x.grind) {
        for (int i = 0; i < n; ++i)
            returns[i] += p.grindGain * p.splitGrind(A.grind*a[i].mid+B.grind*b[i].mid+C.grind*c[i].mid);
    } else if (p.useGrind) {
        for (int i = 0; i < n; ++i)
            returns[i] += p.grindGain * p.grind(A.grind * a[i].mid + B.grind * b[i].mid + C.grind * c[i].mid);
    }

    for (int i = 0; i < n; ++i) {
        const float dry = A.dry * a[i].mid + B.dry * dryB[i] + C.dry * c[i].mid;
        mono[i] = p.low2.lp(p.low1.lp(p.dc.hp(dry + returns[i] + mono[i])));
    }
    if (p.useSide && p.panOrWiden) {
        if (A.widen)
            for (int i = 0; i < n; ++i)
                a[i].side += A.side(a[i].mid);
        if (B.widen)
            for (int i = 0; i < n; ++i)
                b[i].side += B.side(dryB[i]);
        if (C.widen)
            for (int i = 0; i < n; ++i)
                c[i].side += C.side(c[i].mid);
        for (int i = 0; i < n; ++i) {
            const float side = A.dry * a[i].side + B.dry * b[i].side + C.dry * c[i].side;
            a[i].side = p.side2.lp(p.side1.lp(side));
        }
    }
    // Send digital layers before the dry switches. Only the return is mono.
    if (p.echoLength) {
        for (int i=0; i<n; ++i) {
            const float bus = .004f*(p.x.sendA*a[i].mid + p.x.sendB*b[i].mid + p.x.sendC*c[i].mid);
            dryB[i] = p.sendLP2.lp(p.sendLP1.lp(bus));
        }
    }
    const bool wetSide = p.useSide && (p.useFold || p.useGrind);
    if (wetSide) {
        for (int i = 0; i < n; ++i)
            returns[i] = p.wet2.lp(p.wet1.lp(returns[i]));
    }

    for (int j = 0; j < frames; ++j, ++pos) {
        const int i = (j + 1) * os - 1;
        const float fade = sat((p.frames - 1 - pos) * (1.f / (.004f * rate)));
        float mid = .4f * fminf(2.36f, fmaxf(-2.36f, mono[i])) * fade;
        if (p.echoLength) {
            const float tail = sat((p.frames+9*p.echoLength-1-pos)/float(p.echoLength));
            mid = fmaxf(-.944f, fminf(.944f, mid + repeat(dryB[i]*fade)*tail));
        }
        const float fx = wetSide ? returns[i] : 0;
        const float local = p.panOrWiden ? a[i].side : 0;
        output[j] = {mid, p.useSide ? .4f * spread(fx, local) : 0};
    }
}
} // namespace bb
