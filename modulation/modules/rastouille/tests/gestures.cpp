#include <cassert>
#include <cstdio>
#include "instrument.h"
using namespace performance;

// Send real active-low key words through both hardware and UI debounce.
struct Rig {
    s7::Patch patch;
    Instrument s;
    void scan(int ms, unsigned mask=0, bool push=false) {
        while (ms--) {
            patch.in.scanWord(~(mask<<12));
            s.controls(patch.in,push);
        }
    }
    Rig() { scan(60); }
    void tap(int i) { scan(70,1u<<i); scan(65); }
    void click() { scan(60,0,true); scan(40); }
    void turn(int n) { turnEncoder(s.keys,s.block.controls,s.monitor,n); }
    void hold(int i) { scan(600,1u<<i); scan(65); }
    void mute(int i, bool liftKeyFirst) {
        const unsigned mask=1u<<i;
        scan(650,mask);
        scan(65,mask,true);
        if (liftKeyFirst) scan(55,0,true);
        else scan(55,mask);
        scan(60);
    }
};
static Screen lcd;
static void checkMode(int i, Mode mode) {
    Rig r;
    auto &s=r.s;
    auto &c=s.block.controls[i];
    auto &e=s.monitor.editor;
    auto &p=e.picker;
    s.arm.armed=true;
    c.pot[Level]=1;
    c.mode=mode;
    c.pitch.scale=Minor;
    c.pitch.root=7;
    r.hold(i);
    assert(e.field==QEnable && e.selected==i);
    r.turn(-1);
    assert(!c.pitch.scale);
    r.turn(1);
    assert(c.pitch.scale==Minor && c.pitch.root==7);
    r.click();
    assert(e.field==QScale);
    r.scan(1000,0,true);
    r.scan(50);
    assert(e.field==-1 && s.arm.armed);
    c.pitch.scale=Bypass;
    r.tap(i);
    assert(!p.row && e.selected==i);
    r.scan(1900); // No timed double-click window.
    r.tap(i);
    assert(p.row==Picker::Modes && p.mode==mode);
    r.turn(1);
    assert(p.mode==Mode((mode+1)%ModeCount) && c.mode==mode);
    r.scan(6100);
    assert(!p.row && c.mode==mode);
    r.tap(i); r.tap(i);
    r.tap(i);
    assert(p.row==Picker::Shapes);
    const int initial=p.shape;
    for (int n=0;n<p.options();n++) {
        r.turn(1);
        s.monitor.report(s.block);
        lcd.draw(s.block);
    }
    assert(p.shape==initial);
    r.turn(1);
    const int choice=p.shape;
    r.tap(i);
    assert(p.row==Picker::Modes && p.shape==choice);
    r.click();
    assert(!p.row && c.mode==mode);
    assert(choice==(mode==Random ? c.loop : mode==Processor ? int(c.hold) : c.model()));
    r.scan(100,1u<<i);
    r.turn(-1);
    r.scan(550,1u<<i);
    assert(s.monitor.knob==Snapshot::LiveShape);
    assert(initial==(mode==Random ? c.loop : mode==Processor ? int(c.hold) : c.model()));
    s.monitor.report(s.block);
    lcd.draw(s.block);
    r.scan(65);
    assert(e.field==-1 && !p.row && !c.muted);
    s.eor[i]=s.lights[i]=10;
    r.mute(i,true);
    assert(c.muted && !s.taps && !p.row && e.field==-1 && !s.eor[i] && !s.lights[i]);
    assert(s.arm.armed && !s.block.controls[(i+1)%4].muted);
    s.pulse=1u<<i;
    for (int n=0;n<1500;n++) {
        s.lane(i);
        assert(s.output(i)==32768 && !s.previous[i] && !s.eor[i] && !s.lights[i]);
        s.pulse=0;
    }
    r.mute(i,false);
    assert(!c.muted && !s.taps && !p.row && e.field==-1 && s.arm.armed);
    r.scan(900,0,true);
    r.scan(45);
    assert(!s.arm.armed);
}
int main() {
    for (int i=0;i<4;i++) for (int m=0;m<ModeCount;m++) checkMode(i,Mode(m));
    Rig r;
    auto &s=r.s;
    auto &c=s.block.controls[0];
    c.pot[Level]=1;
    s.arm.armed=true;
    r.tap(0); r.tap(0); r.turn(Envelope); r.tap(0); r.turn(Bounce);
    assert(c.mode==Wave && c.ad.index==Plain);
    r.click();
    assert(c.mode==Envelope && c.model()==Bounce);
    r.tap(0); r.tap(0); r.turn(-1); r.click();
    assert(c.mode==Wave && c.model()==Basic && c.ad.index==Bounce);
    r.tap(0); r.tap(0); r.turn(1);
    r.scan(1100,0,true); r.scan(50);
    assert(!s.monitor.editor.picker.row && s.arm.armed && c.mode==Wave);
    // Mute does not pause or reset a lane.
    Voice reference(123);
    r.mute(0,false);
    for (int n=0;n<631;n++) { s.lane(0); reference.tick(c,false,false); }
    r.mute(0,true);
    s.lane(0);
    assert(s.previous[0]!=0 && s.previous[0]==reference.tick(c,false,false));
    puts("PASS all keys and modes, picker, timeout, Q recall, both mute releases, DAC, EOR, phase, global hold guard");
}
