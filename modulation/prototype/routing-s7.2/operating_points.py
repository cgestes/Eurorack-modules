"""Reproducible Rastouille S7.2 nominal and corner checks."""

import itertools
import math


def front_end():
    print("S7.2 CV / CLK / RST inputs: 220k tip return, two 2.21k + 15n sections, nominal 1M ADS8688A")
    r, c, adc, rtip = 2210, 15e-9, 1e6, 220e3
    dc = adc / (adc + 2 * r)
    z_in = 1 / (1 / rtip + 1 / (adc + 2 * r))
    print(
        f"DC input impedance {z_in / 1e3:.2f} kOhm (1.68x S6.1 107.2 kOhm); 1k source drop {100 * 1000 / (1000 + z_in):.3f}%"
    )
    for scale, bias in [("±10.24 V (default)", 2.25), ("±5.12 V", 2.00), ("0 to 10.24 V", 2.50)]:
        print(f"  {scale}, typical current (Vin - {bias:.2f} V) / Rin")
        for jack in [-5, 0, 5, 10]:
            current = (jack - bias) / (adc + 2 * r)
            at_adc = jack - 2 * r * current
            if jack == 0:
                assert 0.0087 < at_adc < 0.0111
            if scale.startswith("0") and jack < 0 or scale.startswith("±5") and jack > 5:
                continue
            print(f"    {jack:3} V -> panel {jack - r * current:+.6f} V, at U9 {at_adc:+.6f} V")
    print("Measure offset and gain per jack and range. Cable/source resistance is external.")
    for source in (0, 1000):
        for hz in (0, 1024, 4000, 8000):
            y = 2j * math.pi * hz * c
            rs = source / (1 + source / rtip)
            transfer = (
                1
                / (1 + source / rtip)
                / ((1 + (r + rs) * y) * (1 + r * (y + 1 / adc)) + (r + rs) * (y + 1 / adc))
            )
            print(f"  Zsource {source:4} ohm / {hz:4} Hz -> {20 * math.log10(abs(transfer)):7.3f} dB")
    print("6-channel ADS8688A auto-scan @ 32 kS/s -> 5.333 kS/s per channel (187.5 us spacing).")
    corners = []
    for supply, vref, feed, pot, load in itertools.product(
        (3.15, 3.45), (2.997, 3.003), (0.99, 1.01), (0.8, 1.2), (150e-6, 250e-6)
    ):
        corners.append((supply - vref) * (1 / 201 + 1 / (330 * feed)) - 12 * vref / (100e3 * pot) - load)
    assert min(corners) > 0.0001 and max(corners) < 0.015
    print(
        f"LM4040 shunt current {min(corners) * 1e3:.3f} to {max(corners) * 1e3:.3f} mA (pots + Pico ADC_VREF only)."
    )


