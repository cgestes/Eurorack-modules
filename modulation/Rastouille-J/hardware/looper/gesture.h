#pragma once
#include <stdint.h>

// Positions are recorded before mapping. One tick is 128 DAC frames.
namespace gesture {
constexpr unsigned Hz = 250, Capacity = 128 * Hz, One = 65536;
enum Mode { Live, Record, Play, Armed };
enum Direction { Forward, Reverse, Bounce };
struct Point {
    float v[4];
};
inline float bounded(float v, float lo = -1, float hi = 1) {
    return v < lo ? lo : v > hi ? hi : v;
}
struct Frame {
    uint8_t bytes[5];
    // Cap build preserves 12-bit positions plus the latch state. The study's
    // optional pressure variant shares the same 40 bits as four 10-bit fields.
    void put(Point p, bool pad, bool latch) {
        uint64_t bits = 0;
        for (unsigned i = 0; i < (pad ? 4u : 3u); i++) {
            int scale = pad ? 511 : 2047;
            float a = bounded(p.v[i]) * scale;
            unsigned n = unsigned(int(a + (a < 0 ? -.5f : .5f)) + scale);
            bits |= uint64_t(n) << ((pad ? 10 : 12) * i);
        }
        if (!pad && latch)
            bits |= 1ull << 36;
        for (unsigned i = 0; i < 5; i++)
            bytes[i] = bits >> (8 * i);
    }
    Point get(bool pad) const {
        uint64_t bits = 0;
        for (unsigned i = 0; i < 5; i++)
            bits |= uint64_t(bytes[i]) << (8 * i);
        Point p{};
        for (unsigned i = 0; i < (pad ? 4u : 3u); i++) {
            int scale = pad ? 511 : 2047;
            int k = int((bits >> ((pad ? 10 : 12) * i)) & (pad ? 1023 : 4095)) - scale;
            p.v[i] = bounded(float(k) * (pad ? 1.f / 511 : 1.f / 2047), i == 3 ? 0.f : -1.f);
        }
        return p;
    }
};
static_assert(sizeof(Frame) == 5, "Storage format must stay fixed");
struct Loop {
    Frame frames[Capacity];
    unsigned count = 0, target = 0, bars = 0, bpm = 120, quarters = 0;
    Mode mode = Live;
    Direction dir = Forward;
    unsigned speed = 2, mask = 0; // 1/4, 1/2, 1, 2, 4
    bool pad = false, frozen = false, offset = false, back = false, external = false;
    int64_t phase = 0, stride = One;
    Point out{};
    unsigned index() const { return unsigned(phase >> 16); }
    static unsigned sizeFor(unsigned n, unsigned tempo) {
        return n ? (n * 60000u + tempo / 2) / tempo : Capacity;
    }
    void rate() {
        stride = One;
        if (bars && count)
            stride = (int64_t(One) * count * bpm + 30000 * bars) / (60000 * bars);
        stride = (stride << speed) / 4;
    }
    void configure(unsigned d, unsigned s, unsigned tempo) {
        if (d > 2 || s > 4 || tempo < 30 || tempo > 300)
            return;
        if (d != dir)
            back = d == Reverse;
        dir = Direction(d);
        speed = s;
        bpm = tempo;
        rate();
    }
    void stop() {
        frozen = offset = false;
        mask = 0;
        phase = 0;
        if (mode == Record)
            bars = 0;
        mode = Live;
    }
    void clear() {
        stop();
        count = target = bars = 0;
        out = {};
    }
    bool record(unsigned n, bool pressure, bool ext) {
        if (n > 64 || sizeFor(n, bpm) > Capacity)
            return false;
        clear();
        pad = pressure;
        bars = n;
        target = sizeFor(n, bpm);
        quarters = 0;
        external = ext && n;
        mode = n ? Armed : Record;
        return true;
    }
    void rewind() {
        back = dir == Reverse;
        phase = back && count ? int64_t(count - 1) * One : 0;
        quarters = 0;
    }
    void play() {
        if (!count)
            return;
        if (mode == Record && count != target && !external)
            bars = 0;
        mode = Play;
        frozen = false;
        mask = 0;
        offset = false;
        rate();
        rewind();
        out = frames[index()].get(pad);
    }
    // Armed takes start on a quarter. External takes end on the actual
    // final edge, so accelerating a clock during capture still records N bars.
    void pulse() {
        if (mode == Armed) {
            mode = Record;
            quarters = 0;
            return;
        }
        if (mode == Record && external && count && ++quarters >= 4 * bars) {
            play();
            return;
        }
        if (mode != Play || !bars || !external || frozen)
            return;
        // Correct phase to the nearest quarter rather than accumulating drift.
        int64_t grid = (int64_t(count) * One << speed) / (16 * bars);
        if (!grid)
            return;
        int64_t span = int64_t(count) * One;
        int64_t p = back ? span - One - phase : phase;
        p = ((p + grid / 2) / grid) * grid;
        if (dir == Bounce && p >= span - One) {
            back = !back;
            p = 0;
        } else if (p >= span)
            p = 0;
        phase = back ? span - One - p : p;
        if (phase < 0)
            phase = 0;
    }
    void advance() {
        if (count < 2)
            return;
        int64_t span = int64_t(count) * One;
        phase += back ? -stride : stride;
        if (dir == Bounce) {
            int64_t end = span - One;
            while (phase < 0 || phase > end) {
                if (phase < 0) {
                    phase = -phase;
                    back = false;
                } else {
                    phase = 2 * end - phase;
                    back = true;
                }
            }
        } else {
            while (phase < 0)
                phase += span;
            while (phase >= span)
                phase -= span;
        }
    }
    void replace(unsigned pos, Point hand) {
        Point old = frames[pos].get(pad);
        for (unsigned i = 0; i < 4; i++)
            if (mask & (1u << i))
                old.v[i] = hand.v[i];
        frames[pos].put(old, pad, (frames[pos].bytes[4] & 16) != 0);
    }
    void tick(Point hand, bool latch = false) {
        if (mode != Play) {
            out = hand;
            if (mode == Record) {
                frames[count++].put(hand, pad, latch);
                if (count >= Capacity && external) {
                    if (quarters + 1 < 4 * bars || target + 2 < Capacity)
                        bars = 0;
                    play();
                } else if (count >= target && !external)
                    play();
            }
            return;
        }
        if (frozen)
            return;
        unsigned a = index(), b = a + 1 < count ? a + 1 : 0;
        float frac = (phase & 65535) * (1.f / 65536);
        Point left = frames[a].get(pad), right = frames[b].get(pad);
        for (unsigned i = 0; i < 4; i++) {
            float v = left.v[i] + frac * (right.v[i] - left.v[i]);
            out.v[i] =
                (mask & (1u << i)) ? hand.v[i] : bounded(v + (offset ? hand.v[i] : 0), i == 3 ? 0.f : -1.f);
        }
        if (mask) {
            replace(a, hand);
            // Write crossed samples too, including wraps and bounce turns.
            int64_t remain = stride;
            int64_t step = stride;
            while (remain > One) {
                stride = One;
                advance();
                replace(index(), hand);
                remain -= One;
            }
            stride = remain;
            advance();
            stride = step;
        } else
            advance();
    }
};
} // namespace gesture
