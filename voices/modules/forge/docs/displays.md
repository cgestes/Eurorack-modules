# Display study for Forge and BAMBAM

31 December 2026 · Panel and controller candidates for Teensy 4.1. No hardware selection or panel change.

[Compare six Forge views offline](forge-displays.html) · [Print the five screens on A4](../output/pdf/Forge-displays-A4.pdf) · [Forge panel](../README.md) · [BAMBAM faceplate](../../../../percussion/modules/bambam/hardware/Bambam-Face/README.md)

**Try the 4.3″ Crystalfontz module first.** Its integrated BT817 accepts drawing commands over SPI. That lets us test the interface against the existing audio workload before designing any display electronics. For BAMBAM, the 3.5″ EastRising VGA panel puts four times as many pixels in the current window. For a common intermediate size, the 3.97″ option gives each of the four encoder columns 200 pixels across.

![The same Forge Routes screen on the three higher-density displays](images/forge-displays.png)

## Size and resolution

The comparison shows the active pixels in landscape. Part numbers link to the manufacturer or supplier. Prices are single-unit USD listings at the time of the study, before shipping, tax and any extra electronics.

| Candidate | Pixels | Active area (mm) | Body (mm) | Typical brightness | USD |
|---|---|---|---|---|---|
| BAMBAM reference · [NHD-3.5-320240JF-ASXP](https://newhavendisplay.com/content/specs/NHD-3.5-320240JF-ASXP.pdf#page=4) | 320 × 240 | 70.08 × 52.56 | 76.9 × 63.9 | 1100 nits | — |
| 3.5″ · [ER-TFT035-7](https://www.buydisplay.com/ips-3-5-inch-full-viewing-640x480-tft-display-capacitive-touch-screen) | 640 × 480 | 70.08 × 52.56 | 76.84 × 63.84 × 3.2 | 350 nits | 20.87 |
| 3.97″ · [ER-TFT3.97-2](https://www.buydisplay.com/3-97-inch-ips-tft-lcd-display-with-a-480-800-pixel-mcu-interface) | 800 × 480 | 86.40 × 51.84 | 96.85 × 57.14 × 2.0 | 350 nits | 11.84 |
| Forge reference · [NHD-4.3-480272EF-ASXP](https://newhavendisplay.com/content/specs/NHD-4.3-480272EF-ASXP.pdf#page=4) | 480 × 272 | 95.04 × 53.86 | 105.5 × 67.2 | 1000 nits | — |
| 4.3″ · [CFA800480E0-043SN](https://www.crystalfontz.com/product/cfa800480e0043sn-800x480-4-point-3-inch-eve-tft) | 800 × 480 | 95.04 × 53.86 | 105.5 × 67.15 × 8.55 | 1000 nits | 75.88 |

The two higher-density EastRising parts are bare panels. The Crystalfontz price includes its graphics board. The nominal pixel densities are 232 ppi for 3.5″ VGA, 235 ppi for 3.97″ and 214 horizontally by 226 vertically for the 4.3″ module. Check the physical proportions of circles and waveform grids on the 4.3″ sample.

## Integration choices

- **3.5″**. The [NV3052C panel drawing and pinout](https://www.buydisplay.com/download/manual/ER-TFT035-7_Datasheet.pdf#page=6) show a 54-pin flex. SPI configures the display and a continuous parallel RGB stream drives the pixels. A BT817 carrier would need a matching connector, timing, panel initialisation and backlight supply. Check the active-area offset and flex bend even though the body is within 0.06 mm of BAMBAM’s reference in width and height.
- **3.97″**. The NT35510 on the [−2 version](https://www.buydisplay.com/download/manual/ER-TFT3.97-2_Datasheet.pdf) accepts parallel MCU writes. The [Teensy driver](https://github.com/KurtE/NT35510_t4x_p) uses FlexIO3 on Teensy 4.1, with interrupts for asynchronous updates. Its default 8-bit bus occupies pins 16–19, already used by the encoder and Trill sensors on the [BAMBAM bench](../../../../percussion/modules/bambam/firmware/README.md#connected-test-rig). For a shared BT817 design, evaluate the distinct [−1 RGB version](https://www.buydisplay.com/3-97-inch-480x800-ips-tft-lcd-capacitive-touch-screen) at $10.97 and verify rotation, RGB timing and startup. Either size requires a wider BAMBAM window.
- **4.3″**. Start with the no-touch SN module, [CFA10098 breakout](https://www.crystalfontz.com/product/cfa10098-eve-breakout-board) and 30-way cable. The [drawing on page 8](https://www.crystalfontz.com/products/document/5201/CFA800480E0-043Sx_Family_Datasheet.pdf#page=8) puts the active area 3.90 mm below the housing top. At Forge’s current window position the housing bottom falls at 13.93 − 3.90 + 67.15 = 77.18 mm. The [encoder reserves](../control-map.csv) begin at 85.10 − 7.20 = 77.90 mm. Only **0.72 mm nominal** remains before the projecting flex tails, tolerances and mounting hardware. Check the 8.55 mm depth, connector access and standoffs in the assembled stack.

## Why offload drawing

One 800 × 480 RGB565 frame takes 750 KiB. At 40 frames per second, full redraws move 245.76 Mbit/s before protocol overhead. The [Teensy 4.1](https://www.pjrc.com/store/teensy41.html) has two internal 512 KiB RAM regions shared with code and audio. Keep DSP and input handling on Teensy. Send drawing commands and waveform coordinates over SPI to the [BT817](https://brtchip.com/product/bt817q/), which supplies RGB timing and refreshes the panel.

A 512-point trace at four bytes per vertex and 40 updates/s needs about 82 kB/s for vertices. Two traces use 4096 bytes of the [8 KiB display list](https://brtchip.com/wp-content/uploads/Support/Documentation/Datasheets/ICs/EVE/DS_BT817_8.pdf#page=41) before text and other graphics. Budget the expanded commands for each view. Reduce point counts or use a bitmap for complex traces if needed.

## Bench plan

1. Print at 100% and check the 50 mm line. Read Routes and the four values with fingers on the encoders. The offline HTML contains snapshots of Forge at revision ff32ba8b, program 018 Arc weld, rendered into each target pixel grid. The same layout fills each screen. Revisit text spacing on 4∶3 before evaluating a final design.
2. Mock up the flex, mounting posts and controls with a physical sample. Test dimming at rack viewing angles. The Crystalfontz datasheet lists 125 mA typical at 3.3 V for logic plus 188 mA at 5 V for backlighting. Budget separate regulated power and measure startup, brightness range and interference in the audio path.
3. Repeat the [BAMBAM workload](../../../../percussion/modules/bambam/firmware/measurements/HEADROOM.md) on the same firmware with each screen configuration. Record the audio callback p99, peak, late blocks, memory, UI frame times and encoder latency with scope, meters and controls active. Keep display work outside the audio callback and skip a UI refresh when busy. The earlier 27-voice test peaked at 79.18% on the SPI bench setup. All high-density configurations still need hardware tests.
