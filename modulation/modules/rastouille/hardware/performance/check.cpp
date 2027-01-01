#include "instrument.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>
using namespace performance;
int main() {
    Average average;
    for (int target : {-4000, 4000}) {
        int result = 0;
        for (int i = 0; i < 256; i++)
            assert(average.add(target + (i % 2 ? 7 : -7), result) == (i == 255));
        assert(result == target);
    }
    Instrument s;
    s7::Patch patch;
    auto scan = [&](int ms, bool edit = false, unsigned buttons = 0) {
        while (ms--) {
            patch.in.scanWord(~(buttons << 12));
            s.controls(patch.in, edit);
        }
    };
    scan(1200, true);
    assert(!s.arm.armed && s.output(2) == 32768);
    scan(35);
    scan(1000, true, 1);
    assert(!s.arm.armed);
    scan(50);
    scan(800, true);
    assert(!s.arm.armed);
    scan(100, true);
    assert(s.arm.armed);
    scan(50);
    scan(60, false, 1);
    assert(s.target() == -4);
#ifdef METER
    assert(s.output(0) == 6554);
#endif
    scan(60, false, 9);
    assert(s.target() == 0);
    scan(60, false, 8);
    assert(s.target() == 4);
#ifdef METER
    assert(s.output(2) == 58982);
#endif
    scan(60);
#ifndef METER
    // Releasing key four has selected its waveform. First hold returns
    // to the scopes without changing arm state. Meter has no such menu.
    assert(s.monitor.pinned);
    scan(850, true);
    assert(s.arm.armed && !s.monitor.pinned);
    scan(50);
#endif
    scan(850, true);
    assert(!s.arm.armed && s.output(0) == 32768);
    scan(50);
    for (unsigned a = 0; a < 8; ++a)
        for (unsigned b = 0; b < 2; ++b)
            s.knob(a, b, a == 0 ? 0 : 4095);
    s.controls(patch.in, false);
    auto &c = s.block.controls;
    assert(c[0].pot[Rate] == 0 && c[0].pot[Shape] == 0 && c[0].pot[Level] == 1);
    assert(s.extra.gain[3] == 1);
    s.input(0, 35977);
    assert(fabs(s.cv[0] - 1) < .01f);
    s.begin(patch, 0);
    assert(c[0].cv == 0);
    for (int i = 0; i < 16; ++i)
        patch.in.scanWord(0xffef);
    s.begin(patch, 0);
    assert(c[0].cv == s.cv[0]);
    for (int i = 0; i < 16; ++i)
        patch.in.scanWord(0xffee);
    s.input(6, 35977);
    s.begin(patch, 0);
    assert(fabs(c[0].cv - 2) < .02f);
    patch.rstFlash = true;
    s.previous[1] = 4;
    s.begin(patch, 0);
    assert(s.previous[1] == 0 && !patch.rstFlash);
    for (int mode = 0; mode < ModeCount; mode++) {
        for (auto &ch : c)
            ch.mode = Mode(mode);
        bool movement = false;
        for (unsigned t = 0; t < sampleRate; t++) {
            patch.routed = t % 800 == 0 ? 15 : 0;
            s.frames = t % samplesPerColumn;
            s.begin(patch, 0);
            for (int i = 0; i < 4; i++) {
                s.lane(i);
                const float lo = tenVolt(c[i].mode) ? 0.f : -5.f;
                assert(s.previous[i] >= lo && s.previous[i] <= lo + 10.f);
                assert(s.output(i) == 32768);
                movement |= s.dac[i] != 32768;
            }
            assert(!(s.indicators() & 0xf0));
            if (s.frames == samplesPerColumn - 1)
                for (auto &tr : s.block.traces)
                    tr = {};
        }
        assert(movement);
    }
    s.arm.armed = true;
    c[0].mode = Wave;
    for (int t = 0; t < 41; t++) {
        patch.routed = t == 0;
        s.begin(patch, 0);
        s.lane(0);
        assert(bool(s.indicators() & 16) == (t < 40));
    }
    puts("PASS held boot, key interlock, mute, meter targets, mux, ADC, plug normals, reset, five "
         "modes, 160000 lane updates and 5 ms EOR");
}
