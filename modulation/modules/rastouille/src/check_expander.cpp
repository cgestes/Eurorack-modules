#include <initializer_list>
#include "voice.h"
#include <cassert>
#include <cstdio>
using namespace rastouille;
int main() {
    Expander x;
    x.volts[0]=-.75f;
    x.volts[1]=0; // a patched zero must break the automatic normal
    const float jack[]={.5f,.5f,.5f,.5f}, out[]={2,2,2,2};
    Controls c[4]{};
    for(int mode=0;mode<ModeCount;mode++) {
        for(int i=0;i<4;i++) {
            c[i].mode=Mode(mode);
            c[i].input=4+(i+1)%4;
        }
        for(unsigned present:{0u,1u}) for(unsigned mask=0;mask<4;mask++)
        for(int sel=0;sel<4;sel++) for(int k=-100;k<=100;k++) {
            x.plugs=mask;x.enabled=present;
            for(int i=0;i<4;i++) {x.gain[i]=k*.01f; x.source[i]=sel;}
            routeInputs(c,jack,out,&x);
            for(int i=0;i<4;i++) {
                int s=sel;
                if(!sel) s=(mask==3?(i<2?1:2):int(mask));
                if(!present||(s==1&&!(mask&1))||(s==2&&!(mask&2))) s=0;
                assert(x.selected(i)==s);
                float base=mode==Processor?2:.5f;
                float in=s==3?1:s==1?-.75f:0;
                assert(fabsf(c[i].cv-(base+in*k/100))<1e-5f);
            }
        }
    }
    puts("PASS X injected across all 5 modes, 4 source choices, 4 patch states, enabled/bypassed, 201 gains");
}
