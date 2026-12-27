#pragma once
#include "scope.h"
#include <stdio.h>
#include <string.h>

namespace panel {
enum Focus { Preset, Fold, Gap, Width, Tempo };
// Four touch fields at a time on the temporary bench. No changes to the rack pots.
struct Field { const char* name; int* value; int low, high, step; };
constexpr int effectsPage = 7, sagPage = 8, pageCount = 14;
static int page;
static Field field(int index) {
    auto& p = current.patch;
    auto& x = current.mods;
    const Field all[] = {
        {"FOLD",&foldControl(),0,100,1},{"GAP",&p.bass.gap,0,65,1},{"WIDTH",&p.stereo.width,0,100,1},{"BPM",&p.bpm,100,260,1},
        {"FORMANTS",&x.formant,0,100,1},{"VOWEL IN",&x.vstart,0,100,1},{"VOWEL OUT",&x.vend,0,100,1},{"MORPH MS",&x.vtime,10,1600,10},
        {"MODE",&x.slide,0,2,1},{"INTERVAL",&x.interval,-19,24,1},{"GLIDE MS",&x.glide,1,900,5},{"RESONANCE",&x.resonance,0,100,1},
        {"METAL",&x.metal,5,500,5},{"NOISE TAIL",&x.tail,5,500,5},{"RISE MS",&x.attack,0,1500,5},{"CURVE",&x.curve,1,4,1},
        {"RATTLE",&x.rattle,0,100,1},{"CLOSE MS",&x.closeat,0,1800,5},{"CHOKE MS",&x.choke,1,180,1},{"NOISE TAIL",&x.tail,5,500,5},
        {"SEND A",&x.sendA,0,100,1},{"SEND B",&x.sendB,0,100,1},{"SEND C",&x.sendC,0,100,1},{"RETURN",&x.echo,0,100,1},
        {"DIVISION",&x.division,0,3,1},{"FEEDBACK",&x.feedback,0,90,1},{"LOW CUT",&x.highpass,20,1200,5},{"HIGH CUT",&x.lowpass,180,16000,100},
        {"REANIM",&x.reanim,0,1,1},{"GRIND",&x.grind,0,1,1},{"F LEVEL",&p.fold.level,0,100,1},{"G LEVEL",&p.grind.level,0,100,1},
        {"SAG PCT",&x.sag,-300,300,5},{x.sagUs<1000?"TIME US":"TIME MS",&x.sagUs,20,2000000,1},
        {"POSITION",&x.sagRoute,0,2,1},{"F LEVEL",&p.fold.level,0,100,1},
        {"FOLD",&x.rfold,0,100,1},{"SLOPE",&x.slope,2,60,1},{"MOTION",&x.motion,0,100,1},{"PROFILE",&x.profile,0,8,1},
        {"BITE HZ",&x.bite,60,12000,10},{"HEAT DB",&x.heat,0,36,1},{"CUT DB",&x.cut,-18,0,1},{"F LEVEL",&p.fold.level,0,100,1},
        {"PUSH",&x.push,0,100,1},{"SPLIT HZ",&x.split,120,3500,10},{"BODY",&x.body,0,100,1},{"TEETH",&x.teeth,0,100,1},
        {"G SEND A",&p.channel[0].grind,0,100,1},{"G SEND B",&p.channel[1].grind,0,100,1},{"G SEND C",&p.channel[2].grind,0,100,1},{"TONE HZ",&x.tone,800,14000,100},
        {"F SEND A",&p.channel[0].send,0,100,1},{"F SEND B",&p.channel[1].send,0,100,1},{"F SEND C",&p.channel[2].send,0,100,1},{"F LEVEL",&p.fold.level,0,100,1}
    };
    static_assert(sizeof all/sizeof *all == pageCount*4, "incomplete page");
    return all[4*page+index-1];
}
static Focus focus = Preset;
static bool ringOK, barOK, ringDown, barDown;

struct Screen {
    static constexpr int w = 320, h = 240;
    uint16_t pixels[w * h];
    using Color = uint16_t;
    static constexpr Color bg = 0x0863, tile = 0x1106, grid = 0x21aa, label = 0x9517;
    static constexpr Color white = 0xeffe, mint = 0x3f57, orange = 0xfbca, yellow = 0xff4b;

