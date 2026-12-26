#include "display.h"
#include <cstdio>
#include <cmath>
static rastouille::Screen screen;
int main() {
    ui::View f;
    f.mode = gesture::Play;
    f.armed = true;
    f.seconds10 = 58;
    f.progress = 112;
    f.bpm = 120;
    f.bars = 8;
    f.bar = 3;
    f.slot = 5;
    f.full = true;
    f.vector = true;
    f.mask = 4;
    f.offset = true;
    for (unsigned field = 0; field < ui::Fields; field++) {
        f.field = field;
        f.edit = field < ui::Save;
        ui::paint(screen, f);
    }
    f.field = ui::Direction;
    f.dir = 2;
    f.edit = true;
    for (int i = 0; i < 56; i++) {
        float a = 6.2831853f * i / 56.f;
        float r = 35 + 11 * sinf(3 * a);
        f.x = int(cosf(a) * r);
        f.y = int(sinf(a) * r);
        f.z = int(39 * cosf(2 * a));
        ui::paint(screen, f);
    }
    for (auto px : screen.pixels) {
        putchar(((px >> 11) * 255 + 15) / 31);
        putchar((((px >> 5) & 63) * 255 + 31) / 63);
        putchar(((px & 31) * 255 + 15) / 31);
    }
}
