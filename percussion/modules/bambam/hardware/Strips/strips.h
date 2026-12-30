#pragma once
#include <stdint.h>

// 64 HP control card. The wiper order is Controls.csv, independent of the
// front panel's drawing order. The SPI adapter owns chip select and timing.
namespace strips {
constexpr unsigned banks = 6, wipers = 45;
static_assert(wipers <= 8*banks && wipers > 8*(banks-1));
struct Scan {
    uint16_t code[wipers]{};
    unsigned next = 0;
    // One conversion per call, outside the audio ISR. transfer24 asserts
    // CS for all 24 clocks. MCP3208, DS21298E Fig 6-1, SPI mode 0, MSB first.
    template<class Bus> bool step(Bus& bus) {
        const unsigned bank = next / 8, ch = next % 8;
        const uint32_t tx = (0x18u | ch) << 14;
        code[next] = uint16_t(bus.transfer24(bank,tx) & 4095u);
        if (++next < wipers) return false;
        next = 0;
        return true;
    }
};

// A mapped change or patch recall sets a new target for pickup. Only
// a crossing or arrival in the pickup window transfers control to the pot.
struct Pickup {
    int last = -1;
    int target = 0;
    bool live = false;
    void arm(int code) { target = code; live = false; }
    bool update(int code) {
        const bool crossed = last >= 0 && ((last < target && code >= target) ||
                                           (last > target && code <= target));
        const int difference = code-target;
        last = code;
        if (!live && !crossed && (difference < -8 || difference > 8)) return false;
        live = true;
        if (difference > -3 && difference < 3 && code && code != 4095) return false;
        if (code == target) return false;
        target = code;
        return true;
    }
};

struct Selectors {
    // Active contacts after debouncing, with the centre SAG position open.
    // Read again after recall, before publishing any parameter edits.
    bool fonderie = false, split = false;
    uint8_t sag = 1;
    void read(bool foldAlt, bool grindAlt, bool pre, bool band) {
        fonderie = foldAlt;
        split = grindAlt;
        if (!(pre && band)) sag = pre ? 0 : band ? 2 : 1;
    }
    template<class Modes> void apply(Modes& m) const {
        m.reanim = fonderie; m.grind = split; m.sagRoute = sag;
    }
};

// All gains are linear, 0..1. Convert to calibrated VCA control voltages
// only after this step. The sub cell takes a post-Level sine on lane B.
// External inserts replace the effect source, never the dry or sub source.
struct Gains { float dry, fold, grind, sub; };
inline Gains balance(bool on, bool fx, float trim, float dist, float grind,
                     bool cleanB=false, float subLevel=0) {
    if (!on) return {};
    const auto left = [](float x) { return x < .5f ? 1.f : 2.f*(1.f-x); };
    const auto right = [](float x) { return x > .5f ? 1.f : 2.f*x; };
    const float wet = fx ? trim*right(dist) : 0;
    return {fx ? trim*left(dist) : trim, wet*left(grind), wet*right(grind),
            cleanB ? subLevel : 0};
}
} // namespace strips
