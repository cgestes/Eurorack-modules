# LINK: clock and data on one cable

**Simulation only, nothing measured.** [Explore the results](../prototypes/Link-simulation.html) offline, or read [results.json](results.json). The [breadboard test](bench/README.md) is ready to build.

The rising edge is the clock, 24 per beat. The pulse stays high for 2.5 ms. From 0.2 ms after the edge, serial data (8N1) switches between 5 V and 8 V. The receiver detects the clock at 2 V and the data at 6.5 V.

## Findings

- **Use 125 kbit/s.** It passes every chain tested, stress included, except the slow op-amp mult and the logic buffer. It carries 27 bytes per pulse, 648 per beat.
- **An ordinary TL072 buffered mult passes the data**, as do two in a row.
- **A slow op-amp mult (0.3 V/µs) loses it**, and is borderline at 62.5 kbit/s. **A logic buffer always loses it.** The clock edge passes both, and the pulse length changes by 2 µs or less, so data coded in the pulse length (steps of 100 µs) would survive.
- **70 to 140 BPM:** worst error 214 ms with one pulse per beat, 8.9 ms with a plain 24-pulse clock, 0.6 ms with LINK launched too late to announce, 0.04 ms announced. **140 to 70:** 429, 18, 1.1 and 0.05 ms.
- **Do not patch LINK into unfiltered edge-coupled trigger inputs.** The generic model counts 71 triggers in one pulse. Rastouille S7 TRIG, the NLC clock input and Bongo Fury each count one. Bongo Fury is hit about 36% harder (1.20 V against 0.88 V at its trigger node).
- **Noise:** with 30 pF to an audio cable from a 1 kohm source, the clock edge alone couples a 6.9 mV peak below 20 kHz. The burst alone couples about 4 mV, and lasts 2 ms.
- **Data below 0 V, between pulses,** passes the same chains and does not hit Bongo Fury harder. It fools the edge-coupled input just as much, needs a negative supply and arrives later. Not chosen.

## Messages

[protocol.py](protocol.py) is the reference encoder and receiver. [link.h](bench/link.h) is the same thing for firmware, checked against it.

| Byte | Content |
|---|---|
| 0 | Address: 0 is everyone, any other number is set on the receiving module |
| 1 | Kind: 1 tempo, 2 pattern |
| 2 | Payload length |
| 3… | Payload |
| last 2 | CRC-16/CCITT-FALSE of everything before it |

16-bit values are sent low byte first. A frame always fits inside one clock pulse, 27 bytes at 125 kbit/s. After a damaged frame, the receiver ignores the rest of that pulse.

- **Tempo**, always to everyone: position now, position of the change, BPM × 100. Positions count clock pulses within 16 bars, 0 to 1535. 140 BPM from pulse 96, sent at pulse 90: `00 01 06 5a 00 60 00 b0 36 58 19`.
- **Pattern**: slot 0 to 3 (the track, on Rastouille), CRC-16 of the whole pattern, part number, number of parts, then up to 17 bytes. The receiver checks the whole pattern again, then swaps it in at the next pattern start. Parts of two versions never mix.
- **Several modules:** each keeps only its own address and address 0. Two modules with the same address play the same patterns.
- **No replies:** the sender repeats patterns. With 10% of pulses lost, four 64-step tunes needed 2.3 passes on average and 5 at worst in 500 runs. One pass is 32 pulses, about 1.4 beats.

Checked: no frame with one or two wrong bits is accepted. Pure noise passes about once in 65,000 tries, so the receiver also rejects impossible tempos and positions. In the cable simulation, 104 runs damaged the data and no wrong frame was accepted.

## Assumptions

- Cables are 150 pF/m. Stress triples that and uses 8 other messages. Every decode is repeated with ±0.4 V of offset.
- Op-amps are one pole with a slew limit: 8 V/µs and 3 MHz for the TL072, 0.3 V/µs and 0.7 MHz for the slow one. Each has a 1 kohm output resistor and 100 kohm input. Mults with filters, other gains or clamped inputs are not covered.
- The Rastouille and NLC inputs follow our schematics, reduced to their first stage. The edge-coupled input (1 nF) and the 4000 logic thresholds (7.1 V and 4.7 V on 12 V) are generic. That logic input does not see a plain 5 V clock at all, and its margin with data is only 0.3 V.
- The tempo model assumes an ideal clock, an 11-byte tempo frame, 20 µs of processing and Rastouille's 32 kHz output rate. It leaves out converter delay and processor jitter.
- Random noise, ground loops, plugging transients and radio pickup are not modelled.

## Run

```sh
python3 protocol.py   # message tests
python3 simulate.py   # needs ngspice
```
