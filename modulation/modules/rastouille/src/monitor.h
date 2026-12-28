#pragma once
#include "screen.h"

namespace rastouille {
// The display follows physical knobs, never automatic CV movement.
struct Monitor {
    float anchor[4][3] = {};
    int channel = -1, knob = -1;
    unsigned remaining = 0;
    Editor editor;
    void home() {
        editor.home();
        channel = knob = -1;
        remaining = 0;
    }
    void rotate(Controls *channels, int detents) {
        if (detents) {
            auto &c=channels[editor.selected];
            if (c.model() && editor.field<0) {
                auto &a=c.bank().amount[c.model()];
                // Discrete controls move one count per detent. Store a
                // normalised amount so the same bank also works in previews.
                if (isEnvelope(c.mode) && c.model()==Ratchet) {
                    int count=bound(repeats(a)+detents,2,8);
                    a=((count-2)*100+3)/6;
                } else if (c.mode==Wave && c.model()==Steps) {
                    int count=bound((a ? levels(a) : 17)-detents,2,17);
                    a=count==17 ? 0 : 5+((16-count)*95+7)/14;
                } else a=bound(int(a)+detents*5,0,100);
                edit(editor.selected,-2);
                return;
            }
            channel = knob = -1;
            editor.turn(channels,detents);
        }
    }
    void click(const Controls *channels) {
        channel = knob = -1;
        editor.click(channels);
    }
    void report(Snapshot &s) const {
        s.focus=channel;
        s.knob=knob;
        s.editor=editor;
    }
    void edit(int i, int j) {
        editor.select(i);
        channel = i;
        knob = j;
        remaining = 1600;
    }
    void poll(int i, const Controls &c, bool init = false) {
        for (int j=0; j<3; ++j) {
            if (init) anchor[i][j] = c.pot[j];
            if (__builtin_fabsf(anchor[i][j]-c.pot[j]) > .012f) {
                anchor[i][j] = c.pot[j];
                // Keep explicit menu edits on the chosen channel while playing.
                if (editor.field < 0 || editor.quickMs) edit(i,j);
            }
        }
    }
    void tick(unsigned ms=1) {
        editor.tick(ms);
        if (remaining && ms >= remaining) { remaining=0; channel=-1; }
        else if (remaining) remaining-=ms;
    }
};
struct Press {
    unsigned stable = 0, held = 0;
    bool choosing=false;
    bool down = false, routed = false, chord = false, repeat = false;
    float start[3] = {};
    int moved = 0;
    void poll(int i, Controls &c, bool active, Monitor &m) {  // 1 kHz
        if (down == active) stable = 0;
        else if (++stable == 15) {
            stable = 0;
            down = active;
            if (down) {
                for (int j=0; j<3; ++j) start[j] = c.pot[j];
                repeat = m.channel==i && m.knob==-1;
                choosing = routed = chord = false;
                held = 0;
                m.edit(i,-1);
            } else if (repeat && !routed && !chord && !choosing && held < 400) {
                c.mode = Mode((c.mode+1)%ModeCount);
#ifdef RASTOUILLE_ENV10
                c.wide = false;  // Require an explicit selection on each mode change.
#endif
                m.edit(i,-1);
            }
        }
        if (down && !chord) {
            if (held < 400) ++held;
            if (choosing) { m.edit(i,-2); return; }
            if (!routed) {
                m.edit(i,-1);
                for (int j=0; j<3; ++j) {
                    if (__builtin_fabsf(start[j]-c.pot[j]) > .05f) {
                        if (c.mode==Processor) c.input=i;
                        else { c.source=i; c.target=Target(j); }
                        moved=j;
                        routed = true;
                        break;
                    }
                }
            }
            if (routed) m.edit(i,moved);
        }
    }
};

// Hold a channel and turn EDIT to choose the contour. A plain click still
// opens the parameter page (phase or curve, shape, CV routing and links).
inline void turnEncoder(Press *keys, Controls *c, Monitor &m, int steps) {
    if (!steps) return;
    int i=m.editor.selected;
    auto &key=keys[i];
    if (key.down && !key.chord && !key.routed && c[i].hasShapes()) {
        key.choosing=true;
        c[i].bank().index=wrap(c[i].model()+steps,shapeCount);
        m.edit(i,-2);
    } else m.rotate(c,steps);
}

// A held PING key turns an EDIT click into a local ping, without changing mode.
inline int tapChannel(Press *keys, const Controls *c, Monitor &m) {
    int i=m.editor.selected;
    auto &key=keys[i];
    if (c[i].mode!=Ping || !key.down || key.chord || key.routed || key.choosing) return -1;
    key.repeat=false;
    m.edit(i,-1);
    return i;
}

inline void updateLinks(Press *keys, Controls *c, Monitor &m) {
    for (int i=1; i<4; ++i) {
        auto &a = keys[i-1], &b = keys[i];
        if (!canLink(c,i)) c[i].link = Jack;
        else if (a.down && b.down && !a.chord && !b.chord && !a.routed && !b.routed && !a.choosing && !b.choosing) {
            a.chord = b.chord = true;
            c[i].link = Link((c[i].link+1)%3);
            m.edit(i,-1);
        }
    }
}
}
