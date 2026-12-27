// Starting settings. Knob values are in the units shown on the page.
const SOUNDS = {
  frenchcore: { name: 'Frenchcore', tune: 43.65, sweep: 42, decay: 340, shape: 35, bite: 770, heat: 20, cut: -15, fold: 10 },
  zaag: { name: 'Zaag', tune: 60, sweep: 10.2, decay: 520, shape: 70, bite: 590, heat: 14, cut: -11, fold: 15 },
  kick: { name: 'Kick', tune: 50, sweep: 30, decay: 480, shape: 0, bite: 150, heat: 4, cut: 0, fold: 0 },
  industrial: { name: 'Industrial', tune: 47, sweep: 26, decay: 480, shape: 50, bite: 900, heat: 18, cut: -8, fold: 50 },
  dnb: { name: 'DnB kick', tune: 58, sweep: 34, decay: 210, shape: 0, bite: 2200, heat: 6, cut: 0, fold: 0 },
  techno: { name: 'Techno kick', tune: 45, sweep: 28, decay: 720, shape: 0, bite: 110, heat: 9, cut: -4, fold: 0 },
  tom: { name: 'Tom', tune: 105, sweep: 7, decay: 600, shape: 25, bite: 320, heat: 3, cut: 0, fold: 0 },
  snare: { name: 'Snare', tune: 185, sweep: 9, decay: 260, shape: 50, bite: 1800, heat: 6, cut: 0, fold: 0 },
  hat: { name: 'Hi-hat', tune: 400, sweep: 0, decay: 135, shape: 15, bite: 8500, heat: 6, cut: 0, fold: 0 },
};
const steps = s => [...s.replace(/ /g, '')].map(c => c === 'X' ? 2 : c === 'x' ? 1 : 0);
const voice = (model, more = {}) => { const { name, ...v } = SOUNDS[model]; return { model, ...v, detune: 0, level: 100, ...more }; };
const lead = (model, more = {}) => voice(model, { fold: 0, slope: 9, motion: 100, ...more });
const KITS = {
  frenchcore: { name: 'Frenchcore', bpm: 200, a: lead('frenchcore', { detune: 8 }), b: voice('snare', { detune: 15, level: 55 }), pa: 'X...X...X...X...', pb: '....X.......X..x', widen: 40, width: 60 },
  reanimated: { name: 'Reanimated', bpm: 200, a: lead('frenchcore', { fold: 80, heat: 2, cut: 0, detune: 6 }), b: voice('hat', { decay: 420, level: 40, detune: 25 }), pa: 'X...X...X...X...', pb: '..X...X...X...X.', widen: 35, width: 60 },
  zaag: { name: 'Zaag', bpm: 165, a: lead('zaag', { detune: 10 }), b: voice('hat', { decay: 420, level: 40, detune: 25 }), pa: 'X...X...X...X...', pb: '..X...X...X...X.', widen: 40, width: 60 },
  industrial: { name: 'Industrial', bpm: 138, a: lead('industrial', { fold: 25, detune: 10 }), b: voice('snare', { tune: 150, heat: 16, fold: 45, decay: 340, level: 60, detune: 20 }), pa: 'X..x..X...x.X...', pb: '....X.......X..x', widen: 50, width: 70 },
  dnb: { name: 'DnB', bpm: 174, a: lead('dnb', { detune: 6 }), b: voice('snare', { detune: 15, level: 80 }), pa: 'X.........X.....', pb: '....X..x.x..X...', widen: 45, width: 50 },
  techno: { name: 'Techno', bpm: 138, a: lead('techno', { detune: 5 }), b: voice('hat', { decay: 480, level: 40, detune: 25 }), pa: 'X...X...X...X...', pb: '..X...X...X...X.', widen: 45, width: 60 },
  hats: { name: 'Hats', bpm: 165, a: lead('hat', { detune: 25, level: 90 }), b: voice('hat', { decay: 480, detune: 25 }), pa: 'X.xxX.x.X.xxX.x.', pb: '.......X.......X', widen: 50, width: 60, choke: true },
  toms: { name: 'Toms', bpm: 132, a: lead('tom', { tune: 82, detune: 12, heat: 9 }), b: voice('tom', { tune: 130, detune: 12, heat: 9 }), pa: 'X..x..X.....X.x.', pb: '....X...x.X....x', widen: 45, width: 70 },
};
const kit = id => { const k = KITS[id]; return { kit: id, sides: 0, choke: false, order: 'after', share: 'own', listen: 'stereo', ...k, name: undefined, a: { ...k.a }, b: { ...k.b }, pa: steps(k.pa), pb: steps(k.pb) }; };
if (typeof module !== 'undefined') module.exports = { SOUNDS, KITS, kit, voice, lead };