    void rect(int x, int y, int width, int height, Color c) {
        for (int j = y; j < y + height; ++j)
            for (int i = x; i < x + width; ++i) pixels[j * w + i] = c;
    }

    // Five columns per glyph, low bit at the top. Only the bank's alphabet.
    void text(int x, int y, const char* s, int scale, Color c) {
        static constexpr uint8_t font[][5] = {
            {62, 81, 73, 69, 62},   {0, 66, 127, 64, 0},   {98, 81, 73, 73, 70},  {34, 65, 73, 73, 54},
            {24, 20, 18, 127, 16},  {39, 69, 69, 69, 57},  {62, 73, 73, 73, 48},  {1, 113, 9, 5, 3},
            {54, 73, 73, 73, 54},   {6, 73, 73, 73, 62},   {126, 9, 9, 9, 126},   {127, 73, 73, 73, 54},
            {62, 65, 65, 65, 34},   {127, 65, 65, 65, 62}, {127, 73, 73, 73, 65}, {127, 9, 9, 9, 1},
            {62, 65, 73, 73, 122},  {127, 8, 8, 8, 127},   {0, 65, 127, 65, 0},   {32, 64, 65, 63, 1},
            {127, 8, 20, 34, 65},   {127, 64, 64, 64, 64}, {127, 2, 12, 2, 127},  {127, 4, 8, 16, 127},
            {62, 65, 65, 65, 62},   {127, 9, 9, 9, 6},     {62, 65, 81, 33, 94},  {127, 9, 25, 41, 70},
            {38, 73, 73, 73, 50},   {1, 1, 127, 1, 1},     {63, 64, 64, 64, 63},  {31, 32, 64, 32, 31},
            {127, 32, 24, 32, 127}, {99, 20, 8, 20, 99},   {7, 8, 112, 8, 7},     {97, 81, 73, 69, 67},
            {8, 8, 62, 8, 8}, {8,8,8,8,8}, {64,32,16,8,4}};
        for (; *s && x + 5 * scale <= w; ++s, x += 6 * scale) {
            char a = *s;
            if (a >= 'a' && a <= 'z') a -= 32;
            int k = a >= 'A' && a <= 'Z' ? a - 'A' + 10 : a >= '0' && a <= '9' ? a - '0' : 36;
            if (a == '-') k = 37;
            if (a == '/') k = 38;
            if (a == '.') rect(x + 2*scale, y + 6*scale, scale, scale, c);
            if (k == 36 && a != '+') continue;
            for (int i = 0; i < 5; ++i)
                for (int j = 0; j < 7; ++j)
                    if ((font[k][i] >> j) & 1) rect(x + scale * i, y + scale * j, scale, scale, c);
        }
    }
    void center(int x, int y, const char* s, int scale, Color c) {
        text(x - (int(strlen(s)) * 6 - 1) * scale / 2, y, s, scale, c);
    }
    void indicator(int x, const char* s, bool ok, bool active) {
        rect(x, 10, 5, 5, active ? orange : ok ? mint : grid);
        text(x + 9, 9, s, 1, ok ? white : label);
    }

