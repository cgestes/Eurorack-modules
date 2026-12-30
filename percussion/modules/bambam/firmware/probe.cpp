#include "Bambam/player.h"
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

using namespace bb;
using Timer = std::chrono::steady_clock;
struct Stereo {
    int16_t l, r;
};
static Sample cache[maxFrames];

static std::vector<Stereo> render(Player& player, const Control& ctl, int n) {
    std::vector<Stereo> data(n);
    for (int j = 0; j < n; j += 128) {
        int16_t l[128], r[128];
        const int count = std::min(n - j, 128);
        player.block(ctl, l, r, count);
        for (int k = 0; k < count; k++)
            data[j + k] = {l[k], r[k]};
    }
    return data;
}

static void testTransport() {
    Slot a{}, b{};
    Player player(cache);
    a.program.prepare(patches[16]);
    // A default-initialized key must never read uninitialized cache memory.
    Player cold(cache);
    cold.hit({&a, false, true, 127});
    assert(cold.repeats == 0);
    a.revision = 1;
    b.program.prepare(patches[14]);
    b.revision = 2;
    const int n = a.program.frames, m = b.program.frames;
    Control ctl{&a, true, true, 127};
    auto ref = render(player, ctl, 2 * n + 123);
    assert(player.hits == 3 && player.repeats == 2);
    // Trigger a different sound while playing, abort its cache fill, then restart.
    ctl.slot = &b;
    ctl.loop = false;
    player.hit(ctl);
    render(player, ctl, 257);
    player.hit(ctl);
    auto hit = render(player, ctl, m + 128);
    assert(player.repeats == 2);
    for (int i = m; i < m + 128; i++)
        assert(!hit[i].l && !hit[i].r);
    player.hit(ctl);
    auto again = render(player, ctl, m);
    assert(player.repeats == 3);
    assert(!memcmp(hit.data() + 32, again.data() + 32, (m - 32) * sizeof(Stereo)));
    // No half-updated program at a loop boundary.
    ctl.slot = &a;
    ctl.loop = true;
    auto first = render(player, ctl, n - 17);
    ctl.slot = &b;
    auto second = render(player, ctl, 17 + m);
    assert(!memcmp(first.data(), ref.data(), (n - 17) * sizeof(Stereo)));
    assert(!memcmp(second.data(), ref.data() + n - 17, 17 * sizeof(Stereo)));
    assert(!memcmp(second.data() + 17, again.data(), m * sizeof(Stereo)));
    ctl.velocity = 67;
    player.hit(ctl);
    auto quiet = render(player, ctl, 299);
    for (int i = 32; i < 299; i++) {
        const int m = (again[i].l + again[i].r) / 2;
        const int s = (again[i].l - again[i].r) / 2;
        assert(quiet[i].l + quiet[i].r == 2 * (m * 67 / 127));
        assert(quiet[i].l - quiet[i].r == 2 * (s * 67 / 127));
    }
    ctl.loop = false;
    player.stop();
    auto silence = render(player, ctl, 512);
    for (int i = 31; i < 512; i++)
        assert(!silence[i].l && !silence[i].r);
}

// A stacked sine must stay close to the ordinary float path in both channels.
// Exercise every active voice, including the first 32 samples and tail.
static void testStacks(const Program& program, bool stress, const std::vector<Stereo>& live) {
    Slot reference{program, 1};
    bool optimized = false;
    for (Layer& layer : reference.program.layer) {
        if (stress) assert(layer.voices == 9 && layer.sineStack);
        optimized |= layer.sineStack;
        layer.sineStack = false;
    }
    if (!optimized) return;
    Player player(cache);
    auto baseline = render(player, {&reference, true, false, 127}, program.frames);
    for (int i = 0; i < program.frames; ++i) {
        assert(std::abs(live[i].l - baseline[i].l) <= 4);
        assert(std::abs(live[i].r - baseline[i].r) <= 4);
    }
}

