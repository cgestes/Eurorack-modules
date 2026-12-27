#pragma once
#include <stdint.h>

// Screen interface shared by the RP2350, browser and host test. ASCII plus
// > arrow, * multiply, / divide, ~ separator, @ play, # stop and = plus/minus.
struct View {
    uint8_t pattern, bar, beat, bars, fraction, highlight;
    char length[64], next[64], source[64], tempo[64], destination[64], target[64], message[64];
};
static_assert(sizeof(View)==454);
constexpr int W=160,H=128;
extern "C" View* view();
extern "C" const uint16_t* pixels();
extern "C" int render(); // 0 OK, nonzero if there is invalid or clipped content
