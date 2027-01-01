#include "../Bambam/Bambam.ino"
#include <cassert>
#include <cstdio>

static void send(std::string s) {
    Serial.input = s + "\r\n";
    loop();
    kick.update();
    assert(!kick.blocks);
}
static void advance(int ms) {
    for (int i = 0; i < ms * bb::rate / 1000 / AUDIO_BLOCK_SAMPLES; i++)
        kick.update();
    now += ms;
    loop();
}
int main() {
    setup();
    advance(1190);
    assert(kick.player.hits == 4);
    assert(nextControl.velocity == 127);
    assert(!midiReads); // Empty reads mask the USB audio interrupt on Teensy.
    midiPending = 33;
    loop();
    assert(midiReads == 32 && midiPending == 1);
    loop();
    assert(midiReads == 33 && !midiPending);
    send("p 14");
    send("bpm 260");
    send("gap 63");
    send("cache");
    send("loop");
    advance(1100);
    assert(kick.player.repeats > 2);
    controlChange(1, 1, 92);
    advance(500);
    const auto key = revision, repeats = kick.player.repeats;
    for (int i = 0; i < 32; i++)
        controlChange(1, 1, 92);
    send("width 72");
    advance(300);
    assert(revision == key && kick.player.repeats > repeats);
    send("width 903");
    send("p -2");
    send("gap 12 3");
    assert(revision == key);

    usb_audio_transmit_setting = 0;
    send("bench");
    advance(4001);
    assert(current.index == bb::patchCount - 1 && stage == Stress && meters.usbOff == meters.blocks);
    usb_audio_transmit_setting = 1;
    advance(4001);
    assert(stage == Warmup && kick.player.repeats == 0 && !meters.usbOff);
    advance(1001);
    advance(4001);
    assert(kick.player.hits && kick.player.hits == kick.player.repeats);
    assert(stage == Idle && current.index == 14 && nextControl.loop && nextControl.cache);
    assert(current.patch.bpm == 260 && current.patch.bass.gap == 63 && current.patch.stereo.width == 72);
    send("bench");
    advance(500);
    send("stop");
    advance(7);
    assert(stage == Idle && !nextControl.loop && current.index == 14);
    for (const auto& block : kick.data)
        for (auto x : block.data)
            assert(!x);
    programChange(1, 17);
    controlChange(1, 1, 0);
    noteOn(1, 36, 82);
    kick.update();
    assert(current.index == 17 && !nextControl.loop && nextControl.velocity == 82);
    for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++)
        assert(kick.data[0].data[i] == kick.data[1].data[i]);
    send("demo 4");
    send("interval -12");
    send("glide 180");
    assert(current.mods.interval == -12 && current.mods.glide == 180);
    send("interval -20");
    assert(current.mods.interval == -12);
    noteOn(1,36,100);kick.update();
    const auto atRoot = kick.player.hits;
    advance(160);
    noteOn(1,48,100);kick.update();
    assert(kick.player.hits == atRoot);
    controlChange(1,80,127);
    assert(closing);
    kick.update();
    assert(!closing);
    send("demo 6");
    assert(current.mods.sendB && !current.patch.texture.level && !nextControl.cache);
    send("p 51");
    assert(!current.mods.sendB && current.patch.texture.level && !current.demo);
    send("demo 21");
    send("fold 44");send("slope 33");send("heat 15");send("cut -9");send("bite 390");
    send("cut -19");send("profile 9");send("slope 61");send("reanim 0");
    assert(foldControl()==44 && current.mods.rfold==44);
    assert(current.patch.fold.drive==42 && current.patch.fold.motion==65);
    const int bias = current.patch.fold.bias;
    send("fold 17");send("reanim 1");
    assert(foldControl()==17 && current.mods.bite==390 && current.patch.fold.bias==bias);
    send("reanim 0");send("fold 44");
    assert(current.mods.slope==33 && current.mods.heat==15 && current.mods.cut==-9);
    assert(current.mods.bite==390 && !current.mods.profile);
    controlChange(1,84,127);controlChange(1,85,127);controlChange(1,88,127);
    assert(current.mods.reanim && current.mods.grind && foldControl()==44 && current.mods.bite==12000);
    send("push 11");send("teeth 94");send("tone 1245");send("split 3500");send("body 0");
    controlChange(1,85,0);
    const auto& g=current.patch.grind;
    assert(!current.mods.grind && g.push==11 && g.resonance==94 && g.cut==1245);
    assert(g.rectify==100 && g.peak==120);
    controlChange(1,91,0); // Controller movement also changes the paired Classic knob.
    assert(g.resonance==0);
    send("grind 1");assert(current.mods.teeth==0 && current.mods.tone==1245);
    send("p 1");assert(!current.mods.reanim && !current.mods.grind);
    assert(current.patch.fold.gain==current.mods.rfold && current.patch.grind.cut==current.mods.tone);
    send("demo 27");
    assert(current.mods.sag==160 && current.mods.sagUs==3200);
    send("sag -100");send("sagms 46");send("sag -301");send("sagUs 19");
    assert(current.mods.sag==-100 && current.mods.sagUs==46000);
    send("sagUs 20");assert(current.mods.sagUs==20);
    for (int i=0; i<128; ++i) {
        controlChange(1,92,i);controlChange(1,93,i);
        assert(current.mods.sag>=-300 && current.mods.sag<=300);
        assert(current.mods.sagUs>=20 && current.mods.sagUs<=2000000);
        if(i==64)assert(!current.mods.sag);
    }
    assert(current.mods.sag==300 && current.mods.sagUs==2000000);
    send("demo 33");assert(current.mods.sagRoute==2 && current.mods.heat==18);
    send("sagRoute 0");send("sagRoute 3");assert(current.mods.sagRoute==0);
    for(int v=0;v<=127;v++){
        controlChange(1,94,v);
        assert(current.mods.sagRoute==(v<43?0:v<86?1:2));
    }
    send("p 1");assert(current.mods.sag==0 && current.mods.sagUs==120000 && current.mods.sagRoute==1);
    programChange(1,112);
    assert(current.mods.formant==94 && current.mods.reanim && current.mods.grind && current.mods.sub==92);
    send("sub 0");assert(!current.mods.sub);
    controlChange(1,95,127);assert(current.mods.sub==100);
    send("p 127");assert(current.mods.formant==78 && current.mods.profile==0 && current.mods.sagRoute==2);
    send("p 0");assert(current.mods.sub==-1 && !current.mods.formant && !current.mods.reanim);
    puts("Sketch controls, cache reuse and benchmark restore OK (host shim)");
}
