#!/usr/bin/env python3
"""LINK messages: reference encoder and receiver, for the firmware to match.
Frame: address, kind, length, payload, CRC-16 (low byte first, like every 16-bit value).
A frame never crosses into the next clock pulse. Run this file to test it."""
import random, struct

EVERYONE = 0            # other addresses are set on each receiving module
TEMPO, PATTERN = 1, 2
ROOM = 27               # bytes in one pulse at 125 kbit/s
PART = ROOM-5-5         # pattern bytes per frame
LOOP = 1536             # clock pulses in 16 bars, the longest pattern
SLOTS, PARTS = 4, 32
BPM = (20, 400)

def crc(data):          # CRC-16/CCITT-FALSE
    c = 0xffff
    for b in data:
        c ^= b << 8
        for _ in range(8): c = (c << 1 ^ (0x1021 if c & 0x8000 else 0)) & 0xffff
    return c

def frame(address, kind, payload):
    f = bytes([address, kind, len(payload)])+payload
    return f+struct.pack('<H', crc(f))

def tempo(now, at, bpm):
    """At pulse `now`, announce `bpm` from pulse `at`. Both count within 16 bars."""
    return frame(EVERYONE, TEMPO, struct.pack('<HHH', now, at, round(bpm*100)))

def pattern(address, slot, data):
    parts = [data[i:i+PART] for i in range(0, len(data), PART)]
    if not 0 < len(parts) <= PARTS or not 0 <= slot < SLOTS: raise ValueError('pattern does not fit')
    return [frame(address, PATTERN, struct.pack('<BHBB', slot, crc(data), i, len(parts))+p) for i, p in enumerate(parts)]

def frames(burst):
    """Valid frames in one pulse. Stops at the first damaged one: its length cannot be trusted."""
    out = []
    while len(burst) >= 5:
        n = burst[2]+5
        if len(burst) < n or crc(burst[:n-2]) != struct.unpack('<H', burst[n-2:n])[0]: break
        out.append((burst[0], burst[1], burst[3:n-2])); burst = burst[n:]
    return out

class Receiver:
    def __init__(self, address): self.address, self.tempo, self.ready, self.partial = address, None, {}, {}
    def pulse(self, burst):
        for address, kind, p in frames(burst):
            if address not in (EVERYONE, self.address): continue
            if kind == TEMPO and len(p) == 6:
                now, at, bpm = struct.unpack('<HHH', p)
                if now < LOOP and at < LOOP and BPM[0] <= bpm/100 <= BPM[1]: self.tempo = now, at, bpm/100
            elif kind == PATTERN and len(p) > 5: self.part(p)
    def part(self, p):
        slot, tag, i, n = struct.unpack('<BHBB', p[:5]); d = p[5:]
        if slot >= SLOTS or not i < n <= PARTS or len(d) > PART or (i < n-1 and len(d) != PART): return
        old = self.partial.get(slot)
        if not old or old[0] != (tag, n): old = self.partial[slot] = (tag, n), {}
        old[1][i] = d
        if len(old[1]) == n:            # complete: ready to swap in at the next pattern start
            whole = b''.join(old[1][k] for k in range(n)); del self.partial[slot]
            if crc(whole) == tag: self.ready[slot] = whole

if __name__ == '__main__':
    R = random.Random(1)
    assert crc(b'123456789') == 0x29b1                          # published check value
    t = tempo(90, 96, 140); assert t.hex() == '0001065a006000b036'+t[-2:].hex() and len(t) == 11
    print('test frame, 140 BPM from pulse 96, sent at 90:', t.hex(' '))
    a, b = Receiver(1), Receiver(2); a.pulse(t+tempo(91, 96, 140)); b.pulse(t)
    assert a.tempo == (91, 96, 140) and b.tempo == (90, 96, 140)
    # Address: only module 1 takes its patterns; everyone takes address 0.
    tunes = [R.randbytes(128) for _ in range(4)]; sent = [f for s, d in enumerate(tunes) for f in pattern(1, s, d)]
    assert max(map(len, sent)) == ROOM
    for f in sent: a.pulse(f); b.pulse(f)
    assert a.ready == dict(enumerate(tunes)) and not b.ready and not b.partial
    b.pulse(pattern(EVERYONE, 0, b'hello')[0]); assert b.ready == {0: b'hello'}
    # Parts of two versions never mix.
    c = Receiver(1); new = R.randbytes(128); p, q = pattern(1, 0, tunes[0]), pattern(1, 0, new)
    for f in p[:5]+q[5:]: c.pulse(f)
    assert not c.ready
    for f in q[:5]: c.pulse(f)
    assert c.ready == {0: new}
    # Every 1-bit and 2-bit error in a tempo and a full pattern frame.
    n = bad = 0
    for f in (t, sent[0]):
        w = int.from_bytes(f, 'big'); L = len(f)*8
        for i in range(L):
            for j in range(i, L):
                x = w ^ 1 << i ^ (1 << j if j != i else 0); n += 1; bad += bool(frames(x.to_bytes(len(f), 'big')))
    print(f'1 and 2 wrong bits: {bad} of {n} accepted'); assert not bad
    # Pure noise in place of a frame.
    N = 300000; bad = 0
    for _ in range(N):
        x = bytearray(R.randbytes(ROOM)); x[2] = R.choice((6, 22)); bad += bool(frames(bytes(x)))
    print(f'random bytes with a plausible length: {bad} of {N} accepted, about {N/65536:.1f} expected'); assert bad < 20
    # 10% of pulses lost, all four tunes repeated until complete.
    rounds = []
    for _ in range(500):
        r = Receiver(1); k = 0
        while len(r.ready) < 4:
            k += 1
            for f in sent:
                if R.random() > .1: r.pulse(f)
        assert r.ready == dict(enumerate(tunes)); rounds.append(k)
    print(f'four 64-step tunes: {len(sent)} pulses, {len(sent)/23:.1f} beats with one pulse per beat kept for tempo')
    print(f'with 10% of pulses lost: {sum(rounds)/500:.1f} passes on average, {max(rounds)} at worst in 500 runs')
