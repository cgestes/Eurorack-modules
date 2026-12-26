#pragma once
#include "gesture.h"
#include <string.h>
namespace gesture {
// One spare allows a new version to be committed before retiring the old.
// Each record has a reservation page, a commit page, then the actual frames.
constexpr uint32_t Slots = 12, Blocks = Slots + 1, Block = 40 * 4096, Page = 256, Data = 2 * Page;
constexpr uint32_t Owner = 0x314a5452u, Seal = 0x534a4c31u;
struct Meta {
    uint32_t seal, slot, generation, count, bars, bpm, dir, speed, crc;
};
static_assert(sizeof(Meta) == 36 && Capacity * sizeof(Frame) + Data <= Block);
inline uint32_t checksum(uint32_t c, const uint8_t *data, unsigned n) {
    while (n--) {
        c ^= *data++;
        for (int i = 0; i < 8; i++)
            c = (c >> 1) ^ ((0 - (c & 1)) & 0xedb88320u);
    }
    return c;
}
inline uint32_t check(const Meta &m, const uint8_t *bytes) {
    auto h = checksum(~0u, reinterpret_cast<const uint8_t *>(&m), sizeof(m) - 4);
    return ~checksum(h, bytes, m.count * sizeof(Frame));
}
template <class Media> struct Bank {
    Media &media;
    int found[Slots];
    uint32_t latest = 0;
    int spare = -1;
    Meta header(unsigned b) const {
        Meta m;
        memcpy(&m, media.read(b) + Page, sizeof(m));
        return m;
    }
    bool valid(unsigned b, Meta m) const {
        return m.seal == Seal && m.slot < Slots && m.generation && m.count && m.count <= Capacity &&
               m.bars <= 64 && m.bpm >= 30 && m.bpm <= 300 && m.dir <= 2 && m.speed <= 4 &&
               check(m, media.read(b) + Data) == m.crc;
    }
    void scan() {
        bool available[Blocks]{};
        latest = 0;
        spare = -1;
        for (auto &k : found)
            k = -1;
        for (unsigned b = 0; b < Blocks; b++) {
            const uint8_t *block = media.read(b);
            uint32_t id;
            memcpy(&id, block, sizeof(id));
            if (id == ~0u) {
                unsigned i = 0;
                while (i < Block && block[i] == 255)
                    ++i;
                available[b] = i == Block; // Never reclaim an unknown non-blank partition.
                continue;
            }
            if (id != Owner || memcmp(block + 4, "RASTOUILLE J1", 13))
                continue;
            available[b] = true;
            auto m = header(b);
            if (!valid(b, m))
                continue;
            int &f = found[m.slot];
            if (f < 0 || m.generation > header(f).generation)
                f = b;
            if (m.generation > latest)
                latest = m.generation;
        }
        for (int f : found)
            if (f >= 0)
                available[f] = false;
        for (unsigned i = 0; i < Blocks; i++) {
            int b = (latest + i) % Blocks;
            if (available[b]) {
                spare = b;
                break;
            }
        }
    }
    bool load(unsigned slot, Loop &t) {
        if (slot >= Slots || found[slot] < 0)
            return false;
        int b = found[slot];
        auto m = header(b);
        if (!valid(b, m))
            return false;
        t.clear();
        t.pad = false;
        t.count = m.count;
        t.bars = m.bars;
        t.external = false;
        memcpy(t.frames, media.read(b) + Data, m.count * sizeof(Frame));
        t.configure(m.dir, m.speed, m.bpm);
        t.rewind();
        return true;
    }
    bool save(unsigned slot, const Loop &t) {
        if (slot >= Slots || t.mode != Live || !t.count || t.pad || latest == ~0u || spare < 0)
            return false;
        unsigned b = spare;
        Meta m{Seal, slot, latest + 1, t.count, t.bars, t.bpm, t.dir, t.speed, 0};
        auto raw = reinterpret_cast<const uint8_t *>(t.frames);
        m.crc = check(m, raw);
        alignas(4) uint8_t pg[Page]{};
        memcpy(pg, &Owner, 4);
        memcpy(pg + 4, "RASTOUILLE J1", 13);
        if (!media.erase(b) || !media.write(b, 0, pg, Page))
            return false;
        unsigned length = t.count * sizeof(Frame), full = length - length % Page;
        if (full && !media.write(b, Data, raw, full))
            return false;
        if (full < length) {
            memset(pg, 0xff, Page);
            memcpy(pg, raw + full, length - full);
            if (!media.write(b, Data + full, pg, Page))
                return false;
        }
        if (memcmp(media.read(b) + Data, raw, length))
            return false;
        memset(pg, 0xff, Page);
        memcpy(pg, &m, sizeof(m));
        if (!media.write(b, Page, pg, Page))
            return false;
        scan();
        return found[slot] == int(b);
    }
};
} // namespace gesture
