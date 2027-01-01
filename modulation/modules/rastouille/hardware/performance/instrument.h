#pragma once
#include "monitor.h"
#include "patch.h"
#ifdef BOARD_TRIMS
#include BOARD_TRIMS
#else
#include "trim.h"
#endif

#if defined(RASTOUILLE_ENV10) && (!defined(RASTOUILLE_ECO) || defined(METER))
#error The 10 V envelope player requires the S7.8 DAC80504 performance target.
#endif

namespace performance {
using namespace rastouille;
static_assert(sampleRate == 8000);
struct Average {
    unsigned count = 0;
    int total = 0;
    bool add(int sample, int &result) {
        total += sample;
        if (++count != 256)
            return false;
        result = (total + (total < 0 ? -128 : 128)) / 256;
        total = 0;
        count = 0;
        return true;
    }
};
struct Instrument {
    Snapshot block{};
    Voice voice[4]{Voice(123), Voice(794), Voice(1465), Voice(2136)};
    Monitor monitor{};
    Press keys[4]{};
    EncoderSwitch edit{};
    int mute = -1;
    bool blockArm = false;
    s7::ArmSwitch arm{};
    Quadrature encoder{};
    Expander extra{};
    float cv[4]{}, previous[4]{};
    unsigned eor[4]{}, lights[4]{}, pulse = 0, taps = 0, frames = 0;
    uint16_t dac[4]{32768, 32768, 32768, 32768};
    unsigned late = 0;
    bool started = false;
    unsigned released = 0;
    float pots[2][8]{};
    bool scanned[2][8]{};
    void latch() {
        for (unsigned bus = 0; bus < 2; bus++)
            for (unsigned address = 0; address < 8; address++) {
                if (!scanned[bus][address])
                    continue;
                const float v = pots[bus][address];
                if (bus && address >= 4)
                    extra.gain[address - 4] = 2 * v - 1;
                else
                    block.controls[address & 3].pot[bus ? Shape : address < 4 ? Rate : Level] = v;
            }
    }

