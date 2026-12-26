#!/usr/bin/env python3
"""Compares link.h with ../protocol.py, then runs both boards' logic against each other in virtual time. Needs clang++ or g++."""
import ctypes, random, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.dont_write_bytecode = True; sys.path.insert(0, str(HERE.parent))
import protocol as P
SRC = r'''
#include "bench.h"
#include <cstdio>
extern "C" {
unsigned c_tempo(uint8_t *o, unsigned a, unsigned b, unsigned t) { return link::tempo(o,a,b,t); }
unsigned c_pattern(uint8_t *o, unsigned a, unsigned s, const uint8_t *d, unsigned n, unsigned i) { return link::pattern(o,a,s,d,n,i); }
void *c_new(unsigned a) { return new link::Receiver(a); }
void c_free(void *r) { delete (link::Receiver*)r; }
void c_pulse(void *r, const uint8_t *b, unsigned n) { link::Reader x; for (unsigned i=0;i<n;++i) if (auto f=x.push(b[i])) ((link::Receiver*)r)->take(f); }
unsigned c_get(void *r, unsigned s, uint8_t *o) { auto &x=((link::Receiver*)r)->slot[s]; if (!x.ready) return 0; memcpy(o,x.done,x.readySize); return x.readySize; }
unsigned c_tempo_of(void *r, uint16_t *o) { auto &x=*(link::Receiver*)r; o[0]=x.now; o[1]=x.at; o[2]=x.bpm100; return x.heard; }
// One run of both boards: edge delay in us, one byte in `spoil` damaged, a jump every 200 pulses.
void c_run(unsigned rate, unsigned pulses, unsigned spoil, bool data, double *out) {
    using namespace bench; constexpr double T=37.5;
    Sender s; Meter m(T); s.rate=m.rate=rate; s.data=data; double t=100; unsigned n=0, jumps=0, seed=7; double plain=0, ann=0, late=0; bool told=true;
    for (unsigned k=0;k<pulses;++k) {
        if (k%200==150) s.jump(k/200%4<2);
        double gap=s.pulse(); auto tick=[&](double u){ return uint32_t(uint64_t((t+u)*T)&0x7fffffff); };
        m.ref(true,tick(0)); m.link(true,tick(1.5),t+1.5);
        if (m.jump.ready) { m.jump.ready=false; ++jumps; if (m.jump.plain>plain) plain=m.jump.plain; double &w=m.jump.announced?ann:late; if (m.jump.link>w) w=m.jump.link; told&=m.jump.told; }
        for (unsigned i=0;i<s.bytes;++i) { uint8_t b=s.burst[i]; if (spoil && ++n%spoil==0) b^=1u<<(seed++%8); m.byte(b,t+GuardUs+(i+1)*1e7/Rates[rate]+20); }
        m.link(false,tick(HighUs+1.7),t+HighUs+1.7); t+=gap;
    }
    double r[]={double(m.c.clean),double(m.c.damaged),double(m.c.empty),double(m.rx.complete),double(jumps),plain,ann,late,double(told),m.c.edge.lo,m.c.edge.hi,m.c.width.lo,m.c.width.hi};
    for (unsigned i=0;i<sizeof r/sizeof *r;++i) out[i]=r[i];
}
}'''
with tempfile.TemporaryDirectory() as d:
    (Path(d)/'t.cpp').write_text(SRC); lib = str(Path(d)/'t.so')
    subprocess.run([shutil.which('clang++') or 'g++', '-std=c++17', '-O1', '-Wall', '-Wextra', '-Werror', '-shared', '-fPIC', '-I', str(HERE), str(Path(d)/'t.cpp'), '-o', lib], check=True)
    L = ctypes.CDLL(lib); L.c_new.restype = ctypes.c_void_p
    for f in (L.c_free, L.c_pulse, L.c_get, L.c_tempo_of): f.argtypes = None
    buf = ctypes.create_string_buffer(1024); V = ctypes.c_void_p; R = random.Random(2)
    for _ in range(3000):                       # same bytes out
        a, b, t = R.randrange(1536), R.randrange(1536), R.randrange(2000, 40001)
        n = L.c_tempo(buf, a, b, t); assert buf.raw[:n] == P.tempo(a, b, t/100)
        x = R.randbytes(R.randrange(1, 545)); ad, s = R.randrange(256), R.randrange(4)
        for i, f in enumerate(P.pattern(ad, s, x)): n = L.c_pattern(buf, ad, s, x, len(x), i); assert buf.raw[:n] == f
    pulses = 0
    for _ in range(400):                        # same result in, with damage, wrong addresses and nonsense
        c, p = V(L.c_new(3)), P.Receiver(3); todo = []
        for _ in range(6): todo += P.pattern(R.choice((0, 3, 3, 3, 4)), R.randrange(4), R.randbytes(R.randrange(1, 545)))
        if R.random() < .5: R.shuffle(todo)
        todo += [P.tempo(R.randrange(1700), R.randrange(1700), R.randrange(1000, 50000)/100) for _ in range(10)]
        todo += [P.frame(R.choice((0, 3)), R.randrange(4), R.randbytes(R.randrange(30))) for _ in range(20)]
        while todo:
            burst = b''.join(todo.pop() for _ in range(min(len(todo), R.randrange(1, 5)))); 
            if R.random() < .1: burst = bytearray(burst); burst[R.randrange(len(burst))] ^= 1 << R.randrange(8); burst = bytes(burst)
            L.c_pulse(c, burst, len(burst)); p.pulse(burst); pulses += 1
        for s in range(4): n = L.c_get(c, s, buf); assert (buf.raw[:n] or None) == p.ready.get(s)
        o = (ctypes.c_uint16*3)(); h = L.c_tempo_of(c, o); assert (tuple(o) if h else None) == (p.tempo and (*p.tempo[:2], round(p.tempo[2]*100)))
        L.c_free(c)
    print(f'link.h matches protocol.py: 3000 random messages out, {pulses} pulses in')
    names = 'clean damaged empty patterns jumps plain_ms announced_ms late_ms told edge_lo edge_hi width_lo width_hi'.split()
    for rate in range(4):
        o = (ctypes.c_double*13)(); L.c_run(rate, 2060, 0, True, o); r = dict(zip(names, o)); print(['62.5k', '125k', '250k', '500k'][rate], {k: round(v, 3) for k, v in r.items()})
        assert r['clean'] == 2060 and not r['damaged'] and r['jumps'] == 10 and r['told'] and r['announced_ms'] < .01 and 17.8 < r['plain_ms'] < 17.9
        assert rate == 0 or r['patterns'] > 50
    o = (ctypes.c_double*13)(); L.c_run(1, 2060, 500, True, o); r = dict(zip(names, o)); print('125k, 1 byte in 500 damaged', {k: round(v, 3) for k, v in r.items()})
    assert 90 < r['damaged'] < 120 and r['clean']+r['damaged'] == 2060 and r['patterns'] > 20
    L.c_run(1, 500, 0, False, o); assert o[2] == 500; print('no data: 500 empty pulses, clock still counted')
