/* Tapage and Nocturne on the modules page: experiments for the bench, and the twelve clocks drawn against the bar. */
(() => {
'use strict';
const { el, sv } = RACK, { lanes, legend } = FOCUS;
const NAMES = [...'ABCDEFGHIJKL'];
const BARS = 3, BEATS = 4 * BARS;

/** Twelve rows of pulses over three bars, from the ratios the panel is set to. The player page on the bench
    knows the ratios: a label, and n pulses every d beats. */
function timeline(lab) {
  const W = 520, L = 58, R = 8, T = 18, ROW = 15, H = T + 12 * ROW + 6, pw = W - L - R;
  const x = beat => L + pw * beat / BEATS;
  const svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, class: 'plot', role: 'img' }), rows = sv('g');
  for (let b = 0; b <= BEATS; b++) {
    svg.append(sv('path', { d: `M${x(b)} ${T - 4}V${H - 4}`, class: 'grid', 'vector-effect': 'non-scaling-stroke', 'stroke-width': b % 4 ? 1 : 2 }));
    if (b % 4 === 0 && b < BEATS) svg.append(sv('text', { x: x(b) + 3, y: 10, class: 'tick', text: `bar ${b / 4 + 1}` }));
  }
  svg.append(rows);
  const update = () => {
    const view = lab.view('tapage'), page = view?.page;
    if (!page) { view?.ready.then(update); return rows.replaceChildren(); }
    const ratio = label => page.RATIOS.find(r => r.label === label);
    const set = lab.ctl('tapage', 'ratios', null) || page.DEFAULTS, night = lab.has('nocturne');
    rows.replaceChildren(...NAMES.map((name, i) => {
      const { label, n, d } = ratio(set[i]) || ratio(page.DEFAULTS[i]), y = T + i * ROW, dim = i > 5 && !night;
      const ticks = [];
      for (let k = 0; n && k * d / n < BEATS - 1e-9; k++) ticks.push(`M${x(k * d / n).toFixed(2)} ${y + 1}v${ROW - 4}`);
      return sv('g', { opacity: dim ? .35 : 1 },
        sv('title', { text: `Clock ${name} · ${label}${n ? ` · ${+(4 * n / d).toFixed(2)} pulses in a bar` : ''}${dim ? ' · on Nocturne' : ''}` }),
        sv('rect', { x: 0, y, width: W, height: ROW, fill: 'transparent' }),
        sv('text', { x: 4, y: y + ROW - 5, class: 'axis', text: name, style: 'font-weight:700;fill:var(--fg)' }),
        sv('text', { x: 20, y: y + ROW - 5, class: 'tick', text: label }),
        sv('path', { d: ticks.join(''), stroke: i > 5 ? 'var(--s2)' : 'var(--s1)', 'stroke-width': n / d > 8 ? 1 : 2, 'stroke-linecap': 'round', fill: 'none' }));
    }));
  };
  update();
  return { el: el('div', { class: 'chart' }, legend(['A to F, on Tapage', 'G to L, on Nocturne']), svg), update };
}

const AT_120 = { clock: { bpm: 120, when: 'beat' } };

