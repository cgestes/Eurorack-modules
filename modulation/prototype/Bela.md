# Bela references for Rastouille

Start with **Gliss** for the relationship between envelopes, LFOs and voltage range. Open **SALT** for the four-channel electrical interface and **PEPPER** for a buildable comparison. The Pico 2 stays in Rastouille. These are references for the [converter and rate study](cv16/README.md) and [S6.1 hardware](schematic-s6/README.md).

| Design | Useful detail | Experiment for Rastouille |
|---|---|---|
| [Gliss and Gliss 1U](https://learn.bela.io/products/modular/gliss/) · [KiCad](https://github.com/BelaPlatform/gliss-hardware) · [firmware](https://github.com/BelaPlatform/gliss-firmware) | The usable span is −5 to +10 V. Gliss can play the same recorded gesture once as an envelope or repeatedly as an LFO. [Its I/O ranges are configurable](https://bela.io/products/gliss/). | Try the same contour at 0–10 V and ±5 V with the zero line visible. A future record mode could capture a SHAPE pot movement or a CV input and use either playback method. |
| [SALT and SALT+](https://learn.bela.io/products/modular/salt/) · [signal levels](https://learn.bela.io/using-bela/technical-explainers/working-with-salt/) | Four CV and trigger paths expand to eight. SALT has DC-coupled ±5 V CV outputs. Its input pots offset the 10 V input window. | Keep trigger jacks available during CV modulation. Test a bipolar source and a positive envelope into the same destination. Display where clipping begins. |
| [PEPPER](https://learn.bela.io/products/modular/pepper/) · [DIY build](https://github.com/BelaPlatform/Bela/wiki/Pepper) | Eight 16-bit CV outputs cover 0–5 V. The stereo audio outputs are DC coupled and reach ±5 V. The CV outputs have about 1 kΩ source impedance. | Compare one destination with a passive split to two. The existing [S5.1 output model](schematic/DC-check.txt) already shows why the feedback point matters. |
| [Bela, Mini and expanders](https://learn.bela.io/products/products-overview/product-comparison-tables/) · [real-time I/O](https://learn.bela.io/using-bela/about-bela/understanding-real-time/) | Original Bela has eight analogue inputs and eight analogue outputs. Mini has the inputs only. Bela’s audio, analogue and digital streams share time even when their sample rates differ. | Schedule DAC latching on a fixed clock. Give controls and LCD refresh slower schedules. Scope the relative timing of trigger, CV capture and OUT while all four channels run. |
| [Bela Gem Stereo and Multi](https://bela.io/gem) · [Multi specifications](https://shop.bela.io/products/bela-gem-multi) | Multi offers DC coupling on eight of ten audio outputs, with eight separate 16-bit analogue inputs. | For each output test sustained DC, a slow ramp and a fast sine on the same jack. Check the filter response and DC offset across all three tests. |
| [Trill](https://learn.bela.io/products/products-overview/product-comparison-tables/#trill-sensors) | Trill Flex and Craft make custom touch surfaces possible. Gliss translates touch position and size into two controls. | Explore recording two linked gestures with the existing controls before allocating panel space to a sensor. |

## A patch that exposes the trade-offs

1. Use a slow positive AD for a VCA, then switch to bipolar. Confirm that the idle voltage moves from 0 V to −5 V at full positive LEVEL.
2. Set an LFO to 110 Hz and modulate a 220 Hz carrier. Compare a smooth sine with Fold at the same frequency. Listen for extra tones when changing the output update rate.
3. Keep the modulator running while a second channel holds a steady voltage. Check that the held output stays quiet when the display redraws. Repeat with a second 100 kΩ load on the fast channel.

The [O_C comparison](schematic/Ornament-and-Crime.md) covers an independent approach to converters, calibration and routing. No Bela design files or firmware are bundled here.
