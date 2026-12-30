// Teensy 4.1 bench build. Tools > USB Type > Serial + MIDI + Audio.
// Generate generated.h first (make in the parent directory).
#include <Arduino.h>
#include "player.h"

#if !defined(USB_MIDI_AUDIO_SERIAL) || !defined(ARDUINO_TEENSY41)
#error Select Teensy 4.1 and Serial + MIDI + Audio
#endif
static_assert(bb::rate == AUDIO_SAMPLE_RATE_EXACT, "The stock USB endpoint is 44.1 kHz");

DMAMEM static bb::Sample pcm[bb::maxFrames];
DMAMEM static float echoMemory[bb::maxFrames];
static bb::Slot slots[2];
// Only loop() edits a sound. The ISR sees a prepared, immutable slot.
struct Settings {
    int index;
    bb::Patch patch;
    bool loop, cache;
    bb::Mods mods{};
    int demo = 0;
};
static Settings current{16, {}, true, false}, saved;
enum Stage { Idle, Reanimated, Stress, Warmup, Cached };
static Stage stage = Idle;
static uint32_t since;
static uint32_t revision = 0;
static bb::Control nextControl{};
enum Event : uint8_t { None, Fire, Silence, Measure, Pitch };
static volatile float noteRatio = 1;
static volatile bool closing = false;
static volatile Event pending = None;
static volatile bool clearStats = false;

struct Meters {
    uint64_t cycles;
    uint32_t blocks, peak, late, starved, usbOff, bins[101];
};
static Meters meters;

class Kick : public AudioStream {
public:
    bb::Player player{pcm, echoMemory};
    Kick() : AudioStream(0, nullptr) {}
    void update() override {
        const uint32_t before = ARM_DWT_CYCCNT;
        const uint32_t budget = uint32_t(uint64_t(F_CPU) * AUDIO_BLOCK_SAMPLES / bb::rate);
        if (clearStats) {
            meters = {};
            player.hits = player.repeats = player.limited = 0;
            AudioStream::cpu_cycles_total_max = 0;
            AudioMemoryUsageMaxReset();
            clearStats = false;
        }
        audio_block_t *l = allocate(), *r = allocate();
        if (l && r) {
            if (pending == Silence) player.stop();
            if (pending == Fire) player.hit(nextControl);
            if (pending == Pitch) player.note(nextControl, noteRatio);
            if (closing) { player.choke(); closing = false; }
            pending = None;
            player.block(nextControl, l->data, r->data, AUDIO_BLOCK_SAMPLES);
            transmit(l, 0);
            transmit(r, 1);
        } else
            ++meters.starved;
        if (l) release(l);
        if (r) release(r);
        const uint32_t used = ARM_DWT_CYCCNT - before;
        meters.cycles += used;
        ++meters.blocks;
        if (!usb_audio_transmit_setting) ++meters.usbOff;
        if (used > meters.peak) meters.peak = used;
        if (used >= budget) ++meters.late;
        const uint32_t bucket = used >= budget ? 100 : (used * 100 + budget - 1) / budget;
        ++meters.bins[bucket];
    }
};
// AudioStream calls objects in construction order. Queue the previous block
// at the timer edge, before the variable-cost synth. Adds one block of latency.
static AudioOutputUSB usb;
static Kick kick;
static AudioConnection left(kick, 0, usb, 0), right(kick, 1, usb, 1);

