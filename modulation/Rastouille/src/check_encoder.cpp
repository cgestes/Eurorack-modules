#include <cassert>
#include <cstdio>
#include "monitor.h"
using namespace rastouille;
static Screen screen;

int main() {
    // At every detent A is stable. A chattering B must never create a step.
    Quadrature rotary;
    auto read = [&](int pins, int ticks=40) {
        int steps=0;
        while (ticks--) steps+=rotary.read(pins);
        return steps;
    };
    assert(!read(3) && !read(1) && !read(3));
    assert(!read(2,7) && !read(3,10) && read(2)==1);
    assert(!read(0) && !read(2) && !read(0) && read(1)==1);
    assert(read(0)==-1 && !read(2) && read(3)==-1);
    assert(!read(0) && !read(3));  // missed transitions
    EncoderSwitch click;
    int shortCount=0, homeCount=0;
    auto hold = [&](bool low, int ms) {
        while (ms--) {
            auto event=click.poll(low);
            shortCount+=(event==EncoderSwitch::Click);
            homeCount+=(event==EncoderSwitch::Home);
        }
    };
    hold(true,8); hold(false,18);
    assert(!shortCount && !homeCount);
    hold(true,65); hold(false,20);
    assert(shortCount==1 && !homeCount);
    hold(true,1200); hold(false,20);
    assert(shortCount==1 && homeCount==1);

    Monitor m;
    Snapshot s;
    auto &c=s.controls;
    for (int i=0; i<4; ++i) {
        c[i]={{.5f,.5f,1},0,Wave,Rate};
        m.poll(i,c[i],true);
        s.division[i]=-1;
    }
    auto &e=m.editor;
    m.rotate(c,-1);
    assert(c[0].phaseDegrees==355 && e.field==Performance);
    m.rotate(c,19);
    assert(c[0].phaseDegrees==90 && c[1].phaseDegrees==0);
    Voice lfo(17);
    c[0].pot[Shape]=0;
    assert(lfo.tick(c[0],true)==-2.5f);
    m.tick(1599); assert(e.field==Performance);
    m.tick(); assert(e.field==-1);

    m.edit(1,-1);
    m.click(c);
    m.tick(2400);
    c[3].pot[Level]=.25f;
    m.poll(3,c[3]);
    assert(e.selected==1 && e.field==Performance && m.channel==-1);
    m.click(c); assert(e.field==Variation);
    m.rotate(c,-1); assert(c[1].model()==Drift && c[0].model()==Basic);
    m.rotate(c,1); assert(c[1].model()==Basic);
    m.click(c); m.rotate(c,-1);
    assert(e.field==Source && c[1].source==0);
    m.click(c); m.rotate(c,-1); assert(c[1].target==Level);
    m.rotate(c,1); assert(c[1].target==Rate);
    m.click(c); m.rotate(c,-43); assert(c[1].amount==-100);
    float jack[]={5,0,0,0};
    routeInputs(c,jack,jack);
    assert(effective(c[0]).rate==1 && effective(c[1]).rate==0);
    m.rotate(c,20);
    assert(effective(c[1]).rate==.5f);
    m.click(c); assert(e.field==Chain && !c[1].resetOnly);
    m.click(c); assert(e.field==-1);
    c[0].mode=c[1].mode=Envelope;
    m.rotate(c,25); assert(c[1].curve==100 && !c[0].curve);
    c[1].curve=0;
    Voice line(12), bend(12);
    for (int n=0; n<2100; ++n) {
        c[1].curve=0;
        float a=line.tick(c[1],!n);
        c[1].curve=100;
        float b=bend.tick(c[1],!n);
        assert(a>=b && line.event==bend.event);
        if (n==500) assert(fabsf(b-1.25f)<.001f);
    }
    for (int f=Variation; f<=Chain; ++f) m.click(c);
    assert(e.field==Chain);
    m.rotate(c,-1); assert(c[1].link==EndFall);
    m.click(c); assert(e.field==-1);
    c[2].mode=Random;
    m.edit(2,-1);
    m.rotate(c,17); assert(c[2].loop==16);
    m.rotate(c,-12); assert(c[2].loop==4);
    Voice random(48);
    for (int length=1; length<=16; ++length) {
        float prev[16];
        for (int j=0; j<length; ++j) { random.draw(); prev[j]=random.next; }
        for (int j=0; j<4*length; ++j) {
            random.draw(length);
            assert(random.next==prev[j%length]);
        }
    }
    // Draw every editor field with signed depths, every source and both clock states.
    int renders=0;
    for (int i=0; i<4; ++i) for (int n=0; n<=120; ++n) {
        m.edit(i,-1);
        auto &a=c[i];
        a.mode=Mode(n%ModeCount);
        if (i) c[i-1].mode=Envelope;
        a.source=n%4; a.cv=n%2 ? -5.5f : 5.5f;
        a.amount=a.curve=(n%41)*5-100;
        a.loop=n%17; a.phaseDegrees=5*(n%72);
        a.target=Target(n%3); a.link=canLink(c,i) ? Link((n/3)%3) : Jack;
        a.pot[0]=n/120.f;
        s.division[i]=n%2 ? n%(a.mode==Ping ? pingSlots : 7) : -1;
        for (int f=Performance; f<=lastField(c,i); ++f) {
            if (f==Variation && !a.hasShapes()) continue;
            m.click(c); m.report(s); screen.draw(s);
            assert(e.field==f);
            int row=fieldRow(a,f);
            int y=a.hasShapes() ? 35+22*row : 39+25*row;
            assert(screen.pixels[y*width+14]==colors[a.mode]);
            // The hint below unlinked AD and PING must stay clear of DEPTH.
            if (isEnvelope(a.mode) && f==Depth && !canLink(c,i))
                for (int x=14; x<306; ++x)
                    assert(screen.pixels[146*width+x]==ink);
            ++renders;
        }
    }
    printf("PASS · rotary, hold, focus, depth, phase, curve, loops, links, %d editor renders\n",renders);
}
