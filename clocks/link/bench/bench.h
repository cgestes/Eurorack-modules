// What the two boards do, without any hardware, so it also runs on a computer.
#pragma once
#include "link.h"

namespace bench {
constexpr uint32_t Rates[]={62500,125000,250000,500000};
constexpr double HighUs=2500, GuardUs=200, RoomUs=2200;
inline double away(double v) { return v<0 ? -v : v; }
inline unsigned room(uint32_t rate) { return unsigned(RoomUs*rate/1e7); }
inline double pulseUs(double bpm) { return 6e7/bpm/24; }          // its own inverse

struct Sender {
    unsigned rate=1; bool data=true; double bpm=70;
    uint16_t pos=link::Loop-1;                 // position of the pulse last made
    bool waiting=false; uint16_t at=0; double next=0; unsigned step=0;
    uint8_t tune[link::Slots][128]; uint8_t burst[128]; unsigned bytes=0;
    Sender() { uint32_t x=1; for (auto &t : tune) for (auto &b : t) { x^=x<<13; x^=x>>17; x^=x<<5; b=uint8_t(x>>11); } }
    void jump(bool announced) {                // 70 to 140 or back
        next=bpm<100?140:70; waiting=true;
        unsigned p=(pos+1u)%link::Loop;
        if (announced) { unsigned bar=(p/96+1)*96; if (bar-p<4) bar+=96; at=uint16_t(bar%link::Loop); }
        else at=uint16_t(p);
    }
    double pulse() {                           // fills burst, returns the time to the next pulse in us
        pos=uint16_t((pos+1)%link::Loop); bytes=0;
        bool announce=waiting; uint16_t when=at; double told=next;
        if (waiting && pos==at) { bpm=next; waiting=false; }
        if (!announce) { announce=pos%24==0; when=pos; told=bpm; }
        if (!data) return pulseUs(bpm);
        unsigned space=room(Rates[rate]);
        if (announce) bytes=link::tempo(burst,pos,when,uint16_t(told*100+.5));
        while (space-bytes>=link::Longest) {   // patterns, over and over
            unsigned n=link::parts(128); bytes+=link::pattern(burst+bytes,1,uint8_t(step/n),tune[step/n],128,uint8_t(step%n));
            step=(step+1)%(n*link::Slots);
        }
        if (space-bytes>=link::Overhead) {     // exactly fill the pulse, the hardest case
            uint8_t junk[link::Longest]; for (auto &b : junk) b=uint8_t(crcSeed=link::crc(&b,1,crcSeed));
            bytes+=link::frame(burst+bytes,link::Everyone,link::Filler,junk,space-bytes-link::Overhead);
        }
        return pulseUs(bpm);
    }
    uint16_t crcSeed=1;
};

struct Range { double lo=1e9, hi=-1e9; void add(double v) { if (v<lo) lo=v; if (v>hi) hi=v; } bool any() const { return hi>=lo; } };

// Largest gap, in ms, between a player running at period `est` and the true pulse spacing `real` (us).
inline double miss(double est, double real) { return (est<real ? real-est : (1-real/est)*real)/1000; }

struct Meter {
    // Times come from three edge counters that share one clock. Bytes and messages use the processor's own time.
    double ticksPerUs; unsigned rate=1;
    link::Reader reader; link::Receiver rx{1};
    struct Count { uint32_t ref=0, link=0, trig=0, clean=0, damaged=0, empty=0, tempo=0; Range edge, width; } c;
    struct Jump { bool ready=false, announced=false, told=false; double from=0, to=0, plain=0, link=0; } jump;
    explicit Meter(double t) : ticksPerUs(t) {}

    bool haveRef=false, inPulse=false, seen=false; uint32_t refAt=0, linkAt=0; double edgeUs=0;
    unsigned bytes=0;
    double lastGap=0, est=0, wait=0, estNew=0; bool fresh=false;   // for the pulse in progress
    bool synced=false; uint16_t pos=0; double bpm=0, nextBpm=0; bool pending=false; uint16_t at=0;
    bool wasAnnounced=false;

    double us(uint32_t from, uint32_t to) const { return ((to-from)&0x7fffffff)/ticksPerUs; }
    void clear() { c=Count{}; rx.complete=0; }

    void ref(bool high, uint32_t t) {
        if (!high) return;
        ++c.ref;
        if (haveRef) gap(us(refAt,t));
        haveRef=true; refAt=t; seen=false;
    }
    void link(bool high, uint32_t t, double nowUs) {
        if (high) {
            if (!haveRef && c.link) gap(us(linkAt,t));       // no REF wire: compare with LINK itself
            ++c.link; linkAt=t; inPulse=true; bytes=0; reader.pulse(); edgeUs=nowUs;
            if (haveRef && !seen) { c.edge.add(us(refAt,t)); seen=true; }
            begin();
        } else if (inPulse) {
            inPulse=false; c.width.add(us(linkAt,t)-HighUs);
            if (!bytes) ++c.empty;
            else if (reader.clean() && bytes+link::Overhead>room(Rates[rate])) ++c.clean;
            else ++c.damaged;
        }
    }
    void trig(bool high) { if (high) ++c.trig; }
    void byte(uint8_t b, double nowUs) {
        ++bytes;
        const uint8_t *f=reader.push(b);
        if (!f || rx.take(f)!=link::Tempo) return;
        ++c.tempo; synced=true; pos=rx.now;
        if (rx.at==rx.now) {                     // applies to the pulse in progress
            double told=rx.bpm100/100.; pending=false;
            if (told!=bpm) { bpm=told; estNew=pulseUs(told); wait=nowUs-edgeUs; fresh=true; }
        } else { pending=true; at=rx.at; nextBpm=rx.bpm100/100.; }
    }
    void begin() {                               // a new pulse: choose the speed to play at
        fresh=false; wasAnnounced=false;
        if (!synced) return;
        pos=uint16_t((pos+1)%link::Loop);
        if (pending && pos==at) { bpm=nextBpm; pending=false; wasAnnounced=true; }
        est=pulseUs(bpm);
    }
    void gap(double real) {                      // the pulse that just ended really lasted `real`
        if (lastGap && away(real/lastGap-1)>.02) {
            jump.ready=true; jump.from=pulseUs(lastGap); jump.to=pulseUs(real); jump.plain=miss(lastGap,real);
            jump.announced=wasAnnounced; jump.told=est>0 && (fresh || wasAnnounced);
            double e=fresh?estNew:est, worst=e?miss(e,real):0;
            if (fresh && est) { double d=wait<real?wait:real, late=d*away(real/est-1)/1000; if (late>worst) worst=late; }
            jump.link=worst+(c.edge.any()?c.edge.hi/1000:0);
        }
        lastGap=real;
    }
};
}
