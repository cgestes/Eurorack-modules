// Reconstruct jack voltages from the synthetic meter data in check-eco.sh.
#include "instrument.h"
#include <cassert>
#include <cmath>
#include <cstdio>

using namespace performance;

int main() {
    constexpr double offsets[] = {0,.02,-.025,.04};
    constexpr double gains[] = {1,.98,1.02,1.005};
    Instrument s;
    s.arm.armed = true;
    for (int i = 0; i < 4; ++i) {
        auto &c = s.block.controls[i];
        auto verify = [&](double target) {
            double atJack = offsets[i]+gains[i]*(s.output(i)-32768)/3024.75;
            assert(std::abs(atJack-target) < .000171);
        };
        c = {{0,0,1},0,Processor,Rate};
        for (int note = -60; note <= 60; ++note) {
            c.cv = note/12.f;
            s.lane(i);
            verify(note/12.);
        }
        c = {{.5f,.5f,1},0,Envelope,Rate};
        for (int n = 0; n <= 1000; ++n) {
            s.pulse = n == 0 ? 1u<<i : 0;
            s.lane(i);
            verify(s.previous[i]);
        }
        verify(10);
        if (i == 1) assert(s.output(i) > 63015); // trim extends past nominal +10 V
    }
    puts("PASS ENV10 four measured-curve fixtures, 484 note targets and 4004 envelope samples");
}