const tempo = {
  id: 'tempo', title: 'Tempo from a voltage', needs: ['nocturne'],
  text: `The **CV** knob of the Source goes to **TEMPO** on Nocturne, and starts at +4 V. The scope shows clock A, one pulse for each beat.

1. TEMPO reads 20 BPM for each volt, from 40 BPM at 0 V. At +4 V the screen of Tapage shows 120 BPM and the scope reads 120 pulses a minute.
2. Turn CV up to +5 V: 140 BPM. The new tempo lands on the next beat, because **Beat** is lit on the panel. Choose **Bar** or **PTN** to make it wait for one.
3. Press **Ramp** on the panel, then turn CV again: the tempo glides to its target over the bars that Ramp shows.`,
  cables: [['source.cv', 'nocturne.tempo'], ['tapage.a', 'scope.ch1']],
  set: { tapage: AT_120, source: { cv: 4 }, scope: lanes(200) },
};
const follow = {
  id: 'follow', title: 'Following another clock', needs: ['nocturne'],
  text: `The clock of the Source is set to **×24**, 24 pulses for each beat, at 100 BPM. It goes to **CLK** on Nocturne. The scope shows clock A of Tapage.

1. The screen of Tapage shows that the clock is external, and A reads 100 pulses a minute.
2. Turn **TEMPO** on the Source: Tapage follows. It follows the tempo of the pulses, not yet their phase.
3. Pull the cable off CLK. A quarter of a second later the clock is internal again, at the tempo it last heard.`,
  cables: [['source.clock', 'nocturne.clk'], ['tapage.a', 'scope.ch1']],
  set: { tapage: AT_120, source: { bpm: 100, clock: 'x24' }, scope: lanes(200) },
};
const night = {
  id: 'night', title: 'Five, six and seven against four', needs: ['nocturne'],
  text: `Nocturne adds clocks G to L. The scope shows A of Tapage, then **J**, **K** and **L**. At 120 BPM its screen is one bar wide.

1. In one bar A gives four pulses, J six (3:2), K five (5:4) and L seven (7:4).
2. They all meet on the first beat of the bar.
3. Click the letter of a jack on the panel, or press **OUT** and choose it with − and +. Then tap a ratio. The **Curves** tab draws the twelve clocks as they are set.`,
  cables: [['tapage.a', 'scope.ch1'], ['nocturne.j', 'scope.ch2'], ['nocturne.k', 'scope.ch3'], ['nocturne.l', 'scope.ch4']],
  set: { tapage: AT_120, scope: lanes(200) },
};

const clocks = {
  id: 'clocks', title: 'Twelve clocks against the bar',
  text: 'Each row is one clock over three bars, from the ratio it is set to and counted from Start. A ratio is a number of pulses for each beat: '
    + '×2 is two, ÷2 is one every two beats, 5:4 is five every four beats. 2:3 comes back to the first beat every three bars. '
    + 'Change a ratio on the panel and its row follows. A ratio that waits for its beat, bar or pattern shows here when it lands.',
  draw: timeline,
};

FOCUS.add('tapage', {
  experiments: [
    {
      id: 'ratios', title: 'Four clocks, four ratios',
      text: `The scope shows clocks **A**, **B**, **C** and **F**, one above the other, two seconds across the screen. Tapage runs at 120 BPM.

1. A is ×1: one pulse for each beat. The scope reads 120 pulses a minute. B is ×2 and C is ×4. F is ÷2: one pulse every two beats.
2. Each pulse is 5 V for 2 ms. Set **TIME** on the scope to 0.5 ms to see one.
3. Press **OUT** on the panel, choose a jack with **−** and **+**, and tap **÷4**, **÷2**, **×2** or **×4**. The new ratio starts on the next beat, bar or pattern: **Beat**, **Bar** and **PTN** choose which.
4. Turn the dial to change the tempo, and press it to confirm.`,
      cables: [['tapage.a', 'scope.ch1'], ['tapage.b', 'scope.ch2'], ['tapage.c', 'scope.ch3'], ['tapage.f', 'scope.ch4']],
      set: { tapage: AT_120, scope: lanes(200) },
    },
    {
      id: 'transport', title: 'RUN, RESET, BAR and PTN',
      text: `The four transport jacks, ten seconds across the screen. A pattern is two bars here, and a bar lasts two seconds.

1. **RUN** is a gate: it stays at 5 V while the clock runs. **BAR** fires on the first beat of each bar and **PTN** on the first beat of each pattern.
2. Press the play key of the panel. RUN falls, and nothing more comes out.
3. Press it again. RUN rises and **RESET** fires once, together with the first BAR and PTN.`,
      cables: [['tapage.run', 'scope.ch1'], ['tapage.reset', 'scope.ch2'], ['tapage.bar', 'scope.ch3'], ['tapage.ptn', 'scope.ch4']],
      set: { tapage: { clock: { bpm: 120, length: 2, when: 'beat' } }, scope: lanes(1000) },
    },
    tempo, follow, night,
  ],
  views: [clocks],
});
FOCUS.add('nocturne', { experiments: [tempo, follow, night], views: [clocks] });
})();
