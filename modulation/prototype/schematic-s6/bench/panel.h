#pragma once
#include "screen.h"
#include "patch.h"
namespace s6 {
struct Frame {
    unsigned missed=0;
    uint16_t input[4]{};
    unsigned knobs[3][4]{};
    Test test=Mid;
    bool held[4]{}, ready=false, armed=false;
    Indicators plugs{};
};

inline void paint(rastouille::Screen &s,const Frame &f) {
    using namespace rastouille;
    const auto &p=f.plugs;
    s.rect(0,0,width,height,ink);
    const char *tests[]={"LOW","MID","HIGH","110Hz","1024Hz","CLOCK"};
    s.text(7,6,"S6.1",2,white);
    s.text(103,6,tests[f.test],2,colors[2]);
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
    s.text(151,29,"mV",1,gray);
    s.text(188,29,"RATE",1,gray);
    s.text(237,29,"SHP",1,gray);
    s.text(285,29,"LVL",1,gray);
    for(unsigned i=0;i<4;i++) {
        int y=43+25*i;
        Label id;
        id.number(i+1).put(positive(i)?'+':' ');
        s.text(6,y,id.text,2,f.held[i]?colors[2]:white);
        if(f.held[i])s.rect(5,y+16,21,2,colors[2]);
        for(unsigned col=0;col<2;col++) {
            unsigned bit=(col?1u:16u)<<i;
            int x=35+24*col;
            uint16_t hue=col?colors[3]:colors[0];
            if(!(p.known&bit)) {
                s.rect(x,y+6,15,3,p.bad&(1u<<i)?colors[1]:colors[2]);
                continue;
            }
            s.rect(x,y,15,15,p.mask&bit?hue:gray);
            if(!(p.mask&bit))s.rect(x+2,y+2,11,11,ink);
            if(p.clocks&bit)s.text(x+5,y+4,"K",1,ink);
            if(p.flashes&bit)s.rect(x,y+17,15,2,white);
        }
        Label route;
        unsigned src=p.source[i];
        if(src<8) route.put(src<4?'T':'C').number(1+(src&3));
        else route.add(src==9?"..":"--");
        s.text(84,y,route.text,2,(p.routed&(1u<<i))?white:src<4?colors[3]:src<8?colors[0]:gray);
        Label v;
        if(p.mask&(16u<<i)) {
            int mv=milliVolts(i,f.input[i]);
            if(mv<0)v.put('-');
            v.number(mv<0?-mv:mv);
        } else v.add("--");
        s.right(174,y,v,2,white);
        for(int j=0;j<3;j++) {
            Label k;
            k.number((100*f.knobs[j][i]+2047)/4095);
            s.right(218+j*47,y,k,2,gray);
        }
    }
    s.rect(6,144,307,1,gray);
    Label missed;
    missed.add("LATE ").number(f.missed);
    s.text(7,154,missed.text,1,f.missed?colors[1]:gray);
    s.text(148,154,p.bad?"CHECK KEY ADC":"K CLOCK   FILLED PATCHED",1,p.bad?colors[1]:gray);
}
}
