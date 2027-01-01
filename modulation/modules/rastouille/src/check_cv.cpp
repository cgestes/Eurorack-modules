#include <cassert>
#include <cmath>
#include <cstdio>
#include "monitor.h"
using namespace rastouille;
static Screen screen;
int main() {
    Voice voice(57);
    Controls c[4];
    for (auto &a:c) a={{0,0,1},0,Processor,Rate};
    auto &u=c[0];
    u.cv=3;
    assert(voice.tick(u,false)==3);
    u.pot[Level]=0;
    u.offset=5;
    assert(voice.tick(u,false)==-2.5f);
    u.hold=true;
    u.cv=-4;
    assert(voice.tick(u,false)==-2.5f);
    assert(voice.tick(u,true)==4.5f);
    u.offset=20;
    assert(voice.tick(u,false)==5);
    u.pot[Level]=.5f;
    assert(voice.tick(u,false)==2);
    u.mode=Envelope;
    voice.tick(u,false);
    u.mode=Processor; u.offset=0; u.pot[Level]=1;
    assert(voice.tick(u,false)==0);
    // 5 V up in 125 ms and down in 500 ms. Sample only on a trigger.
    u.cv=5; u.pot[Rate]=.25f; u.pot[Shape]=.5f;
    for (int n=1;n<=1001;++n) {
        float v=voice.tick(u,n==1);
        assert(fabsf(v-clip(n*.005f,0,5))<.001f);
        u.cv=0;
    }
    for (int n=1;n<=4001;++n)
        assert(fabsf(voice.tick(u,n==1)-clip(5-n*.00125f,0,5))<.001f);
    assert(!slewMs(.019f) && slewMs(1)==2000);

    Editor e;
    float jacks[]={1,2,3,4}, out[]={-1,-2,-3,-4};
    for (int i=0;i<4;i++) {
        e.select(i); e.click(c); e.turn(c,-200);
        assert(c[i].offset==-50); e.turn(c,400); assert(c[i].offset==50);
        e.click(c);
        unsigned visited=0;
        for (int k=0;k<7;++k) {
            int src=sourceFor(i,c[i]);
            assert(src>=0 && src<8 && src!=4+i);
            visited|=1u<<src;
            routeInputs(c,jacks,out);
            assert(c[i].cv==(src<4?jacks[src]:out[src-4]));
            e.turn(c,1);
        }
        assert(visited==(255u^(1u<<(4+i))) && sourceFor(i,c[i])==i);
        e.turn(c,-7); assert(sourceFor(i,c[i])==i);
        e.click(c); bool held=c[i].hold; e.turn(c,1); assert(c[i].hold!=held);
        e.click(c); assert(e.field==-1);
    }
    // A processor's source, gain and capture state do not overwrite
    // the generator CV route. Test the mode cycle via actual button polls.
    Monitor m; Press key;
    u.source=2; u.input=7; u.target=Level; u.amount=-75;
    u.pot[Level]=1; u.hold=false; u.offset=0; u.pot[Shape]=u.pot[Rate]=0;
    routeInputs(c,jacks,out);
    assert(voice.tick(u,false)==-4);
    m.focus(0);
    for (int n=0;n<100;n++) key.poll(0,u,n<50,m);
    assert(m.editor.picker.row==Picker::Modes);
    m.rotate(c,1);
    assert(u.mode==Wave && u.target==Level && u.amount==-75 && sourceFor(0,u)==2);
    m.click(c);
    assert(m.editor.picker.row==Picker::Shapes);
    m.click(c);
    assert(!m.editor.picker.row && m.pinned);
    Snapshot s;
    for (int i=0;i<4;i++) {
        s.controls[i]=c[i]; s.controls[i].mode=Processor;
        s.traces[i].add(-5,true); s.traces[i].add(5,false);
    }
    screen.push(s);
    for (int i=0;i<4;i++) for (int field=-1;field<=Destination;field++) {
        if (field==Variation) continue;
        s.editor.selected=i; s.editor.field=field;
        for (int j=-1;j<3;j++) {
            s.focus=i; s.knob=j;
            screen.draw(s);
        }
    }
    puts("PASS · CV slew in both directions, sample and hold, gain, bias, bounds, all seven inputs, mode changes, editor");
}
