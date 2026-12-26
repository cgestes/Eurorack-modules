// Simulate one already-patched pulse through both RC stages and the bench firmware.
// Run at 32 kHz, with the ADS8688A auto-sequence and no processor overruns.
#include "../bench/patch.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <algorithm>
#ifdef NDEBUG
#error Enable assertions to check the simulation
#endif

// Thevenin source at the tip. Closed-form solution for an unbuffered two-pole ladder.
// Ideal ADC conversion, with the same nominal 2.25 V / 1 Mohm bias as protocol.h.
struct Filter {
    double fast, slow, gain, bias;
    Filter(double source, double tolerance) {
        const double tip = 220000, adc = 1e6;
        const double first = 2210 + source*tip/(source+tip), second=2210;
        const double c = 15e-9*(1+tolerance);
        const double a = (1/first+1/second)/c, b = 1/second/c, d = (1/second+1/adc)/c;
        const double delta=std::hypot(a-d,2*b);
        fast = (a+d+delta)/2e6;
        slow = (a+d-delta)/2e6;
        gain = tip/(source+tip) * adc/(adc+first+second);
        bias = 2.25*(first+second)/(adc+first+second);
    }
    double step(double us) const {
        if (us<=0) return 0;
        return gain*(1-(fast*std::exp(-slow*us)-slow*std::exp(-fast*us))/(fast-slow));
    }
    uint16_t code(double us, double width, double volts) const {
        double v=bias+volts*(step(us)-step(us-width));
        return uint16_t(std::clamp(std::lround(32768+3200*v),0L,65535L));
    }
};

int main() {
    static_assert(s7::adcChannels==6);
    constexpr int phases=375;  // 0.5 us phase bins over one 187.5 us sample interval
    std::puts("jack,source_ohm,both_caps_pct,volts,pulse_us,detected,phases,detected_pct,last_detection_us");
    for(unsigned ch:{4u,5u}) for(int src:{0,1000,2000}) for(int c:{-5,0,5})
    for(double v:{1.,3.3,5.,10.}) for(int width:{50,100,150,200,250,300,500,1000}) {
        Filter f(src,c*.01);
        unsigned hits=0;
        double latest=-1;
        for(int i=0;i<phases;++i) {
            s7::Patch p;
            uint16_t word=uint16_t(0xfffc & ~(ch==4?8:4));
            for(int j=0;j<15;++j) p.in.scanWord(word);
            assert(p.in.canArm());
            // Pulse begins 0..187 us before the second sample on this channel.
            unsigned detected=0;
            for(unsigned tick=0;tick<96;++tick) {
                unsigned sel=tick%s7::adcChannels;
                double t=(int(tick)-int(ch)-6)*31.25+i*.5;
                p.tick(tick,0,sel,sel==ch ? f.code(t,width,v) : 32768);
                if(p.physical) {
                    assert(p.physical==(1u<<ch) && t>=0);
                    assert(ch==4 ? p.routed==15 && !p.rstFlash : p.rstFlash && p.routed==0);
                    latest=std::max(latest,t);
                    ++detected;
                }
                p.clearFlashes();
            }
            assert(detected<=1 && !(ch==4?p.globalClk:p.globalRst).high);
            hits+=detected;
        }
        if(v==1.) assert(!hits);
        if(v>=3.3 && width>=500) assert(hits==phases);
        std::printf("%s,%d,%d,%.1f,%d,%u,%d,%.2f,%.2f\n",ch==4?"CLK":"RST",src,c,v,width,hits,phases,100.*hits/phases,latest);
    }
}
