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
static void checkMenu(int i, Mode mode) {
    Rig r;
    auto &s=r.s;
    auto &e=s.monitor.editor;
    auto &c=s.block.controls[i];
    auto &q=c.pitch;
    s.arm.armed=true;
    c.mode=mode;
    if (i) s.block.controls[i-1].mode=Envelope; // include LINK/START where available
    c.hold=mode==Processor;
    q.scale=Minor;
    q.root=7;
    r.tap(i);
    r.click();
    assert(e.browsing() && e.menu==ChannelMenu && !e.cursor);
    MenuItems items(e.menu,s.block.controls,i);
    assert(items.count<=8 && items.item[0]==PickMode && items.item[1]==PickQuantizer);
    for (int k=0;k<items.count;k++) {
        assert(e.cursor==k);
        s.monitor.report(s.block);
        lcd.draw(s.block);
        r.turn(1);
    }
    assert(!e.cursor && c.mode==mode && q.scale==Minor && !c.muted);
    r.turn(1); r.click();
    assert(e.menu==QuantizerMenu && !e.cursor && q.scale==Minor);
    int other=(i+1)%4;
    r.tap(other);
    assert(e.selected==other && e.menu==QuantizerMenu && !e.cursor);
    r.tap(i);
    assert(e.selected==i && e.menu==QuantizerMenu && !e.cursor);
    r.click();
    assert(!q.scale && q.savedScale==Minor && e.browsing());
    if (mode==Processor) {
        r.turn(-2); r.click();
        assert(e.field==QDelay);
        r.turn(1); r.click();
        assert(q.delayMs==2 && e.browsing());
        r.tap(other);
        assert(e.selected==other && !e.cursor); // no delay on the other channel
        r.tap(i);
    }
#ifdef RASTOUILLE_ENV10
    if (mode==Wave || mode==Random) {
        r.turn(-1); r.click();
        MenuItems wide(e.menu,s.block.controls,i);
        assert(wide.count==8 && wide.item[7]==OutputRange);
        r.turn(-2); r.click();
        assert(e.field==OutputRange);
        r.turn(1); r.click();
        assert(c.wideModulation() && e.cursor==7);
        r.turn(2); r.click();
        assert(e.menu==QuantizerMenu && !e.cursor);
    }
#endif
    r.turn(1); r.click(); r.turn(-1);
    assert(e.field==QScale && !q.scale && q.savedScale==Major);
    s.monitor.report(s.block);
    lcd.draw(s.block);
    r.click();
    assert(e.browsing() && e.cursor==1);
    r.turn(1); r.click(); r.turn(1); r.click();
    assert(!q.scale && q.root==8 && e.cursor==2);
    r.turn(-2); r.click();
    assert(q.scale==Major && q.root==8 && e.browsing() && !c.wideModulation());
    MenuItems pitch(e.menu,s.block.controls,i);
    assert(pitch.count==(mode==Processor ? 8 : 7));
    r.turn(-1); r.click();
    assert(e.menu==ChannelMenu && e.cursor==1);
    r.tap(other); r.tap(i);
    assert(e.selected==i && e.menu==ChannelMenu && e.cursor==1);
    r.turn(1); r.click();
    assert(e.field==Performance);
    r.click();
    assert(e.browsing() && e.cursor==2);
    r.turn(-2); r.click();
    assert(e.picker.row==Picker::Modes && c.mode==mode);
    r.click();
    assert(e.picker.row==Picker::Shapes);
    r.click(); r.click();
    assert(e.menu==ChannelMenu);
    r.scan(1000,0,true); r.scan(50);
    assert(!e.inMenu() && s.arm.armed && !c.muted);
}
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
    r.click();
    assert(c.pitch.scale==Minor && c.pitch.root==7 && e.field==QScale);
    r.scan(1000,0,true);
    r.scan(50);
    assert(e.field==-1 && s.arm.armed);
    c.pitch.scale=Bypass;
    r.tap(i);
    assert(!p.row && e.selected==i && s.monitor.pinned);
    r.scan(1900); // No timed double-click window.
    r.tap(i);
    assert(p.row==Picker::Modes && c.mode==mode);
    r.turn(1);
    assert(c.mode==Mode((mode+1)%ModeCount));
    r.scan(10000); // No auto-cancel in the picker.
    assert(p.row==Picker::Modes && c.mode==Mode((mode+1)%ModeCount));
    r.turn(-1);
    assert(c.mode==mode);
    r.click();
    assert(p.row==Picker::Shapes);
    const int initial=Picker::currentShape(c);
    for (int n=0;n<Picker::options(mode);n++) {
        r.turn(1);
        s.monitor.report(s.block);
        lcd.draw(s.block);
    }
    assert(Picker::currentShape(c)==initial);
    r.turn(1);
    const int choice=Picker::currentShape(c);
    r.tap(i);
    assert(p.row==Picker::Modes && Picker::currentShape(c)==choice);
    r.click();
    assert(p.row==Picker::Shapes);
    r.click();
    assert(!p.row && c.mode==mode && s.monitor.pinned);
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
    for (int i=0;i<4;i++) for (int m=0;m<ModeCount;m++) {
        checkMenu(i,Mode(m));
        checkMode(i,Mode(m));
    }
    Rig r;
    auto &s=r.s;
    auto &c=s.block.controls[0];
    c.pot[Level]=1;
    s.arm.armed=true;
    r.tap(0); r.tap(0); r.turn(Envelope);
    assert(c.mode==Envelope && c.ad.index==Plain);
    r.click(); // Step Mode -> Shape with one hand.
    assert(s.monitor.editor.picker.row==Picker::Shapes);
    r.turn(Bounce);
    assert(c.mode==Envelope && c.model()==Bounce);
    r.click(); // Push again -> Done (pinned channel view).
    assert(!s.monitor.editor.picker.row && s.monitor.pinned);
    r.scan(10000);
    s.monitor.report(s.block);
    assert(s.block.pinned && s.block.focus==0);
    r.tap(0); r.turn(-1);
    assert(c.mode==Wave && c.model()==Basic && c.ad.index==Bounce);
    r.click(); r.click();
    assert(!s.monitor.editor.picker.row && s.monitor.pinned);
    r.scan(1100,0,true); r.scan(50);
    assert(!s.monitor.pinned && s.arm.armed);
    r.tap(0); r.tap(0); r.turn(1);
    assert(c.mode==Envelope);
    r.scan(1100,0,true); r.scan(50);
    assert(!s.monitor.editor.picker.row && s.arm.armed && c.mode==Envelope);
    // Hold-for-Q shows ready progress at 500 ms before release.
    r.scan(560,1u);
    s.monitor.report(s.block);
    assert(s.block.holding==0 && s.block.holdMs==500);
    lcd.draw(s.block);
    r.scan(65);
    assert(s.monitor.editor.field==QEnable);
    r.scan(600,0,true); r.scan(50);
    // Mute does not pause or reset a lane.
    c.mode=Wave;
    Voice reference(123);
    r.mute(0,false);
    for (int n=0;n<631;n++) { s.lane(0); reference.tick(c,false,false); }
    r.mute(0,true);
    s.lane(0);
    assert(s.previous[0]!=0 && s.previous[0]==reference.tick(c,false,false));
    puts("PASS all keys and modes, menus, channel switching, immediate picker, no timeout, Q recall, hold feedback, both mute releases, DAC, EOR, phase, global hold guard");
}
