#include <initializer_list>
#include <cassert>
#include <cmath>
#include <cstdio>
#include "monitor.h"
using namespace rastouille;
static Screen screen;

// The first peak clocks the next channel once, even at zero level.
// A second follower clocks from the end of the entire contour.
static void envelope(int model, int amount, float skew, Mode mode) {
    Controls c[2]={{{.5f,skew,1},0,mode,Rate},{{.5f,.5f,1},0,Envelope,Rate}};
    c[0].bank().index=model;
    c[0].bank().amount[model]=amount;
    if (skew==0) c[0].pot[Level]=.5f;
    Voice v[]={Voice(123),Voice(456)};
    const int first=mode==Ping ? 4000 : 0, length=mode==Ping ? 4000 : 2000;
    int rises=0,falls=0,expected=0;
    for (int i=0;i<=first+length;++i) {
        float volts=v[0].tick(c[0],i==0 || (mode==Ping && i%4000==0));
        if (i==first) expected=first+int(length*v[0].contour.firstPeak(skew,c[0].bank()));
        assert(std::isfinite(volts) && volts>=0 && volts<=5);
        if (skew==0 || i<=first) assert(volts==0);
        c[1].link=EndRise;
        bool start=inputEdge(1,c,v,false);
        v[1].tick(c[1],start);
        if (start) {
            assert(i>=expected && i<=expected+1);
            ++rises;
        }
        c[1].link=EndFall;
        if (inputEdge(1,c,v,false)) {
            assert(i==first+length);
            ++falls;
        }
    }
    assert(rises==1 && falls==1);
}
static void oscillator(int model,int amount,float shape) {
    Controls c={{.5f,shape,1},0,Wave,Rate};
    c.phaseDegrees=355;
    Controls base=c;
    c.osc.index=model;
    c.osc.amount[model]=amount;
    Voice a(235),b(235);
    float difference=0;
    for (int i=0;i<24000;++i) {
        bool edge=i%4000==0;
        float x=a.tick(c,edge), y=b.tick(base,edge);
        assert(a.phase==b.phase);
        assert(std::isfinite(x) && x>=-5 && x<=5);
        difference+=fabsf(x-y);
    }
    if (!amount || !model) assert(difference==0);
    else if (shape==.35f) assert(difference>100);
    if (model==Steps && amount==50 && shape==.35f) {
        // Verify Steps produces more than 3 distinct levels (guards against integer division).
        int n=levels(amount);
        int seen=0;
        for (int k=0;k<n;++k) {
            float target=2.f*k/(n-1)-1;
            bool found=false;
            Controls s=c; s.phaseDegrees=0;
            Voice vs(1);
            for (int i=0;i<8000;++i)
                if (fabsf(vs.tick(s,false)-target*5)<.02f) { found=true; break; }
            if (found) ++seen;
        }
        assert(seen==n);
    }
}
static void gestures() {
    Controls c[4];
    for (auto &ch:c) ch={{.5f,.5f,1},0,Ping,Rate};
    Monitor m;
    Press keys[4];
    auto poll=[&](bool down){
        for (int t=0;t<25;++t) {
            m.tick();
            keys[0].poll(0,c[0],down,m);
        }
    };
    auto turn=[&](int n){turnEncoder(keys,c,m,n);};
    poll(true);poll(false);poll(true);turn(Bounce);
    assert(tapChannel(keys,c,m)==-1);
    poll(false);
    assert(c[0].mode==Ping && c[0].model()==Bounce);
    turn(1);
    assert(c[0].bank().value()==80);
    m.click(c);turn(-1);
    assert(c[0].curve==-5 && c[0].bank().value()==80);
    for (Mode mode:{Ping,Envelope,Wave}) {
        c[0].mode=mode;
        m.home(); m.click(c); m.click(c);
        assert(m.editor.field==Variation);
        int orig=c[0].model(), amount=c[0].bank().value();
        for (int step=1;step<=shapeCount;++step) {
            turn(1);
            assert(c[0].model()==(orig+step)%shapeCount);
            assert(m.editor.field==Variation && c[0].curve==-5);
        }
        assert(c[0].bank().value()==amount);
        m.click(c);
        assert(m.editor.field==Source);
    }
    c[0].mode=Ping;
    poll(true);turn(-1);poll(false);
    assert(c[0].model()==Ratchet);
    turn(-20);
    for (int j=2;j<=8;++j) {
        assert(repeats(c[0].bank().value())==j);
        turn(1);
    }
    c[0].mode=Wave;
    assert(c[0].model()==Basic);
    poll(true);turn(Steps);poll(false);
    turn(-20);
    assert(c[0].bank().value()==0);
    for (int j=16;j>=2;--j) {
        turn(1);
        assert(c[0].bank().value()>0 && levels(c[0].bank().value())==j);
    }
    turn(-15);
    assert(c[0].bank().value()==0);
    c[0].mode=Envelope;
    assert(c[0].model()==Plain);
    c[0].mode=Ping;
    assert(c[0].model()==Ratchet && c[0].bank().amount[Bounce]==80);
}
int main() {
    gestures();
    Snapshot s;
    Voice v(456);
    for (int k=0;k<shapeCount;++k) for (int a:{0,50,100}) {
        for (float skew:{0.f,.35f,.5f,1.f}) {
            envelope(k,a,skew,Envelope);
            envelope(k,a,skew,Ping);
            oscillator(k,a,skew);
        }
        for (int i=0;i<4;++i) {
            Controls c={{.5f,.5f,1},0,i==0?Wave:i==1?Envelope:Ping,Rate};
            c.bank().index=k;
            c.bank().amount[k]=a;
            if (i==3) c.link=EndRise;
            s.meta(i,c,v);
        }
        for (int i=-1;i<4;++i) {
            s.focus=i;
            for (int knob=-2;knob<3;++knob) { s.knob=knob; screen.draw(s); }
            if (i>=0) {
                s.editor.selected=i;
                for (int field=0;field<=lastField(s.controls,i);++field) {
                    s.editor.field=field;
                    screen.draw(s);
                }
                s.editor.home();
            }
        }
    }
    puts("PASS · 144 envelope timing cases, 72 LFO comparisons, shape gestures, discrete edits and LCD views");
}
