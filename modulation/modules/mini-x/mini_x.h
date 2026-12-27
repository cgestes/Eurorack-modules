#pragma once
#include <stdint.h>

// Portable behaviour shared by the preview and a future scanner. Timing is in
// voice samples. Drive U12 once per frame after SPI0 converter transactions.
namespace mini_x {
enum GateMode { Fall, Rise, Clock, Window };
struct Input {
    float depth[2] = {};
    float volts = 0;
    bool patched = false;
    float contribution(int i) const { return patched ? depth[i] * volts : 0.f; }
};
struct Gates {
    unsigned remaining[2] = {};
    uint8_t run(uint8_t frame, int i, GateMode mode, bool fall, bool rise, bool clock, float output,
                unsigned sampleRate) {
        const uint8_t bit = 1u << (6 + i);
        const bool fire = mode == Fall ? fall : mode == Rise ? rise : mode == Clock && clock;
        if (fire)
            remaining[i] = sampleRate / 100; // 10 ms, retriggerable
        if (mode == Window)
            remaining[i] = 0;
        const bool high = mode == Window ? (output > 2.5f || output < -2.5f) : remaining[i] > 0;
        if (remaining[i])
            --remaining[i];
        return high ? frame | bit : frame & ~bit;
    }
};
} // namespace mini_x
