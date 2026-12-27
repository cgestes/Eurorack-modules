// Rastouille S7.4. Isolated pulse and two-pulse rearm study. See README.md.
#include <cstdint>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
#ifdef NDEBUG
#error Run with assertions enabled
#endif
constexpr int bins = 2;  // sample phase bins per us
constexpr int period = 250 * bins;
constexpr double tau = 1e6 * 0.643594253 / (2 * 3.141592654 * 15000); // us

// State variables in volts. Simulate once and subsample at each possible phase.
// Representative channels 0 and 6 are hypothetical trigger modes. 4 and 5 are real.
std::vector<uint16_t> samples(unsigned ch, double src, double c1pct, double c2pct,
        double volts, int high, int gap, int substeps, bool internalFilter) {
    const bool timing = ch==4 || ch==5, x = ch>=6;
    const double tip = timing ? 220e3 : 2.2e6;
    const double r1 = 2210 + (x ? src : src*tip/(src+tip));
    const double top = volts * (x ? 1 : tip/(src+tip));
    const double c1 = (x ? .0022 : .015) * (1+c1pct/100); // uF
    const double c2 = (x ? .022 : .015) * (1+c2pct/100);
    const double dt = 1.0 / (bins*substeps); // us
    const int end = gap ? 2*high+gap : high;
    std::vector<uint16_t> out;
    double a=0, b=0, follower=0, u=0, v=0;
    for(int k=-1500*bins; k<(end+1500)*bins; ++k) {
        if(k>=0) out.push_back(uint16_t(std::clamp(
                std::lround(32768+3200*(internalFilter ? v : b)),0L,65535L)));
        const bool on = (k>=0 && k<high*bins) ||
                        (gap && k>=(high+gap)*bins && k<end*bins);
        for(int j=0;j<substeps;++j) {
            double i1 = ((on ? top : 0)-a)/r1 - (x ? a/tip : 0);
            double i2 = ((timing ? a : follower)-b)/2210;
            v += (u-v)*dt/tau;
            u += (b-u)*dt/tau;
            follower += std::clamp(a-follower, -.4*dt,.4*dt);
            a += (i1-(timing ? i2 : 0))*dt/c1;
            b += (i2+(2.25-b)/1e6)*dt/c2;
        }
    }
    return out;
}

// Historical ADC-only comparison. CLK/RST had two series resistors before
// the converter, unlike the buffered S7.5 inputs. Keep its transfer function.
constexpr int milliVolts(unsigned channel, uint16_t raw) {
    const int r = (channel == 4 || channel == 5) ? 4420 : 2210;
    const int64_t mv16 = int64_t(int(raw) - 32768) * 5 * (1000000 + r) - 16LL * 2250 * r;
    const int64_t corrected = channel >= 6 ? mv16 * 2202210 / 2200000 : mv16;
    return int((corrected + (corrected >= 0 ? 8000000 : -8000000)) / 16000000);
}

// Start with a settled, low input. Count a rise at 2 V, rearm below 0.8 V.
int sweep(unsigned ch, const std::vector<uint16_t>& data, int stride, int wanted) {
    int hits = 0;
    for (int phase = 0; phase < stride; ++phase) {
        bool high = false;
        int count = 0;
        for (size_t k = phase; k < data.size(); k += stride) {
            bool next = milliVolts(ch, data[k]) >= (high ? 800 : 2000);
            count += next && !high;
            high = next;
        }
        assert(!high && count <= wanted);
        hits += count == wanted;
    }
    return hits;
}

int main(int argc, char**) {
    // Extra arguments halve the integration step, then bypass the ADC filter.
    std::puts("jack,ohms,c1_pct,c2_pct,volts,high_us,gap_us,rate_hz,hits,phases,percent");
    for(unsigned ch:{0u,6u,4u,5u}) for(int src:{0,1000,2000})
    for(int a:{-5,0,5}) for(int b:{-5,0,5})
    for(double v:{1.,3.3,5.,9.,10.}) for(int high:{50,100,200,250,300,500,1000})
    for(int gap:{0,50,100,200,250,300,500,1000}) {
        if(gap && high!=1000 && !(high==500 && gap==500)) continue;
        auto data=samples(ch,src,a,b,v,high,gap,argc>1?40:20,argc<3);
        for(int rate:{4000,8000,16000}) {
            if(rate>4000 && (src!=1000 || a || b)) continue;
            const int phases=bins*1000000/rate;
            int hits=sweep(ch,data,phases,gap?2:1);
            if(v==1.) assert(!hits);
            std::printf("%s,%d,%d,%d,%.1f,%d,%d,%d,%d,%d,%.2f\n",
                ch==0 ? "CV1-4" : ch==6 ? "CV5-6" : ch==4 ? "CLK" : "RST",
                src,a,b,v,high,gap,rate,hits,phases,100.*hits/phases);
        }
    }
}
