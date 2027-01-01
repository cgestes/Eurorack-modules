# Tapage M2 · Pico 2 screen test

[Open the interactive clock](../../../prototypes/Tapage.html) and click its screen in the editor. The browser runs the transport and encodes the current position, countdown, status, pending changes and encoder picker in a 485-byte [View](display.h). [display.cpp](display.cpp) paints a 160 × 128 bitmap using RGB565 and built-in digits and glyphs. The same source compiles to WebAssembly inside the single HTML file and to Cortex-M33 instructions for the Pico 2. A full frame is 40,960 bytes. The browser expands the colour channels for display and scales the canvas with nearest-neighbour sampling. The simulation tests pixel placement. Colour response, refresh, viewing angle, glare and the bezel depend on the real hardware.

## Bench image

[Tapage-M2-display.uf2](../output/Tapage-M2-display.uf2) cycles eight still states every 3.5 seconds on a non-wireless [Pico 2 with headers](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf). GP17 stays low. The test does not scan controls, generate clocks, or enable the gate and lamp latches. The display backlight uses the rack-derived 5 V rail. The browser remains the reference for the live transport and UI. A future clock firmware should keep SPI screen writes outside the gate timer and avoid blocking on transfers.

1. Check the [hardware notes](../hardware/README.md#face--display-controls-and-fit) and [flex contact map](../hardware/LCD.csv) against a sample with power disconnected. Meter flex orientation and both power rails before fitting the glass. Check blanking with a scope before attaching instruments.
2. On a standalone Pico 2 reserved for testing, use BOOTSEL to load the UF2. This replaces any existing program. Disconnect USB before fitting or powering the stack. Use a current-limited bench supply and leave the expansion cable and jack outputs disconnected.
3. Compare scene 2 with the [native browser frame](../LCD-160x128.png) and the [3× inspection view](../LCD-3x.png). Check for lost edge pixels, mirrored or rotated text, wrong amber colour, misplaced dots, banding and insufficient backlight. Scene 3 has a one-beat countdown and scene 5 tests long labels. Scenes 6–8 show the second channel bank, ratio editing and Config. Check legibility with the plate and knob installed.

[bench.cpp](bench.cpp) starts SPI0 at 4 MHz on GP6/GP7. D/C, CS and reset use GP8, GP9 and GP10. The initial ST7735S settings follow the [ER-TFT018-3 product](https://www.buydisplay.com/128x160-1-8-inch-color-tft-lcd-display-with-st7735-controller-spi) and its [controller example](https://www.buydisplay.com/8051/ER-TFT018-3_8051_Tutorial.zip). The assumed flex-right orientation uses MY and MV, RGB, a one-column offset and a two-row offset. Confirm these on the actual display. The first transfer covers the full screen. Later writes cover the bounding rectangle of the changed pixels. A full write at 4 MHz takes at least 81.92 ms.

## Reproduce the comparison

Use CMake, Ninja, an Arm bare-metal GCC toolchain, the Raspberry Pi Pico SDK with its submodules, picotool, clang++ with the wasm32 target, wasm-ld, Python 3, uv and Node. For the browser test, install Playwright and Google Chrome. Start from clocks/modules/tapage with PICO_SDK_PATH set. The included build used Pico SDK 2.2.1-develop.

```sh
python3 firmware/embed.py --check
node --test test.mjs
node browser.cjs --export
build=$(mktemp -d)
cmake -S firmware -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build "$build" --parallel 5
picotool info -a "$build/tapage_display.uf2"
uv run firmware/parity.py "$build/tapage_display.elf"
```

[embed.py](embed.py) without --check replaces the inline binary after renderer edits. Set WASM_CXX to select a compiler. Binary equality on rebuild depends on compiler version. [parity.py](parity.py) runs the built ELF's renderer under Cortex-M33 emulation and compares all 40,960 bytes with the offline WebAssembly result for eight compiled scenes plus 99 additional states. It compares the second frame against all 20,480 Chrome pixels after conversion back to RGB565. The test covers the rendering functions. It does not emulate the TFT controller, the SPI waveform or a connected Pico. The Chrome test also exercises all 18 × 18 output ratio pairs at three boundaries in two modes.