def detection():
    print("\nS7.2 clamped 1% TN plug detectors (10 jacks: CV1-4, TRIG1-4, CLK, RST) -> 2x 74HC165")
    print(
        "1% resistors (390k TN, 390k up to 3V3, 1M down, TRIP 150k/270k + 100nF), BAS70-04 clamps, +/-20 nA leakage."
    )
    r_tip, r_tn, r_up, r_dn, tr1, tr2 = 220e3, 390e3, 390e3, 1000e3, 150e3, 270e3
    for kind in ("plug", "empty CV/CLK/RST", "empty TRIG"):
        volts = []
        delta = []
        tips = []
        for a, b, c, d, e, f in itertools.product([0.99, 1.01], repeat=6):
            for vcc, z_adc, v_adc, leak in itertools.product(
                [3.15, 3.45], [850000+4420*0.999, 1150000+4420*1.001], [0, 5.25], [-2e-8, 2e-8]
            ):
                A, B, R = r_up * a, r_dn * b, r_tn * c
                trip = vcc * (tr2 * d) / (tr1 * e + tr2 * d)
                if kind == "plug":
                    tip, load = 0, math.inf
                elif kind == "empty CV/CLK/RST":
                    load = 1 / (1 / (r_tip * f) + 1 / z_adc)
                    tip = v_adc * load / z_adc
                else:
                    load = 200e3 * f
                    tip = 0
                sense = (vcc / A + tip / (R + load) + leak) / (1 / A + 1 / B + 1 / (R + load))
                volts.append(sense)
                delta.append(sense - trip)
                if math.isfinite(load):
                    tips.append(tip + (sense - tip) * load / (R + load))
        print(
            f"  {kind:17s}: sense {min(volts):.3f}..{max(volts):.3f} V, vs TRIP {min(delta) * 1e3:+.0f}..{max(delta) * 1e3:+.0f} mV"
        )
        if kind == "plug":
            assert min(delta) > 0.150
        elif kind == "empty CV/CLK/RST":
            assert max(delta) < -0.100
        else:
            assert max(delta) < -0.350 and max(tips) * 0.505 < 0.30
            print(f"    empty TRIG tip <= {max(tips):.3f} V (Q1-4 Vbase <= {max(tips) * 0.505:.3f} V)")
    print(
        f"  Max +/-13.2 V contact-overlap clamp current: {13.2e6 / (r_tn * 0.99):.1f} uA through BAS70-04."
    )
    print("  Digital 74HC165 readout: separate key and plug bits.")


def power_and_timing():
    print("\nS7.2 supply, filter and timing checks")
    ctl, logic = 0.27, 0.012  # +12 mA for 4 illuminated button LEDs + TCA9517A
    va = 0.0115 + 0.008 + 0.0005 + logic + 0.004  # +4 mA EOR drivers
    v15 = 0.008 + 4 * 0.0013 + 4 * 10 / 50000
    neg = 0.008 + 4 * 0.0013 + 4 * 5 / 50000
    f_lc = 1 / (2 * math.pi * math.sqrt(22e-6 * 47e-6))
    print(f"  V15 LC pi-filter (22 uH + 47 uF): corner {f_lc:.0f} Hz (ideal undamped model).")
    print(f"  U4 pass loss @ 13.2 V in, 4.85 V out: {(13.2 - 4.85) * va:.3f} W.")
    # Split the idle term out of U3. 70% is an assumed incremental efficiency,
    # not a measured total efficiency at light load. 35 mA is typical at 12 V.
    idle = 0.035
    incoming = idle + (5 * ctl / 0.8 + 15 * v15 / 0.7) / (10.8 - 0.6) + va
    print(
        f"  U3 planning allowance at low line {1000 * (idle + 15 * v15 / 0.7 / 10.2):.1f} mA including nominal 35 mA idle."
    )
    print(f"  Estimated +12 V rail @ 10.8 V: {incoming * 1000:.0f} mA; -12 V rail: {neg * 1000:.1f} mA.")
    p_out = (15.75 + 13.2) ** 2 / 990
    p_eor = (5.1 + 13.2) ** 2 / 990
    print(
        f"  Opposing-rail fault dissipation: OUT 1k 2W = {p_out:.3f} W; EOR 1k 0.5W = {p_eor:.3f} W (I_clamp <= 18.5 mA)."
    )
    assert p_out < 2.0 and p_eor < 0.5
    spi_bits = 32 + 5 * 24 + 8  # 1x ADC (32) + 4x DAC + LDAC (120) + 1x 74HC595 byte (8)
    print(f"  SPI0 clock time @ 12.5 MHz: {spi_bits}/12.5 = {spi_bits / 12.5:.2f} us of 31.25 us tick.")
    print("  R16 = 150R in series with MISO. Verify at GP16.")
    print(
        "  OUT1–4 use 4k7 jack feedback, 180 pF local feedback and 82k / 2n2 in series. See simulation/outputs.py."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    front_end()
    detection()
    power_and_timing()
