#pragma once

namespace rastouille {
constexpr unsigned sampleRate = 8000;
// The input period is measured in 8 kHz samples. Negative entries are
// divisors. Keeping time as integer beat positions avoids a drift at x3.
constexpr int pingRates[] = {-8,-4,-3,-2,1,2,3,4,8};
constexpr int pingSlots = sizeof(pingRates)/sizeof(*pingRates);

struct PingClock {
    static constexpr unsigned maxInterval = 60*sampleRate;
    unsigned since = 0, interval = 0, within = 0, beat = 0;
    unsigned span = 0, stride = 1, position = 0;
    int slot = -1;
    bool armed = false;
    bool tick(bool pulse, float rate) {
        if (armed && since <= maxInterval) ++since;
        bool received = false;
        if (pulse && (!armed || since >= sampleRate/50)) {
            received = armed && since <= maxInterval;
            armed = true;
            if (received) interval = since;
            since = 0;
        }
        if (!interval) return false;

        // Predict beat boundaries from the last pair of pings when unplugged.
        // A slightly late edge corrects the expected beat without a second EOF.
        ++within;
        if (received || within >= interval) {
            bool correct = received && slot >= 0 && within <= interval/8;
            float zone = rate*pingSlots;
            bool changed = slot < 0 || zone < slot-.09f || zone > slot+1.09f;
            if (changed) slot = zone >= pingSlots ? pingSlots-1 : int(zone);
            int ratio = pingRates[slot];
            unsigned beats = ratio<0 ? unsigned(-ratio) : 1;
            stride = ratio>0 ? unsigned(ratio) : 1;
            span = interval*beats;
            if (changed) beat = 0;
            else if (!correct && ++beat >= beats) beat = 0;
            within = 0;
            position = beat*interval;
            return !beat && (!correct || changed);
        }
        position += stride;
        if (position < span) return false;
        position -= span;
        return true;
    }
    unsigned duration() const { return (span + stride - 1)/stride; }
};
}
