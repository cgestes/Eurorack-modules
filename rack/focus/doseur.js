/* Doseur, Doseur CV and Doseur Send on the modules page: experiments for the bench, and the gain laws as curves.
   The curves are drawn from the functions of the engine, so they show the model that plays. The figures quoted in
   the texts are the ones of mixers/shared/circuits/README.md, which rack/tools/check.cjs holds the model to. */
(() => {
'use strict';
const law = RACK.state.engines.doseur.law, { lanes, percent } = FOCUS;
const dB = gain => 20 * Math.log10(Math.max(gain, 1e-6));
const show = v => `${(Math.abs(v) < .05 ? 0 : v).toFixed(1).replace('-', '−')} dB`;
const gainAxis = (min, step) => ({ min, max: 0, label: 'Gain, dB', show, tick: v => String(v).replace('-', '−'), ticks: Array.from({ length: -min / step + 1 }, (_, i) => min + step * i) });
const rows = (list, ...fns) => list.map(x => [String(x), ...fns.map(fn => show(fn(x)))]);

/** One sine into channel 1, seen before and after the mixer: channel 1 of the scope is the reference for the dB it reads. */
const through = (out, more = []) => [['source.osc', 'doseur.in1L'], ['source.osc', 'scope.ch1'], [out, 'scope.ch2'], ...more];

// The laws, as decibels against what a hand or a cable sets.
const level = r => dB(law.levelGain(r / 100));
const left = p => dB(law.balanceGain(p / 100, false)), right = p => dB(law.balanceGain(p / 100, true));
const closing = ms => law.closeDb(ms / 1000), opening = ms => law.openDb(ms / 1000);
const vca = volts => dB(law.cvGain(volts));
const send = r => dB(law.sendGain(r / 100));

// ---------------------------------------------------------------- Doseur

FOCUS.add('doseur', {
  experiments: [
    {
      id: 'level', title: 'The level knob works in decibels',
      text: `A 220 Hz sine of ±5 V goes into input 1. Channel 1 of the scope shows it as it leaves the Source, channel 2 shows **Main L**.

1. **Level 1** is fully clockwise: both traces lie on each other and the scope reads 0 dB. The mixer has a gain of 1.
2. Turn Level 1 down. At three quarters the scope reads −8.8 dB, at half −14.4 dB, at a quarter −26.4 dB.
3. The light of channel 1 stays as bright: it shows the level before the knob.

What you hear is the headphone output. **PHONES**, the knob beside the headphone jack, sets its volume.`,
      cables: through('doseur.mainL'),
      set: { doseur: { vol1: 1 } },
    },
    {
      id: 'mute', title: 'A mute that does not click',
      text: `The scope scrolls, a second across the screen, and shows the sine as a band.

1. Click the switch of channel 1 to the centre: **OFF**. The band closes on a ramp: −20 dB after 3.2 ms, −60 dB after 13.1 ms. The light of the channel turns red: there is signal, and it is muted.
2. Click it up again. It opens faster: −3 dB after 7 ms.
3. Press and hold the lower half of the switch while it is off: **TEMP** plays the channel for as long as you hold.

Press **HOLD** on the scope just after a flip to keep the ramp on the screen.`,
      cables: through('doseur.mainL'),
      set: { doseur: { vol1: 1 }, scope: { time: 100, volts: 2 } },
    },
    {
      id: 'normal', title: 'The left jack feeds both sides',
      text: `Only **In 1 L** is patched. The scope shows Main L on channel 1 and Main R on channel 2.

1. Both sides carry the sine: the left jack feeds the right one until something is plugged into R.
2. Drag a cable from **NOISE** on the Source to **In 1 R**, the second jack of the first row. The right side now carries the noise and the left side keeps the sine.
3. Pull that cable off the jack. The sine is back on both sides.`,
      cables: [['source.osc', 'doseur.in1L'], ['doseur.mainL', 'scope.ch1'], ['doseur.mainR', 'scope.ch2']],
      set: { doseur: { vol1: 1 }, scope: lanes(2) },
    },
    {
      id: 'clip', title: 'Where the bus clips',
      text: `Three channels carry the same ±5 V sine at full level. That asks 15 V of a bus that stops at ${law.clip} V.

1. The top and the bottom of Main L are flat on the scope, and the **L** light is red.
2. Turn **Level 3** down. The wave becomes round again when its peak is under ${law.clip} V.
3. The light is still red: two channels at full level already make 10 V, and it turns red from ${law.peak} V, about 1 dB before the bus clips. Turn **Level 2** down a little and it goes green.`,
      cables: [['source.osc', 'doseur.in1L'], ['source.osc', 'doseur.in2L'], ['source.osc', 'doseur.in3L'], ['source.osc', 'scope.ch1'], ['doseur.mainL', 'scope.ch2']],
      set: { doseur: { vol1: 1, vol2: 1, vol3: 1, phones: .25 }, scope: { time: 2, volts: 5 } },
    },
  ],
  views: [
    {
      id: 'level', title: 'Level knob',
      text: 'The pot is linear. A resistor from its wiper to ground bends its voltage, and the VCA reads that voltage as decibels: 33 mV for each. '
        + 'The result is gentle over the upper half of the turn and steep at the bottom. Each dot is one of the six level knobs of the bench: turn one and it moves.',
      chart: lab => ({
        x: percent('Level knob'), y: gainAxis(-60, 10),
        series: [{ name: 'Gain', fn: level }],
        marks: () => [1, 2, 3, 4, 5, 6].map(c => ({ x: 100 * lab.ctl('doseur', `vol${c}`, .75), series: 0, name: `Level ${c}` })),
      }),
      table: { head: ['Level knob, %', 'Gain'], rows: rows([0, 25, 50, 75, 90, 100], level) },
    },
    {
      id: 'mute', title: 'Mute ramp',
      text: 'Closing is a capacitor that charges through 150 kΩ, read as decibels. Opening is faster, through a diode and 6.8 kΩ. '
        + 'The last decibel of the opening is slow, because the diode stops conducting.',
      chart: () => ({
        x: { min: 0, max: 40, ticks: [0, 10, 20, 30, 40], label: 'Time after the switch, ms', show: v => `${v.toFixed(1)} ms`, tick: String }, y: gainAxis(-80, 20),
        series: [{ name: 'Closing', fn: closing }, { name: 'Opening', fn: opening }],
      }),
      table: { head: ['After, ms', 'Closing', 'Opening'], rows: rows([1.3, 3.2, 7, 13.1, 21.6, 40], closing, opening) },
    },
  ],
});

// ---------------------------------------------------------------- Doseur CV

FOCUS.add('doseur-cv', {
  experiments: [
    {
      id: 'vca', title: 'A VCA on every channel',
      text: `**VCA 1** takes 0 to +5 V. With nothing plugged in it rests at +5 V and the channel is open. Here the **CV** knob of the Source commands it, and starts at +5 V.

1. Turn CV down. Each volt under +5 V costs about 2 dB: the scope reads −4.6 dB at 2.5 V and −7.5 dB at 1 V.
2. Go on under 0.7 V. The VCA now closes quickly: −24.9 dB at 0.5 V, and silence at 0 V.
3. A negative voltage keeps it closed. An LFO that swings both ways closes the channel for half of its cycle.`,
      cables: through('doseur.mainL', [['source.cv', 'doseur-cv.vca1']]),
      set: { doseur: { vol1: 1 }, source: { cv: 5 } },
    },
    {
      id: 'balance', title: 'Balance takes from one side only',
      text: `The sine goes to both sides of channel 1. The scope shows Main L on channel 2 and Main R on channel 3, against the Source on channel 1.

1. **Balance 1**, the top knob of Doseur CV, is at the centre: both sides read 0 dB. Nothing is lost there.
2. Turn it clockwise. The right side stays at 0 dB and the left side goes down: ${show(left(75))} at three quarters, ${show(left(90))} at 90%.
3. The last tenth of the turn is steep. Fully clockwise the left side is silent.`,
      cables: through('doseur.mainL', [['doseur.mainR', 'scope.ch3']]),
      set: { doseur: { vol1: 1 }, scope: lanes(2) },
    },
    {
      id: 'balcv', title: 'Balance from a voltage',
      text: `Noise plays on channel 1. The oscillator of the Source is now a slow LFO of ±5 V into **BAL 1**. The scope scrolls and shows Main L above Main R.

1. The noise moves to one side and back to the other, once every two seconds. **BAL** takes −5 to +5 V and adds to the knob.
2. Turn **Balance 1** to one side. The LFO now only reaches the centre from there.
3. Lower **LEVEL** on the Source: the movement gets narrower.`,
      cables: [['source.noise', 'doseur.in1L'], ['source.osc', 'doseur-cv.bcv1'], ['doseur.mainL', 'scope.ch1'], ['doseur.mainR', 'scope.ch2']],
      set: { doseur: { vol1: 1 }, source: { hz: .5 }, scope: lanes(500) },
    },
  ],
  views: [
    {
      id: 'vca', title: 'VCA input',
      text: 'Two decibels for each volt under +5 V. Under about 0.7 V two diode legs take over and close the VCA quickly. '
        + 'The dot is the CV knob of the Source, when a cable takes it to a VCA jack.',
      chart: lab => ({
        x: { min: 0, max: 5, ticks: [0, 1, 2, 3, 4, 5], label: 'Voltage at the VCA jack, V', show: v => `${v.toFixed(2)} V`, tick: String }, y: gainAxis(-60, 10),
        series: [{ name: 'Gain', fn: vca }],
        marks: () => lab.cables().some(([a, b]) => a === 'source.cv' && /\.vca\d$/.test(b)) ? [{ x: RACK.clamp(lab.ctl('source', 'cv', 0), 0, 5), series: 0, name: 'CV of the Source' }] : [],
      }),
      table: { head: ['Voltage, V', 'Gain'], rows: rows([5, 4, 2.5, 1, .5, 0], vca) },
    },
    {
      id: 'balance', title: 'Balance knob',
      text: 'One side keeps its level and the other goes down, with the law of the VCA input. Each balance knob of the bench has a dot on both curves.',
      chart: lab => ({
        x: percent('Balance knob, clockwise'), y: gainAxis(-60, 10),
        series: [{ name: 'Left', fn: left }, { name: 'Right', fn: right }],
        marks: () => lab.has('doseur-cv') ? [1, 2, 3, 4, 5, 6].flatMap(c => [0, 1].map(series => ({ x: 100 * lab.ctl('doseur-cv', `bal${c}`, .5), series, name: `Balance ${c}` }))) : [],
      }),
      table: { head: ['Balance knob, %', 'Left', 'Right'], rows: rows([0, 10, 25, 50, 75, 90, 95, 100], left, right) },
    },
  ],
});

// ---------------------------------------------------------------- Doseur Send

FOCUS.add('doseur-send', {
  experiments: [
    {
      id: 'post', title: 'A send is taken after the fader',
      text: `**Send A** of channel 1, the top left knob of Doseur Send, is fully open. The scope shows **Send A L** on channel 2, against the Source on channel 1.

1. The send carries the channel at 0 dB.
2. Turn **Level 1** on Doseur down: the send follows. It is taken after level, balance and mute.
3. Flip channel 1 **OFF**: the send is silent too.
4. Turn the send knob itself. It is an audio pot: ${show(send(50))} at half a turn.`,
      cables: through('doseur-send.outAL'),
      set: { doseur: { vol1: 1 }, 'doseur-send': { aux1A: 1 } },
    },
    {
      id: 'buses', title: 'Three mixes of the same channels',
      text: `The sine plays on channel 1 and noise on channel 2. Channel 1 is sent to bus A and channel 2 to bus B. The scope shows Send A L, Send B L and Main L, one above the other.

1. Bus A has the sine alone, bus B the noise alone, and the main mix has both.
2. Open **Send B** of channel 1, the second knob of the top row: the sine joins the noise on bus B.
3. Each bus sums and clips like the main one, and has a light of its own.`,
      cables: [['source.osc', 'doseur.in1L'], ['source.noise', 'doseur.in2L'], ['doseur-send.outAL', 'scope.ch1'], ['doseur-send.outBL', 'scope.ch2'], ['doseur.mainL', 'scope.ch3']],
      set: { doseur: { vol1: 1, vol2: .75 }, 'doseur-send': { aux1A: 1, aux2B: 1 }, scope: lanes(2) },
    },
  ],
  views: [
    {
      id: 'send', title: 'Send knob',
      text: 'An audio pot of 10 kΩ, loaded by the 47 kΩ that leads into its bus. A dot marks each send knob of the bench that is open.',
      chart: lab => ({
        x: percent('Send knob'), y: gainAxis(-60, 10),
        series: [{ name: 'Gain', fn: send }],
        marks: () => [1, 2, 3, 4, 5, 6].flatMap(c => ['A', 'B', 'C'].map(b => ({ x: 100 * lab.ctl('doseur-send', `aux${c}${b}`, 0), series: 0, name: `Send ${b} of channel ${c}` }))).filter(m => m.x > 0),
      }),
      table: { head: ['Send knob, %', 'Gain'], rows: rows([10, 25, 50, 75, 90, 100], send) },
    },
  ],
});
})();
