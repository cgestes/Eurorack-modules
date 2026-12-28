// Simulated SPI peer for the S7.7 builds. Compile with -DRASTOUILLE_ECO.
#include "protocol.h"
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
using namespace s7;
#ifndef RASTOUILLE_ECO
#error Select S7.7
#endif
#ifdef NDEBUG
#error Enable assertions
#endif

struct Fixture {
    std::array<uint16_t,4> pending{}, live{};
    unsigned writes=0, channelWrites=0, sync=0, adcRanges=0, latches=0;
    bool reset=false, settled=false, primed=false;
    unsigned fault=0, id=0x0497;
    void dac(unsigned reg, uint16_t v) {
        ++writes;
        if(reg==5 && v==10){
            assert(!reset);
            reset=true;
            live.fill(32768);
            pending=live;
        } else if(reg==2){
            assert(settled && v==0xf00f);
            sync=v;
        } else if(reg==5 && v==16){
            assert(sync==0xf00f && channelWrites==15);
            live=pending;
            ++latches;
            channelWrites=0;
        } else {
            assert(reg>=8 && reg<=11 && sync==0xf00f && adcRanges==255);
            pending[reg-8]=v;
            channelWrites |= 1u<<(reg-8);
        }
    }
    unsigned read(unsigned r) const {
        if(r==1) return ((fault==1 && reset)||(fault==2 && latches)) ? 0xffff : id;
        assert(settled);
        if(r==3) return fault==3 ? 15 : 0;
        if(r==4) return fault==4 ? 0x100 : 0;
        if(r==7) return fault==5 || (fault==6 && latches);
        if(r==2) return sync ? (fault==7 ? 0 : sync) : (fault==21 ? 0 : 0xff00);
        assert(r>=8 && r<=11);
        return fault==r ? 0 : pending[r-8];
    }
    unsigned adc(unsigned cmd,unsigned bytes) {
        if(bytes==4) {
            assert(cmd==0x8500 || cmd==0xa000);
            primed=cmd==0xa000;
            return 0;
        }
        assert(bytes==3 && settled);
        if(cmd==adcWrite(1,255)) return fault==12 ? 0 : 255;
        unsigned n=(cmd>>9)-5;
        assert(n<8 && cmd==adcWrite(5+n,0));
        adcRanges|=1u<<n;
        return fault==13+n ? 1 : 0;
    }
    void delay(unsigned ms) {assert(reset); if(ms>=30) settled=true;}
};

int main() {
    for(bool positiveOnly : {false,true}){
        unsigned prior=0;
        for(int x=0;x<65536;x++){
            unsigned a=centeredCode(x,positiveOnly);
            double ideal=32768+((x==65535?65536:x)-(positiveOnly?0:32768))*6.0/13;
            assert(std::abs(a-ideal)<=0.5 && a>=prior && (!x || a<=prior+1));
            prior=a;
        }
    }
    assert(centeredCode(0,false)==17644 && centeredCode(65535,false)==47892);
    assert(centeredCode(65535,true)==63015 && centeredCode(0,true)==32768);
    for(unsigned id=0;id<65536;id++){
        Fixture io;
        io.id=id;
        if ((id>>2)!=0x125) {
            assert(!start(io) && !io.writes);
        } else {
            assert(start(io) && io.primed && io.latches==1);
            for(unsigned i=0;i<4;i++) stageOutput(io,i,65535,positive(i));
            for(auto v:io.live) assert(v==32768);
            latchOutputs(io);
            assert(io.latches==2);
            for(unsigned i=0;i<4;i++) assert(io.live[i]==(i%2 ? 47892 : 63015));
        }
    }
    for(unsigned n=1;n<=21;n++){
        Fixture f; f.fault=n;
        assert(!start(f) && !f.primed);
        for(auto v:f.live) assert(v==32768);
    }
    puts("PASS DAC80504 131072 code mappings, 65536 ID words, simultaneous latch, 21 faults");
}