static void benchmark(int id, int rounds, bool cached) {
    Slot slot{};
    slot.program.prepare(patches[id], factoryMods(id));
    slot.revision = 1;
    Control ctl{&slot, true, cached, 127};
    Player player(cache);
    const int n = slot.program.frames;
    render(player, ctl, n); // warm-up, including the first cache fill
    const int blocks = (rounds * n + 127) / 128;
    std::vector<double> times(blocks);
    unsigned checksum = 0;
    for (int i = 0; i < blocks; i++) {
        int16_t l[128], r[128];
        const auto start = Timer::now();
        player.block(ctl, l, r, 128);
        times[i] = std::chrono::duration<double, std::nano>(Timer::now() - start).count() / 128;
        for (int j = 0; j < 128; j++)
            checksum = 31 * checksum + unsigned(l[j]) + 3 * unsigned(r[j]);
    }
    std::sort(times.begin(), times.end());
    double sum = 0;
    for (double t : times)
        sum += t;
    printf("%-13s %-5s mean %6.1f  p50 %6.1f  p99 %6.1f  max %7.1f ns/frame, checksum %08x\n",
           patches[id].name, cached ? "cache" : "live", sum / blocks, times[blocks / 2],
           times[blocks * 99 / 100], times.back(), checksum);
}

int main(int argc, char** argv) {
    fprintf(stderr, "Rate %d | %d patches | Program %zu bytes | Engine %zu bytes\n", rate, patchCount,
            sizeof(Program), sizeof(Engine));
    if (argc > 1) {
        for (int id : {14, 16, 70, 80, 96, 112, patchCount - 1})
            for (bool cached : {false, true})
                benchmark(id, std::max(1, atoi(argv[1])), cached);
        return 0;
    }
    testTransport();
    Slot slot{};
    Engine engine{};
    Player player(cache);
    const int stock = patchCount + Mods::circuitCount;
    // Demo 32 sends to both processors. Compare all switch positions with the editor.
    for (int id = 0; id < stock + 12; id++) {
        Patch patch{};
        Mods mods{};
        if (id < patchCount) { patch = patches[id]; mods = factoryMods(id); }
        else {
            int base;
            assert(demo(id < stock ? 21 + id - patchCount : 32, base, patch, mods));
            if (id >= stock) {
                linkFracasPots(patch, mods);
                const int variant = id - stock;
                mods.reanim = variant & 1;
                mods.grind = (variant >> 1) & 1;
                mods.sagRoute = variant / 4;
            }
        }
        slot.program.prepare(patch, mods);
        slot.revision = id + 1;
        Control ctl{&slot, true, true, 127};
        const int n = slot.program.frames;
        assert(n == slot.program.cycle); // Factory hits all fit their beat.
        assert(n > 0 && n <= maxFrames);
        engine.start(slot.program);
        std::vector<Frame> data(n);
        engine.render(data.data(), n);
        assert(!engine.active());
        engine.start(slot.program);
        // Vary the batch boundary across every layer onset and loop.
        for (int k = 0; k < n; k += 13) {
            Frame alt[13];
            const int count = std::min(13, n - k);
            engine.render(alt, count);
            for (int j = 0; j < count; ++j) {
                const auto f = data[k + j], y = alt[j];
                assert(f.mid == y.mid && f.side == y.side && std::isfinite(y.mid) && std::isfinite(y.side));
            }
        }
        // PCM from the actual player, across callbacks that straddle the beat.
        const auto repeats = player.repeats;
        auto stereo = render(player, ctl, 2 * n);
        if (memcmp(stereo.data(), stereo.data() + n, n * sizeof(Stereo))) {
            fprintf(stderr, "Repeat mismatch %s\n", patch.name);
            return 1;
        }
        assert(player.repeats == repeats + !slot.program.dynamic() && player.limited == 0);
        ctl.cache = false;
        auto live = render(player, ctl, n);
        assert(!memcmp(stereo.data(), live.data(), n * sizeof(Stereo)));
        testStacks(slot.program, id == patchCount - 1, live);
        fwrite(data.data(), sizeof(Frame), n, stdout);
        fwrite(live.data(), sizeof(Stereo), n, stdout);
        // Longest and shortest loop, maximum fold and gap, exact mono.
        for (int tempo : {100, 260}) {
            Patch edit = patch;
            edit.bpm = tempo;
            edit.stereo.width = 0;
            edit.fold.gain = 100;
            edit.bass.gap = 65;
            slot.program.prepare(edit, mods);
            auto mono = render(player, ctl, slot.program.cycle);
            for (auto f : mono)
                assert(f.l == f.r);
        }
    }
}
