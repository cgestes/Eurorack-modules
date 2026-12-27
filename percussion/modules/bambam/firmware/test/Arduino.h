#pragma once
// Minimal host shim for sketch control tests. No USB or timing simulation.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>

#define ARDUINO_TEENSY41
#define USB_MIDI_AUDIO_SERIAL
#define DMAMEM
#define F_CPU 600000000
#define AUDIO_BLOCK_SAMPLES 128
#define AUDIO_SAMPLE_RATE_EXACT 44100.0f
#define AudioMemory(n) ((void)0)
#define AudioMemoryUsageMax() 2
#define AudioMemoryUsageMaxReset() ((void)0)
uint32_t ARM_DWT_CYCCNT = 0, now = 0;
uint8_t usb_audio_transmit_setting = 1;
uint32_t millis() {
    return now;
}
void noInterrupts() {}
void interrupts() {}

struct {
    std::string input;
    void begin(int) {}
    bool available() { return !input.empty(); }
    int read() {
        int c = input.front();
        input.erase(0, 1);
        return c;
    }
    void printf(const char*, ...) {}
    void println(const char*) {}
} Serial;
static uint32_t midiPending = 0, midiReads = 0;
struct {
    void setHandleNoteOn(void (*)(uint8_t, uint8_t, uint8_t)) {}
    void setHandleControlChange(void (*)(uint8_t, uint8_t, uint8_t)) {}
    void setHandleProgramChange(void (*)(uint8_t, uint8_t)) {}
    bool read() {
        ++midiReads;
        if (!midiPending) return false;
        --midiPending;
        return true;
    }
} usbMIDI;
uint32_t usb_midi_available() { return midiPending; }
struct audio_block_t {
    int16_t data[AUDIO_BLOCK_SAMPLES];
};
struct AudioStream {
    inline static unsigned cpu_cycles_total_max = 0;
    audio_block_t data[2];
    int blocks = 0;
    AudioStream(int, void*) {}
    virtual void update() = 0;
    audio_block_t* allocate() { return &data[blocks++]; }
    void transmit(audio_block_t*, int) {}
    void release(audio_block_t*) { --blocks; }
};
struct AudioOutputUSB {};
struct AudioConnection {
    AudioConnection(AudioStream&, int, AudioOutputUSB&, int) {}
};
