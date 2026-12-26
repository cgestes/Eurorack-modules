#pragma once
#include "screen.h"
#include "patch.h"

namespace s7 {
struct Frame {
    unsigned missed=0, peakCycles=0;
    uint16_t input[adcChannels]{};
    unsigned knobs[4][4]{};
    Test test=Mid;
    bool held[4]{}, ready=false, armed=false;
    uint8_t i2cFound=0; // first responding 7-bit I2C address on J4, 0 if none
    Indicators plugs{};
};

inline void paint(rastouille::Screen &s,const Frame &f) {
    using namespace rastouille;
    const auto &p=f.plugs;
    s.rect(0,0,width,height,ink);
    const char *tests[]={"LOW","MID","HIGH","110Hz","1024Hz","CLOCK"};
    s.text(7,6,"S7.5",2,white);
    s.text(85,6,tests[f.test],2,colors[2]);
    s.text(248,6,f.armed?"ARMED":"IDLE",2,f.armed?colors[1]:colors[0]);
    if(!f.ready) {
        s.text(16,65,"CHECK RACK AND SPI0",2,colors[1]);
        s.text(16,98,"WAITING FOR CONVERTERS",2,gray);
        return;
    }
    s.text(7,29,"CH",1,gray);
    s.text(37,29,"CV",1,gray);
    s.text(61,29,"TR",1,gray);
    s.text(88,29,"SRC",1,gray);
    bool clock=f.test==ClockTest;
    if (clock) {
        s.text(123,29,"GATE",1,gray);
        s.text(180,29,"RISES",1,gray);
        s.text(284,29,"mV",1,gray);
    } else {
        s.text(146,29,"mV",1,gray);
        s.text(186,29,"RATE",1,gray);
        s.text(236,29,"SHP",1,gray);
        s.text(284,29,"LVL",1,gray);
    }
    for(unsigned i=0;i<4;i++) {
        int y=42+24*i;
        Label id;
        id.number(i+1).put(positive(i)?'+':' ');
        s.text(6,y,id.text,2,f.held[i]?colors[2]:white);
        if(f.held[i])s.rect(5,y+16,21,2,colors[2]);
        for(unsigned col=0;col<2;col++) {
            unsigned bit=(col?1u:16u)<<i;
            bool on=col?((p.trMask&(1u<<i))!=0):((p.cvMask&(16u<<i))!=0);
            int x=35+24*col;
            uint16_t hue=col?colors[3]:colors[0];
            if(!(p.known&bit)) { s.rect(x,y+6,15,3,colors[2]); continue; }
            s.rect(x,y,15,15,on?hue:gray);
            if(!on) s.rect(x+2,y+2,11,11,ink);
            if(p.flashes&(1u<<(col?i:Cv1+i))) s.rect(x,y+17,15,2,white);
        }
        Label route;
        unsigned src=p.source[i];
        if(src<4) route.put('T').number(1+src);
        else if(src==Clock) route.add("CK");
        else if(src==Reset) route.add("RS");
        else if(src>=Cv1 && src<Silent) route.put('C').number(1+src-Cv1);
        else route.add(src==Settling?"..":"--");
        if(p.manual&(1u<<i)) s.rect(84,y+17,21,2,colors[2]);
        s.text(84,y,route.text,2,(p.routed&(1u<<i))?white:src<4?colors[3]:src<Silent?colors[0]:gray);
        Label v;
        unsigned adc=i;
        bool present=p.cvMask&(16u<<i);
        if(clock) {
            bool high=p.levels&(1u<<src);
            bool presentGate=src<4 ? (p.trMask & (1u<<src))!=0 :
                src==Clock ? p.clkPlug : src==Reset ? p.rstPlug :
                src<Silent && (p.cvMask & (16u<<(src-Cv1)))!=0;
            s.text(123,y,!presentGate?"--":high?"HI":"LO",2,high?colors[1]:gray);
            Label count;
            count.number(p.counts[i]);
            s.right(228,y,count,count.n>5?1:2,white);
            present=false;
            if(src==Clock || src==Reset) {
                adc=src;
                present=src==Clock?p.clkPlug:p.rstPlug;
            } else if(src>=Cv1 && src<Silent) {
                adc=fastBit(src-Cv1);
                present=p.cvMask&(16u<<(src-Cv1));
            }
        }
        if(present) {
            int mv=milliVolts(adc,f.input[adc]);
            if(mv<0)v.put('-');
            v.number(mv<0?-mv:mv);
        } else v.add("--");
        if(clock) {
            s.right(311,y,v,2,white);
            continue;
        }
        s.right(174,y,v,v.n>5?1:2,white);
        for(int j=0;j<3;j++) {
            Label k;
            k.number((100*f.knobs[j][i]+2047)/4095);
            s.right(218+j*47,y,k,2,gray);
        }
    }
    // X input status is independent of voltage, including an inserted 0 V cable.
    for(unsigned j=0;j<2;j++) {
        unsigned mask=1u<<(8+j);
        Label v;
        v.add(j?"CV6 ":"CV5 ");
        if(!(p.known&mask)) v.add("..");
        else if(!(p.cvMask&mask)) v.add("--");
        else {
            int mv=milliVolts(6+j,f.input[6+j]);
            if(mv<0)v.put('-');
            v.number(mv<0?-mv:mv);
        }
        if(p.flashes&(1u<<(Cv1+4+j))) s.rect(7+78*j,145,20,2,white);
        s.text(7+78*j,136,v.text,1,p.cvMask&mask?colors[0]:gray);
    }
    s.text(163,136,"MOD",1,white);
    for(unsigned j=0;j<4;j++) {
        Label a;
        a.number((100*f.knobs[3][j]+2047)/4095);
        s.right(212+33*j,136,a,1,colors[j]);
    }
    s.rect(6,148,307,1,gray);
    Label bot;
    bot.add("LATE ").number(f.missed);
    s.text(7,154,bot.text,1,f.missed?colors[1]:gray);
    s.text(76,154,p.clkPlug?"CLK":"---",1,p.clkFlash?white:(p.clkPlug?colors[0]:gray));
    s.text(106,154,p.rstPlug?"RST":"---",1,p.rstFlash?white:(p.rstPlug?colors[1]:gray));
    Label i2c;
    i2c.add("I2C ");
    if(f.i2cFound) i2c.number(f.i2cFound);
    else i2c.add("--");
    s.text(146,154,i2c.text,1,f.i2cFound?colors[0]:gray);
    if (clock && f.armed) {
        Label peak;
        unsigned tenths=(f.peakCycles+11)/12; // 120 MHz PWM counter
        peak.add("MAX ").number(tenths/10).put('.').number(tenths%10);
        s.text(213,154,peak.text,1,gray);
        s.text(265,154,"/ 31.25",1,gray);
    } else s.text(213,154,clock?"KEY + EDIT  SRC":"X   /   mV  %",1,gray);
}
}
