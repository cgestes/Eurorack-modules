# Nocturne · 8 HP for Tapage

**JLCPCB prototype uploads** · [Electronics](../../production/boards/nocturne) · [BOM](../../production/boards/nocturne/Nocturne-N1-BOM.csv) · [CPL](../../production/boards/nocturne/Nocturne-N1-CPL.csv) · [Front plate](../../production/faceplates/nocturne) · [Settings and open checks](../../production/README.md)

Upload the two ZIPs separately.

[Play the pair fullscreen](../../prototypes/Nocturne.html?fullscreen=1) · [Play the 18 HP pair](../../prototypes/Nocturne.html) · [See the controls](Preview.png) · [Print a full-size fit check](output/pdf/Nocturne-1-to-1.pdf) · [Panel render](Panel-N1.png)

[Four schematic sheets](output/pdf/Nocturne-N1.pdf) · [Assembly and copper](output/pdf/Nocturne-N1-Boards.pdf) · [KiCad project](hardware/Nocturne/Nocturne.kicad_pro) · [Faceplate](hardware/Panel/Panel.kicad_pcb) · [Board BOM](hardware/BOM.csv) · [Ribbon parts](hardware/Harness.csv) · [Build notes](hardware/README.md)

![Tapage and Nocturne. The display is following outputs G to L.](Duo.png)

**TAPAGE** keeps the clock, screen and controls. **NOCTURNE** gives the rest of the rack a way to play it. One ribbon takes all 15 available signals on EXP-26. The pair has twelve independently configurable clocks and four dedicated transport outputs. One Pico 2 owns all the timing.

## Fullscreen with Tapage

Tap **Fullscreen** or turn a phone sideways. All jacks and the LCD are passive. Press **OUT** on Tapage or push its idle encoder. Turn to select A–L. Push to edit the ratio, turn and push to confirm. The four gold shortcuts also set ratios. Hold the encoder for [Config](../tapage/README.md#config) to set beats per bar and bars per pattern for both banks. The six Nocturne lamps follow G–L.

Use **More → External signals** to simulate triggers, CV and a 24 PPQN source patched into Nocturne. **Listen** monitors the beat and the selected output. Choose **Groove** or exit fullscreen under **More**. [Tapage player controls](../tapage/README.md#fullscreen-player)

## Try a transition in the editor

1. Open the [paired editor](../../prototypes/Nocturne.html?fullscreen=0). Select G, choose BAR on Tapage and click ×2. Watch G change from one pulse per bar to eight at the next downbeat.
2. Select PTN. Set RAMP to four bars and move TEMPO to 160 BPM. Choose L and set 5:4. At the next pattern L starts its new ratio and the four-bar tempo rise begins. Click the LCD to inspect the shared 160 × 128 display renderer.
3. Try CLK to take tempo from the simulated source. Use RESET to line up the downbeat. Disconnect CLK to resume internal control at the last external BPM.

## Patch map

| Left | Centre | Right | Behaviour |
| --- | --- | --- | --- |
| CLK | RESET | RUN | Connect an ideal 24 PPQN source, restart the counters, or toggle the run gate. |
| TAP | −1 | +1 | Tap two quarter notes 250–1500 ms apart or accumulate one BPM per edge. |
| TEMPO | BARS | RAMP | Set the BPM target, next pattern length or duration of the next move. In the editor, clicking a CV jack selects its slider. |
| G · ÷4 | H · ÷8 | I · ÷16 | One pulse per bar, two bars or four bars in 4/4 by default. |
| J · 3:2 | K · 5:4 | L · 7:4 | Six, five or seven pulses per bar by default. |

On Tapage, press OUT and turn to select A through L. The editor also lets you click a jack directly. The gold shortcuts give ÷4, ÷2, ×2 and ×4. Push, turn and push again to use another ratio. The LCD shows the selected bank of six. Beat, bar and pattern boundaries follow the [Tapage timing rules](../tapage/README.md#timing-contract). The pattern number counts elapsed groups of bars from reset. A pulse train cannot identify a remote sequencer's pattern slot.

The browser sends CV changes as events. It remembers applied output ratios locally where storage is available. Internal TEMPO runs from 40 to 240 BPM at 20 BPM per volt. BARS CV selects 1, 2, 4, 8, 16 or 32 bars. For a custom count, Config covers every length from 1 to 32. The CV slider shows the closest preset until you move it. RAMP selects an immediate step or 1, 2, 4, 8 or 16 bars. Both selectors divide 0–10 V into six equal ranges. CLK overrides tap, tempo CV, manual tempo edits and ramps. Stopping rewinds the counters. RESET cancels queued tempo and ratio edits and uses the selected pattern length.

## What has been tested

N1.0 is a **routed prototype**. The self-contained preview uses Tapage's transport, optional browser audio monitor and WebAssembly screen renderer. It models ideal clock lock and stretches the lamp flashes for visibility. It does not measure edge jitter, startup, ADC noise or LED brightness. Tapage's [Pico 2 firmware](../tapage/firmware/README.md) still tests the screen only. The physical clock engine and expander handling remain to be implemented.

[Check the hardware](hardware/CHECKLIST.md) before considering fabrication. The design has no second rack power connector. With power off, connect J1 only to Tapage J2. See the [interface and bench plan](hardware/README.md) for polarity, signal levels, operating estimates and remaining risks.

## Reproduce the preview

Use Python 3 and installed Chrome with Node and Playwright available. Run these commands from this directory. The generated HTML opens directly from disk without these tools.

```sh
python3 preview.py
node browser.cjs
```

The Chrome test exercises all fifteen jacks, counts all twelve clocks over eight bars, tests quantization and ramps, checks print dimensions against the drill centres and tests four screen sizes. It refreshes the PNGs and A4 PDF. Run the board review again after changing the panel illustration.
