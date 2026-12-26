# Ornament & Crime hardware references for Rastouille

The most useful comparison is **O_C T4.1 / O.R.N.8 running Phazerville**. Its designers gave conversion, display updates and diagnostics specific hardware resources. Rastouille can use those ideas with its existing Pico 2.

## Four designs worth opening

| Design | What to look at | Consequence for Rastouille |
|---|---|---|
| [Original O_C hardware](https://ornament-and-cri.me/hardware-basics/) and [calibration](https://ornament-and-cri.me/calibration/) | The original Teensy 3.1/3.2 board has four analogue inputs, four trigger inputs and a DAC8565 with four 16-bit outputs. The output resistor sits inside the feedback loop for DC accuracy. Calibration supports nine points per output. | Make output loading part of the acceptance test. Record error at the jack over the full voltage range before choosing a calibration strategy. |
| [JakPlugg µO_C](https://github.com/jakplugg/uO_c) | This 8 HP hardware redesign runs the original firmware. Its build notes call out two incompatible display mounting patterns. The repository includes the schematic and panel file. | Validate the actual display carrier, cable exit, standoffs and visible area as a set. Matching a display diagonal alone cannot guarantee fit. |
| [Teensy 4.0 running Phazerville on original O_C hardware](https://firmware.phazerville.com/) | The project supports a processor upgrade while retaining the original interface. [Paul Stoffregen describes the shared SPI bottleneck](https://github.com/PaulStoffregen/O_C_T41). | Count the available buses before allocating converter and screen bandwidth. Measure output jitter during full-screen refresh. |
| [Paul Stoffregen’s O_C T4.1](https://github.com/PaulStoffregen/O_C_T41) and [Phazerville Quadrants](https://firmware.phazerville.com/Quadrants) | The newer board has eight CV inputs and eight CV outputs. There is a dedicated ADC, an analogue mux and separate data paths for CV input, CV output and display. The CV input interface uses FlexIO. Quadrants can host four applets at once. | Keep four outputs visible together. The screen should explain what each channel does and which event starts it. An external ADC is a possible next revision if the present input path falls short. |

The [Phazerville device list](https://firmware.phazerville.com/) distinguishes the original Teensy 3.2, the 4.0 upgrade and the redesigned 4.1 platform. The 4.1 design is the important hardware reference here. Rastouille runs its own S5 firmware.

## Decisions for S5.1

**Instrument the boards.** The T4.1 [test-point guide](https://github.com/PaulStoffregen/O_C_T41#test-points-for-troubleshooting) describes how to track a bad reading to one side of the stack. Rastouille now includes a Bench sheet for each board. Start with the protected rails and regulated supply, then measure REF3, the two biases and each raw converter channel. Probe the two scan buses with a scope. The reference voltages in the schematic come from Rastouille’s circuit.

**Keep the output clock independent of redraws.** The existing Pico implementation drives the two MCP4822s on SPI0 and the LCD on SPI1. A separate core draws the screen. The panel still shares power and ground with the converters. Compare the DAC select timing, output noise and REF3 ripple with the LCD active and inactive. Repeat with all four LEDs changing brightness.

**Quantify the accuracy trade.** The [original O_C output circuit](https://ornament-and-cri.me/hardware-basics/) is a strong reference if pitch becomes a goal. S5.1 senses before the 1 kΩ resistor. A 100 kΩ destination receives 100/101 of the commanded voltage, about 4.95 V at a 5 V setting. A second 100 kΩ input brings that to about 4.90 V. A static calibration cannot correct arbitrary load changes. Keep this simpler stage for modulation prototyping. Before promising pitch accuracy, compare a compensated output stage for DC error, cable stability and current under a fault.

**Keep dedicated trigger jacks.** The [T4.1 trigger notes](https://github.com/PaulStoffregen/O_C_T41#external-trigger) describe trigger detection shared with the first four CV inputs and a way to separate them. Rastouille already has four TRIG and four CV jacks. Simultaneous clock and CV control matters for PING. Bench-test slow ramps and noise around the NPN threshold before deciding whether a comparator with hysteresis is warranted.

## Firmware ideas to revisit after bring-up

- [Piqued](https://firmware.phazerville.com/Piqued) connects the Peaks envelope lineage to a quad envelope instrument. It supports trigger assignment, individual segment curves and Euclidean filtering. The first experiment for Rastouille would be assigning any TRIG source separately from the local CV source.
- [Input Mapping](https://firmware.phazerville.com/Hemisphere-Input-Mapping) includes software self-patching. The current CV processor reads another channel one sample late. Extending that source choice to AD, LFO and PING would need explicit feedback behaviour and a visible source indicator.
- [Quadrants](https://firmware.phazerville.com/Quadrants) is a useful four-part performance interface to study. Try a temporary view of the four signal paths using Rastouille’s numbered keys before adding further menu pages.

These are design references. No O_C PCB files or Phazerville firmware have been incorporated into the KiCad projects or the Pico build.
