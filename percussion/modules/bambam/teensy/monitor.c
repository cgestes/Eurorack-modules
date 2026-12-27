// Mac USB monitor. Only connect a unique Teensy stereo input, never a microphone.
#include <portaudio.h>
#include <pa_mac_core.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <stdatomic.h>

static volatile sig_atomic_t done;
static atomic_int signalSeen;
static void finish(int sig) {
    (void)sig;
    done = 1;
}

static int monitor(const void* in, void* out, unsigned long frames, const PaStreamCallbackTimeInfo* t,
                   PaStreamCallbackFlags flags, void* state) {
    (void)t;
    (void)flags;
    (void)state;
    const float* src = in;
    float* dst = out;
    float peak = 0;
    for (unsigned long i = 0; i < frames * 2; ++i) {
        float v = src ? src[i] * 0.25f : 0;
        dst[i] = v;
        if (v > peak) peak = v;
    }
    if (peak > 0.001f) atomic_store(&signalSeen, 1);
    return paContinue;
}

static int listen(void) {
    int input = paNoDevice;
    int output = Pa_GetDefaultOutputDevice();
    for (int i = 0; i < Pa_GetDeviceCount(); ++i) {
        const PaDeviceInfo* d = Pa_GetDeviceInfo(i);
        if (d->maxInputChannels != 2 ||
            (strcmp(d->name, "Teensy MIDI_Audio") && strcmp(d->name, "Teensy MIDI/Audio")))
            continue;
        if (input != paNoDevice) return paInvalidDevice;
        input = i;
    }
    if (input == paNoDevice || output == paNoDevice) return paInvalidDevice;
    const PaDeviceInfo* out = Pa_GetDeviceInfo(output);
    if (out->maxOutputChannels < 2 || strstr(out->name, "Teensy")) return paInvalidDevice;
    PaMacCoreStreamInfo info;
    PaMacCore_SetupStreamInfo(&info, paMacCorePlayNice);
    PaStreamParameters source = {input, 2, paFloat32, .012, &info};
    PaStreamParameters sink = {output, 2, paFloat32, .012, &info};
    PaStream* s;
    int err = Pa_OpenStream(&s, &source, &sink, out->defaultSampleRate, 0, paNoFlag, monitor, NULL);
    if (err) return err;
    err = Pa_StartStream(s);
    if (!err) {
        fprintf(stderr, "Teensy USB -> %s at -12 dB. Ctrl-C to stop.\n", out->name);
        int active = 0;
        while (!done && Pa_IsStreamActive(s) == 1) {
            Pa_Sleep(500);
            int next = atomic_exchange(&signalSeen, 0);
            if (next != active) fprintf(stderr, "%s\n", next ? "Receiving audio" : "Silent");
            active = next;
        }
        Pa_StopStream(s);
    }
    Pa_CloseStream(s);
    return err;
}

int main(void) {
    signal(SIGINT, finish);
    signal(SIGTERM, finish);
    int err = Pa_Initialize();
    if (!err) {
        err = listen();
        Pa_Terminate();
    }
    if (err) fprintf(stderr, "Teensy monitor failed. %s\n", Pa_GetErrorText(err));
    return err != paNoError;
}
