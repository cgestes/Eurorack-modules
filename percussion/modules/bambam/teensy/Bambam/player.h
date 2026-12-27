#pragma once
#include "engine.h"
#ifdef BB_PANEL
#include "scope.h"
#endif

namespace bb {
// Immutable until the foreground publishes the other slot.
struct Slot {
    Program program;
    uint32_t revision;
#ifdef BB_PANEL
    int gap;
#endif
};
struct Control {
    const Slot* slot;
    bool loop, cache;
    uint8_t velocity;
};

// Keep Mid and Side separate through velocity and retriggers. Rounding L and R
// independently would change the mono signal depending on the stereo width.
struct Sample {
    int16_t mid, side;
    void write(int16_t& left, int16_t& right) const {
        left = mid + side;
        right = mid - side;
    }
};
inline Sample scaled(Sample x, int velocity) {
    return {int16_t(x.mid * velocity / 127), int16_t(x.side * velocity / 127)};
}
inline Sample splice(Sample old, Sample next, int remaining) {
    auto mix = [remaining](int a, int b) { return int16_t((a * remaining + b * (32 - remaining)) / 32); };
    return {mix(old.mid, next.mid), mix(old.side, next.side)};
}

class Player {
    Engine engine{};
    Sample* const cache;
    Sample previous{}, cut{};
    int fade = 0, cursor = 0, length = 0, velocity = 127;
    // A nonzero fill key is published only on the last frame of an uninterrupted hit.
    uint32_t filling = 0, cached = 0;
    bool replay = false;
    uint32_t liveKey = 0;
    bool keys = false;

    void start(const Control& ctl) {
        const auto& slot = *ctl.slot;
        const uint32_t key = ctl.cache && !slot.program.dynamic() ? slot.revision : 0;
        liveKey = slot.revision;
        keys = false;
        replay = key && cached == key;
        filling = replay ? 0 : key;
        if (filling) cached = 0;
        if (replay)
            ++repeats;
        else
            engine.start(slot.program, ctl.loop);
        cursor = 0;
        length = ctl.loop ? slot.program.cycle : slot.program.frames + 9 * slot.program.echoLength;
        velocity = ctl.velocity;
#ifdef BB_PANEL
        scope.begin(slot.gap);
#endif
        ++hits;
    }

    Sample quantizeFrame(Frame f) {
        auto quantize = [](float x) {
            const float v = x * (32767 * .6f);
            return int(v + (v < 0 ? -.5f : .5f));
        };
        const int m = quantize(f.mid);
        int s = quantize(f.side);
        const int room = 32767 - (m < 0 ? -m : m);
        if (s > room || s < -room) {
            s = s < 0 ? -room : room;
            ++limited;
        }
        return {int16_t(m), int16_t(s)};
    }

public:
#ifdef BB_PANEL
    Scope scope;
#endif
    uint32_t hits = 0, repeats = 0, limited = 0;
    explicit Player(Sample* memory, float* delay = nullptr) : cache(memory) { engine.connect(delay); }
    void choke() {
        if (!replay && cursor < length) {
            filling = 0;
            engine.choke();
        }
    }
    void note(const Control& ctl, float ratio) {
        if (!keys || !liveKey || liveKey != ctl.slot->revision || cursor >= ctl.slot->program.cycle)
            hit(ctl);
        keys = true;
        engine.note(ratio);
    }
    void stop() {
        engine.clearDelay();
        keys = false;
#ifdef BB_PANEL
        scope.position = -1;
#endif
        cut = previous;
        fade = 32;
        cursor = length = 0;
        filling = 0;
    }
    void hit(const Control& ctl) {
        if (cursor < length || fade) {
            cut = previous;
            fade = 32;
        }
        start(ctl);
    }
    void block(const Control& ctl, int16_t* left, int16_t* right, int count) {
        while (count > 0) {
            if (cursor == length && ctl.loop) start(ctl);
            const int remaining = length - cursor;
            int n = count < remaining ? count : remaining;
            if (n > batchFrames) n = batchFrames;
            if (!n) {
                for (int i = 0; i < count; ++i) {
                    previous = fade ? splice(cut, {}, --fade) : Sample{};
                    previous.write(left[i], right[i]);
                }
                return;
            }

            // The common repeat path only needs the stereo matrix.
            if (replay && velocity == 127 && !fade) {
                for (int i = 0; i < n; ++i)
                    cache[cursor + i].write(left[i], right[i]);
                previous = cache[cursor + n - 1];
            } else {
                Frame rendered[batchFrames];
                if (!replay) engine.render(rendered, n);
                for (int i = 0; i < n; ++i) {
                    Sample x = replay ? cache[cursor + i] : quantizeFrame(rendered[i]);
                    if (filling) cache[cursor + i] = x;
                    if (velocity != 127) x = scaled(x, velocity);
                    if (fade) x = splice(cut, x, --fade);
                    x.write(left[i], right[i]);
                    previous = x;
                }
            }
#ifdef BB_PANEL
            scope.record(left, right, n, length);
#endif
            cursor += n;
            if (cursor == length && filling) cached = filling;
            left += n;
            right += n;
            count -= n;
        }
    }
};
} // namespace bb