// Prepare away from the interrupt. Publish a new slot and any accompanying
// transport command together, so a loop boundary cannot split the change.
static void publish(Event event = None, const bb::Slot* prepared = nullptr, uint8_t velocity = 127) {
    noInterrupts();
    if (prepared) nextControl.slot = prepared;
    nextControl.loop = current.loop;
    nextControl.cache = current.cache && !nextControl.slot->program.dynamic();
    if (event != None) {
        pending = event == Measure ? Fire : event;
        nextControl.velocity = velocity;
    }
    if (event == Measure) clearStats = true;
    interrupts();
}
static const bb::Slot* preparePatch() {
    auto* dst = nextControl.slot == slots ? slots + 1 : slots;
    dst->program.prepare(current.patch, current.mods);
    dst->revision = ++revision;
#ifdef BB_PANEL
    dst->gap = current.patch.bass.gap;
#endif
    return dst;
}
static void selectPatch(int index, Event event = None) {
    current.index = index;
    current.mods = bb::factoryMods(index); current.demo = 0;
    current.patch = bb::patches[index];
    bb::linkFracasPots(current.patch, current.mods);
    if (event == Measure) {
        current.loop = true;
        current.cache = false;
    }
    publish(event, preparePatch());
}
static bool selectDemo(int id) {
    if (!bb::demo(id, current.index, current.patch, current.mods)) return false;
    bb::linkFracasPots(current.patch, current.mods);
    current.demo = id;
    current.cache = false;
    publish(Fire, preparePatch());
    return true;
}
static void startHit(bool repeat, uint8_t velocity = 127) {
    current.loop = repeat;
    publish(Fire, nullptr, velocity);
}
static void stopPlayback() {
    const bool restore = stage != Idle;
    if (restore) current = saved;
    stage = Idle;
    current.loop = false;
    publish(Silence, restore ? preparePatch() : nullptr);
}
static int& foldControl() {
    return current.mods.reanim ? current.mods.rfold : current.patch.fold.gain;
}
static void status() {
    const auto& p = current.patch;
    Serial.printf("p %d %s | bpm %d | gap %d | width %d | fold %d | %s %s | F %s G %s | sag %d%% %d us | sagRoute %d\n", current.index, p.name, p.bpm,
                  p.bass.gap, p.stereo.width, foldControl(), current.loop ? "loop" : "one-shot",
                  nextControl.cache ? "cache" : "live", current.mods.reanim ? "Fonderie" : "Classic",
                  current.mods.grind ? "Split" : "Classic",current.mods.sag,current.mods.sagUs,current.mods.sagRoute);
}
static void stats() {
    noInterrupts();
    const Meters m = meters;
    const auto hits = kick.player.hits, cached = kick.player.repeats, limited = kick.player.limited;
    const uint32_t graph = AudioStream::cpu_cycles_total_max;
    const auto pool = AudioMemoryUsageMax();
    interrupts();
    const float pct = 100.f * bb::rate / (float(F_CPU) * AUDIO_BLOCK_SAMPLES);
    uint32_t p99 = 0, sum = 0;
    while (p99 < 100 && (sum += m.bins[p99]) < m.blocks - m.blocks / 100)
        ++p99;
    status();
    Serial.printf("blocks=%lu hits=%lu cached=%lu avg=%.2f%% p99_bucket=%lu%% peak=%.2f%% graph_peak=%.2f%% "
                  "late=%lu alloc_fail=%lu usb_off=%lu limited=%lu pool=%u/16\n",
                  m.blocks, hits, cached, m.blocks ? pct * m.cycles / m.blocks : 0.f, p99, pct * m.peak,
                  pct * graph * 64, m.late, m.starved, m.usbOff, limited, unsigned(pool));
}

// The same parameter path serves serial and MIDI. Repeated controller
// values must leave the current revision (and a valid repeat cache) alone.
static void edit(int& field, int value) {
    if (field == value) return;
    field = value;
    bb::linkFracasPots(current.patch, current.mods, &field);
    publish(None, preparePatch());
}
static void noteOn(uint8_t, uint8_t key, uint8_t velocity) {
    if (stage != Idle || !velocity) return;
    if (current.mods.slide && current.patch.bass.level) {
        current.loop = false;
        // A B phrase takes MIDI 36 as its root. Bound steps to a four-octave range.
        const float ratio = exp2f((int(key) - 36) / 12.f);
        noteRatio = ratio > 4 ? 4 : ratio < .25f ? .25f : ratio;
        publish(Pitch, nullptr, velocity);
    } else startHit(false, velocity);
}
static void programChange(uint8_t, uint8_t index) {
    if (stage == Idle && index < bb::patchCount) selectPatch(index);
}
static void controlChange(uint8_t, uint8_t cc, uint8_t v) {
    if (cc == 120 || cc == 123) return stopPlayback();
    if (stage != Idle) return;
    const int percent = (v * 100 + 63) / 127;
    if (cc == 80 && v >= 64) closing = true;
    if (cc == 81) edit(current.mods.formant, percent);
    if (cc == 82) edit(current.mods.vstart, percent);
    if (cc == 83) edit(current.mods.echo, percent);
    if (cc == 1) edit(current.patch.stereo.width, percent);
    if (cc == 74) edit(foldControl(), percent);
    if (cc == 84) edit(current.mods.reanim, v >= 64);
    if (cc == 85) edit(current.mods.grind, v >= 64);
    if (cc == 86) edit(current.mods.slope, 2 + (58*v+63)/127);
    if (cc == 87) edit(current.mods.motion, percent);
    if (cc == 88) edit(current.mods.bite, int(60*exp2f(7.64385619f*v/127)+.5f));
    if (cc == 89) edit(current.mods.heat, (36*v+63)/127);
    if (cc == 90) edit(current.mods.body, percent);
    if (cc == 91) edit(current.mods.teeth, percent);
    if (cc == 92) {
        const int steps = int(v) - 64;
        edit(current.mods.sag, int(roundf(steps*300.f/(steps > 0 ? 63.f : 64.f))));
    }
    if (cc == 93) edit(current.mods.sagUs, int(roundf(20.f*powf(10.f,5.f*v/127.f))));
    if (cc == 94) edit(current.mods.sagRoute, (3 * v) / 128);
    if (cc == 95) edit(current.mods.sub, percent);
    if (cc == 75) edit(current.patch.bass.gap, (v * 65 + 63) / 127);
}
static void advanceBench() {
    if (stage == Idle || uint32_t(millis() - since) < (stage == Warmup ? 1000u : 4000u)) return;
    if (stage != Warmup) stats();
    switch (stage) {
    case Reanimated:
        stage = Stress;
        selectPatch(bb::patchCount - 1, Measure);
        break;
    case Stress:
        stage = Warmup;
        current.cache = true;
        publish(Fire);
        break;
    case Warmup:
        stage = Cached;
        clearStats = true;
        break;
    case Cached:
        stage = Idle;
        current = saved;
        publish(current.loop ? Fire : Silence, preparePatch());
        Serial.println("Benchmark complete");
        break;
    case Idle:
        break;
    }
    since = millis();
}
#ifdef BB_PANEL
#include "panel.h"
#endif

