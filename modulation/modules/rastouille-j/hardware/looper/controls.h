#pragma once
#include "gesture.h"
#include <math.h>
namespace gesture {
struct Calibration {
    int low[3]{0, 0, 0}, mid[3]{2048, 2048, 2048}, high[3]{4095, 4095, 4095};
    void begin(const int *k) {
        for (int i = 0; i < 3; i++)
            low[i] = mid[i] = high[i] = k[i];
    }
    void move(const int *k) {
        for (int i = 0; i < 3; i++) {
            if (k[i] < low[i])
                low[i] = k[i];
            if (k[i] > high[i])
                high[i] = k[i];
        }
    }
    bool good() const {
        for (int i = 0; i < 3; i++)
            if (mid[i] - low[i] < 150 || high[i] - mid[i] < 150)
                return false;
        return true;
    }
    Point read(const int *k) const {
        Point p{};
        for (int i = 0; i < 3; i++) {
            int d = k[i] - mid[i], span = d < 0 ? mid[i] - low[i] : high[i] - mid[i];
            int dead = span / 25;
            p.v[i] = d > dead    ? bounded(float(d - dead) / (span - dead))
                     : d < -dead ? bounded(float(d + dead) / (span - dead))
                                 : 0;
        }
        return p;
    }
};
struct Cap {
    bool armed = false, state = false, raw = false;
    unsigned count = 0;
    bool press(int value) {
        bool on = value > 2252 || (raw && value >= 819);
        if (raw != on) {
            count = 0;
            raw = on;
        }
        if (count < 12 && ++count == 12) {
            state = on;
            if (!on)
                armed = true;
            else if (armed) {
                armed = false;
                return true;
            }
        }
        return false;
    }
};
// The two CV inputs scale pairs of lanes. An empty pair normals to +5 V.
inline Point map(Point p, bool vector, float a = 5, float b = 5) {
    float x = p.v[0], y = p.v[1], z = p.v[2];
    float r = bounded(sqrtf(x * x + y * y), 0, 1);
    Point q{{x, y, z, r}};
    if (vector) {
        float sn = sinf(z * 1.57079633f), cs = cosf(z * 1.57079633f);
        float u = x * cs + y * sn, v = y * cs - x * sn, scale = fmaxf(fabsf(u), fabsf(v));
        float k = scale > 1e-6f ? r / scale : 0;
        u *= k;
        v *= k;
        q = {{(1 - u) * (1 + v) * .25f, (1 + u) * (1 + v) * .25f, (1 - u) * (1 - v) * .25f,
              (1 + u) * (1 - v) * .25f}};
    }
    for (unsigned i = 0; i < 4; i++)
        q.v[i] = bounded(q.v[i] * (i < 2 ? a : b), -5, 5);
    return q;
}
struct Ramp {
    int32_t code[4]{32768 << 8, 32768 << 8, 32768 << 8, 32768 << 8}, inc[4]{};
    void aim(Point volts) {
        for (int i = 0; i < 4; i++) {
            int target = int((volts.v[i] + 5.f) * 6553.5f + .5f);
            inc[i] = ((target << 8) - code[i]) / 128;
        }
    }
    uint16_t get(unsigned i) {
        code[i] += inc[i];
        return uint16_t(code[i] >> 8);
    }
    void mute() {
        for (int i = 0; i < 4; i++) {
            code[i] = 32768 << 8;
            inc[i] = 0;
        }
    }
};
} // namespace gesture
