// Feed every crossing from the analogue test through the actual capture and route code.
#include "patch.h"
#include <cassert>
#include <cstdio>
#ifdef NDEBUG
#error Enable assertions
#endif
int main() {
    unsigned mask, cases=0, events=0;
    double edges[6];
    while(std::scanf("%u",&mask)==1) {
        for(auto& t:edges) assert(std::scanf("%lf",&t)==1);
        for(unsigned j=0;j<8;++j) if(mask&(1u<<j)) {
            const unsigned bit=1u<<j;
            for(int phase=0;phase<125;++phase) {
                s7::Patch p;
                for(int i=0;i<15;++i)p.in.scanWord(0xff00); // all dual jacks present
                p.turn(0,j<4?j+1:j<6?j+3:j-1);
                unsigned parity=(phase&1)?255:0, level=0, k=0;
                for(unsigned tick=0;tick<27;++tick) {
                    const double now=tick*31.25+phase*.25;
                    while(k<6 && edges[k]<=now) {
                        if(!(k&1)) parity^=bit;
                        level^=bit;
                        ++k;
                    }
                    p.tick(tick,0,(parity<<8)|level);
                }
                assert(k==6 && !level && p.counts[0]==3);
                ++cases;
                events+=p.counts[0];
            }
        }
    }
    assert(cases==8*5*3*3*125);
    std::printf("PASS %u phase cases and %u captured rises across all 8 inputs at 32 kHz\n",cases,events);
}
