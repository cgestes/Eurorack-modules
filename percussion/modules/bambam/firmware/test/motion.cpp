#include "../Bambam/player.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
#include <algorithm>
using namespace bb;
static Sample cache[maxFrames];
static float line[maxFrames];
static std::vector<int16_t> play(int demoId, bool loop, int cut=-1, bool combined=false) {
    int index;
    Patch patch;
    Mods x;
    assert(demo(demoId,index,patch,x));
    if (combined) {
        patch = patches[patchCount - 1];
        x.slide=2; x.formant=88; x.attack=100; x.tail=370; x.rattle=65;
        x.sendA=11; x.sendB=46; x.sendC=93; x.feedback=69;
    }
    Slot slot{};
    slot.revision=1;slot.program.prepare(patch,x);
    Player player(cache,line);
    Control ctl{&slot,loop,true,127};
    const int n=loop?slot.program.cycle*2:slot.program.frames+slot.program.echoLength*9;
    std::vector<int16_t> l(n),r(n);
    player.hit(ctl);
    for(int i=0;i<n;i+=97) {
        if(i==cut*97) player.choke();
        player.block(ctl,l.data()+i,r.data()+i,std::min(97,n-i));
    }
    assert(*std::max_element(l.begin(),l.end())>200);
    if(slot.program.dynamic())assert(!player.repeats);
    assert(player.hits==(loop?2u:1u));
    return l;
}
int main(){
    // At full distortion the processed B has no dry gain. Raising the
    // clean sine must still change Mid while leaving Side untouched.
    for (const int slide : {0, 1, 2}) {
        Patch patch=patches[83];
        assert(patch.channel[1].dry==0);
        auto mods=factoryMods(83);
        mods.slide=slide;
        auto render=[&](int sub){
            Program pg{};
            mods.sub=sub;
            pg.prepare(patch,mods);
            std::vector<Frame> frames(pg.frames);
            Engine e{};
            e.start(pg);
            e.render(frames.data(),pg.frames);
            return frames;
        };
        auto wet=render(0),withSub=render(100);
        float difference=0;
        for(size_t i=0;i<wet.size();++i) {
            assert(wet[i].side==withSub[i].side);
            difference=fmaxf(difference,fabsf(wet[i].mid-withSub[i].mid));
        }
        assert(difference>.1f);
    }
    for(int id:{2,4,6,10,11,13}){
        auto a=play(id,false);
        auto b=play(id,true);
        if(id==6)assert(*std::max_element(a.begin()+rate/2,a.end())>100);
        if(id==4)assert(*std::max_element(a.begin()+rate,a.end())>400);
        if(id==10){
            auto muted=play(10,false,20);
            assert(std::equal(a.begin(),a.begin()+1940,muted.begin()));
            assert(*std::max_element(muted.begin()+rate/6,muted.end())<10);
        }
        if(id==13)assert(*std::max_element(a.begin()+rate/2,a.end())>300);
        printf("demo %d  %zu frames  loop %zu\n",id,a.size(),b.size()/2);
    }
    play(6,false,-1,true);
    // Exercise both sag detectors through a glide, echo and split texture.
    play(32,true,20,true);
}
