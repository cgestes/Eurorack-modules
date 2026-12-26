#include "mini_x.h"
#include <cassert>

int main() {
    using namespace mini_x;
    Input input = {{0.25f, 0.75f}, -4.f, false};
    for (int i = 0; i < 2; ++i)
        assert(input.contribution(i) == 0.f);
    input.patched = true;
    assert(input.contribution(0) == -1.f && input.contribution(1) == -3.f);
    for (unsigned f = 0; f < 256; ++f) {
        Gates out{};
        auto frame = uint8_t(f);
        for (int t = 0; t < 180; ++t) {
            // Gate 1 retriggers. Gate 2 starts and finishes independently.
            const auto priorGate2 = frame & 0x80;
            frame = out.run(frame, 0, Fall, t == 2 || t == 21, false, false, 0.f, 8000);
            assert((frame & 0x80) == priorGate2);
            frame = out.run(frame, 1, Rise, false, t == 12, false, 0.f, 8000);
            assert((frame & 0x3f) == (f & 0x3f));
            assert(bool(frame & 0x40) == (t >= 2 && t < 101));
            assert(bool(frame & 0x80) == (t >= 12 && t < 92));
        }
    }
}
