// Streaming adapter for the Mini D9X model. Each worklet owns its own instance.
#include "../../modulation/Mini-Rastouille/model/voice.h"
#include "../../modulation/Mini-Rastouille-X/mini_x.h"
using namespace rastouille;

static Voice voices[] = {Voice(123), Voice(794)};
static Controls channel[2];
static mini_x::Input extra;
static mini_x::GateMode assignment[2];
static mini_x::Gates gates, eor;
static float volts[6]; // OUT 1/2, EOR 1/2, X GATE 1/2

extern "C" {
const float *outputs() { return volts; }
void controls(int i, int mode, float rate, float shape, float level, int target, int link,
              int model, int edit, int source, int hold, float depth, int gate) {
    auto &c = channel[i];
    c.pot[0] = rate;
    c.pot[1] = shape;
    c.pot[2] = level;
    c.mode = Mode(mode);
    c.target = Target(target);
    c.link = Link(link);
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
        c.input = source;
        c.hold = hold;
        c.offset = edit;
    }
    extra.depth[i] = depth;
    assignment[i] = mini_x::GateMode(gate);
}

// Bits 0..2 are CLK, TRIG 1 and TRIG 2. A local trigger always wins.
// Without CLK, TRIG 1 also feeds an empty TRIG 2.
void tick(unsigned edges, unsigned plugs, float cv1, float cv2, float cvx) {
    const bool clock = edges & 1;
    const bool first = (plugs & 2) ? edges & 2 : clock;
    const bool trigger[] = {first, (plugs & 4) ? bool(edges & 4) : (plugs & 1) ? clock : first};
    extra.patched = plugs & 32;
    extra.volts = cvx;
    // Snapshot internal routes before either channel advances.
    for (int i = 0; i < 2; ++i) {
        auto &c = channel[i];
        c.cv = c.mode == Processor && c.input >= 0 ? volts[c.input] : i ? cv2 : cv1;
        c.cv += extra.contribution(i);
    }
    for (int i = 0; i < 2; ++i) {
        auto &c = channel[i];
        const bool edge = inputEdge(i, channel, voices, trigger[i]);
        volts[i] = voices[i].tick(c, edge, trigger[i]);
        const bool rise = voices[i].event == EndRise, fall = voices[i].event == EndFall;
        volts[2 + i] = eor.run(0, i, mini_x::Rise, fall, rise, clock, volts[i], sampleRate) ? 5 : 0;
        volts[4 + i] = gates.run(0, i, assignment[i], fall, rise, clock, volts[i], sampleRate) ? 5 : 0;
    }
}
}
