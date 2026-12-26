// LINK messages for firmware. Same format and limits as ../protocol.py; test.py compares the two.
#pragma once
#include <cstdint>
#include <cstring>

namespace link {
constexpr uint8_t Everyone=0, Tempo=1, Pattern=2, Filler=0x7f;   // Filler is ignored by every receiver
constexpr unsigned Overhead=5, Part=17, Loop=1536, Slots=4, Parts=32, Longest=27;

inline uint16_t crc(const uint8_t *p, unsigned n, uint16_t c=0xffff) {   // CRC-16/CCITT-FALSE
    while (n--) { c^=uint16_t(*p++)<<8; for (int i=0;i<8;++i) c=c&0x8000?uint16_t(c<<1^0x1021):uint16_t(c<<1); }
    return c;
}
inline unsigned put16(uint8_t *p, uint16_t v) { p[0]=uint8_t(v); p[1]=uint8_t(v>>8); return 2; }
inline uint16_t get16(const uint8_t *p) { return uint16_t(p[0]|p[1]<<8); }

// Each writer returns the bytes written.
inline unsigned frame(uint8_t *out, uint8_t address, uint8_t kind, const uint8_t *payload, unsigned n) {
    out[0]=address; out[1]=kind; out[2]=uint8_t(n); memmove(out+3,payload,n);
    return n+3+put16(out+3+n,crc(out,n+3));
}
inline unsigned tempo(uint8_t *out, uint16_t now, uint16_t at, uint16_t bpm100) {
    uint8_t p[6]; put16(p,now); put16(p+2,at); put16(p+4,bpm100);
    return frame(out,Everyone,Tempo,p,6);
}
inline unsigned parts(unsigned size) { return (size+Part-1)/Part; }
inline unsigned pattern(uint8_t *out, uint8_t address, uint8_t slot, const uint8_t *data, unsigned size, uint8_t part) {
    uint8_t p[5+Part]; unsigned from=part*Part, n=size-from<Part?size-from:Part;
    p[0]=slot; put16(p+1,crc(data,size)); p[3]=part; p[4]=uint8_t(parts(size)); memcpy(p+5,data+from,n);
    return frame(out,address,Pattern,p,5+n);
}

// Feed it the bytes of one pulse as they arrive. After a damaged frame it ignores the rest of the pulse.
struct Reader {
    uint8_t buf[260]; unsigned n=0; bool dead=false;
    void pulse() { n=0; dead=false; }
    const uint8_t *push(uint8_t b) {            // a complete valid frame, or null
        if (dead) return nullptr;
        buf[n++]=b;
        if (n<Overhead || n<buf[2]+Overhead) return nullptr;
        n=0;
        if (crc(buf,buf[2]+3)==get16(buf+3+buf[2])) return buf;
        dead=true; return nullptr;
    }
    bool clean() const { return !dead && n==0; }
};

struct Receiver {
    uint8_t address;
    bool heard=false; uint16_t now=0, at=0, bpm100=0;                     // last tempo message
    struct Slot { bool open=false, ready=false; uint16_t tag=0; uint8_t count=0; uint32_t have=0; unsigned size=0, readySize=0;
                  uint8_t data[Parts*Part], done[Parts*Part]; } slot[Slots];
    uint32_t complete=0;
    explicit Receiver(uint8_t a) : address(a) {}
    uint8_t take(const uint8_t *f) {                                    // kind that was accepted, or 0
        const uint8_t *p=f+3; unsigned n=f[2];
        if (f[0]!=Everyone && f[0]!=address) return 0;
        if (f[1]==Tempo && n==6) {
            uint16_t a=get16(p), b=get16(p+2), t=get16(p+4);
            if (a>=Loop || b>=Loop || t<2000 || t>40000) return 0;
            heard=true; now=a; at=b; bpm100=t; return Tempo;
        }
        if (f[1]!=Pattern || n<=5) return 0;
        unsigned s=p[0], i=p[3], c=p[4], d=n-5; uint16_t tag=get16(p+1);
        if (s>=Slots || i>=c || c>Parts || d>Part || (i+1<c && d!=Part)) return 0;
        Slot &x=slot[s];
        if (!x.open || x.tag!=tag || x.count!=c) { x.open=true; x.tag=tag; x.count=uint8_t(c); x.have=0; }
        memcpy(x.data+i*Part,p+5,d); x.have|=1u<<i;
        if (i+1==c) x.size=i*Part+d;
        if (x.have!=(c==32?~0u:(1u<<c)-1)) return Pattern;
        x.open=false;
        if (crc(x.data,x.size)==tag) { memcpy(x.done,x.data,x.size); x.readySize=x.size; x.ready=true; ++complete; }
        return Pattern;
    }
};
}
