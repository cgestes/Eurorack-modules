// Exercise the S7.8 player through the physical DAC register boundary.
#include "instrument.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>

using namespace performance;
static_assert(unipolarEnvelopes);
static Screen screen;

struct Peer {
    unsigned lane = 0;
    uint16_t data[4]{};
    void dac(unsigned reg, uint16_t code) {
        if (lane == 4) {
            assert(reg == 5 && code == 0x10);
            lane = 0;
        } else {
            assert(reg == 8 + lane);
            data[lane++] = code;
        }
    }
};

static void mixed() {
    Instrument s;
    Peer io;
    auto &c = s.block.controls;
    s.arm.armed = true;
    // Rotate roles on the live instrument. Switch modes partway through a display column.
    for (int k = 0; k < 4; ++k) {
        int ad = k, ping = (k+1)%4, wave = (k+2)%4, cv = (k+3)%4;
        c[ad] = {{.5f,.5f,1},0,Envelope,Rate};
        c[ping] = {{.5f,.5f,1},0,Ping,Rate};
        c[wave] = {{.6f,1.f/3,1},0,Wave,Rate};
        c[cv] = {{0,0,1},0,Processor,Rate};
        uint16_t lo = 65535, hi = 0;
        for (int n = 0; n < 8200; ++n) {
            c[cv].cv = n % 2 ? 10.f : -10.f;
            s.pulse = n%2000 == 0 ? (1u<<ad) | (1u<<ping) : 0;
            for (int i = 0; i < 4; ++i) {
                s.lane(i);
                s.stage(io,i);
                float y = s.previous[i];
                if (i == ad || i == ping) assert(y >= 0 && y <= 10);
                else assert(y >= -5 && y <= 5);
                double volts = (int(io.data[i])-32768)*65./(3*65536);
                assert(std::abs(volts-y) < 0.000167);
            }
            s7::latchOutputs(io);
            assert(io.lane == 0 && io.data[cv] == (n%2 ? 47892 : 17644));
            if (!n) assert(io.data[ad] == 32768 && io.data[ping] == 32768);
            if (n == 3000) assert(io.data[ad] == 63015 && io.data[ping] == 63015);
            lo = std::min(lo,io.data[wave]);
            hi = std::max(hi,io.data[wave]);
            if (++s.frames == samplesPerColumn) {
                s.frames = 0;
                s.block.focus = n%3 == 0 ? -1 : ad;
                screen.push(s.block);
                screen.draw(s.block);
                for (auto &t : s.block.traces) t = {};
            }
        }
        assert(lo == 17644 && hi == 47892);
    }
    s.arm.armed = false;
    for (int i = 0; i < 4; ++i) {
        s.stage(io,i);
        assert(io.data[i] == 32768);
    }
    s7::latchOutputs(io);
}

static void contours() {
    for (Mode mode : {Envelope, Ping}) {
        for (int shape = 0; shape < shapeCount; ++shape) {
            for (float level : {0.f,.5f,1.f}) {
                Voice v(125);
                Controls c{{.5f,.5f,level},0,mode,Level};
                c.bank().index = shape;
                float peak = 0;
                for (int n = 0; n < 6100; ++n) {
                    float y = v.tick(c,n%2000 == 0);
                    assert(y >= 0 && y <= 10*level);
                    peak = std::max(peak,y);
                }
                if (!shape) assert(std::abs(peak-10*level) < .001f);
                c.cv = -10;
                assert(effective(c).level == std::max(0.f,level-.5f));
                c.cv = 10;
                assert(effective(c).level == std::min(1.f,level+.5f));
            }
        }
        Controls c{{.5f,.5f,1},0,mode,Rate};
        c.pitch.scale = Chromatic;
        c.pitch.octave = 2;
        Voice v(152);
        assert(v.tick(c,false) == 0);
        for (int n = 0; n <= 3000; ++n) {
            float y = v.tick(c,n%2000 == 0);
            assert(y >= 0 && y <= 10);
            if (n == 3000) assert(y == 10);
        }
        c.pot[Level] = 0;
        assert(v.tick(c,false) == 0 && v.quant.note == Quantizer::none);
    }
}

static void wideRange() {
    Instrument s;
    auto &b = s.block;
    s.arm.armed = true;
    for (Mode mode : {Wave, Random}) {
        for (int i = 0; i < 4; ++i) {
            auto &c = b.controls[i];
            c = {{1,1.f/3,1},0,mode,Rate};
            assert(!c.wideModulation());
            auto &editor = b.editor;
            editor.select(i);
            for (int click=0; click<7 && editor.field!=OutputRange; ++click)
                editor.click(b.controls);
            assert(editor.field==OutputRange);
            editor.turn(b.controls,1);
            assert(c.wideModulation());
            screen.draw(b);
            uint16_t lo=65535, hi=0;
            for (int n=0; n<40000; ++n) {
                s.lane(i);
                lo=std::min(lo,s.output(i));
                hi=std::max(hi,s.output(i));
                assert(s.previous[i]>=-10 && s.previous[i]<=10);
            }
            if (mode==Wave) assert(lo==2521 && hi==63015);
            else assert(lo<6000 && hi>59000);
            auto &tr=b.traces[i];
            int pos=screen.write;
            screen.push(b);
            assert(screen.history[i][pos].high==tr.high*.5f);
            assert(screen.history[i][pos].low==tr.low*.5f);
            editor.click(b.controls);
            assert(editor.field==-1);
            screen.draw(b);
            c.pitch.scale=Chromatic;
            assert(!c.wideModulation() && lastField(b.controls,i)==Chain);
            for (int n=0;n<1000;++n) { s.lane(i); assert(std::abs(s.previous[i])<=5); }
            c.pitch.scale=Bypass;
            editor.field=OutputRange;
            editor.turn(b.controls,-1);
            assert(!c.wideModulation());
            editor.turn(b.controls,1);
            s.monitor.focus(i);
            for (int n=0;n<40;++n) s.keys[i].poll(i,c,n<20,s.monitor);
            assert(s.monitor.editor.picker.row==Picker::Modes);
            turnEncoder(s.keys,b.controls,s.monitor,1);
            assert(c.mode!=mode && !c.wide);
            s.monitor.click(b.controls);
            assert(s.monitor.editor.picker.row==Picker::Shapes);
            s.monitor.click(b.controls);
            assert(!s.monitor.editor.picker.row);
            b.traces[i]={};
        }
    }
}

int main() {
    mixed();
    contours();
    wideRange();
    for (int base : {-60,0}) {
        Pitch p;
        p.scale = Chromatic;
        Quantizer q;
        for (int n = base; n <= base+120; ++n)
            assert(q.run(n/12.f,p,0,base) == n/12.f && q.note == n);
    }
    puts("PASS ENV10 four mixed lanes, selectable wide modulation, DAC writes and latch, mute, display, six AD/PING shapes, LEVEL CV, both 121-note windows");
}