    Instrument() {
        for (auto &c : block.controls)
            c = {{.5f, .5f, .5f}, 0, Wave, Rate};
        extra.enabled = true;
    }
    void knob(unsigned address, unsigned bus, unsigned raw) {
        const float v = clip(raw / 4095.f);
        auto &p = pots[bus][address];
        p = scanned[bus][address] ? p + 0.125f * (v - p) : v;
        scanned[bus][address] = true;
    }
    void input(unsigned index, uint16_t raw) {
        float v =
            (s7::milliVolts(index, raw) * .001f - inputTrim[index].offset) * inputTrim[index].scale;
        if (index < 4)
            cv[index] = v;
        else if (index >= 6)
            extra.volts[index - 6] = v;
    }
    void controls(const s7::Inputs &in, bool pressed) {
        auto &c = block.controls;
        monitor.tick();
        for (int i = 0; i < 4; i++) {
            monitor.poll(i, c[i], !started);
            keys[i].poll(i, c[i], in.key[i].on(), monitor);
        }
        started = true;
        updateLinks(keys, c, monitor);
        latch();
        if (released < 15) {
            released = pressed ? 0 : released + 1;
            if (released < 15)
                return;
        }
#ifdef METER
        // The meter has no editor. Its keys select reference voltages.
        edit.poll(pressed);
        arm.update(edit.down,!in.canArm());
#else
        bool wasDown=edit.down;
        auto action = edit.poll(pressed);
        if (!wasDown && edit.down) {
            const auto &e=monitor.editor;
            // Remember where the press began. Going home after 550 ms must
            // never turn the same press into a global toggle at 800 ms.
            blockArm=e.field>=0 || e.picker.row || e.tapping;
            mute=-1;
        }
        if (edit.down) {
            if (mute<0) mute=muteKey(keys,monitor);
            for (const auto &key : keys) if (key.down) blockArm=true;
        }
        arm.update(edit.down && !blockArm, !in.canArm());
        if (action == EncoderSwitch::Click) {
            pushEncoder(mute, c, monitor, taps);
            if (mute>=0) eor[mute]=lights[mute]=0;
        }
        else if (action == EncoderSwitch::Home)
            monitor.home();
#endif
    }
    void begin(s7::Patch &patch, unsigned pins) {
        auto &c = block.controls;
        turnEncoder(keys, c, monitor, encoder.read(pins >> 12));
        if (patch.rstFlash) {
            for (int i = 0; i < 4; i++) {
                voice[i] = Voice(123 + 671 * i);
                previous[i] = 0;
                lights[i] = eor[i] = 0;
            }
        }
        pulse = patch.routed | taps;
        taps = 0;
        patch.clearFlashes();
        float jacks[4];
        for (int i = 0; i < 4; i++)
            jacks[i] = patch.in.cv[i].on() ? cv[i] : 0;
        extra.plugs = patch.in.cv[4].on() | (unsigned(patch.in.cv[5].on()) << 1);
        routeInputs(c, jacks, previous, &extra);
    }
    // One lane per 31.25 us slot. All four use the same input snapshot.
    void lane(int i) {
        auto &c = block.controls;
        bool jack = pulse & (1u << i);
        bool edge = inputEdge(i, c, voice, jack);
        float y = voice[i].tick(c[i], edge, jack);
        // Continue timing and link events. Silence the jack and CV normals.
        if (c[i].muted) y=0;
        previous[i] = y;
        float corrected = (y - outputTrim[i].offset) * outputTrim[i].scale;
#ifdef RASTOUILLE_ENV10
        // Both voltage windows use the same midscale zero. Convert to physical
        // DAC codes once, leaving room beyond the requested endpoints for trim.
#ifdef BOARD_TRIMS
        // The meter's +/-4 V commands are rounded to whole DAC codes. Match
        // their exact spacing when using a measured two-point fit.
        constexpr float codesPerVolt =
            (s7::centeredCode(58982, false) - s7::centeredCode(6554, false)) / 8.f;
#else
        constexpr float codesPerVolt = 65536.f * 3 / 65;
#endif
        dac[i] = uint16_t(clip(32768.f + corrected * codesPerVolt + .5f, 256, 65280));
#else
        dac[i] = uint16_t(clip(32768.f + corrected * 6553.6f + .5f, 0, 65535));
#endif
        bool event = isEnvelope(c[i].mode)                        ? voice[i].event == EndRise
                     : c[i].mode == Processor && c[i].pitch.scale ? voice[i].quant.changed
                                                                  : edge;
        if (c[i].muted) eor[i]=lights[i]=0;
        else if (event)
            eor[i] = sampleRate / 200;
        else if (eor[i])
            --eor[i];
        if (!c[i].muted && (edge || event))
            lights[i] = sampleRate / 16;
        else if (lights[i])
            --lights[i];
        block.traces[i].add(y, event || edge);
        if (frames == samplesPerColumn - 1)
            block.timing(i, voice[i]);
    }
    uint8_t indicators() const {
        unsigned leds = 0, gates = 0;
        for (int i = 0; i < 4; i++) {
            if (keys[i].down || lights[i])
                leds |= 1u << i;
            if (arm.armed && eor[i])
                gates |= 1u << i;
        }
        return s7::shiftByte(leds, gates);
    }
    int target() const {
        if (!arm.armed || keys[0].down == keys[3].down)
            return 0;
        return keys[0].down ? -4 : 4;
    }
    template<class IO> void stage(IO &io, unsigned i) const {
#ifdef RASTOUILLE_ENV10
        io.dac(8+i, output(i));
#else
        s7::stageOutput(io, i, output(i));
#endif
    }
    uint16_t output(unsigned i) const {
#ifdef METER
        (void)i;
        return uint16_t(32768 + 6553.6f * target() + .5f);
#else
        return arm.armed ? dac[i] : 32768;
#endif
    }
};
} // namespace performance
