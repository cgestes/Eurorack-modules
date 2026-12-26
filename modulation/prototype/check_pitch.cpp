#include "monitor.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
using namespace rastouille;
static Screen screen;

int main(){
    unsigned count=0;
    for(int root=0;root<12;++root) for(int s=Chromatic;s<ScaleCount;++s) {
        Pitch q;
        q.root=root;q.scale=s;q.hysteresis=0;q.custom=1;
        Quantizer engine;
        int previous=-61;
        for(int i=-3000;i<=3000;++i){
            float v=i/600.f;
            float out=engine.run(v,q);
            assert(out>=-5 && out<=5 && q.allows(engine.note));
            assert(engine.note>=previous && engine.changed==(engine.note!=previous));
            assert(std::fabs(out*12-engine.note)<1e-4);
            for (int n=-60;n<=60;n++)
                if(q.allows(n))assert(std::fabs(n-v*12)+.0001f>=std::fabs(engine.note-v*12));
            previous=engine.note;
            ++count;
        }
    }
    for(int mask=1;mask<4096;++mask) {
        Quantizer engine;
        Pitch q;
        q.scale=Custom;q.custom=mask;q.root=9;
        for(int degree:{-12,-1,0,1,12}) for(int octave:{-4,0,4}) {
            q.degree=degree;q.octave=octave;
            for(float v:{-5.f,-.01f,0.f,.01f,5.f}) {
                float out=engine.run(v,q);
                assert(out>=-5 && out<=5 && q.allows(engine.note));
            }
        }
        for(int n=0;n<12;++n){q.toggle(n);assert(q.mask());}
    }
    Quantizer engine;
    Pitch q;
    q.scale=Chromatic;q.hysteresis=6;
    engine.run(0,q);
    assert(engine.changed && engine.gate==40);
    for(int j=0;j<100;++j) {
        engine.run((j%2?.54f:.46f)/12,q);
        assert(engine.note==0 && !engine.changed);
    }
    assert(!engine.gate);
    engine.run(.57f/12,q);assert(engine.note==1 && engine.changed);
    engine.run(.46f/12,q);assert(engine.note==1 && !engine.changed);
    engine.run(.43f/12,q);assert(engine.note==0 && engine.changed);
    engine.run(1,q,100);assert(engine.volts<.002);
    for(int j=1;j<801;++j)engine.run(1,q,100);
    assert(std::fabs(engine.volts-1)<.0001f);
    Controls c={{0,.5,1},0,Processor,Rate};
    c.hold=true;c.pitch.scale=Major;
    c.pitch.delayMs=1;
    Voice test(23);
    assert(test.tick(c,true)==0);
    c.cv=1;
    for(int j=1;j<8;++j)assert(test.tick(c,false)==0);
    assert(test.tick(c,false)==1);
    c.cv=2;assert(test.tick(c,false)==1);
    c.pitch.delayMs=0;assert(test.tick(c,true)==2);
    c.pitch.degree=2;assert(test.tick(c,false)==2+4/12.f);
    c.pot[Shape]=0;assert(test.tick(c,false)==1+4/12.f);
    c.pitch.degree=0;c.pitch.scale=Bypass;assert(test.tick(c,false)==2);
    for(int m=0;m<ModeCount;++m){
        Controls a={{.65f,.5f,.66f},.123f,Mode(m),Shape};
        Voice dry(656),wet(656);
        for(int j=0;j<40000;++j){
            bool trig=j%2000==0;
            a.pitch.scale=Bypass;
            float before=dry.tick(a,trig,trig);
            a.pitch.scale=Minor;
            float out=wet.tick(a,trig,trig);
            assert(wet.event==dry.event);
            assert(m==Processor || wet.quant.input==before);
            assert(a.pitch.allows(wet.quant.note) && std::fabs(out*12-wet.quant.note)<.0001);
        }
    }
    Snapshot snap{};
    for(auto &ctl:snap.controls) ctl={{0,.5f,1},0,Processor,Rate};
    for(int s=0;s<ScaleCount;++s)for(int note=-60;note<=60;note++){
        snap.controls[0].pitch.scale=s;snap.controls[0].pitch.root=10;
        snap.notes[0]=note;snap.pitchIn[0]=snap.traces[0].last=note/12.f;
        snap.focus=0;
        snap.editor.field=-1;screen.draw(snap);
        for(int f=QScale;f<=QDelay;++f){snap.editor.field=f;screen.draw(snap);}
    }
    std::printf("PASS %u nearest-note checks, 4095 custom scales, hysteresis, glide, capture delay, five modes, pitch LCD\n",count);
}
