#define BB_PANEL 1
#define BB_HOST 1
#include "../Bambam/Bambam.ino"
#include <cassert>
#include <cstdio>

int main() {
    using namespace panel;
    setup();
    // Two hits share a USB block. Check every display bin against output PCM.
    const int frames = nextControl.slot->program.frames;
    int phase = 0, col = 0, n = 0;
    bb::Scope::Trace expected{};
    while (n < frames) {
        kick.update();
        for (int i = 0; i < AUDIO_BLOCK_SAMPLES && n < frames; ++i, ++n) {
            for (const auto& channel : kick.data) {
                auto& v = expected.bins[col];
                if (channel.data[i] < v.lo) v.lo = channel.data[i];
                if (channel.data[i] > v.hi) v.hi = channel.data[i];
            }
            phase += bb::Scope::columns;
            if (phase >= frames) {
                phase -= frames;
                ++col;
            }
        }
    }
    snapshot();
    assert(trace.pos >= 0 && kick.player.scope.complete == 1 && trace.last.gap == 43);
    assert(memcmp(expected.bins, trace.last.bins, sizeof expected.bins) == 0);
    assert(trace.last.bins[2].hi > 0 || trace.last.bins[2].lo < 0);
    ringOK = barOK = true;
    for (int i = 0; i < 30; ++i) kick.update();
    snapshot();
    assert(trace.pos > 80 && trace.pos < 100);
    screen.draw(trace, true);
    assert(fwrite(screen.pixels, 1, sizeof screen.pixels, stdout) == sizeof screen.pixels);
    // The marker and preview move before the next audio callback.
    bar(3200);
    screen.draw(trace, true);
    assert(screen.pixels[67 * 320 + 8 + 65 * 304 / 100] == Screen::yellow);
    assert(trace.bin(170, 197).hi == 0 && trace.bin(170, 197).lo == 0);
    assert(trace.bin(209, 197).hi == expected.bins[142].hi);
    trace.live.gap = 65;
    trace.live.bins[3].hi = 123;
    assert(trace.bin(3, 197).hi == 123);
    bar(-1);

    tap(310, 40);
    assert(current.index == 17);
    change(-18);
    assert(current.index == bb::patchCount - 2);
    change(1);
    assert(current.index == 0);
    for (int i = 0; i < bb::patchCount; ++i) {
        selectPatch(i);
        screen.draw(trace, true);
    }
    selectPatch(16);
    tap(44, 150);
    change(50);
    assert(current.patch.fold.gain == 100);
    ring(12);
    ring(3430);
    assert(current.patch.fold.gain == 99);
    ring(12);
    assert(current.patch.fold.gain == 100);
    ring(-1);
    bar(0);
    assert(current.patch.bass.gap == 0);
    bar(3200);
    assert(current.patch.bass.gap == 65);
    bar(-1);
    tap(258, 150);
    change(-500);
    assert(current.patch.bpm == 100);
    tap(160, 205);
    kick.update();
    snapshot();
    assert(trace.pos == -1 && !current.loop);
    tap(285, 211);
    assert(current.cache);
    tap(45, 212);
    kick.update();
    snapshot();
    assert(trace.pos >= 0 && !current.loop);
    toggle();
    assert(current.loop);
    char cmd[] = "bench";
    command(cmd);
    const auto old = revision;
    change(1);
    tap(296, 211);
    bar(2600);
    ring(12);
    assert(stage == Reanimated && !current.cache && revision == old);
    tap(165, 213);
    assert(stage == Idle && current.cache && !current.loop && current.patch.bpm == 100);
    selectPatch(16);
    for (int id : {2,4,6,10,11,13}) {
        tap(42,104);
        assert(current.demo == id);
        kick.update();
        assert(!kick.blocks);
        screen.draw(trace, true);
    }
    tap(281,100);
    assert(closing);
    kick.update();
    assert(!closing);
    tap(132,12);
    assert(page==effectsPage);
    const int classic=current.patch.fold.gain;
    tap(33,147); tap(115,147);
    assert(current.mods.reanim && current.mods.grind && foldControl()==classic);
    controlChange(1,74,0);
    assert(!current.mods.rfold && !current.patch.fold.gain);
    tap(33,147);
    assert(!current.mods.reanim && foldControl()==0);
    for (int id=21;id<21+bb::Mods::circuitCount;id++) {
        tap(42,104);
        assert(current.demo==id);
        if (id>=27) assert(page==sagPage && current.mods.sag!=0);
        kick.update();
        screen.draw(trace,true);
    }
    for (int pos : {0,1,2}) {
        tap(194,145);
        assert(focus==Width && current.mods.sagRoute==pos);
        screen.draw(trace,true);
    }
    for (int n=0; n<pageCount; ++n) {
        int before = page;
        tap(155,102);
        assert(page == (before+1)%pageCount);
        for (int j=0; j<4; ++j) {
            tap(j*80+35,145);
            const auto f = field(j+1);
            change(-20000);
            assert(*f.value==f.low);
            screen.draw(trace,true);
            change(20000);
            assert(*f.value==f.high);
            screen.draw(trace,true);
        }
    }
    fprintf(stderr, "Panel controls, scope, bank display and bench lock OK\n");
}
