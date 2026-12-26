// Independent converter study. Shares the S5 envelope and oscillator functions.
#include "../../src/shapes.h"
using namespace rastouille;

constexpr unsigned capacity = 32000 * 4;
static float samples[capacity];

static float levelVolts(float unitValue, float level, bool positive) {
    // LEVEL attenuates to silence in either direction. Left reverses the contour.
    if (!positive) return (2*unitValue - 1) * (5*level);
    return 10 * (level < 0 ? (1-unitValue)*-level : unitValue*level);
}

// Two DAC81404 ranges with the same span. A positive endpoint saturates at 65535.
static uint16_t quantize(float v, bool positive) {
    float count = (v + (positive ? 0 : 5)) * (65536.f/10);
    return count >= 65535 ? 65535 : count <= 0 ? 0 : uint16_t(count + .5f);
}

static float decode(uint16_t code, bool positive) {
    return code * (10.f / 65536) - (positive ? 0 : 5);
}

// Call once per scope trace or audition. First six model numbers match shapes.h.
// Extra model 6 is a smooth sine, reserved for the audio-rate comparison.
extern "C" float *render(int env, int model, int positive, float level, float shape,
                         int amount, float cyclesPerSample, unsigned count) {
    if (model<0 || model>(env?5:6) || count>capacity || cyclesPerSample<=0 ||
        cyclesPerSample>.5f) return nullptr;
    ShapeSet bank{};
    bank.index=model;
    if (model<shapeCount) bank.amount[model]=amount;
    EnvelopeShape contour{0x859d14f7u};
    Motion motion{0x9e3779b9u};
    motion.to=2*nextUnit(motion.seed)-1;
    uint32_t step=uint32_t(4294967296.f*cyclesPerSample+.5f), phase=0;
    contour.trigger();
    for (unsigned i=0;i<count;++i) {
        float p=phase*(1.f/4294967296.f);
        float x;
        if (env) x=contour.render(p,shape,model==0?amount:0,bank);
        else if (model==6) x=.5f+.5f*sine(p);
        else x=.5f+.5f*motion.tick(p,shape,model==0?amount:0,bank,false);
        float volts=levelVolts(unit(x),level,positive);
        samples[i]=decode(quantize(volts,positive),positive);
        phase+=step;
        if (env && phase<step) contour.trigger();
    }
    return samples;
}
