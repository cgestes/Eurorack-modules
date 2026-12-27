// Generated from plus.html by bank.mjs.
#pragma once
#include <string.h>
namespace bb {
struct Mods {
    int vstart = 0;
    int vend = 100;
    int vtime = 360;
    int resonance = 62;
    int formant = 0;
    int slide = 0;
    int interval = 12;
    int glide = 240;
    int metal = 100;
    int tail = 100;
    int attack = 0;
    int curve = 1;
    int rattle = 0;
    int closeat = 0;
    int choke = 12;
    int sendA = 0;
    int sendB = 0;
    int sendC = 0;
    int division = 2;
    int feedback = 52;
    int highpass = 125;
    int lowpass = 3700;
    int echo = 56;
    int sag = 0;
    int sagUs = 120000;
    int sagRoute = 1;
    int reanim = 0;
    int grind = 0;
    int profile = 0;
    int rfold = 80;
    int slope = 9;
    int motion = 100;
    int bite = 770;
    int heat = 2;
    int cut = 0;
    int push = 55;
    int split = 640;
    int body = 68;
    int teeth = 58;
    int tone = 6200;
    static constexpr int circuitCount = 13;
    bool set(const char* key, long v) {
        if (!strcmp(key, "vstart") && v >= 0 && v <= 100) { vstart = int(v); return true; }
        if (!strcmp(key, "vend") && v >= 0 && v <= 100) { vend = int(v); return true; }
        if (!strcmp(key, "vtime") && v >= 10 && v <= 1600) { vtime = int(v); return true; }
        if (!strcmp(key, "resonance") && v >= 0 && v <= 100) { resonance = int(v); return true; }
        if (!strcmp(key, "formant") && v >= 0 && v <= 100) { formant = int(v); return true; }
        if (!strcmp(key, "slide") && v >= 0 && v <= 2) { slide = int(v); return true; }
        if (!strcmp(key, "interval") && v >= -19 && v <= 24) { interval = int(v); return true; }
        if (!strcmp(key, "glide") && v >= 1 && v <= 900) { glide = int(v); return true; }
        if (!strcmp(key, "metal") && v >= 5 && v <= 500) { metal = int(v); return true; }
        if (!strcmp(key, "tail") && v >= 5 && v <= 500) { tail = int(v); return true; }
        if (!strcmp(key, "attack") && v >= 0 && v <= 1500) { attack = int(v); return true; }
        if (!strcmp(key, "curve") && v >= 1 && v <= 4) { curve = int(v); return true; }
        if (!strcmp(key, "rattle") && v >= 0 && v <= 100) { rattle = int(v); return true; }
        if (!strcmp(key, "closeat") && v >= 0 && v <= 1800) { closeat = int(v); return true; }
        if (!strcmp(key, "choke") && v >= 1 && v <= 180) { choke = int(v); return true; }
        if (!strcmp(key, "sendA") && v >= 0 && v <= 100) { sendA = int(v); return true; }
        if (!strcmp(key, "sendB") && v >= 0 && v <= 100) { sendB = int(v); return true; }
        if (!strcmp(key, "sendC") && v >= 0 && v <= 100) { sendC = int(v); return true; }
        if (!strcmp(key, "division") && v >= 0 && v <= 3) { division = int(v); return true; }
        if (!strcmp(key, "feedback") && v >= 0 && v <= 90) { feedback = int(v); return true; }
        if (!strcmp(key, "highpass") && v >= 20 && v <= 1200) { highpass = int(v); return true; }
        if (!strcmp(key, "lowpass") && v >= 180 && v <= 16000) { lowpass = int(v); return true; }
        if (!strcmp(key, "echo") && v >= 0 && v <= 100) { echo = int(v); return true; }
        if (!strcmp(key, "sag") && v >= -300 && v <= 300) { sag = int(v); return true; }
        if (!strcmp(key, "sagUs") && v >= 20 && v <= 2000000) { sagUs = int(v); return true; }
        if (!strcmp(key, "sagRoute") && v >= 0 && v <= 2) { sagRoute = int(v); return true; }
        if (!strcmp(key, "reanim") && v >= 0 && v <= 1) { reanim = int(v); return true; }
        if (!strcmp(key, "grind") && v >= 0 && v <= 1) { grind = int(v); return true; }
        if (!strcmp(key, "profile") && v >= 0 && v <= 8) { profile = int(v); return true; }
        if (!strcmp(key, "rfold") && v >= 0 && v <= 100) { rfold = int(v); return true; }
        if (!strcmp(key, "slope") && v >= 2 && v <= 60) { slope = int(v); return true; }
        if (!strcmp(key, "motion") && v >= 0 && v <= 100) { motion = int(v); return true; }
        if (!strcmp(key, "bite") && v >= 60 && v <= 12000) { bite = int(v); return true; }
        if (!strcmp(key, "heat") && v >= 0 && v <= 36) { heat = int(v); return true; }
        if (!strcmp(key, "cut") && v >= -18 && v <= 0) { cut = int(v); return true; }
        if (!strcmp(key, "push") && v >= 0 && v <= 100) { push = int(v); return true; }
        if (!strcmp(key, "split") && v >= 120 && v <= 3500) { split = int(v); return true; }
        if (!strcmp(key, "body") && v >= 0 && v <= 100) { body = int(v); return true; }
        if (!strcmp(key, "teeth") && v >= 0 && v <= 100) { teeth = int(v); return true; }
        if (!strcmp(key, "tone") && v >= 800 && v <= 14000) { tone = int(v); return true; }
        return false;
    }
};
} // namespace bb
