# Parts and wiring

Written by `circuit.py` from the parts list it simulates.

## Parts

| Part | Quantity | References |
|---|---|---|
| Raspberry Pi Pico 2 | 2 | A, B |
| 3.5 mm mono jack | 4 | J2 to J5 |
| ±12 V supply lead | 1 | J1 |
| 1N4148 | 1 | D3 |
| 1N5819 | 2 | D1, D2 |
| 2N3904 | 1 | Q1 |
| Capacitor 10 µF electrolytic, 25 V | 2 | C1, C2 |
| Capacitor 100 nF ceramic | 3 | C3, C4, C5 |
| LM393 | 1 | U2 |
| Resistor 100k | 3 | R6, R18, R19 |
| Resistor 10k | 2 | R14, R20 |
| Resistor 120k | 2 | R12, R16 |
| Resistor 18k | 1 | R15 |
| Resistor 1k | 3 | R5, R7, R21 |
| Resistor 2.2k | 2 | R13, R17 |
| Resistor 27k | 1 | R10 |
| Resistor 3.3k | 1 | R4 |
| Resistor 33k | 2 | R1, R9 |
| Resistor 4.7k | 1 | R3 |
| Resistor 5.6k | 1 | R11 |
| Resistor 56k | 1 | R2 |
| Resistor 68k | 1 | R8 |
| TL072 | 1 | U1 |

5% resistors are fine.

## Wiring

Everything on one line is joined. Tick each line with a meter before powering.

| Net | Connect |
|---|---|
| +12V | D1 K, C1 +, C3, U1 8 |
| +3V3 | B 3V3 (36), R10, R13, R14, R17, R20 |
| -12V | D2 A, C2 -, C4, U1 4 |
| GND | J1 GND, C1 -, C2 +, C3, C4, C5, A GND (3), B GP22 (29), B GND (28), R4, J2 S, J3 S, R6, J4 S, J5 S, R9, U2 4, R11, R15, R19, D3 A, Q1 E |
| VBUS | C5, B VBUS (40), U2 8 |
| +12IN | J1 +12, D1 A |
| -12IN | J1 -12, D2 K |
| BASE | R18, R19, D3 K, Q1 B |
| CLK | A GP2 (4), R1 |
| CLK_N | B GP6 (9), U2 1, R12, R13 |
| DATA | A GP0 (1), R2 |
| DATA_N | B GP1 (2), U2 7, R16, R17 |
| DRIVE | U1 1, R3, R5 |
| FB | U1 2, R3, R4 |
| FOLLOW | U1 6, U1 7, R7 |
| LINK_IN | J5 T, R8, R18 |
| LINK_OUT | R5, J2 T |
| MIX | U1 3, R1, R2 |
| MULT_IN | U1 5, J3 T, R6 |
| MULT_OUT | R7, J4 T |
| REF_RX | B GP7 (10), R21 |
| REF_TX | A GP3 (5), R21 |
| SENSE | R8, R9, U2 2, U2 6 |
| TH_CLK | U2 3, R10, R11, R12 |
| TH_DATA | U2 5, R14, R15, R16 |
| TRIG_N | B GP8 (11), Q1 C, R20 |
