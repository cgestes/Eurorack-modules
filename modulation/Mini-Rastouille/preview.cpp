// Browser adapter for the Rastouille portable voice model in model.
// Patches are recalculated from reset so both panels get identical triggers.
#include "voice.h"
#include "../Mini-Rastouille-X/mini_x.h"
using namespace rastouille;

static Voice voices[] = {Voice(123), Voice(794), Voice(1465)};
static Controls control[3];
static float previous[3];
static float data[3][32000]; // Four beats at 60 BPM
static unsigned first[3];
static uint8_t gateData[2][32000];
static mini_x::Input extra;
static mini_x::GateMode assignment[2];

extern "C" {
void channel(int i, int mode, float rate, float shape, float level, int link, int model, int edit,
             int source, int capture, float cv) {
    voices[i] = Voice(123 + i * 671);
    previous[i] = 0;
    control[i] = {{rate, shape, level}, cv, Mode(mode), Rate, Link(link)};
    auto &c = control[i];
    if (c.hasShapes()) {
        c.bank().index = model;
        if (model)
            c.bank().amount[model] = edit;
        else if (mode == Wave)
            c.phaseDegrees = edit;
        else
            c.curve = edit;
    } else if (mode == Random)
        c.loop = edit;
    else {
        c.input = source; // Mini index, -1 selects the local jack
        c.hold = capture;
        c.offset = edit;
    }
}

void expand(int i, int patched, float volts, float depth, int target, int gate) {
    extra.patched = patched;
    extra.volts = volts;
    extra.depth[i] = depth;
    control[i].target = Target(target);
    assignment[i] = mini_x::GateMode(gate);
}
const uint8_t *gates(int i) { return gateData[i]; }

void project(int count, unsigned period) {
    mini_x::Gates out;
    float base[3] = {control[0].cv, control[1].cv, control[2].cv};
    if (count < 2 || count > 3 || !period || period > 8000)
        return;
    // The second pulse establishes PING, then allow one full /8 cycle to settle.
    const unsigned origin = 9 * period;
    for (int i = 0; i < count; ++i)
        first[i] = ~0u;
    for (unsigned t = 0; t < origin + 4 * period; ++t) {
        const bool pulse = t % period == 0;
        for (int i = 0; i < count; ++i) {
            auto &c = control[i];
            c.cv = c.mode == Processor && c.input >= 0 && c.input < count ? previous[c.input]
                                                                          : base[i];
            if (i < 2)
                c.cv += extra.contribution(i);
        }
        for (int i = 0; i < count; ++i) {
            const bool edge = inputEdge(i, control, voices, pulse);
            previous[i] = voices[i].tick(control[i], edge, pulse);
            if (i < 2) {
                auto frame = out.run(0, i, assignment[i], voices[i].event == EndFall,
                                     voices[i].event == EndRise, pulse, previous[i], sampleRate);
                if (t >= origin)
                    gateData[i][t - origin] = (frame >> (6 + i)) & 1;
            }
            if (t < origin)
                continue;
            data[i][t - origin] = previous[i];
            if (voices[i].event == EndRise && first[i] == ~0u)
                first[i] = t - origin;
        }
    }
}
const float *samples(int i) { return data[i]; }
int peak(int i) { return first[i] == ~0u ? -1 : int(first[i]); }
}
