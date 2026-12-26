// Display exactly the firmware screen, with one plugged jack and a settled baseline.
#include "panel.h"
static s7::Patch patch;
static s7::Frame frame;
static rastouille::Screen screen;
extern "C" {
void reset(unsigned src,unsigned assignments,unsigned zero) {
    patch=s7::Patch{};
    frame=s7::Frame{};
    frame.test=s7::ClockTest;
    frame.ready=true;
    const unsigned contact[]={16,32,64,128,8,4,1,2};
    for(unsigned m=0;m<15;m++)patch.in.scanWord(~contact[src]);
    for(unsigned i=0;i<4;i++) patch.turn(i,(assignments>>(4*i))&15);
    frame.input[src]=zero;
    patch.tick(0,0,0);
}
void step(unsigned tick,unsigned signal,unsigned raw) {
    frame.input[tick%8]=raw;
    patch.tick(tick+1,0,signal);
}
unsigned count(unsigned i) {return patch.counts[i];}
uint16_t* render() {
    frame.plugs.read(patch);
    s7::paint(screen,frame);
    return screen.pixels;
}
}
