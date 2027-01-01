#include <initializer_list>
#include <cassert>
#include <cstdio>
#include "monitor.h"
using namespace rastouille;
static Screen screen;

// The two clocks here can be patched independently of the link.
void pair(float shape, int start, int secondPeriod, int stretch, Link link) {
    Controls c[2]={{{.38f,shape,.5f},0,Ping,Rate},{{.62f,.5f,0},0,Ping,Rate,link}};
    Voice v[]={Voice(3),Voice(4)};
    int shots=0, endings=0;
    for (int n=0;n<37000;n++) {
        bool clock=(n%4000)==0;
        // A silent channel is still a valid event source.
        assert(v[0].tick(c[0],clock)==0);
        bool jack=n%secondPeriod==0;
        bool fire=inputEdge(1,c,v,jack);
        float out=v[1].tick(c[1],fire,jack);
        assert(out<=0 && out>=-5);
        if (fire) { assert(start+8000*shots==n); ++shots; }
        if (n==start+stretch/2) assert(fabsf(out+5)<.001f);
        if (v[1].event==EndFall) {
            assert(start+8000*endings+stretch==n);
            ++endings;
        }
    }
    assert(shots>=4 && endings>=3);
    printf("Pair · onset %d · length %d · spacing 8000 samples\n",start,stretch);
}

int main() {
    // All nine tempos, including triplets. Use odd intervals and unplug
    // halfway through. A free-running beat must not accumulate rounding errors.
    constexpr int period=4001;
    for (int s=0; s<pingSlots; ++s) {
        Controls c={{(s+.5f)/pingSlots,.5f,1},0,Ping,Rate};
        Voice v(56);
        int rises=0, falls=0;
        int mult=pingRates[s]>0 ? pingRates[s] : 1;
        int div=pingRates[s]<0 ? -pingRates[s] : 1;
        for (int i=0; i<=period*25; ++i) {
            float out=v.tick(c,i<period*12 && i%period==0);
            assert(out>=0 && out<=5);
            if (i<period) assert(out==0 && !v.ping.span);
            else assert(v.ping.slot==s);
            if (v.event==EndRise) ++rises;
            if (v.event==EndFall) {
                ++falls;
                assert(i==period+(falls*period*div+mult-1)/mult);
            }
        }
        assert(falls==24*mult/div && rises==falls);
    }
    pair(2.f/9,6000,4000,2000,EndRise);
    pair(7.f/9,10000,4000,2000,EndRise);
    pair(.5f,8000,2000,1000,EndRise);
    pair(.5f,12000,4000,2000,EndFall);

    PingClock slow;
    slow.tick(true,.5f);
    for (unsigned i=1;i<sampleRate*60;++i) assert(!slow.tick(i==20,.5f));
    assert(slow.tick(true,.5f) && slow.duration()==sampleRate*60);
    // One late pulse shouldn't trigger the downstream voice twice.
    PingClock late;
    int count=0;
    for (int i=0;i<11000;i++) count+=late.tick(i==0 || i==4000 || i==8100,.5f);
    assert(count==2 && late.interval==4100);

    Controls c[4]={{{.6f,0,1},0,Wave,Rate}};
    Monitor m;
    for (int i=Performance;i<=Chain;i++) m.click(c);
    assert(m.editor.field==Chain);
    m.rotate(c,1); assert(c[0].resetOnly);
    for (Mode mode : {Wave,Random}) {
        Voice v(90); c[0].mode=mode;
        for (int n=0;n<10000;++n) {
            float out=v.tick(c[0],n%3200==0);
            assert(!v.period && v.division==-1);
            if (mode==Wave && n%3200==0) assert(out==-5);
            if (mode==Wave && n%3200==1600) assert(fabsf(out+3)<.001f);
        }
        c[0].resetOnly=false;
        for (int n=0;n<=3200;++n) v.tick(c[0],n%3200==0);
        assert(v.period==3200);
        c[0].resetOnly=true;
    }
    m.edit(0,-1);
    c[0].mode=Ping;
    unsigned taps=0;
    pushEncoder(-1,c,m,taps);
    assert(m.editor.menu==ChannelMenu);
    MenuItems items(ChannelMenu,c,0);
    int tap=0;
    while (tap<items.count && items.item[tap]!=TapTempo) ++tap;
    assert(tap<items.count);
    m.rotate(c,tap);
    pushEncoder(-1,c,m,taps);
    assert(m.editor.tapping && !taps);
    pushEncoder(-1,c,m,taps);
    assert(taps==1 && !c[0].muted);
    m.rotate(c,1);
    assert(m.editor.browsing() && m.editor.cursor==tap);
    Snapshot s;
    for (int i=0; i<4; ++i) {
        s.controls[i]={{.5f,.5f,.5f},0,Ping,Shape,i?EndRise:Jack};
        s.duration[i]=sampleRate*60*8;
        s.traces[i].add(-5,true);
        s.traces[i].add(5,false);
    }
    screen.push(s);
    for (int slot=-1;slot<pingSlots;++slot) {
        for (auto &value : s.division) value=slot;
        for (int i=-1;i<4;i++) for (int k=-1;k<3;k++) {
            s.focus=i; s.knob=k;
            screen.draw(s);
        }
    }
    puts("PASS · ratios, taps, holdover, jitter, separate clock and start, sync/reset, ping LCD");
}
