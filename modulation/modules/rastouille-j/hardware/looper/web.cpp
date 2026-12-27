#include "gesture.h"
using namespace gesture;
// Keep the blank take in WASM BSS, out of the self-contained HTML payload.
alignas(Loop) static unsigned char storage[sizeof(Loop)];
void *operator new(__SIZE_TYPE__, void *p) noexcept {
    return p;
}
static Loop &tape = *reinterpret_cast<Loop *>(storage);
extern "C" {
void init() {
    new (storage) Loop;
}
void config(int d, int s, int tempo) {
    tape.configure(d, s, tempo);
}
int record(int n, int pad, int ext) {
    return tape.record(n, pad, ext);
}
void pulse() {
    tape.pulse();
}
void play() {
    tape.play();
}
void stop() {
    tape.stop();
}
void clear() {
    tape.clear();
}
void freeze(int on) {
    tape.frozen = on;
}
void writeMask(int mask) {
    tape.mask = mask & 15;
}
void offset(int on) {
    tape.offset = on;
}
void tick(float x, float y, float z, float p, int latched) {
    tape.tick({{x, y, z, p}}, latched);
}
float output(int i) {
    return tape.out.v[i & 3];
}
int size() {
    return tape.count;
}
int indexOfFrame() {
    return tape.index();
}
int mode() {
    return tape.mode;
}
int barCount() {
    return tape.bars;
}
int goal() {
    return tape.target;
}
unsigned char *memoryStart() {
    return tape.frames[0].bytes;
}
float trace(int i, int axis) {
    return i >= 0 && unsigned(i) < tape.count ? tape.frames[i].get(tape.pad).v[axis & 3] : 0;
}
void restore(unsigned n, unsigned bars, int pad, int ext) {
    if (n > 0 && n <= Capacity && bars <= 64) {
        tape.stop();
        tape.pad = pad;
        tape.bars = bars;
        tape.count = n;
        tape.external = ext;
        tape.play();
    }
}
}
extern "C" void setExternal(int v) {
    tape.external = v && tape.bars;
}
extern "C" void rewind() {
    tape.rewind();
}
