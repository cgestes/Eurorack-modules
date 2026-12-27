# Controls S7.5.1 · TLV7034PWR prototype option

Use this variant if JLCPCB has too few TLV7044PWRs for **U103, U104 and U105**. In the [component matching screen](https://jlcpcb.com/help/article/component-matching-guidelines-for-pcba-orders), use the magnifier on that row to select [TI TLV7034PWR, C3658291](https://jlcpcb.com/partdetail/TexasInstruments-TLV7034PWR/C3658291) for all three positions. Two assembled sets need six. Confirm the row is checked and the deficit is gone. Leave U106 and U107 as SN74HCS165DR.

For a new upload, use **one** alternate BOM with its original ZIP and CPL.

| Job | PCB | Parts | Placement |
|---|---|---|---|
| Core + Controls + J1, 372 placements | [ZIP](../../Panels/Core-Controls-J1/UPLOAD-Core-Controls-J1.zip) | [Alternate BOM](BOM-Core-Controls-J1.csv) | [CPL](../../Panels/Core-Controls-J1/CPL.csv) |
| Core + Controls, 363 placements | [ZIP](../../Panels/Core-Controls/UPLOAD-Core-Controls.zip) | [Alternate BOM](BOM-Core-Controls.csv) | [CPL](../../Panels/Core-Controls/CPL.csv) |
| Controls only, 128 placements | [ZIP](../../Controls-S7.5.1/UPLOAD-Controls-S7.5.1.zip) | [Alternate BOM](BOM-Controls-S7.5.1.csv) | [CPL](../../Controls-S7.5.1/CPL.csv) |

## Scope of the substitution

The baseline schematic, worksheet, stock snapshot and standard BOM still identify the open-drain TLV7044PWR. Record the TLV7034PWR substitution on the build traveler. This exception to the open-drain instruction covers only these three ICs on S7.5.1.

- [TI's shared datasheet](https://www.ti.com/lit/ds/symlink/tlv7044.pdf#page=5), Figure 4-7 and Table 4-3, gives the same PW14 pinout. The electrical table for quad devices on page 10 covers both input stages. The TLV7034 actively drives high as well as low. Both versions use the same detection polarity.
- Each of the 12 outputs goes to one Schmitt data input on a [SN74HCS165](https://www.ti.com/lit/ds/symlink/sn74hcs165.pdf), with one 100 kΩ pull-up to the shared 3.3 V rail. No other driver shares any of these nets. Keep R154–R163 and R172–R173 fitted. A low output sinks about 33 µA through the pull-up at nominal voltage, under 35 µA through it at 3.45 V and −1% resistance.
- Both EasyEDA packages use the same 14 numbered lands, footprint ID 80a3980f11914ca3a11dea6a81230c3d, and 0.65 mm pitch. In the JLCPCB placement preview confirm pin 1 against the original orientation sheet. Bottom CPL angles are 90° for U103 and U104 and 0° for U105.
- The substitution has been checked against the netlist and component data. Verify on the first assembled set that all ten local and both J1 jack states switch correctly, including power-up, plug removal and an unconnected expander. Check for false detection while the display and clocks run. Continue with the [first-article checks](../../README.md).

Run `python3 modulation/pcba/tlv7034.py` from the repository root with KiCad 10 on PATH. It checks schematic parity and connectivity, verifies the original assembly file hashes, then checks the three alternate BOMs. Use `--write` to regenerate them.
