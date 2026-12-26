/* Rastouille and Rastouille X on the modules page: experiments for the bench, and what the RATE knob sets.
   The patches are those of the player page, by their number there. What a text says of a patch was measured on the
   bench, and rack/tools/check-modules.cjs measures it again. */
(() => {
'use strict';
const SHARED_CLOCK = 0, FREE_RUN = 2, PING_PAIR = 4, SPLIT_CHORD = 10;
const { MODE, channel, delay } = RACK.state.engines.rastouille;         // the modes of a channel as the engine numbers them, a saved channel by name
const { lanes, percent } = FOCUS;
const outs = [1, 2, 3, 4].map(c => [`rastouille.out${c}`, `scope.ch${c}`]);

// ---------------------------------------------------------------- Rastouille

// README of Rastouille: an LFO takes 64 s at the left end of RATE and runs at 16 Hz at the right end. An AD lasts 8 s to 7.8 ms.
const lfoSeconds = turn => 64 * 2 ** (-10 * turn), adSeconds = turn => 8 * 2 ** (-10 * turn);
const time = s => s >= 1 ? `${+s.toPrecision(3)} s` : `${+(1000 * s).toPrecision(3)} ms`;
const rate = {
  id: 'rate', title: 'RATE knob',
  text: 'Each tenth of a turn halves the time. An LFO goes from one cycle in 64 s to 16 Hz, an AD envelope from 8 s to 7.8 ms. '
    + 'The scale is logarithmic, so both are straight lines. Once the panel on the bench has been touched, each LFO, random and AD channel has a dot.',
  chart: lab => ({
    x: percent('RATE knob'),
    // The axis is the logarithm of the time in seconds.
    y: { min: -7.5, max: 6.5, ticks: [6, 3, 0, -3, -7], label: 'Time', show: v => time(2 ** v), tick: v => time(+(2 ** v).toPrecision(2)) },
    series: [{ name: 'One cycle of an LFO', fn: p => Math.log2(lfoSeconds(p / 100)) }, { name: 'Length of an AD', fn: p => Math.log2(adSeconds(p / 100)) }],
    marks: () => (lab.ctl('rastouille', 'panel', null)?.ch || []).map(channel)
      .map((c, i) => ({ x: 100 * c.rate, series: c.mode === MODE.AD ? 1 : 0, name: `RATE ${i + 1}`, mode: c.mode }))
      .filter(m => [MODE.LFO, MODE.AD, MODE.RND].includes(m.mode)),
  }),
  table: { head: ['RATE knob, %', 'One cycle of an LFO', 'Length of an AD'], rows: [0, 10, 25, 50, 60, 75, 100].map(p => [String(p), time(lfoSeconds(p / 100)), time(adSeconds(p / 100))]) },
};

FOCUS.add('rastouille', {
  experiments: [
    {
      id: 'free', title: 'Four outputs, running free',
      text: `The patch is **Free run**, with nothing plugged into the inputs. The scope shows the four outputs, five seconds across the screen.

1. Channels 1, 2 and 4 are LFOs and channel 3 is random.
2. Turn **RATE** and **SHAPE** of a channel and watch its lane. SHAPE takes an LFO from a rising ramp through a triangle and a falling ramp to a square.
3. **LEVEL** works both ways. At the centre the output rests at 0 V, fully right it swings from −5 to +5 V, and left of the centre the wave is turned over. Channel 2 starts there.
4. Click the panel, press **1** to **4** to choose a channel, then **M** to step it through its five modes: LFO, AD, RND, PING and CV.`,
      cables: outs,
      set: { rastouille: { patch: FREE_RUN }, scope: lanes(500) },
    },
    {
      id: 'clock', title: 'One clock for four channels',
      text: `The patch is **Shared clock**. The clock of the Source goes to **CLK**, at 120 BPM. The scope shows it above OUT 1, OUT 2 and OUT 4, four beats across the screen.

1. An empty TR jack takes the clock from CLK. LFO 1 takes two beats for a cycle and LFO 4 takes four.
2. Channel 2 is an AD envelope. It starts on every beat and goes from 0 V nearly to +5 V.
3. Turn **TEMPO** on the Source. The LFOs stretch to keep their two and four beats. The envelope starts more often and keeps its length: that is **RATE 2**.
4. Pull the cable off CLK. The envelope stays at 0 V, and the LFOs go on at the speed of their RATE knob.`,
      cables: [['source.clock', 'rastouille.clk'], ['source.clock', 'scope.ch1'], ['rastouille.out1', 'scope.ch2'], ['rastouille.out2', 'scope.ch3'], ['rastouille.out4', 'scope.ch4']],
      set: { rastouille: { patch: SHARED_CLOCK }, scope: lanes(200) },
    },
    {
      id: 'ping', title: 'Envelopes that follow the tempo',
      text: `The patch is **Ping pair**. The clock of the Source goes to **TR 1** and reaches the channels below, because their TR jacks are empty. The scope shows the clock above OUT 1, OUT 2 and OUT 3.

1. Channel 1 is a PING at ÷2: one envelope every two beats, as long as the two beats. PING measures the clock.
2. Channel 2 is a PING at ×2, half a beat long and turned over by its LEVEL. It does not start on the clock. It starts when channel 1 reaches its peak.
3. Turn **SHAPE 1**: the peak of the first envelope moves, and the second envelope moves with it.
4. Turn **TEMPO** on the Source. Both envelopes stretch or shrink with the beat.
5. Channel 3 is an LFO that the clock starts again on every beat.`,
      cables: [['source.clock', 'rastouille.tr1'], ['source.clock', 'scope.ch1'], ['rastouille.out1', 'scope.ch2'], ['rastouille.out2', 'scope.ch3'], ['rastouille.out3', 'scope.ch4']],
      set: { rastouille: { patch: PING_PAIR }, scope: lanes(200) },
    },
    {
      id: 'cv', title: 'CV mode: slew, gain and offset',
      text: `Channel 2 is in **CV** mode: it works on the voltage at **CV 2**. The oscillator of the Source sends it a square of ±5 V, once a second. The scope shows the square above OUT 2.

1. **RATE 2** and **SHAPE 2** are fully left and **LEVEL 2** fully right: OUT 2 copies the square.
2. Turn RATE 2 up: the rises take longer. SHAPE 2 does the same for the falls. Fully right, 5 V take two seconds.
3. LEVEL 2 is a gain from −1 to +1. The centre is silence, and left of it the square is turned over.
4. Press **2** on the panel, then turn **EDIT**: it adds an offset, 100 mV for each click.

OUT 2 is ${Math.round(1000 * delay)} ms late on the square. That is the browser, which runs the engine of the module in blocks.`,
      cables: [['source.osc', 'rastouille.cv2'], ['source.osc', 'scope.ch1'], ['rastouille.out2', 'scope.ch2']],
      // edit: what the engine sets on the panel once the patch is loaded, by channel, counted from 0.
      set: { rastouille: { patch: FREE_RUN, edit: { 1: { mode: MODE.CV, rate: 0, shape: 0, level: 1 } } }, source: { hz: 1, shape: 'square' }, scope: lanes(200) },
    },
  ],
  views: [rate],
});

// ---------------------------------------------------------------- Rastouille X

FOCUS.add('rastouille-x', {
  experiments: [
    {
      id: 'mod', title: 'A voltage over the rate',
      text: `Rastouille X adds a **MOD** knob to each channel and two inputs, **CV 5** and **CV 6**. The patch is **Free run**. The **CV** knob of the Source goes to CV 5 and starts at 0 V. The scope shows OUT 1 and OUT 4.

1. **MOD 1** is fully right and **MOD 4** fully left. MOD 2 and 3 are at the centre and take nothing.
2. Turn CV on the Source up to +1 V. LFO 1 runs twice as fast and LFO 4 half as fast: one octave for each volt, up or down.
3. Bring MOD 1 back toward the centre: the voltage does less.
4. With nothing in CV 6, CV 5 reaches all four MOD knobs.`,
      cables: [['source.cv', 'rastouille-x.cv5'], ['rastouille.out1', 'scope.ch1'], ['rastouille.out4', 'scope.ch2']],
      set: { rastouille: { patch: FREE_RUN, edit: { 0: { mod: 1 }, 3: { mod: 0 } } }, source: { cv: 0 }, scope: lanes(500) },
    },
    {
      id: 'split', title: 'Two voltages, two pairs',
      text: `The patch is **X · Split chord**. The four channels are in CV mode, with nothing in their own CV jacks: each one puts out what its MOD knob takes. The **CV** knob of the Source goes to **CV 5** and starts at +2 V.

1. OUT 1 and OUT 2 rest at +1 V, OUT 3 and OUT 4 at −1 V. MOD 1 and 2 are half-way to the right, a gain of +0.5. MOD 3 and 4 are half-way to the left, −0.5.
2. Turn CV. The outputs move in steps of a twelfth of a volt, one semitone: the channels are quantized.
3. Drag a cable from **GATE** on the Source to **CV 6**. OUT 3 and OUT 4 go to 0 V and no longer follow the knob: once CV 6 is patched, MOD 3 and 4 take it and CV 5 keeps MOD 1 and 2.
4. Press the GATE button. Its 5 V put OUT 3 and OUT 4 at −2.5 V.`,
      cables: [['source.cv', 'rastouille-x.cv5'], ...outs],
      set: { rastouille: { patch: SPLIT_CHORD }, source: { cv: 2 }, scope: lanes(200) },
    },
  ],
});
})();
