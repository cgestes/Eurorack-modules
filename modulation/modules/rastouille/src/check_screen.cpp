#include <cassert>
#include <cstdio>
#include "monitor.h"
using namespace rastouille;

static Screen panel;

int main() {
    // At rate .5 the period is 2000 samples, with the peak at sample 1000.
    // Trigger ch2 from ch1's peak, ch3 from ch2's end, ch4 from ch3's peak.
    Voice v[] = {Voice(1),Voice(2),Voice(3),Voice(4)};
    Controls c[4];
    for (auto &ch : c) ch = {{.5f,.5f,1},0,Envelope,Rate};
    c[0].pot[Level] = .5f;  // silent source still clocks a link
    c[1].link = c[3].link = EndRise;
    c[2].link = EndFall;
    int fired[4] = {-1,-1,-1,-1};
    for (int n=0; n<5500; ++n) {
        for (int i=0; i<4; ++i) {
            bool edge = inputEdge(i,c,v,n==0 || (i>0 && n==100));
            if (edge) { assert(fired[i]==-1); fired[i]=n; }
            v[i].tick(c[i],edge);
        }
    }
    printf("Cascade starts at %d, %d, %d, %d samples\n",fired[0],fired[1],fired[2],fired[3]);
    assert(fired[0]==0 && fired[1]==1000 && fired[2]==3000 && fired[3]==4000);

    // Advance debounced buttons and physical knob motion at the 1 kHz UI rate.
    Press press[4];
    Monitor monitor;
    for (int i=0; i<4; ++i) monitor.poll(i,c[i],true);
    auto poll = [&](int ms, int mask) {
        while (ms--) {
            monitor.tick();
            for (int i=0; i<4; ++i) {
                monitor.poll(i,c[i]);
                press[i].poll(i,c[i],mask & (1<<i),monitor);
            }
            updateLinks(press,c,monitor);
        }
    };
    poll(600,1);
    poll(30,0);
    assert(c[0].mode==Envelope && monitor.editor.field==QEnable);
    monitor.home();
    poll(1600,0);
    assert(monitor.channel==-1);
    poll(120,3);
    poll(30,0);
    assert(c[0].mode==Envelope && c[1].mode==Envelope && c[1].link==EndFall);
    poll(50,1);
    c[0].pot[Shape]+=.08f;
    poll(50,1);
    poll(20,0);
    assert(c[0].target==Shape && c[0].mode==Envelope);
    poll(50,1);
    poll(20,0);
    assert(c[0].mode==Envelope && monitor.editor.selected==0);
    poll(50,1);  // second tap while the channel detail is visible
    poll(20,0);
    assert(monitor.editor.picker.row==Picker::Modes);
    turnEncoder(press,c,monitor,1);
    assert(c[0].mode==Envelope && c[1].link==EndFall);
    monitor.click(c);
    assert(c[0].mode==Random && c[1].link==Jack);
    c[2].cv=5;
    poll(1700,0);
    assert(monitor.channel==-1);
    c[3].pot[Level]=.75f;
    poll(2,0);
    assert(monitor.channel==3 && monitor.knob==Level);

    // Include a single-sample full-scale peak in an otherwise flat column.
    Snapshot s;
    for (int i=0; i<4; ++i) {
        s.meta(i,c[i],v[i]);
        for (unsigned j=0; j<samplesPerColumn; ++j) s.traces[i].add(j==51 ? 5 : 0,j==51);
    }
    panel.push(s);
    panel.draw(s);
    assert(panel.pixels[(21-15)*width+236]==colors[Random]);
    assert(panel.flash[0]==5);
    for (int n=0; n<130; ++n) panel.push(s);
    assert(panel.count==columns);
    // Stress timing strings, clock limits and all views under sanitizers.
    for (int n=0; n<=120; ++n) {
        for (int i=0; i<4; ++i) {
            auto &a=s.controls[i];
            a.mode=Mode((i+n)%3);
            a.target=Target((n/3)%3);
            a.cv=n%2 ? -5.5f : 5.5f;
            a.link=(i && a.mode==Envelope) ? EndRise : Jack;
            a.pot[0]=a.pot[1]=a.pot[2]=n/120.f;
            s.division[i]=i==1 ? n%7 : -1;
        }
        for (int i=-1; i<4; ++i) {
            s.focus=i;
            s.knob=n%4-1;
            panel.draw(s);
        }
    }
    printf("PASS · keys, focus, links, peak capture, 605 LCD renders, %zu bytes per frame\n",sizeof(panel.pixels));
}
