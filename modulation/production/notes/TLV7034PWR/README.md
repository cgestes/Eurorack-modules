# Controls S7.5.1 · Standard comparator for assembly

The factory BOMs specify [TI TLV7034PWR, C3658291](https://jlcpcb.com/partdetail/TexasInstruments-TLV7034PWR/C3658291) for **U103, U104 and U105**. Check the [component match](https://jlcpcb.com/help/article/component-matching-guidelines-for-pcba-orders) for three parts per panel or six for two panels. Leave U106 and U107 as SN74HCS165DR.

Use the current files below for new orders. The earlier BOMs in this directory are snapshots from the shortage review.

| Job | PCB | Parts | Placement |
|---|---|---|---|
| Core + Controls + J1, 372 placements | [Files](../../sets/rastouille-with-j-set/) | [Standard BOM](../../sets/rastouille-with-j-set/BOM.csv) | [CPL](../../sets/rastouille-with-j-set/CPL.csv) |
| Core + Controls, 363 placements | [Files](../../sets/rastouille-set/) | [Standard BOM](../../sets/rastouille-set/BOM.csv) | [CPL](../../sets/rastouille-set/CPL.csv) |
| Controls only, 128 placements | [Files](../../boards/rastouille-controls/) | [Standard BOM](../../boards/rastouille-controls/BOM.csv) | [CPL](../../boards/rastouille-controls/CPL.csv) |

## Scope of the substitution

The schematic shows the open-drain TLV7044. The push-pull TLV7034PWR substitution applies only to these three ICs on S7.5.1. Record the fitted part on the build sheet.

- [TI's shared datasheet](https://www.ti.com/lit/ds/symlink/tlv7044.pdf#page=5), Figure 4-7 and Table 4-3, gives the same PW14 pinout. The electrical table for quad devices on page 10 covers both input stages. The TLV7034 actively drives high as well as low. Both versions use the same detection polarity.
- Each of the 12 outputs goes to one Schmitt data input on a [SN74HCS165](https://www.ti.com/lit/ds/symlink/sn74hcs165.pdf), with one 100 kΩ pull-up to the shared 3.3 V rail. No other driver shares any of these nets. Keep R154–R163 and R172–R173 fitted. A low output sinks about 33 µA through the pull-up at nominal voltage, under 35 µA through it at 3.45 V and −1% resistance.
- Both EasyEDA packages use the same 14 numbered lands, footprint ID 80a3980f11914ca3a11dea6a81230c3d, and 0.65 mm pitch. In the JLCPCB placement preview confirm pin 1 against the orientation sheet for the selected job. Bottom CPL angles are 90° for U103 and U104 and 0° for U105.
- The substitution has been checked against the netlist and component data. Verify on the first assembled set that all ten local and both J1 jack states switch correctly, including power-up, plug removal and an unconnected expander. Check for false detection while the display and clocks run. Continue with the [first-article checks](../../README.md).

Run `python3 modulation/pcba/tlv7034.py` from the repository root with KiCad 10 on PATH. It checks schematic parity, the twelve output nets, assembly file hashes, BOMs, placements and orientations for all three standard jobs. The [standard builder](../../README.md#reproduce-from-the-repository-root) runs the connectivity check before generating the Controls BOM.
