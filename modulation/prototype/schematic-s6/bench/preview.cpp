// Feed ideal contacts and test signals through the Pico scanner and LCD renderer.
#include "panel.h"
using namespace s6;
static Patch patch;
static Frame frame;
static rastouille::Screen lcd;
static unsigned timeTicks, signal[8], clicks;
extern "C" {
void *memset(void *dst, int val, unsigned size) {
    auto ptr=static_cast<uint8_t*>(dst);
    for(unsigned i=0;i<size;++i) ptr[i]=uint8_t(val);
    return dst;
}
void *memcpy(void *dst,const void *src,unsigned size) {
    auto ptr=static_cast<uint8_t*>(dst);
    for(unsigned i=0;i<size;++i) ptr[i]=static_cast<const uint8_t*>(src)[i];
    return dst;
}
void reset() {
    patch=Patch{};
    frame=Frame{};
    frame.ready=true; frame.test=ClockTest;
    for(int i=0;i<4;i++) {
        frame.input[i]=zero(i);
        frame.knobs[0][i]=800+750*i;
        frame.knobs[1][i]=2048;
        frame.knobs[2][i]=4095;
    }
    clicks=timeTicks=0;
}
void connectJack(unsigned i,unsigned v) {if(i<8)signal[i]=v;}
static unsigned mv(unsigned port) {
    switch(signal[port]) {
    case 2:return timeTicks%16000<1600?5000:0;
    case 3:return timeTicks%8000<1600?5000:0;
    case 4:return 2500;
    default:return 0;
    }
}
void advance(unsigned ms,unsigned keys) {
    for(unsigned t=0;t<32*ms;t++,++timeTicks) {
        unsigned i=timeTicks&3, addr=(timeTicks>>2)&7;
        unsigned gates=0;
        for(unsigned j=0;j<4;j++) if(mv(j)>0) gates|=1u<<j;
        frame.input[i]=zero(i)+(mv(4+i)*1000+78)/157;
        patch.tick(timeTicks,gates,i,frame.input[i]);
        if(i==2 && addr>=4) {
            unsigned k=addr-4;
            int bits=(signal[k+4]!=0)+2*(signal[k]!=0)+4*((keys>>k)&1);
            patch.row[k].scan(centers[bits]);
            frame.held[k]=patch.row[k].key.on();
        }
        if(timeTicks%1600==1599) {
            frame.plugs.read(patch);
            clicks=frame.plugs.routed;
            patch.clearFlashes();
        }
    }
}
unsigned state(unsigned n) {
    if(n<4) return frame.plugs.source[n];
    if(n==4)return frame.plugs.mask;
    if(n==5)return frame.plugs.clocks;
    if(n==6)return clicks;
    if(n==7)return frame.plugs.known;
    unsigned keys=0;
    for(unsigned i=0;i<4;i++) keys|=unsigned(frame.held[i])<<i;
    return keys;
}
uint16_t* render() {
    paint(lcd,frame);
    return lcd.pixels;
}
}
