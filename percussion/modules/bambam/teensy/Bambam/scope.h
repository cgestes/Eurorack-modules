#pragma once
#include <stdint.h>

namespace bb {
// Bin the stereo envelope across hit boundaries within a USB block.
struct Scope {
    static constexpr int columns = 304;
    struct Bin {
        int16_t lo, hi;
    };
    struct Trace {
        Bin bins[columns];
        int gap;
    };
    Trace traces[2]{};
    unsigned complete = 0;
    int position = -1;
    int phase = 0, column = 0;
    Bin peak{};

    // Merge the already played part of this hit with the previous hit.
    // Called with audio interrupts masked. Leave drawing to the foreground.
    struct View {
        Trace last, live;
        int pos;
        Bin bin(int i, int target) const {
            if (i < pos && live.gap * columns / 100 == target) return live.bins[i];
            const int old = last.gap * columns / 100;
            if (old == target || (i < old && i < target)) return last.bins[i];
            // While an edit is pending, slide the old post-onset envelope
            // as a preview. Each new column replaces it with actual USB PCM.
            const int j = i - target + old;
            if (i < target || j >= columns) return {};
            return last.bins[j];
        }
    };
    void snapshot(View& view) const {
        view.pos = position;
        view.last = traces[(complete + 1) & 1];
        view.live = traces[complete & 1];
    }
    void begin(int gap) {
        traces[complete & 1].gap = gap;
        phase = column = 0;
        peak = {};
    }
    void record(const int16_t* left, const int16_t* right, int n, int frames) {
        auto& trace = traces[complete & 1];
        for (int i = 0; i < n; ++i) {
            const int16_t l = left[i], r = right[i];
            if (l < peak.lo) peak.lo = l;
            if (r < peak.lo) peak.lo = r;
            if (l > peak.hi) peak.hi = l;
            if (r > peak.hi) peak.hi = r;
            phase += columns;
            if (phase >= frames) {
                trace.bins[column++] = peak;
                peak = {};
                phase -= frames;
            }
        }
        position = column;
        if (column == columns) {
            ++complete;
            position = -1;
        }
    }
};
} // namespace bb
