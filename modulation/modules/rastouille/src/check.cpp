#include <cassert>
#include <cstdio>
#include "voice.h"
using namespace rastouille;

int main() {
    Controls c = {{.6f,1.f/3,1},0,Wave,Rate};
    Voice freeRun(19);
    for (unsigned i=0; i<=sampleRate; ++i) {
        float v = freeRun.tick(c,false);
        if (i%4000 == 0) assert(fabsf(v-(i==4000?5:-5))<.001f);
    }
    for (int d=0; d<7; ++d) {
        c.pot[0] = (d+.5f)/7;
        c.pot[1] = 0;
        Voice wave(311), random(312);
        uint32_t previous = 0;
        int draws = 0;
        for (int i=0; i<9*4000; ++i) {
            bool edge = i%4000==0;
            c.mode = Wave;
            float v = wave.tick(c,edge);
            c.mode = Random;
            float r = random.tick(c,edge);
            if (i>=4000) {
                float p = ratios[d]*(i/4000.f);
                assert(fabsf(v - (10*(p-floorf(p))-5)) < .0001f);
                draws += previous != random.seed;
                assert(fabsf(r) <= 5 && random.period==4000);
            }
            previous = random.seed;
        }
        assert(draws == 8*ratios[d]);
        for (int i=0; i<6100; ++i) random.tick(c,false);
        assert(!random.period);
    }
    c = {{.5f,.5f,1},0,Envelope,Rate};
    Voice env(42);
    assert(env.tick(c,false)==0);
    for (int i=0; i<2500; ++i) {
        float v = env.tick(c,i==0);
        if (i==1000) assert(fabsf(v-5)<.001f);
        if (i>2001) assert(v==0);
    }
    // Retrigger during attack starts a new envelope from zero.
    env.tick(c,true);
    for (int i=0; i<500; ++i) env.tick(c,false);
    assert(env.tick(c,false)>2);
    assert(env.tick(c,true)==0);
    c.pot[2] = 0;
    for (int i=0; i<1100; ++i) assert(env.tick(c,i==0)<=0);
    c = {{.5f,0,.5f},5,Wave,Level};
    assert(env.tick(c,true)==-5);
    for (int i=0; i<200; ++i) env.tick(c,false);
    c.cv = -5;
    assert(env.tick(c,true)==5);
    c.cv = 0;
    assert(env.tick(c,false)==0);
    for (int m=0; m<3; ++m)
        for (int t=0; t<3; ++t)
            for (int i=0; i<100000; ++i) {
                c.mode=Mode(m);
                c.target=Target(t);
                for (int j=0; j<3; ++j) c.pot[j]=((i*(j+1))%801)/800.f;
                c.cv = (i%25)-12;
                float v = env.tick(c,i%201==0);
                assert(v>=-5 && v<=5);
                assert(code(v)>0 && code(v)<4095);
                float out = (3.f*10/34.3f)*7.04f - .00302f*code(v);
                assert(fabsf(out-v)<.00152f);
            }
    printf("PASS · free LFO, 7 clock ratios, random draws, timeout, envelope, sign, CV and 900000 bounded samples.\n");
    printf("Nominal MCP4822 codes at -5 / 0 / +5 V = %d / %d / %d\n",code(-5),code(0),code(5));
}
