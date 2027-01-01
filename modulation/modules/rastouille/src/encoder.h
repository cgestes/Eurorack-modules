#pragma once
#include "voice.h"

namespace rastouille {

// ALPS EC11E15244B2, 15 quadrature cycles and 30 detents per turn.
// A is stable at detents, B may switch there. Latch B on each A edge
// for direction, then require a stable A level for 3 ms at 8 kHz.
// A = GP12 bit 0, B = GP13 bit 1. Both contacts pull low when on.
struct Quadrature {
    int previous = -1, settled = 0, pending = 0;
    unsigned stable = 0;
    int read(unsigned pins) {
        int ab = pins & 3u;
        int a = ab & 1;
        if (previous < 0 || (previous ^ ab) == 3) {
            settled = a;
            pending = 0;
        } else if ((previous ^ ab) & 1) {
            pending = a == settled ? 0 : (a != (ab >> 1) ? 1 : -1);
            stable = 0;
        }
        previous = ab;
        if (!pending || ++stable < sampleRate * 3 / 1000) return 0;
        settled = a;
        int result = pending;
        pending = 0;
        return result;
    }
};

enum Field { Performance, Variation, Source, Destination, Depth, Chain,
#ifdef RASTOUILLE_ENV10
             OutputRange,
#endif
             QEnable, QScale, QRoot, QOctave, QDegree, QHysteresis, QDelay };
inline int fieldRow(const Controls &c, int field) {
    return field - (field>Variation && !c.hasShapes());
}
inline bool hasInputSetting(const Controls *c, int i) {
    return c[i].mode==Random || c[i].mode==Wave || canLink(c,i);
}
inline int bound(int x, int lo, int hi) { return x < lo ? lo : x > hi ? hi : x; }
inline int wrap(int x, int total) { return (x%total+total)%total; }

inline int lastField(const Controls *c, int i) {
#ifdef RASTOUILLE_ENV10
    if (c[i].canWiden()) return OutputRange;
#endif
    if (c[i].mode==Processor) return Destination; // Offset, input, capture
    return hasInputSetting(c,i) ? Chain : Depth;
}

// Mode and shape selection apply immediately while browsing, with no auto-cancel.
struct Picker {
    enum Row { Closed, Modes, Shapes };
    Row row = Closed;
    static int options(Mode m) { return m==Random ? 17 : m==Processor ? 2 : shapeCount; }
    static const char *rowName(Mode m) { return m==Random ? "LOOP" : m==Processor ? "CAPTURE" : "SHAPE"; }
    static int currentShape(const Controls &c) {
        return c.mode==Random ? c.loop : c.mode==Processor ? int(c.hold) : c.model();
    }
    static bool setMode(Controls *channels, int i, Mode next) {
        auto &c=channels[i];
        if (next==c.mode) return false;
        c.mode=next;
#ifdef RASTOUILLE_ENV10
        c.wide=false;
#endif
        bool unlinked=false;
        for (int j=0;j<4;j++) if (channels[j].link!=Jack && !canLink(channels,j)) {
            channels[j].link=Jack;
            unlinked=true;
        }
        return unlinked;
    }
    static void setShape(Controls &c, int next) {
        next=wrap(next,options(c.mode));
        if (c.mode==Random) c.loop=next;
        else if (c.mode==Processor) c.hold=bool(next);
        else c.bank().index=next;
    }
    bool turn(Controls *channels, int i, int steps) const {
        if (row==Shapes) { setShape(channels[i],currentShape(channels[i])+steps); return false; }
        return setMode(channels,i,Mode(wrap(channels[i].mode+steps,ModeCount)));
    }
};

// A single list drives the physical cursor, the LCD and the touch targets.
// The first two positions are identical across modes and voltage profiles.
enum Menu { NoMenu, ChannelMenu, QuantizerMenu };
enum Command { PickMode=-2, PickQuantizer=-3, TapTempo=-4, Back=-5 };
struct MenuItems {
    int item[8]{}, count=0;
    MenuItems(Menu menu,const Controls *c,int i) {
        if (menu==QuantizerMenu) {
            const int last=c[i].mode==Processor && c[i].hold ? QDelay : QHysteresis;
            for (int f=QEnable;f<=last;f++) item[count++]=f;
        } else if (menu==ChannelMenu) {
            item[count++]=PickMode;
            item[count++]=PickQuantizer;
            for (int f=Performance;f<=lastField(c,i);f++)
                if (f!=Variation) item[count++]=f; // Already on the mode picker.
            if (c[i].mode==Ping) item[count++]=TapTempo;
        }
        if (menu!=NoMenu && count<8) item[count++]=Back;
    }
};

struct Editor {
    int selected = 0;
    int field = -1;
    unsigned quickMs = 0;

