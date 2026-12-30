#include "../../hardware/Strips/strips.h"
#include "../Bambam/engine.h"
#include <cassert>
#include <cmath>

struct Spi {
    unsigned reads = 0;
    uint32_t transfer24(unsigned bank,uint32_t tx) {
        const unsigned i=reads++%45;
        assert(bank==i/8);
        // Verify the actual MOSI bytes independently of the scan function.
        assert((tx>>16)==(i%8>=4?7u:6u));
        assert(((tx>>8)&255)==(i%4)*64 && (tx&255)==0);
        return 0xffe000u | (i*89+13);
    }
};
int main(){
    Spi bus;
    strips::Scan scan;
    for(unsigned n=0;n<90;++n)assert(scan.step(bus)==(n%45==44));
    for(unsigned i=0;i<45;++i)assert(scan.code[i]==i*89+13);
    strips::Pickup pot;
    pot.arm(3100);
    assert(!pot.update(300)&&!pot.update(1700)&&pot.update(3360));
    assert(!pot.update(3361)&&pot.update(3200));
    pot.arm(0);
    assert(!pot.update(2800)&&pot.update(4)&&pot.update(0));
    strips::Selectors panel;
    for(int bits=0;bits<12;bits++){
        panel.read(bits&1,bits&2,bits/4==0,bits/4==2);
        bb::Mods m{};
        panel.apply(m);
        assert(m.sagRoute==bits/4&&m.reanim==(bits&1)&&m.grind==((bits>>1)&1));
        panel.read(bits&1,bits&2,true,true);
        panel.apply(m);
        assert(m.sagRoute==bits/4);
    }
    for(int d=0;d<=100;d++)for(int b=0;b<=100;b++){
        auto g=strips::balance(true,true,.7f,d*.01f,b*.01f,true,.62f);
        assert(fabsf(fmaxf(g.dry,fmaxf(g.fold,g.grind))-.7f)<1e-6f);
        assert(g.sub==.62f);
    }
    auto noon=strips::balance(true,true,1,.5f,.5f);
    assert(noon.dry==1&&noon.fold==1&&noon.grind==1&&!noon.sub);
    auto wet=strips::balance(true,true,1,1,1,true,.8f);
    assert(!wet.dry&&!wet.fold&&wet.grind==1&&wet.sub==.8f);
    auto dry=strips::balance(true,false,.7f,1,1,true,.8f);
    assert(dry.dry==.7f&&!dry.fold&&!dry.grind&&dry.sub==.8f);
    auto mute=strips::balance(false,true,1,.5f,.5f,true,.8f);
    assert(!mute.dry&&!mute.fold&&!mute.grind&&!mute.sub);
}
