/* Exercises for the D9X family. The Source and Scope use the same jacks as a rack patch. */
(() => {
'use strict';
const { lanes } = FOCUS;
const envelopes = { mode1: 1, mode2: 1, rate1: .5, rate2: .55, shape1: .5, shape2: .5, level2: 1, link2: 1 };
const pair = {
  id: 'events', title: 'From peak to end of fall',
  text: 'The clock starts envelope 1. Its peak starts envelope 2. Each GATE on Mini X sends a 10 ms pulse when its envelope finishes.\n\nThe lanes show **OUT 1**, **GATE 1**, **OUT 2** and **GATE 2**. Turn **SHAPE 1** to move the second envelope. Select a channel on the Duo, press **EDIT** until GATE appears and turn it to EOR, CLK or the 2.5 V threshold.',
  cables: [['source.clock', 'mini-duo.clk'], ['mini-duo.out1', 'scope.ch1'], ['mini-x.gate1', 'scope.ch2'],
    ['mini-duo.out2', 'scope.ch3'], ['mini-x.gate2', 'scope.ch4']],
  set: { 'mini-duo': envelopes, scope: lanes(100) },
};
FOCUS.add('mini-duo', {
  experiments: [
    {
      id: 'link', title: 'Start a second envelope at the peak',
      text: 'At 120 BPM the clock starts the first envelope every 500 ms. **RATE 1** is halfway up, so envelope 1 lasts 250 ms. Its peak sends a 5 V pulse from **EOR 1** and starts channel 2.\n\nWatch the clock, OUT 1, EOR 1 and OUT 2. Turn **SHAPE 1** to move the peak. Press **2** and then press **EDIT** until START appears. Turn it to EOF 1 to wait for the end of the first envelope.',
      cables: [['source.clock', 'mini-duo.clk'], ['source.clock', 'scope.ch1'], ['mini-duo.out1', 'scope.ch2'],
        ['mini-duo.eor1', 'scope.ch3'], ['mini-duo.out2', 'scope.ch4']],
      set: { 'mini-duo': envelopes, scope: lanes(100) },
    },
    { ...pair, needs: ['mini-x'] },
  ],
});
FOCUS.add('mini-x', {
  experiments: [
    {
      id: 'depth', title: 'One input, two depths',
      text: 'Both channels are CV processors with unity gain and no slew. The Source sends **+2 V** to CV X. With **MOD 1** fully up and **MOD 2** halfway, OUT 1 reads **+2 V** and OUT 2 reads **+1 V**.\n\nTurn a MOD knob or change the voltage on the Source. Unplug CV X to remove both contributions. Each local CV input still works.',
      cables: [['source.cv', 'mini-x.cvx'], ['mini-duo.out1', 'scope.ch1'], ['mini-duo.out2', 'scope.ch2']],
      set: { source: { cv: 2 }, 'mini-x': { mod1: 1, mod2: .5 },
        'mini-duo': { mode1: 4, mode2: 4, level2: 1, rate1: 0, rate2: 0, shape1: 0, shape2: 0 }, scope: lanes(100) },
    },
    pair,
  ],
});
})();