    Picker picker{};
    Menu menu=NoMenu;
    int cursor=0;
    bool browsing() const { return menu!=NoMenu && field<0 && !tapping; }
    bool inMenu() const { return menu!=NoMenu || field>=0 || picker.row || tapping; }
    void open(Menu page,int index=0) {
        home();
        menu=page;
        cursor=index;
    }
    bool tapping = false;
    void home() { field=-1; quickMs=0; picker.row=Picker::Closed; tapping=false; menu=NoMenu; cursor=0; }
    void tick(unsigned ms=1) {
        if (quickMs && ms >= quickMs) home();
        else if (quickMs) quickMs -= ms;
    }
    void select(int i) {
        selected = i;
        home();
    }
    void click(Controls *c) {
        quickMs = 0;
        if (field>=QEnable) {
            if (field==QEnable && !c[selected].pitch.scale) {
                c[selected].pitch.setScale(c[selected].pitch.savedScale);
                field=QScale;
                return;
            }
            if (!c[selected].pitch.scale || ++field>(c[selected].mode==Processor && c[selected].hold ? QDelay : QHysteresis)) home();
            return;
        }
        ++field;
        if (field==Variation && !c[selected].hasShapes()) ++field;
        if (field > lastField(c,selected)) home();
    }
    void turn(Controls *channels, int steps) {
        if (!steps) return;
        auto &c = channels[selected];
        if (field < 0 || quickMs) {
            field = Performance;
            quickMs = 1600;
        }
        if (field>=QEnable) {
            auto &q=c.pitch;
            switch(field) {
            case QEnable:
                if (steps<0) q.setScale(Bypass);
                else if (!q.scale) q.setScale(q.savedScale);
                break;
            case QScale:
                // The menu has an explicit bypass. Prepare a scale while off
                // without retuning the patch or accidentally enabling it.
                if (menu==QuantizerMenu) {
                    int &scale=q.scale ? q.scale : q.savedScale;
                    scale=1+wrap(scale-1+steps,ScaleCount-1);
                } else q.setScale(wrap(q.scale+steps,ScaleCount));
                break;
            case QRoot: q.root=wrap(q.root+steps,12); break;
            case QOctave: q.octave=bound(q.octave+steps,-4,4); break;
            case QDegree: q.degree=bound(q.degree+steps,-12,12); break;
            case QHysteresis: q.hysteresis=bound(q.hysteresis+steps,0,25); break;
            case QDelay: q.delayMs=bound(q.delayMs+steps,0,5); break;
            }
            return;
        }
        if (c.mode==Processor) {
            if (field==Performance) c.offset=bound(c.offset+steps,-50,50);
            if (field==Source) {
                // Four jacks and three other channel outputs, skip own output.
                int skip=4+selected, src=sourceFor(selected,c);
                int pos=wrap(src-(src>skip)+steps,7);
                c.input=pos+(pos>=skip);
            }
            if (field==Destination) c.hold=wrap(int(c.hold)+steps,2);
            return;
        }
        switch (field) {
        case Performance:
            if (c.mode == Wave) c.phaseDegrees = wrap(c.phaseDegrees+5*steps,360);
            if (isEnvelope(c.mode)) c.curve = bound(c.curve+5*steps,-100,100);
            if (c.mode == Random) c.loop = bound(c.loop+steps,0,16);
            break;
        case Variation:
            if (c.hasShapes()) c.bank().index=wrap(c.model()+steps,shapeCount);
            break;
        case Source: c.source = wrap(sourceFor(selected,c)+steps,4); break;
        case Destination: c.target = Target(wrap(c.target+steps,3)); break;
        case Depth: c.amount = bound(c.amount+5*steps,-100,100); break;
#ifdef RASTOUILLE_ENV10
        case OutputRange:
            if (c.canWiden()) c.wide = steps>0;
            break;
#endif
        case Chain:
            if (canLink(channels,selected)) c.link = Link(wrap(c.link+steps,3));
            else if (!isEnvelope(c.mode)) c.resetOnly = wrap(int(c.resetOnly)+steps,2);
            else home();
            break;
        }
    }
};

// One event per press. A held press goes home without clicking on release.
struct EncoderSwitch {
    unsigned stable = 0, held = 0;
    bool down = false;
    enum Action { None, Click, Home };
    Action poll(bool active) {  // 1 kHz
        if (active == down) stable = 0;
        else if (++stable == 15) {
            stable = 0;
            down = active;
            if (down) held = 0;
            else if (held < 550) return Click;
        }
        if (down && held < 550 && ++held == 550) return Home;
        return None;
    }
};
}
