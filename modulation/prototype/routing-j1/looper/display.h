#pragma once
#include "screen.h"
#include "gesture.h"
namespace ui {
enum Field { Map, Length, Tempo, Clock, Direction, Speed, Dub, Slot, Save, Load, Calibrate, Fields };
enum Message {
    Normal,
    WaitSPI,
    MustStop,
    Confirm,
    Stored,
    Loaded,
    NoSlot,
    Failed,
    TooLong,
    Learn,
    CalOK,
    BadCal
};
struct View {
    unsigned field = 0, mode = 0, mask = 0, slot = 1, dir = 0, speed = 2, bpm = 120, bars = 0, seconds10 = 0,
             bar = 0, late = 0;
    int x = 0, y = 0, z = 0;
    bool vector = true, held = false, armed = false, offset = false, edit = false, ext = false, full = false;
    unsigned progress = 0;
    Message msg = Normal;
};
inline void paint(rastouille::Screen &s, const View &f) {
    using namespace rastouille;
    static int xs[56]{}, ys[56]{}, idx = 0;
    const char *names[] = {"MAP", "BARS", "BPM",  "CLOCK", "DIR", "SPEED",
                           "DUB", "SLOT", "SAVE", "LOAD",  "CAL"};
    const char *modes[] = {"LIVE", "REC", "PLAY", "WAIT"};
    const char *dirs[] = {"FWD", "REV", "BOUNCE"};
    const char *speeds[] = {"1/4", "1/2", "1x", "2x", "4x"};
    const char *msg[] = {"",
                         "WAIT FOR CONVERTERS",
                         "STOP + DISARM FIRST",
                         "TAP AGAIN TO CONFIRM",
                         "SAVED",
                         "LOADED / KEY 2 PLAY",
                         "EMPTY OR INVALID SLOT",
                         "STORAGE ERROR",
                         "OVER 128s / LESS BARS",
                         "MOVE XYZ FULL THEN TAP",
                         "CALIBRATED",
                         "RETRY CALIBRATION"};
    s.rect(0, 0, width, height, ink);
    s.text(6, 5, "J", 2, colors[2]);
    s.text(26, 5, f.held ? "HOLD" : modes[f.mode], 2, f.mode == 1 ? colors[1] : colors[0]);
    Label t;
    t.number(f.seconds10 / 10).put('.').number(f.seconds10 % 10).put('s');
    s.text(95, 5, t.text, 2, white);
    s.text(247, 5, f.armed ? "OUT ON" : "MUTED", 2, f.armed ? colors[1] : gray);
    s.rect(6, 25, 308, 4, gray);
    if (f.progress)
        s.rect(6, 25, f.progress, 4, colors[2]);
    s.rect(6, 35, 102, 102, rgb(0x1e3336));
    s.rect(57, 35, 1, 102, gray);
    s.rect(6, 86, 102, 1, gray);
    xs[idx] = 57 + f.x;
    ys[idx] = 86 - f.y;
    idx = (idx + 1) % 56;
    for (int i = 0; i < 56; i++) {
        int j = (idx + i) % 56;
        if (xs[j])
            s.rect(xs[j] - 1, ys[j] - 1, 2, 2, i < 36 ? gray : colors[0]);
    }
    s.rect(54 + f.x, 83 - f.y, 7, 7, white);
    s.rect(6, 140, 102, 3, gray);
    s.rect(55 + f.z, 139, 5, 5, colors[2]);
    Label val;
    switch (f.field) {
    case Map:
        val.add(f.vector ? "VECTOR" : "DIRECT");
        break;
    case Length:
        if (f.bars)
            val.number(f.bars);
        else
            val.add("FREE");
        break;
    case Tempo:
        val.number(f.bpm);
        break;
    case Clock:
        val.add(f.ext ? "EXT" : "INT");
        break;
    case Direction:
        val.add(dirs[f.dir]);
        break;
    case Speed:
        val.add(speeds[f.speed]);
        break;
    case Dub:
        if (!f.mask)
            val.add("OFF");
        else
            for (int n = 0; n < 3; n++)
                if (f.mask & (1 << n))
                    val.put("XYZ"[n]);
        break;
    case Calibrate:
        val.add("CENTER");
        break;
    default:
        val.number(f.slot).add(f.full ? " USED" : " NEW");
    }
    s.rect(116, 35, 198, 26, f.edit ? colors[2] : rgb(0x243b40));
    s.text(120, 41, names[f.field], 2, f.edit ? ink : white);
    s.right(309, 41, val, 2, f.edit ? ink : colors[2]);
    Label b;
    if (f.bars)
        b.add("BAR ").number(f.bar).put('/').number(f.bars);
    else
        b.add("FREE");
    b.add("  ").number(f.bpm).add(f.ext ? " EXT" : " BPM");
    s.text(119, 68, b.text, 1, white);
    s.text(119, 82, "1 REC/STOP    2 PLAY/HOLD", 1, white);
    s.text(119, 96, "3 DUB", 1, white);
    for (int i = 0; i < 3; i++) {
        char a[2] = {char('X' + i), 0};
        s.text(163 + i * 11, 96, a, 1, (f.mask >> i) & 1 ? colors[1] : gray);
    }
    s.text(204, 96, "4 OFFSET", 1, f.offset ? colors[2] : gray);
    Label st;
    st.add(dirs[f.dir]).put(' ').add(speeds[f.speed]).add("   SLOT ").number(f.slot);
    s.text(119, 110, st.text, 1, white);
    Label late;
    late.add("LATE ").number(f.late);
    s.text(119, 126, late.text, 1, f.late ? colors[1] : gray);
    s.text(6, 155, f.msg != Normal ? msg[f.msg] : "TURN MENU / TAP EDIT / HOLD ARM", 1,
           f.msg == Normal ? gray : colors[2]);
}
} // namespace ui
