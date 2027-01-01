#include "monitor.h"
using namespace rastouille;
static Voice voices[] = {Voice(123), Voice(794), Voice(1465), Voice(2136)};
static Screen screen;
static Snapshot block;
static auto &control = block.controls;
static Monitor monitor;
static Press buttons[4];
static int mute=-1;
static float inputs[4], lastOut[4];
static unsigned samples, taps, events[4];

static Expander x;
static void routeAll() {
    routeInputs(control,inputs,lastOut,&x);
}
extern "C" {
void expansion(int enabled,int plugs,float cv5,float cv6) {
    x.enabled=enabled;
    x.plugs=unsigned(plugs)&3u;
    x.volts[0]=cv5;
    x.volts[1]=cv6;
    routeAll();
}
void setMod(int i,float knob,int source) {
    if (i<0 || i>=4) return;
    x.gain[i]=clip(knob)*2-1;
    x.source[i]=source;
    routeAll();
}
// Focus loss cancels a held shortcut without treating it as a tap.
void cancelKeys() {
    mute=-1;
    for (auto &b : buttons) b = Press{};
}
void init() {
    x = Expander{};
    taps = 0;
    for(auto &e:events)e=0;
    for (auto &v:lastOut) v=0;
    unsigned n = 0;
    for (auto &v : voices) v = Voice(123 + 671*(n++));
    screen.count = screen.write = samples = 0;
    for (auto &t : block.traces) t = Trace{};
    for (auto &flash : screen.flash) flash = 0;
    cancelKeys();
    monitor = Monitor{};
}
void setControl(int i, int mode, float rate, float shape, float level, float cv, int target, int link, int reset, int input, int edit) {
    control[i] = {{rate,shape,level},0,Mode(mode),Target(target),Link(link)};
    auto &c=control[i];
    if (c.mode==Processor) { c.hold=reset; c.input=input; c.offset=edit; }
    else {
        c.resetOnly=reset;
        if (c.mode==Wave) c.phaseDegrees=edit;
        else if (c.mode==Random) c.loop=edit;
        else c.curve=edit;
    }
    monitor.poll(i,control[i],true);
    inputs[i] = cv;
    routeAll();
}
void pot(int i, int j, float v) {
    control[i].pot[j]=v;
    monitor.poll(i,control[i]);
}
void patch(int i, float cv, int start) {
    inputs[i]=cv;
    if (isEnvelope(control[i].mode)) control[i].link=Link(start);
    else if (control[i].mode==Processor) control[i].hold=bool(start);
    else control[i].resetOnly=bool(start);
    routeAll();
}
void elapsed(unsigned ms, unsigned keys) {
    // Use the physical debounce and chord logic for mouse, touch and keyboard.
    for (unsigned t=0; t<ms; ++t) {
        monitor.tick();
        for (int i=0; i<4; ++i) {
            buttons[i].poll(i,control[i],keys & (1u<<i),monitor);
        }
        updateLinks(buttons,control,monitor);
    }
    routeAll();
}
void choose(int i, int model, int amount, int focus) {
    auto &c=control[i];
    if (!c.hasShapes()) return;
    c.bank().index=wrap(model,shapeCount);
    if (amount>=0) c.bank().amount[c.model()]=bound(amount,0,100);
    if (focus) monitor.edit(i,-2);
}
void pitchControl(int i,int command,int value) {
    if (i<0 || i>=4) return;
    auto &c=control[i];
    auto &q=c.pitch;
    switch(command) {
        case 0: q.setScale(wrap(value,ScaleCount)); break;
        case 1: q.root=wrap(value,12); break;
        case 2: q.octave=bound(value,-4,4); break;
        case 3: q.degree=bound(value,-12,12); break;
        case 4: q.hysteresis=bound(value,0,25); break;
        case 5: q.delayMs=bound(value,0,5); break;
        case 6: q.toggle(value); break;
        case 7: monitor.pitch(i); return;
        case 8: monitor.home(); monitor.editor.select(i); return;
        case 9: // External Rackapp mode change. The next key still selects.
        case 12: // Direct choice in the player's mode selector.
            c.mode=Mode(wrap(value,ModeCount));
            for(int j=0;j<4;++j) if(!canLink(control,j))control[j].link=Jack;
            routeAll();
            monitor.home();
            if (command==12) monitor.focus(i);
            else monitor.edit(i,-1);
            return;
        case 13: q.setScale(q.scale ? Bypass : q.savedScale); break;
        case 10:
            if(value>=0 && value<8 && value!=i+4)c.input=value;
            routeAll();
            break;
        case 11:
            for(auto &dst:control){
                dst.pitch.setScale(q.scale);dst.pitch.custom=q.custom;dst.pitch.root=q.root;
            }
            break;
    }
    monitor.edit(i,-1);
}
void routePage(int i) {
    monitor.home();
    monitor.editor.select(i);
    monitor.editor.field = Source;
}
void encode(int steps, int action) {
    if (action==1) {
        pushEncoder(mute>=0 ? mute : muteKey(buttons,monitor),control,monitor,taps);
        mute=-1;
    }
    else if (action==6) mute=muteKey(buttons,monitor);
    else if (action==7) {
        if (mute>=0) buttons[mute].consumed=false;
        mute=-1;
    }
    else if (action==2) monitor.home();
    else if (action==8) monitor.openMenu();
    else if (action==9) monitor.chooseItem(control,steps);
    else if (action==10) {
        auto &e=monitor.editor;
        if (e.menu==QuantizerMenu) e.open(ChannelMenu,1);
        else monitor.home();
    }
    else if (action==3) monitor.browse(monitor.editor.selected);
    else if (action==4 || action==5) {
        // A tap on the LCD switches the live mode or variation immediately.
        auto &p=monitor.editor.picker;
        if (!p.row) return;
        int i=monitor.editor.selected;
        if (action==4) {
            if (Picker::setMode(control,i,Mode(wrap(steps,ModeCount))))
                monitor.notify(Snapshot::NoticeUnlinked,2200);
            p.row=Picker::Modes;
        } else {
            Picker::setShape(control[i],steps);
            p.row=Picker::Shapes;
        }
    }
    else turnEncoder(buttons,control,monitor,steps);
    routeAll();
}
int state(int i, int key) {
    const auto &c=control[i];
    switch (key) {
        case 0: return monitor.editor.selected;
        case 1: return fieldRow(control[monitor.editor.selected],monitor.editor.field);
        case 2: return monitor.displayed();
        case 3: return c.mode;
        case 4: return c.link;
        case 5: return sourceFor(i,c);
        case 6: return c.target;
        case 7: return c.amount;
        case 8: return c.mode==Processor ? c.offset : c.mode==Wave ? c.phaseDegrees : c.mode==Random ? c.loop : c.curve;
        case 9: return c.mode==Processor ? c.hold : c.resetOnly;
        case 10: return voices[i].ping.duration();
        case 11: return int(10000*voices[i].contour.firstPeak(effective(c).shape,c.bank())+.5f);
        case 12: return int(1000*effective(c).level);
        case 13: return c.model();
        case 14: return c.bank().value();
        case 15: return c.pitch.scale;
        case 16: return c.pitch.root;
        case 17: return c.pitch.octave;
        case 18: return c.pitch.degree;
        case 19: return c.pitch.hysteresis;
        case 20: return c.pitch.delayMs;
        case 21: return c.pitch.mask();
        case 22: return voices[i].quant.note;
        case 23: return int(voices[i].quant.input*10000);
        case 24: return events[i];
        case 25: return monitor.editor.field>=QScale ? monitor.editor.field-QScale : -1;
        case 26: return !c.muted && voices[i].quant.gate>0;
        case 27: return int(lastOut[i]*10000);
        case 28: return x.selected(i);
        case 29: return int(x.contribution(i)*10000);
        case 30: return monitor.editor.picker.row;
        case 31: return control[monitor.editor.selected].mode;
        case 32: return Picker::currentShape(control[monitor.editor.selected]);
        case 33: return c.muted;
        case 34: return monitor.editor.tapping;
        case 35: return monitor.editor.field==QEnable;
        case 36: return monitor.pinned;
        case 37: return monitor.editor.menu;
        case 38: return monitor.editor.browsing() ? monitor.editor.cursor : -1;
        case 39: return MenuItems(monitor.editor.menu,control,monitor.editor.selected).count;
        case 49: return c.pitch.savedScale;
        default:
            if (key>=40 && key<48) {
                const auto &e=monitor.editor;
                MenuItems list(e.menu,control,e.selected);
                if (key-40>=list.count) return 0;
                return int(uintptr_t(Screen::fieldName(control[e.selected],list.item[key-40])));
            }
            return -1;
    }
}
// Render the projected shape from the current controls without touching
// the live voice, its random sequence or its link events.
float project(int i,float p) {
    const auto &c=control[i];
    auto params=effective(c);
    return voices[i].contour.render(p,params.shape,c.curve,c.bank())*params.level;
}
float sample(int i, int pulse) {
    if (!i) routeAll();
    bool jack=pulse || (taps & (1u<<i));
    taps &= ~(1u<<i);
    bool edge = inputEdge(i,control,voices,jack);
    float value = voices[i].tick(control[i],edge,jack);
    if (control[i].muted) value=0;
    lastOut[i]=value;
    if (!control[i].muted && voices[i].quant.changed) ++events[i];
    block.traces[i].add(value,control[i].pitch.scale ? voices[i].quant.changed : edge);
    if (i == 3 && ++samples == samplesPerColumn) {
        screen.push(block);
        for (auto &t : block.traces) t = Trace{};
        samples = 0;
    }
    return value;
}
const uint16_t *render() {
    monitor.report(block);
    for (int i=0; i<4; ++i) block.timing(i,voices[i]);
    screen.draw(block);
    return screen.pixels;
}
}
