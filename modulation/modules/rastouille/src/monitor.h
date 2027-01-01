#pragma once
#include "screen.h"

namespace rastouille {
// The display follows physical knobs, never automatic CV movement.
struct Monitor {
    float anchor[4][3] = {};
    int channel = -1, knob = -1;
    unsigned remaining = 0;
    bool pinned = false;
    int holding = -1;
    unsigned holdMs = 0;
    int notice = Snapshot::NoNotice;
    unsigned noticeMs = 0;
    Editor editor;
    void notify(int kind, unsigned ms=1800) { notice=kind; noticeMs=ms; }
    void home() {
        editor.home();
        pinned=false;
        channel = knob = -1;
        remaining = 0;
        notice = Snapshot::NoNotice;
        noticeMs = 0;
    }
    // Explicit selection stays on screen. Incidental pot motion still
    // returns to the four traces, and never opens a menu by itself.
    void focus(int i) {
        edit(i,-1);
        pinned=true;
    }
    void openMenu() {
        home();
        editor.open(ChannelMenu);
    }
    void chooseItem(Controls *channels,int index) {
        auto &e=editor;
        if (!e.browsing()) return;
        int i=e.selected;
        MenuItems list(e.menu,channels,i);
        if (index<0 || index>=list.count) return;
        e.cursor=index;
        auto &q=channels[i].pitch;
        switch (list.item[index]) {
        case PickMode: browse(i); break;
        case PickQuantizer: e.open(QuantizerMenu); break;
        case QEnable: q.setScale(q.scale ? Bypass : q.savedScale); break;
        case TapTempo: e.tapping=true; break;
        case Back:
            if (e.menu==QuantizerMenu) e.open(ChannelMenu,1);
            else home();
            break;
        default: e.field=list.item[index]; break;
        }
    }
    void browse(int i) {
        home();
        editor.select(i);
        editor.picker.row=Picker::Modes;
    }
    void browse(int i, const Controls &) { browse(i); }
    void pitch(int i, int field=QScale) {
        home();
        editor.select(i);
        editor.field=field;
    }
    void rotate(Controls *channels, int detents) {
        if (detents) {
            auto &c=channels[editor.selected];
            if (editor.tapping) { editor.tapping=false; return; }
            if (editor.browsing()) {
                MenuItems list(editor.menu,channels,editor.selected);
                editor.cursor=wrap(editor.cursor+detents,list.count);
                return;
            }
            if (editor.picker.row) {
                if (editor.picker.turn(channels,editor.selected,detents))
                    notify(Snapshot::NoticeUnlinked,2200);
                return;
            }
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
    void click(Controls *channels) {
        if (editor.picker.row==Picker::Modes) {
            editor.picker.row=Picker::Shapes;
            return;
        }
        if (editor.picker.row==Picker::Shapes) {
            focus(editor.selected);
            return;
        }
        channel = knob = -1;
        editor.click(channels);
    }
    int displayed() const { return channel<0 && pinned ? editor.selected : channel; }
    void report(Snapshot &s) const {
        s.pinned=pinned;
        s.focus=displayed();
        s.knob=channel<0 ? -1 : knob;
        s.holding=holding;
        s.holdMs=holdMs;
        s.notice=notice;
        s.editor=editor;
    }
    void edit(int i, int j) {
        if (editor.selected!=i) pinned=false;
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
                if (!editor.inMenu() || (editor.quickMs && !editor.picker.row)) edit(i,j);
            }
        }
    }
    void tick(unsigned ms=1) {
        editor.tick(ms);
        if (remaining && ms >= remaining) { remaining=0; channel=-1; }
        else if (remaining) remaining-=ms;
        if (noticeMs && ms >= noticeMs) { noticeMs=0; notice=Snapshot::NoNotice; }
        else if (noticeMs) noticeMs-=ms;
    }
};
struct Press {
    unsigned stable = 0, held = 0;
    bool choosing=false, switchedMenu=false;
    bool down = false, routed = false, chord = false, repeat = false, consumed = false;
    float start[3] = {};
    int moved = 0;
    void poll(int i, Controls &c, bool active, Monitor &m) {  // 1 kHz
        if (down == active) stable = 0;
        else if (++stable == 15) {
            stable = 0;
            down = active;
            if (down) {
                for (int j=0; j<3; ++j) start[j] = c.pot[j];
                repeat = m.pinned && m.editor.selected==i && m.editor.field<0;
                choosing = routed = chord = consumed = false;
                held = 0;
                // Compare channels on the same page. Keep only positions
                // common to every mode (delay is specific to CV Hold).
                auto &e=m.editor;
                switchedMenu=e.browsing() && e.selected!=i;
                if (switchedMenu) {
                    e.selected=i;
                    if (e.cursor>=(e.menu==ChannelMenu ? 2 : QDelay-QEnable)) e.cursor=0;
                } else if (!e.browsing() && (e.selected!=i || !e.picker.row)) m.edit(i,-1);
            } else if (choosing && m.editor.selected==i) {
                if (m.holding==i) { m.holding=-1; m.holdMs=0; }
                m.edit(i,c.hasShapes() ? -2 : -1);
            } else {
                if (m.holding==i) { m.holding=-1; m.holdMs=0; }
                if (!routed && !chord && !consumed && m.editor.selected==i) {
                    auto &p=m.editor.picker;
                    if (held>=500) m.pitch(i,QEnable);
                    else if (p.row) {
                        p.row=p.row==Picker::Modes ? Picker::Shapes : Picker::Modes;
                    } else if (repeat) m.browse(i);
                    else if (!switchedMenu) m.focus(i);
                }
            }
        }
        if (down && !chord && !consumed) {
            if (held < 500) ++held;
            if (m.editor.picker.row) return;
            if (choosing) {
                if (m.holding==i) { m.holding=-1; m.holdMs=0; }
                m.edit(i,Snapshot::LiveShape);
                return;
            }
            if (!routed) {
                if (!m.editor.browsing()) {
                    m.edit(i,-1);
                    m.holding=i;
                    m.holdMs=held;
                }
                for (int j=0; j<3; ++j) {
                    if (__builtin_fabsf(start[j]-c.pot[j]) > .05f) {
                        if (c.mode==Processor) c.input=i;
                        else { c.source=i; c.target=Target(j); }
                        moved=j;
                        routed = true;
                        if (m.holding==i) { m.holding=-1; m.holdMs=0; }
                        m.notify(Snapshot::NoticeRouted,1800);
                        break;
                    }
                }
            }
            if (routed) m.edit(i,moved);
        } else if (m.holding==i) {
            m.holding=-1;
            m.holdMs=0;
        }
    }
};

// Hold a channel and turn EDIT to change its variation live.
inline void turnEncoder(Press *keys, Controls *c, Monitor &m, int steps) {
    if (!steps) return;
    int i=m.editor.selected;
    auto &key=keys[i];
    if (key.down && !key.chord && !key.routed && !key.consumed && !m.editor.picker.row) {
        key.choosing=true;
        if (m.holding==i) { m.holding=-1; m.holdMs=0; }
        Picker::setShape(c[i],Picker::currentShape(c[i])+steps);
        m.edit(i,Snapshot::LiveShape);
    } else {
        if (key.down && m.editor.picker.row) key.consumed=true;
        m.rotate(c,steps);
    }
}

// Remember the held key on EDIT down. A player can release either finger
// first. A route, link or shape gesture must not also mute the channel.
inline int muteKey(Press *keys, const Monitor &m) {
    int i=m.editor.selected;
    if (!keys[i].down || keys[i].chord || keys[i].routed || keys[i].choosing) return -1;
    for (int j=0;j<4;j++) if (i!=j && keys[j].down) return -1;
    keys[i].consumed=true;
    return i;
}

inline void pushEncoder(int mute, Controls *c, Monitor &m, unsigned &taps) {
    auto &e=m.editor;
    int i=e.selected;
    if (mute>=0) {
        c[mute].muted=!c[mute].muted;
        m.home();
        e.select(mute);
    } else if (e.tapping) {
        taps|=1u<<i;
    } else if (e.menu!=NoMenu) {
        if (e.browsing()) m.chooseItem(c,e.cursor);
        else e.field=-1;  // Return to the same tile, not the next parameter.
    } else if (!e.picker.row && (e.field<0 || e.quickMs)) {
        m.openMenu();
    } else m.click(c);
}

inline void updateLinks(Press *keys, Controls *c, Monitor &m) {
    for (int i=1; i<4; ++i) {
        auto &a = keys[i-1], &b = keys[i];
        if (!canLink(c,i)) c[i].link = Jack;
        else if (a.down && b.down && !a.chord && !b.chord && !a.routed && !b.routed && !a.choosing && !b.choosing && !a.consumed && !b.consumed) {
            a.chord = b.chord = true;
            if (m.holding==i-1 || m.holding==i) { m.holding=-1; m.holdMs=0; }
            c[i].link = Link((c[i].link+1)%3);
            m.edit(i,-1);
            m.notify(Snapshot::NoticeLinked,1800);
        }
    }
}
}