static void command(char* s) {
    const char* key = strtok(s, " \t");
    if (!key) return;
    const char* arg = strtok(nullptr, " \t");
#ifdef BB_PANEL
    if (!arg && !strcmp(key, "panel")) return panel::report();
#endif
    if (stage != Idle) {
        if (!arg && !strcmp(key, "stop")) stopPlayback();
        return;
    }
    auto& p = current.patch;
    if (arg) {
        char* end;
        const long v = strtol(arg, &end, 10);
        if (*end || end == arg || (v < 0 && strcmp(key, "interval") && strcmp(key, "cut") && strcmp(key, "sag")) || strtok(nullptr, " \t")) {
            Serial.println("invalid argument");
            return;
        }
        if (!strcmp(key, "demo") && v < 100 && selectDemo(int(v))) {
            // The demo numbers match the browser and the listening guide.
        } else if (int* field = current.mods.field(key, v))
            edit(*field, int(v));
        else if (!strcmp(key, "sagms") && v >= 1 && v <= 2000)
            edit(current.mods.sagUs, int(v*1000));
        else if (!strcmp(key, "p") && v < bb::patchCount)
            selectPatch(v);
        else if (!strcmp(key, "bpm") && v >= 100 && v <= 260)
            edit(p.bpm, v);
        else if (!strcmp(key, "gap") && v <= 65)
            edit(p.bass.gap, v);
        else if (!strcmp(key, "width") && v <= 100)
            edit(p.stereo.width, v);
        else if (!strcmp(key, "fold") && v <= 100)
            edit(foldControl(), v);
        else {
            Serial.println("unknown or out of range");
            return;
        }
    } else if (!strcmp(key, "choke")) {
        closing = true;
    } else if (!strcmp(key, "bench")) {
        saved = current;
        Serial.println("Benchmark running. Send stop to cancel.");
        stage = Reanimated;
        selectPatch(16, Measure);
        since = millis();
        return;
    } else if (!strcmp(key, "hit"))
        startHit(false);
    else if (!strcmp(key, "loop"))
        startHit(true);
    else if (!strcmp(key, "stop"))
        stopPlayback();
    else if (!strcmp(key, "stats"))
        return stats();
    else if (!strcmp(key, "reset"))
        clearStats = true;
    else if (!strcmp(key, "stress"))
        selectPatch(bb::patchCount - 1, Measure);
    else if (!strcmp(key, "cache") || !strcmp(key, "live")) {
        current.cache = key[0] == 'c';
        publish();
    } else if (!strcmp(key, "list")) {
        for (int i = 0; i < bb::patchCount; i++)
            Serial.printf("%d %s\n", i, bb::patches[i].name);
    } else {
        Serial.println("p 0..127 | list | hit | loop | stop | bpm 100..260 | gap 0..65 | width 0..100 | sub 0..100 | fold "
                       "0..100 | reanim 0/1 | grind 0/1 | sag -300..300 | sagUs 20..2000000 | sagms 1..2000 | sagRoute 0..2 | demo 2 4 6 10 11 13 21..33 | choke | live | cache | stress | reset | stats | bench");
    }
    status();
}
void setup() {
    Serial.begin(115200);
    usbMIDI.setHandleNoteOn(noteOn);
    usbMIDI.setHandleProgramChange(programChange);
    usbMIDI.setHandleControlChange(controlChange);
#ifdef BB_PANEL
    panel::begin();
#endif
    selectPatch(current.index, Fire);
    AudioMemory(16); // Teensy core starts its block timer for a USB-only graph.
}
void loop() {
    static char line[48];
    static unsigned n = 0;
    advanceBench();
#ifdef BB_PANEL
    panel::poll();
#endif
    // read() masks IRQ_USB1. Never enter it just to check an empty queue:
    // a synth interrupt inside that window can starve the 1 ms audio packets.
    for (int i = 0; i < 32 && usb_midi_available(); ++i)
        usbMIDI.read();
    while (Serial.available()) {
        const int c = Serial.read();
        if (c == '\n' || c == '\r') {
            if (n && n < sizeof line) {
                line[n] = 0;
                command(line);
            }
            n = 0;
        } else if (n < sizeof line)
            line[n++] = char(c);
    }
}