    void draw(const bb::Scope::View& trace, bool usbOn) {
        const auto& p = current.patch;
        rect(0, 0, w, h, bg);
        text(8, 6, "BAMBAM+", 2, mint);
        if (stage != Idle) text(104, 9, "BENCH", 1, orange);
        else {
            rect(94,2,76,21,tile);
            center(132,9,current.mods.reanim ? (current.mods.grind ? "FX  FON SPL" : "FX  FON CL") :
                   (current.mods.grind ? "FX  CL SPL" : "FX  CL CL"),1,mint);
        }
        indicator(179, "RING", ringOK, ringDown);
        indicator(233, "BAR", barOK, barDown);
        indicator(282, "USB", usbOn, false);

        rect(6, 26, 308, 36, tile);
        for (int i = 0; i < 9; ++i) {
            rect(18 + i, 43 - i, 4, 3, mint);
            rect(18 + i, 43 + i, 4, 3, mint);
            rect(298 - i, 43 - i, 4, 3, mint);
            rect(298 - i, 43 + i, 4, 3, mint);
        }
        char value[16];
        snprintf(value, sizeof value, "%02d", current.index);
        text(48, 37, value, 2, focus == Preset ? mint : label);
        center(181, 37, p.name, 2, white);
        if (focus == Preset) rect(42, 60, 236, 2, mint);

        rect(8, 97, 304, 1, grid);
        for (int x = 8; x < 312; x += 38)
            for (int y = 68; y < 127; y += 4) rect(x, y, 1, 2, grid);
        const int gap = p.bass.gap * bb::Scope::columns / 100;
        if (stage == Idle && p.bass.gap != trace.last.gap) text(104, 69, "PREVIEW", 1, yellow);
        for (int i = 0; i < bb::Scope::columns; ++i) {
            const auto v = trace.bin(i, gap);
            int top = (v.hi * 30) >> 15, bottom = (-v.lo * 30) >> 15;
            if (top + bottom) rect(8 + i, 97 - top, 1, 1 + top + bottom, i < gap ? mint : orange);
        }
        rect(8 + gap, 67, 1, 61, yellow);
        rect(8 + gap, 67, 5, 3, yellow);
        if (trace.pos >= 0) rect(8 + trace.pos, 67, 1, 61, white);

        constexpr const char* pages[] = {"MAIN","VOWEL","PITCH","ENV C","CHOKE","SENDS","ECHO","FX","SAG","RAMP","DRIVE","SPLIT","G BUS","F BUS"};
        static_assert(sizeof pages/sizeof *pages == pageCount, "page labels");
        rect(10,109,42,12,bg); rect(110,109,100,12,bg); rect(266,109,44,12,bg);
        text(14,111,"DEMO",1,mint);
        snprintf(value,sizeof value,"PAGE %s",pages[page]);
        center(160,111,value,1,white);
        text(273,111,"CHOKE",1,orange);
        for (int i = Fold; i <= Tempo; ++i) {
            const Field f = field(i);
            const int v = *f.value, x = (i - 1) * 80;
            rect(x + 4, 133, 72, 56, i == focus ? grid : tile);
            center(x + 40, 140, f.name, 1, i == focus ? mint : label);
            const char* pitch[] = {"RESET","GLIDE","LEGATO"};
            const char* div[] = {"1/16","1/8","1/8 D","1/4"};
            if (page == 2 && i == Fold) snprintf(value,sizeof value,"%s",pitch[v]);
            else if (page == 6 && i == Fold) snprintf(value,sizeof value,"%s",div[v]);
            else if (page == effectsPage && i <= Gap)
                snprintf(value,sizeof value,"%s",v ? (i==Fold?"FONDR":"SPLIT") : "CLASS");
            else if (page == sagPage && i == Width)
                snprintf(value,sizeof value,"%s",v==0?"PRE":v==1?"POST":current.mods.reanim?"BITE":"FOCUS");
            else if (page == sagPage && i == Gap && v >= 1000) {
                if (v < 100000) snprintf(value,sizeof value,"%d.%d",v/1000,(v/100)%10);
                else snprintf(value,sizeof value,"%d",(v+500)/1000);
            } else if (page == 9 && i == Tempo) {
                const char* profile[]={"FRENCH","INDUST","ZAAG","DNB","TECHNO","TOM","SNARE","HAT","KICK"};
                snprintf(value,sizeof value,"%s",profile[v]);
            } else snprintf(value,sizeof value,"%d",v);
            center(x + 40, 153, value, strlen(value)>3?2:3, white);
            rect(x + 10, 181, 60, 3, bg);
            const int length = page == sagPage && i == Gap ? int(12*log10f(.05f*v)+.5f) :
                               60*(v-f.low)/(f.high-f.low);
            rect(x + 10, 181, length, 3, i == Gap ? orange : mint);
        }
        rect(4, 196, 96, 39, grid);
        center(52, 209, "HIT", 2, white);
        rect(106, 196, 108, 39, current.loop ? orange : mint);
        center(160, 209, current.loop ? "STOP" : "LOOP", 2, bg);
        rect(220, 196, 96, 39, tile);
        center(268, 209, nextControl.cache ? "CACHE" : "LIVE", 2, nextControl.cache ? yellow : mint);
    }
};
} // namespace panel
