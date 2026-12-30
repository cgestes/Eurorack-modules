// Generated from BAMBAM Strips and BAMBAM+ by bank.mjs.
#pragma once
#include <string.h>
namespace bb {
struct Mods {
    int sub = -1; // Legacy patches follow B Dry until Sub Level is edited.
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
    int* field(const char* key, long v) {
        if (!strcmp(key, "sub") && v >= 0 && v <= 100) return &sub;
        if (!strcmp(key, "vstart") && v >= 0 && v <= 100) return &vstart;
        if (!strcmp(key, "vend") && v >= 0 && v <= 100) return &vend;
        if (!strcmp(key, "vtime") && v >= 10 && v <= 1600) return &vtime;
        if (!strcmp(key, "resonance") && v >= 0 && v <= 100) return &resonance;
        if (!strcmp(key, "formant") && v >= 0 && v <= 100) return &formant;
        if (!strcmp(key, "slide") && v >= 0 && v <= 2) return &slide;
        if (!strcmp(key, "interval") && v >= -19 && v <= 24) return &interval;
        if (!strcmp(key, "glide") && v >= 1 && v <= 900) return &glide;
        if (!strcmp(key, "metal") && v >= 5 && v <= 500) return &metal;
        if (!strcmp(key, "tail") && v >= 5 && v <= 500) return &tail;
        if (!strcmp(key, "attack") && v >= 0 && v <= 1500) return &attack;
        if (!strcmp(key, "curve") && v >= 1 && v <= 4) return &curve;
        if (!strcmp(key, "rattle") && v >= 0 && v <= 100) return &rattle;
        if (!strcmp(key, "closeat") && v >= 0 && v <= 1800) return &closeat;
        if (!strcmp(key, "choke") && v >= 1 && v <= 180) return &choke;
        if (!strcmp(key, "sendA") && v >= 0 && v <= 100) return &sendA;
        if (!strcmp(key, "sendB") && v >= 0 && v <= 100) return &sendB;
        if (!strcmp(key, "sendC") && v >= 0 && v <= 100) return &sendC;
        if (!strcmp(key, "division") && v >= 0 && v <= 3) return &division;
        if (!strcmp(key, "feedback") && v >= 0 && v <= 90) return &feedback;
        if (!strcmp(key, "highpass") && v >= 20 && v <= 1200) return &highpass;
        if (!strcmp(key, "lowpass") && v >= 180 && v <= 16000) return &lowpass;
        if (!strcmp(key, "echo") && v >= 0 && v <= 100) return &echo;
        if (!strcmp(key, "sag") && v >= -300 && v <= 300) return &sag;
        if (!strcmp(key, "sagUs") && v >= 20 && v <= 2000000) return &sagUs;
        if (!strcmp(key, "sagRoute") && v >= 0 && v <= 2) return &sagRoute;
        if (!strcmp(key, "reanim") && v >= 0 && v <= 1) return &reanim;
        if (!strcmp(key, "grind") && v >= 0 && v <= 1) return &grind;
        if (!strcmp(key, "profile") && v >= 0 && v <= 8) return &profile;
        if (!strcmp(key, "rfold") && v >= 0 && v <= 100) return &rfold;
        if (!strcmp(key, "slope") && v >= 2 && v <= 60) return &slope;
        if (!strcmp(key, "motion") && v >= 0 && v <= 100) return &motion;
        if (!strcmp(key, "bite") && v >= 60 && v <= 12000) return &bite;
        if (!strcmp(key, "heat") && v >= 0 && v <= 36) return &heat;
        if (!strcmp(key, "cut") && v >= -18 && v <= 0) return &cut;
        if (!strcmp(key, "push") && v >= 0 && v <= 100) return &push;
        if (!strcmp(key, "split") && v >= 120 && v <= 3500) return &split;
        if (!strcmp(key, "body") && v >= 0 && v <= 100) return &body;
        if (!strcmp(key, "teeth") && v >= 0 && v <= 100) return &teeth;
        if (!strcmp(key, "tone") && v >= 800 && v <= 14000) return &tone;
        return nullptr;
    }
};
} // namespace bb
