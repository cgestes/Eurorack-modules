#include "controls.h"
#include "slots.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <algorithm>
using namespace gesture;
Loop l;
struct Flash {
    uint8_t bytes[Blocks][Block];
    int interrupt = -1;
    Flash() { memset(bytes, 255, sizeof(bytes)); }
    const uint8_t *read(int b) const { return bytes[b]; }
    bool erase(unsigned b) {
        if (interrupt-- == 0)
            return false;
        memset(bytes[b], 255, Block);
        return true;
    }
    bool write(unsigned b, unsigned i, const uint8_t *p, unsigned n) {
        assert(i + n <= Block && n % Page == 0 && i % Page == 0);
        if (interrupt-- == 0) {
            memcpy(bytes[b] + i, p, n / 3);
            return false;
        }
        memcpy(bytes[b] + i, p, n);
        return true;
    }
} media, snapshot;
float delta(float a, float b) {
    return fabsf(a - b);
}
int main() {
    assert(sizeof(l) <= 160 * 1024);
    printf("Loop RAM %zu, %u frames of %zu bytes\n", sizeof(l), Capacity, sizeof(Frame));
    for (int i = 0; i < 4096; i++) {
        float f = i / 2047.5f - 1;
        Point p = {{f, -f, f * .5f, (1 - f) / 2}};
        for (bool pad : {true, false}) {
            Frame g{};
            g.put(p, pad, i & 1);
            auto q = g.get(pad);
            for (int k = 0; k < (pad ? 4 : 3); k++)
                assert(delta(p.v[k], q.v[k]) < (pad ? .001f : .00025f));
            if (!pad)
                assert(((g.bytes[4] >> 4) & 1) == (i & 1));
        }
    }
    Point stick{{.4f, .1f, -.2f, .3f}};
    assert(l.record(0, false, false));
    for (unsigned i = 0; i < Capacity; i++) {
        assert(l.mode == Record);
        l.tick(stick);
    }
    assert(l.mode == Play && l.count == 32000 && l.index() == 0);
    for (unsigned i = 0; i < Capacity; i++)
        l.tick({});
    assert(l.index() == 0);
    l.configure(1, 2, 120);
    l.play();
    assert(l.index() == 31999);
    l.tick({});
    assert(l.index() == 31998);
    l.configure(2, 2, 120);
    l.play();
    for (int i = 0; i < 32000; i++)
        l.tick({});
    assert(l.index() == 31998);
    l.frozen = true;
    l.tick({});
    assert(l.index() == 31998);
    l.frozen = false;
    l.configure(0, 0, 120);
    l.play();
    for (int i = 0; i < 40; i++)
        l.tick({});
    assert(l.index() == 10);
    l.offset = true;
    l.tick(stick);
    assert(delta(l.out.v[0], .8) < .001f);
    l.configure(0, 4, 120);
    l.play();
    l.mask = 4;
    for (int i = 0; i < 8000; i++)
        l.tick({{0, 0, 1, 0}});
    for (auto &f : l.frames) {
        auto p = f.get(false);
        assert(delta(p.v[2], 1) < .0001f && delta(p.v[0], .4) < .001f && delta(p.v[1], .1) < .001f);
    }
    for (unsigned bpm = 30; bpm <= 300; bpm++) {
        l.configure(0, 2, bpm);
        for (unsigned n = 1; n <= 64; n++)
            assert(l.record(n, false, false) == (n * 240 <= 128 * bpm));
    }
    l.configure(0, 2, 120);
    l.record(64, false, false);
    assert(l.mode == Armed);
    l.pulse();
    for (int i = 0; i < 32000; i++)
        l.tick(stick);
    assert(l.count == 32000 && l.mode == Play && l.bars == 64);
    l.record(2, false, true);
    l.pulse();
    for (int beat = 0; beat < 8; beat++) {
        for (int k = 0; k < 120; k++)
            l.tick(stick);
        l.pulse();
    }
    assert(l.mode == Play && l.count == 960 && l.bars == 2);
    l.configure(0, 2, 125);
    for (int k = 0; k < 119; k++)
        l.tick({});
    l.pulse();
    assert(l.index() == 120);
    puts("PASS full loop, modes, independent overdub, freeze, live offset, internal and external clocks");
    Bank<Flash> bank{media};
    bank.scan();
    l.record(0, false, false);
    for (int i = 0; i < 32000; i++)
        l.tick(stick);
    l.stop();
    for (unsigned i = 0; i < Slots; i++) {
        l.frames[0].bytes[0] = i;
        assert(bank.save(i, l));
    }
    for (unsigned i = 0; i < Slots; i++) {
        assert(bank.load(i, l));
        assert(l.frames[0].bytes[0] == i);
    }
    snapshot = media;
    for (int fail = 0; fail < 4; fail++) {
        media = snapshot;
        bank.scan();
        l.frames[0].bytes[0] = 99;
        media.interrupt = fail;
        assert(!bank.save(0, l));
        bank.scan();
        assert(bank.load(0, l));
        assert(l.frames[0].bytes[0] == 0 || l.frames[0].bytes[0] == 99);
        for (unsigned j = 1; j < Slots; j++)
            assert(bank.load(j, l) && l.frames[0].bytes[0] == j);
    }
    media = snapshot;
    bank.scan();
    l.frames[0].bytes[0] = 99;
    assert(bank.save(0, l));
    media.bytes[bank.found[0]][Data + 99] ^= 1;
    bank.scan();
    assert(bank.load(0, l) && l.frames[0].bytes[0] == 0);
    media.bytes[bank.spare][0] = 42;
    bank.scan();
    assert(!bank.save(0, l));
    puts(
        "PASS all 12 slots at 128 s, interrupted replacement, corrupt payload fallback, foreign block guard");
    Ramp r;
    r.aim({{-5, 0, 2.5f, 5}});
    for (int i = 0; i < 128; i++) {
        for (int j = 0; j < 4; j++)
            r.get(j);
    }
    assert(r.code[0] == 0 && r.code[1] == 32768 * 256 && r.code[3] == 65535 * 256);
    auto v = map({{.7071068f, .7071068f, 1, 0}}, true);
    assert(v.v[3] > 4.99);
    v = map({{1, 0, -1, 0}}, false, 2, -4);
    assert(v.v[0] == 2 && v.v[2] == 4 && v.v[3] == -4);
    Cap button;
    for (int i = 0; i < 32; i++)
        assert(!button.press(2700));
    for (int i = 0; i < 32; i++)
        assert(!button.press(20));
    int rises = 0;
    for (int i = 0; i < 32; i++)
        rises += button.press(2700);
    assert(rises == 1);
    puts("PASS bipolar DAC ramps, vector/direct and CV split, release-before-press");
}
