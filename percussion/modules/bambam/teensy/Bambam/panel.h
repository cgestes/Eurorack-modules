#pragma once
#include "screen.h"
#ifndef BB_HOST
#include <Encoder.h>
#include <Bounce.h>
#include <ILI9341_T4.h>
#include <OctoWS2811.h>
#include <Wire.h>
#include <Trill.h>
#endif

namespace panel {
static Screen screen;
static bb::Scope::View trace;

static void change(int steps) {
    if (!steps || stage != Idle) return;
    if (focus == Preset) {
        const int count = bb::patchCount - 1; // reserve stress for the bench
        selectPatch(((current.index + steps) % count + count) % count);
        return;
    }
    const Field f = field(focus);
    if (page == sagPage && focus == Gap) {
        const int pos = int(roundf(40*log10f(.05f * *f.value))) + steps;
        edit(*f.value, pos <= 0 ? 20 : pos >= 200 ? 2000000 :
             pos == 151 ? 120000 : int(roundf(20.f * powf(10.f, pos/40.f))));
        return;
    }
    const int v = *f.value + steps * f.step;
    edit(*f.value, v < f.low ? f.low : v > f.high ? f.high : v);
}

static void toggle() {
    if (current.loop)
        stopPlayback();
    else if (stage == Idle)
        startHit(true);
}
static void tap(int x, int y) {
    if (x < 0 || x >= 320 || y < 0 || y >= 240) return;
    if (y < 24) {
        if (stage == Idle && x >= 92 && x < 173) {
            page = page == effectsPage ? 0 : effectsPage;
            focus = Fold;
        }
        return;
    }
    if (y >= 193 && x >= 104 && x < 217) return toggle();
    if (stage != Idle) return;
    if (y >= 66 && y < 130) {
        if (x >= 220) { closing = true; return; }
        if (x >= 102) { page = (page + 1) % pageCount; focus = Fold; return; }
        constexpr int ids[] = {2,4,6,10,11,13,21,22,23,24,25,26,27,28,29,30,31,32,33};
        constexpr int count = sizeof ids / sizeof *ids;
        int i = 0;
        while (i < count && ids[i] != current.demo) ++i;
        constexpr int pages[] = {1,2,5,4,3,3,9,10,10,11,11,7,8,8,8,8,8,8,8};
        static_assert(count == 6 + bb::Mods::circuitCount && sizeof pages/sizeof *pages == count,
                      "Incomplete demo page list");
        const int next = i == count ? 0 : (i+1)%count;
        selectDemo(ids[next]);
        page = pages[next];
        focus = Preset;
    } else if (y < 66) {
        focus = Preset;
        if (x < 44 || x >= 276) change(x < 44 ? -1 : 1);
    } else if (y >= 130 && y < 193) {
        focus = Focus(Fold + x / 80);
        if (page == effectsPage && focus <= Gap) {
            int& mode = *field(focus).value;
            edit(mode, !mode);
        } else if (page == sagPage && focus == Width) {
            edit(current.mods.sagRoute, (current.mods.sagRoute + 1) % 3);
        }
    } else if (y >= 193) {
        if (x < 104) return startHit(false);
        current.cache = !current.cache;
        publish();
    }
}

// One revolution = 100 Fold units. Pick up where the patch is, including
// across the Ring's seam. The Bar sets the B onset directly.
static void ring(int pos) {
    static int last, fraction;
    constexpr int turn = 3456;
    if (pos < 0 || pos > turn || stage != Idle) {
        ringDown = false;
        return;
    }
    if (!ringDown) {
        ringDown = true;
        last = pos;
        fraction = 0;
    }
    int delta = pos - last;
    last = pos;
    if (delta > turn / 2) delta -= turn;
    if (delta < -turn / 2) delta += turn;
    fraction += delta * 100;
    int steps = fraction / turn;
    fraction -= steps * turn;
    int v = foldControl() + steps;
    edit(foldControl(), v < 0 ? 0 : v > 100 ? 100 : v);
}
static void bar(int pos) {
    bool newTouch = !barDown;
    barDown = pos >= 0 && pos <= 3200 && stage == Idle;
    if (!barDown) return;
    // Keep a held finger from oscillating across a rounding boundary.
    int v = pos * 65, delta = v - 3200 * current.patch.bass.gap;
    if (newTouch || delta > 2000 || delta < -2000) edit(current.patch.bass.gap, (v + 1600) / 3200);
}
static void snapshot() {
    noInterrupts();
    kick.player.scope.snapshot(trace);
    interrupts();
}

#ifdef BB_HOST
static void begin() {}
static void poll() {}
static void report() {}
#else
// The existing modul.arcore harness. Pin 3 belongs to touch, not the LED strip.
static Encoder knob(17, 16);
static Bounce button(5, 6);
static ILI9341_T4::ILI9341Driver tft(9, 10, 13, 11, 12, 6, 4, 3);
static DMAMEM uint16_t mirror[Screen::w * Screen::h];
static DMAMEM ILI9341_T4::DiffBuffStatic<1000> diff;
static bool lcd;
static constexpr int count = 24;
static constexpr uint8_t pins[] = {2};
static DMAMEM int output[count], drawing[count];
static OctoWS2811 leds(count, output, drawing, WS2811_GRB | WS2811_800kHz, 1, pins);

struct Sensor {
    Trill device;
    uint32_t reads, errors, touches;
    int position = -1, size = 0, peak = 0;
    unsigned held = 0;
    bool read() {
        if (!device.read()) {
            ++errors;
            held = 0;
            position = -1;
            return false;
        }
        ++reads;
        // The idle Bar sometimes reports small contacts (~60) alongside a
        // finger. Use the strongest valid contact and require three readings.
        int next = -1;
        size = 0;
        for (int i = 0; i < device.getNumTouches(); ++i) {
            int strength = device.touchSize(i);
            if (strength <= size || strength == 0xffff) continue;
            size = strength;
            next = device.touchLocation(i);
        }
        if (size > peak) peak = size;
        if (size < 100)
            held = 0;
        else if (held < 3)
            ++held;
        if (held < 3) next = -1;
        if (position == -1 && next >= 0) ++touches;
        position = next;
        return true;
    }
    void report(const char* name, bool connected) const {
        Serial.printf("%s=%d reads=%lu errors=%lu touches=%lu pos=%d size=%d peak=%d\n", name, connected,
                      reads, errors, touches, position, size, peak);
    }
};
static Sensor wheel, strip;
static uint32_t frames, shows, taps, presses;
static int32_t steps;

static void begin() {
    pinMode(5, INPUT_PULLUP);
    leds.begin();
    ringOK = wheel.device.setup(Trill::TRILL_RING, 0x38) == 0;
    barOK = strip.device.setup(Trill::TRILL_BAR, 0x20) == 0;
    Wire.setClock(400000);
    lcd = tft.begin(10000000);
    if (!lcd) return;
    tft.setRotation(1);
    tft.setFramebuffer(mirror);
    tft.setDiffBuffers(&diff);
    tft.setVSyncSpacing(-1);
    int calibration[] = {500, 3644, 3748, 395};
    tft.setTouchCalibration(calibration);
}
static void report() {
    Serial.printf("tft=%d frames=%lu led_frames=%lu encoder_steps=%ld presses=%lu taps=%lu focus=%d\n", lcd,
                  frames, shows, steps, presses, taps, int(focus));
    wheel.report("ring", ringOK);
    strip.report("bar", barOK);
    status();
}
static void light(int position) {
    int head = position < 0 ? -1 : position * count / bb::Scope::columns;
    int gap = current.patch.bass.gap * count / 100;
    static int oldHead = -2, oldGap = -1;
    if (head == oldHead && gap == oldGap) return;
    oldHead = head;
    oldGap = gap;
    for (int i = 0; i < count; ++i) {
        int color = i == gap ? 0x240600 : i % 6 == 0 ? 0x010304 : 0;
        if (i == head) color = 0x08281c;
        leds.setPixel(i, color);
    }
    leds.show();
    ++shows;
}
static void poll() {
    static uint32_t pollTime, sensorTime, ledTime, touchTime, screenTime;
    static int32_t remainder;
    static bool which, down;
    const uint32_t now = millis();
    if (now == pollTime) return;
    pollTime = now;
    if (button.update() && button.fallingEdge()) {
        ++presses;
        toggle();
    }
    remainder += knob.readAndReset();
    int delta = remainder / 10;
    if (delta) {
        remainder -= delta * 10;
        steps += delta;
        change(delta);
    }
    if (now - sensorTime >= 5) {
        sensorTime = now;
        which = !which;
        if (which && ringOK) ring(wheel.read() ? wheel.position : -1);
        if (!which && barOK) bar(strip.read() ? strip.position : -1);
    }
    if (now - ledTime >= 8 && !leds.busy()) {
        ledTime = now;
        light(kick.player.scope.position);
    }
    if (!lcd || tft.asyncUpdateActive()) return;
    if (now - touchTime >= 10) {
        touchTime = now;
        int x, y, z;
        bool pressed = tft.readTouch(x, y, z);
        if (pressed && !down) {
            ++taps;
            tap(x, y);
        }
        down = pressed;
    }
    if (now - screenTime >= 25) {
        screenTime = now;
        snapshot();
        screen.draw(trace, usb_audio_transmit_setting);
        tft.update(screen.pixels);
        ++frames;
    }
}
#endif
} // namespace panel
