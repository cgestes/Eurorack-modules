/* The modules page: every module of the catalogue, then one at a time with its facts, its documents, its pictures,
   its control map and, when an engine drives it, a bench to experiment on.
   A classic script so the page opens from disk. What a module shows beyond its facts registers with FOCUS.add(). */
window.FOCUS = (() => {
'use strict';

const C = window.RACK_CATALOGUE, SHELF = window.RACK_DOCS || {};
const { el, sv, clamp, narrow, HP, PH } = RACK;
const STORE = 'modul.arcore.bench.v1';
const GAP = 1;                  // HP between the module and each instrument of its bench
const SERIES = ['var(--s1)', 'var(--s2)', 'var(--s3)'];

const $ = (q, root = document) => root.querySelector(q);
const clone = v => JSON.parse(JSON.stringify(v));
const cat = id => C.modules.find(m => m.id === id);
const STAGE = RACK.STAGE;
const collection = id => C.collections.find(c => c.id === id).name;
const size = m => m.mm ? `${m.mm} mm, about ${m.hp} HP` : `${m.hp} HP`;
const plural = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`;

const extras = {};              // module id -> { views, experiments }, from add()
const docs = {}, loading = {};  // document id -> its data, from doc()
let bench = null;               // the rack of the page, from RACK.bench()
let at = { id: null, tab: 'about', sub: '' };       // the module on the stage, and what the side shows of it
let benches = {};               // module id -> { rack, experiment }: each bench as it was left
let mounted = [];               // the views on screen: { update() }
let query = '', shelf = 'all';
let details = false, chosen = null;     // whether the side is open, and what the Details button last asked for
let listAt = 0, placing = 0;    // where the list was left on a narrow window, and the timer of place()

// ---------------------------------------------------------------- what a module has

const engine = m => RACK.state.engines[m.engine];
/** The module a bench is built around, and the expanders it can take. */
function family(m) {
  const main = m.expands ? cat(m.expands.of) : m;
  return { main, expanders: C.modules.filter(x => x.expands?.of === main.id) };
}
const hasBench = m => !!engine(m);
/** Two expanders of a module that have to touch the same side of it. Only one of them fits. */
const sameSeat = (a, b) => a.id !== b.id && a.expands.touching && b.expands.touching && a.expands.side === b.expands.side;

/** A picture with a stand-in sound has one experiment, the same for all of them. */
function standinExperiments(m) {
  if (!m.standin) return [];
  const jacks = engine(m).jacks(m), voices = jacks.filter(j => j.dir === 'out').slice(0, 4), trigs = jacks.filter(j => j.dir === 'in');
  return [{
    id: 'standin', title: 'The stand-in sound',
    text: `${m.name} has no engine yet. ${voices.length > 1 ? 'Its marked jacks play test sounds' : 'Its marked jack plays a test sound'}, so that a mixer has something to mix. `
      + 'They are not a model of the module.\n\n'
      + (trigs.length ? '1. The clock of the Source fires the trigger input. Turn **TEMPO**, or pull the cable off: the voice goes back to a pattern of its own.\n2. ' : '1. ')
      + 'Read the level and the frequency of each output under the screen of the Scope.',
    cables: [...trigs.map(j => ['source.clock', `${m.id}.${j.id}`]), ...voices.map((j, i) => [`${m.id}.${j.id}`, `scope.ch${i + 1}`])],
    set: { scope: voices.length > 1 ? lanes(trigs.length ? 20 : 5) : { time: trigs.length ? 20 : 5, volts: 2 } },
  }];
}
const experimentsOf = m => extras[m.id]?.experiments || standinExperiments(m);
const viewsOf = m => extras[m.id]?.views || [];

/** Every hole of the front that is known: { width, list: [kind, label, x, y, note] }. */
function controlsOf(m) {
  const map = SHELF[m.id]?.controls;
  if (map) return map;
  const eng = engine(m), jacks = eng?.jacks(m) || [];
  if (!jacks.length) return null;
  return { width: RACK.panelWidth(m), partial: true, list: jacks.map(j => ['jack', j.label, j.x, j.y, j.dir === 'in' ? 'input' : 'output']) };
}

// Each tab of a module: when it has it, what the About tab says of it, the mark on its card, and what draws it.
const count = (m, kind) => SHELF[m.id]?.[kind]?.length || 0;
const TABS = [
  { id: 'about', name: 'About', has: () => true, draw: m => about(m) },
  { id: 'prototypes', name: 'Prototypes', mark: 'prototypes', has: m => m.prototypes?.length,
    draw: m => prototypeTab(m), says: m => plural(m.prototypes.length, 'prototype') },
  { id: 'bench', name: 'Experiments', mark: 'bench', has: hasBench, draw: m => experiments(m),
    says: m => experimentsOf(m).length ? `${plural(experimentsOf(m).length, 'experiment')} on a live bench` : 'A live bench' },
  { id: 'views', name: 'Curves', mark: 'curves', has: m => viewsOf(m).length, draw: m => views(m), says: m => plural(viewsOf(m).length, 'curve') },
  { id: 'panel', name: 'Panel', has: controlsOf, draw: m => panel(m),
    says: m => { const map = controlsOf(m); return `The control map: ${plural(map.list.length, map.partial ? 'jack' : 'hole')}`; } },
  { id: 'doc', name: 'Docs', mark: 'docs', has: m => count(m, 'docs'), draw: m => document_(m), says: m => plural(count(m, 'docs'), 'document') },
  { id: 'pictures', name: 'Pictures', has: m => count(m, 'pictures'), draw: m => pictures(m), says: m => plural(count(m, 'pictures'), 'picture') },
];
const tabsOf = m => TABS.filter(t => t.has(m));

// ---------------------------------------------------------------- Markdown

/** The anchor GitHub gives a heading: lower case, with its letters, digits, hyphens and underscores, and a hyphen for each space. */
const anchor = text => text.trim().toLowerCase().replace(/[^\p{L}\p{M}\p{N}\p{Pc}\- ]/gu, '').replace(/ /g, '-');
const INLINE = /(`+)([\s\S]+?)\1|!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)|\[((?:[^\[\]]|\[[^\]]*\])*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)|\*\*([\s\S]+?)\*\*|\*([^\s*][^*]*?)\*|<br\s*\/?>|<img\b([^>]*)>|<(https?:\/\/[^>\s]+)>|\\([\\`*_{}[\]()#+\-.!|])/g;
const ENTITY = { amp: '&', lt: '<', gt: '>', nbsp: '\u00a0', quot: '"' };
const plain = text => text.replace(/&(amp|lt|gt|nbsp|quot);/g, (_, name) => ENTITY[name]);

function picture(src, alt, maxHeight) {
  if (!/^(docs\/img\/|https?:\/\/)/.test(src)) return alt || '';
  return el('img', { class: 'zoom', src, alt, loading: 'lazy', style: maxHeight ? `max-height:${maxHeight}px` : null });
}
function link(href, kids) {
  if (C.prototypes.some(p => p.href === href.split(/[?#]/, 1)[0])) return el('a', { href, target: '_blank', rel: 'noopener' }, kids);
  if (/^https?:\/\/|^mailto:/.test(href)) return el('a', { href, target: '_blank', rel: 'noopener' }, kids);
  const held = /^#doc:(.+)/.exec(href)?.[1];
  if (held) {
    // A document of this page. It opens on the module that is open when that one has it, or else on the module it is the first document of.
    const ids = Object.keys(SHELF), has = id => SHELF[id]?.docs?.some(d => d[0] === held);
    const owner = [at.id, ...ids.filter(id => SHELF[id].docs?.[0]?.[0] === held), ...ids].find(has);
    return owner ? el('a', { href: `#${owner}/doc/${held}` }, kids) : kids;
  }
  // A tab of a module, or a name: a heading of this document, and a module of the page when there is no such heading.
  // A click finds out which, once the whole document is there.
  if (href[0] === '#') {
    if (href.includes('/')) return el('a', { href }, kids);
    let name = href.slice(1);
    try { name = decodeURIComponent(name); } catch { /* as it is written */ }
    return el('a', { href, 'data-jump': name.toLowerCase() }, kids);
  }
  return kids;
}
/** The nodes of one run of text. */
function inline(text) {
  const out = [];
  let last = 0;
  for (const m of text.matchAll(INLINE)) {
    if (m.index > last) out.push(plain(text.slice(last, m.index)));
    last = m.index + m[0].length;
    if (m[1]) out.push(el('code', { text: m[2].trim() }));
    else if (m[4]) out.push(picture(m[4], m[3]));
    else if (m[6]) out.push(link(m[6], inline(m[5])));
    else if (m[7]) out.push(el('strong', {}, inline(m[7])));
    else if (m[8]) out.push(el('em', {}, inline(m[8])));
    else if (m[9] != null) {
      const attr = name => new RegExp(`\\b${name}=["']?([^"'\\s>]+)`).exec(m[9])?.[1];
      out.push(picture(attr('src') || '', /\balt="([^"]*)"/.exec(m[9])?.[1] || '', +attr('height') || 0));
    } else if (m[10]) out.push(link(m[10], [m[10]]));
    else if (m[11]) out.push(m[11]);
    else out.push(el('br'));
  }
  if (last < text.length) out.push(plain(text.slice(last)));
  return out;
}

const cells = row => row.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(c => c.trim().replace(/\\\|/g, '|'));
const ITEM = /^\s*([-*+]|\d+[.)])\s+(.*)$/, RULE = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;

/** The Markdown our documents use: headings, paragraphs, lists, tables, code, pictures, links and <details>. */
function md(text, heads = new Map()) {
  const lines = text.replace(/\r/g, '').split('\n'), out = document.createDocumentFragment(), para = [];
  const flush = () => { if (para.length) out.append(el('p', {}, inline(para.splice(0).join(' ')))); };
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    let m;
    if (/^\s*```/.test(line)) {
      flush();
      const code = [];
      while (++i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i]);
      out.append(el('pre', {}, el('code', { text: code.join('\n') })));
    } else if ((m = /^(#{1,6})\s+(.*?)\s*#*$/.exec(line))) {
      flush();
      const h = el('h' + Math.min(6, m[1].length + 2), {}, inline(m[2]));
      // The second heading of a name is name-1, as on GitHub.
      const name = anchor(h.textContent), before = heads.get(name) || 0;
      heads.set(name, before + 1);
      h.dataset.anchor = before ? `${name}-${before}` : name;
      out.append(h);
    } else if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) { flush(); out.append(el('hr')); }
    else if (line.trim().startsWith('|') && RULE.test(lines[i + 1] || '')) {
      flush();
      const align = cells(lines[i + 1]).map(c => /^:-+:$/.test(c) ? 'center' : /-:$/.test(c) ? 'right' : null);
      const row = (tag, source) => el('tr', {}, cells(source).map((c, k) => el(tag, { style: align[k] && `text-align:${align[k]}` }, inline(c))));
      const body = [];
      for (i++; i + 1 < lines.length && lines[i + 1].trim().startsWith('|'); i++) body.push(row('td', lines[i + 1]));
      out.append(el('div', { class: 'tw' }, el('table', {}, el('thead', {}, row('th', line)), el('tbody', {}, body))));
    } else if ((m = ITEM.exec(line))) {
      flush();
      const items = [[m[2]]], ordered = /\d/.test(m[1]);
      // A line that is indented carries its item on. A blank line ends the list unless another item follows it.
      for (; i + 1 < lines.length; i++) {
        const next = lines[i + 1], more = ITEM.exec(next);
        if (more) items.push([more[2]]);
        else if (next.trim() && /^\s/.test(next)) items.at(-1).push(next.trim());
        else if (!next.trim() && ITEM.test(lines[i + 2] || '')) continue;
        else break;
      }
      out.append(el(ordered ? 'ol' : 'ul', {}, items.map(item => el('li', {}, inline(item.join(' '))))));
    } else if (/^\s*<details>/.test(line)) {
      flush();
      const inner = [];
      while (++i < lines.length && !/^\s*<\/details>/.test(lines[i])) inner.push(lines[i]);
      const body = inner.join('\n'), summary = /<summary>([\s\S]*?)<\/summary>/.exec(body);
      out.append(el('details', {}, el('summary', {}, inline(summary ? summary[1].trim() : 'More')), md(body.replace(/<summary>[\s\S]*?<\/summary>/, ''), heads)));
    } else if (!line.trim()) flush();
    else para.push(line.trim());
  }
  flush();
  return out;
}

/** Called by rack/docs/<id>.js with one document. */
function doc(id, data) { docs[id] = data; }
function loadDoc(id) {
  return loading[id] ||= new Promise((done, fail) => {
    const s = el('script', { src: `docs/${id}.js` });
    s.onload = () => docs[id] ? done(docs[id]) : fail(new Error(`docs/${id}.js did not hold the document "${id}"`));
    s.onerror = () => fail(new Error(`docs/${id}.js is missing. Run rack/tools/docs.py`));
    document.head.append(s);
  });
}

// ---------------------------------------------------------------- charts

const key = k => el('i', { class: 'lk', style: `--c:${SERIES[k]}` });
/** The names of the series of a chart, each beside its colour. */
const legend = names => el('div', { class: 'legend' }, names.map((name, k) => el('span', {}, key(k), name)));
/** A knob as the x axis of a chart, in percent of its turn. */
const percent = label => ({ min: 0, max: 100, ticks: [0, 25, 50, 75, 100], label, show: v => `${Math.round(v)}%` });
/** The scope with a lane for each channel, this many ms to a division. ±5 V fills a lane of four. */
const lanes = time => ({ time, volts: 5, lanes: 'stack' });

/** A line chart. x and y are { min, max, ticks, label, show(value) }, and tick(value) when the scale reads shorter
    than the tip. series are { name, fn(x) }. marks() returns the dots to lay on the curves, { x, series, name },
    and is asked again by update(). */
function plot({ x, y, series, marks }) {
  const W = 520, H = 230, L = 46, R = 14, T = 10, B = 38, pw = W - L - R, ph = H - T - B;
  const px = v => L + pw * (v - x.min) / (x.max - x.min), py = v => T + ph * (1 - (clamp(v, y.min, y.max) - y.min) / (y.max - y.min));
  const hair = { 'vector-effect': 'non-scaling-stroke', 'stroke-width': 1 };
  const svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, class: 'plot', role: 'img' });
  for (const t of y.ticks) svg.append(sv('path', { d: `M${L} ${py(t)}H${W - R}`, class: 'grid', ...hair }), sv('text', { x: L - 7, y: py(t) + 3.5, class: 'tick', 'text-anchor': 'end', text: (y.tick || y.show)(t) }));
  for (const t of x.ticks) svg.append(sv('path', { d: `M${px(t)} ${T}V${T + ph}`, class: 'grid', ...hair }), sv('text', { x: px(t), y: T + ph + 14, class: 'tick', 'text-anchor': 'middle', text: (x.tick || x.show)(t) }));
  svg.append(sv('text', { x: L + pw / 2, y: H - 5, class: 'axis', 'text-anchor': 'middle', text: x.label }),
    sv('text', { x: 12, y: T + ph / 2, class: 'axis', 'text-anchor': 'middle', transform: `rotate(-90 12 ${T + ph / 2})`, text: y.label }));
  series.forEach((s, k) => {
    let d = '';
    for (let i = 0; i <= 240; i++) { const v = x.min + (x.max - x.min) * i / 240; d += `${i ? 'L' : 'M'}${px(v).toFixed(1)} ${py(s.fn(v)).toFixed(1)}`; }
    svg.append(sv('path', { d, fill: 'none', stroke: SERIES[k], 'stroke-width': 2, 'stroke-linejoin': 'round' }));
  });
  const cross = sv('path', { class: 'cross', ...hair, visibility: 'hidden' }), dots = sv('g');
  svg.append(cross, dots);
  const tip = el('div', { class: 'tip', hidden: true });
  const box = el('div', { class: 'chart' }, series.length > 1 && legend(series.map(s => s.name)), svg, tip);
  // The crosshair finds the x. The tip lists every curve there.
  svg.addEventListener('pointermove', e => {
    const r = svg.getBoundingClientRect(), v = x.min + (x.max - x.min) * ((e.clientX - r.left) / r.width * W - L) / pw;
    if (v < x.min || v > x.max) return leave();
    cross.setAttribute('d', `M${px(v)} ${T}V${T + ph}`);
    cross.setAttribute('visibility', 'visible');
    tip.replaceChildren(el('b', { text: x.show(v) }), ...series.map((s, k) => el('span', {}, key(k), el('b', { text: y.show(s.fn(v)) }), series.length > 1 ? ` ${s.name}` : '')));
    tip.hidden = false;
    const at = px(v) / W * r.width;
    tip.style.left = `${clamp(at + 12, 0, r.width - tip.offsetWidth)}px`;
    tip.style.top = `${svg.offsetTop + 8}px`;
  });
  const leave = () => { cross.setAttribute('visibility', 'hidden'); tip.hidden = true; };
  svg.addEventListener('pointerleave', leave);
  const update = () => dots.replaceChildren(...(marks?.() || []).filter(m => m.x >= x.min && m.x <= x.max).map(m =>
    sv('circle', { cx: px(m.x), cy: py(series[m.series].fn(m.x)), r: 4.5, fill: SERIES[m.series], class: 'dot' },
      sv('title', { text: `${m.name}: ${y.show(series[m.series].fn(m.x))} at ${x.show(m.x)}` }))));
  update();
  return { el: box, update };
}

// ---------------------------------------------------------------- the bench

/** The rack of a bench: the source, the module with the expanders asked for, the scope. One row, nothing spare. */
function benchRack(m, wanted) {
  const { main, expanders } = family(m), gear = engine({ engine: 'bench' }).modules;
  // The module of the page comes first, then the expanders in the order they were asked for.
  // One that needs the seat of an earlier one stays off the bench.
  const seated = [];
  for (const id of new Set([m.id, ...wanted])) {
    const x = expanders.find(e => e.id === id);
    if (x && !seated.some(e => sameSeat(e, x))) seated.push(x);
  }
  const fitted = expanders.filter(x => seated.includes(x));
  const items = [];
  let x = 0;
  const put = (u, id, hp) => { items.push({ u, id, row: 0, x }); x += hp; };
  put('source', 'bench-source', gear['bench-source'].hp);
  x += GAP;
  for (const e of fitted.filter(e => e.expands.side === 'left')) put(e.id, e.id, e.hp);
  put(main.id, main.id, main.hp);
  for (const e of fitted.filter(e => e.expands.side !== 'left')) put(e.id, e.id, e.hp);
  x += GAP;
  put('scope', 'bench-scope', gear['bench-scope'].hp);
  // A bench is named after its module: that is how a save knows whose it is.
  return { name: m.id, rows: 1, hp: x, items, ideas: [], cables: [], ctl: {} };
}
/** A bench set up for an experiment: its cables, and every control at rest but the ones it sets. */
function withExperiment(m, x, more = []) {
  const rack = benchRack(m, new Set([...(x.needs || []), ...more]));
  // The rack gives a cable into the scope the colour of its trace. The others take the colours no trace has.
  const traces = new Set(engine({ engine: 'bench' }).jacks({ id: 'bench-scope' }).map(j => j.color));
  const spare = RACK.COLORS.map((_, c) => c).filter(c => !traces.has(c));
  rack.cables = x.cables.map(([a, b], i) => ({ a: a.split('.'), b: b.split('.'), c: spare[i % spare.length] }));
  rack.ctl = clone(x.set || {});
  return rack;
}
/** The bench of a module as it was left, laid out again, or a new one set up for its first experiment. */
function benchOf(m) {
  const kept = benches[m.id], first = experimentsOf(m)[0];
  if (kept?.rack?.items) {
    const rack = benchRack(m, new Set(kept.rack.items.map(i => i.id)));
    return { ...rack, cables: kept.rack.cables || [], ctl: kept.rack.ctl || {} };
  }
  benches[m.id] = { experiment: first?.id };
  return first ? withExperiment(m, first) : benchRack(m, new Set());
}
/** The benches the browser keeps. */
function stored() { try { return JSON.parse(localStorage.getItem(STORE)) || {}; } catch { return {}; } }
/** Keep the bench of one module. Another tab may have kept other benches since this one read them: they stay as they are. */
function keep(id) { try { localStorage.setItem(STORE, JSON.stringify({ ...stored(), [id]: benches[id] })); } catch { /* private mode */ } }

const onBench = id => RACK.state.rack.items.some(i => i.id === id);
/** What an experiment and a view get to work with. */
const lab = {
  /** A control of a module on the bench, as it is saved: u is 'source', 'scope' or the id of a module. */
  ctl: (u, key, fallback) => RACK.state.rack.ctl[u]?.[key] ?? fallback,
  has: onBench,
  /** The cables of the bench, as ['source.osc', 'doseur.in1L']. */
  cables: () => RACK.state.rack.cables.map(c => [c.a.join('.'), c.b.join('.')]),
  /** The front of a module on the bench, as its engine made it. */
  view: u => RACK.state.mods.get(u)?.view,
  /** What the scope last read on its four channels: [{ lo, hi, hz }]. */
  get scope() { return RACK.state.mods.get('scope')?.audio?.stats || null; },
};

async function setUp(m, x) {
  // An expander that was added by hand stays on the bench.
  const more = RACK.state.rack.items.map(i => i.id).filter(id => cat(id)?.expands);
  benches[m.id] = { experiment: x.id };
  bench.open(withExperiment(m, x, more));
  if (narrow()) $('.work').scrollIntoView({ behavior: 'smooth' });
  await bench.power(true);
}

function toggleExpander(m, id) {
  const fitted = RACK.state.rack.items.map(i => i.id);
  // The one that is added goes first: it takes the seat of an expander that sat where it has to.
  const next = benchRack(m, new Set(fitted.includes(id) ? fitted.filter(i => i !== id) : [id, ...fitted]));
  bench.change(rack => { rack.items = next.items; rack.hp = next.hp; });
  if (narrow()) bench.show(onBench(id) ? id : m.id);
}

function renderBenchBar() {
  const m = cat(at.id), bar = $('#benchbar');
  if (!m || !hasBench(m)) return bar.replaceChildren();
  const s = RACK.state, { expanders } = family(m), on = s.audio.on, gear = engine({ engine: 'bench' }).modules;
  bar.replaceChildren(
    el('button', { class: `btn${on ? ' on' : ''}`, id: 'power', title: 'Start or stop the sound', text: on ? '⏻ Sound on' : '⏻ Power',
      onclick: () => bench.power(!on) }),
    el('span', { class: 'seg jumps' }, s.rack.items.map(({ u, id }) => el('button', { 'data-jumpto': u, text: (cat(id) || gear[id]).name, onclick: () => bench.show(u, 'smooth') }))),
    el('span', { class: 'grp' },
      el('button', { class: 'btn sq', title: 'Zoom out', text: '−', onclick: () => bench.zoom(RACK.state.unit / 1.25) }),
      el('button', { class: `btn${s.fit ? ' pri' : ''}`, title: narrow() ? 'Fit the module in the window' : 'Fit the bench in the window', text: 'Fit', onclick: () => bench.zoom() }),
      el('button', { class: 'btn sq', title: 'Zoom in', text: '+', onclick: () => bench.zoom(RACK.state.unit * 1.25) })),
    ...expanders.filter(x => x.id !== m.id && !(m.expands && sameSeat(m, x))).map(x => el('button', { class: `btn${onBench(x.id) ? ' pri' : ''}`, 'data-with': x.id,
      title: onBench(x.id) ? `Take ${x.name} off the bench` : `Put ${x.name} on the bench`, text: `${onBench(x.id) ? '✓' : '+'} ${x.name}`, onclick: () => toggleExpander(m, x.id) })),
    el('span', { class: 'sp' }),
    el('button', { class: 'btn', title: 'Pull every cable', text: 'Unplug all', disabled: !s.rack.cables.length, onclick: () => bench.change(rack => { rack.cables = []; }) }),
    el('span', { class: 'lbl', text: matchMedia('(pointer:coarse)').matches ? 'Drag from jack to jack, or tap one and then the other.' : 'Drag from jack to jack to patch.' }));
}

// ---------------------------------------------------------------- the stage of a module without an engine

const ideaFace = m => el('div', { class: 'ideaface' }, el('b', { text: m.name }), el('i', { text: `Idea · ${m.hp} HP` }), el('span', { text: m.note || '' }));
function face(m, reverse) {
  const mm = m.mm || m.hp * HP, map = !reverse && controlsOf(m);
  const box = el('div', { class: 'pic', 'data-m': m.id, style: `--mm:${mm}` });
  if (m.stage === 'idea') box.append(ideaFace(m));
  else box.append(el('img', { src: `panels/${m.id}${reverse ? '-rev' : ''}.webp`, alt: reverse ? m.reverse : m.name }));
  // Every hole that is known says what it is.
  for (const [kind, label, x, y, note] of map ? map.list : []) {
    box.append(el('i', { class: 'hole', title: [label, kind, note].filter(Boolean).join(' · '), style: `left:${100 * x / map.width}%;top:${100 * y / PH}%` }));
  }
  return el('figure', {}, box, el('figcaption', { text: m.reverse ? (reverse ? `Reverse · ${m.reverse}` : `Front · ${m.name}`) : `${m.name} · ${size(m)}` }));
}
function renderStill(m) {
  const box = $('#still');
  box.replaceChildren(face(m), m.reverse ? face(m, true) : '');
  fitStill();
  box.scrollLeft = 0;             // at the front, whichever face the last one was left on
}
/** Size the pictures to the stage: --u is the pixels per mm, as in a rack. Returns it. */
function fitStill() {
  const box = $('#still'), pics = [...box.querySelectorAll('.pic')];
  if (!pics.length || !box.clientWidth) return;
  const { paddingLeft, columnGap } = getComputedStyle(box), pad = 2 * parseFloat(paddingLeft), n = pics.length;
  const mm = +pics[0].style.getPropertyValue('--mm');             // both faces are as wide
  // Side by side where there is room. On a narrow window each face takes the width, and the other one is a swipe away.
  const across = narrow() ? (box.clientWidth - pad - 20) / mm : (box.clientWidth - pad - parseFloat(columnGap) * (n - 1)) / (n * mm);
  const u = clamp(Math.min(across, (box.clientHeight - pad - 36) / PH), 1, 9);
  box.style.setProperty('--u', `${u}px`);
  return u;
}

/** Ring a place of a front, on the bench or on its picture: fractions of its width and height. Nothing takes it off. */
function spot(id, fx, fy) {
  for (const old of document.querySelectorAll('.spot')) old.remove();
  if (fx == null) return;
  const live = RACK.state.mods.get(id)?.el.querySelector('.ov');
  const ring = el('i', { class: 'spot' });
  ring.style.top = `${100 * fy}%`;
  if (live) { ring.style.left = `calc(var(--u)*var(--mm)*${fx})`; live.append(ring); }
  else { ring.style.left = `${100 * fx}%`; $(`#still .pic[data-m="${id}"]`)?.append(ring); }
}

// ---------------------------------------------------------------- the side: one module

const chip = x => el('a', { class: `chip st-${x.stage}`, href: `#${x.id}` }, el('i', { class: 'dot' }), x.name);

function about(m) {
  const { main, expanders } = family(m), here = tabsOf(m).filter(t => t.says);
  const kin = m.expands ? [main, ...expanders.filter(x => x.id !== m.id)] : expanders;
  const rows = [['In the rack', m.rack], ['Next step', m.next], ['Hardware', m.hardware], ['Orders', RACK.orderInfo(m)],
    ['Source', m.source && el('code', { text: m.source })],
    ['Goes with', kin.length ? el('span', { class: 'chips' }, kin.map(chip)) : m.goesWith]].filter(r => r[1]);
  return [
    RACK.ladder(m.stage),
    el('dl', {}, rows.map(([k, v]) => [el('dt', { text: k }), el('dd', {}, v)])),
    here.length ? el('div', { class: 'here' }, el('h4', { text: 'On this page' }), el('ul', {}, here.map(t => el('li', {}, el('a', { href: `#${m.id}/${t.id}`, text: t.says(m) })))))
      : el('p', { class: 'note', text: 'Nothing more is kept for this one yet.' }),
    el('div', { class: 'acts' }, (m.links || []).map(([label, href]) => el('a', { class: 'btn link', href, target: '_blank', rel: 'noopener', text: `${label} ↗` })),
      m.stage !== 'blank' && RACK.partsLink({ [m.id]: 1 }),
      el('a', { class: 'btn link', href: 'index.html', text: 'Open the rack' })),
  ];
}

// A prototype is a standalone page. Opening one leaves the rack and the bench running.
const players = new Map(C.prototypes.map(p => [p.id, p]));
const subjects = [...new Set(C.modules.map(m => m.subject).concat(C.prototypes.map(p => p.subject)))]
  .filter(subject => C.prototypes.some(p => p.subject === subject));
const subjectName = s => s[0].toUpperCase() + s.slice(1);
function prototypeCard(p, owner) {
  const featured = p.id === owner?.prototypes[0];
  const href = owner && p.moduleFragment ? p.href + '#' + owner.id : p.href;
  const related = p.modules.filter(id => id !== owner?.id);
  const links = related.map(id => el('a', { href: '#' + id + '/prototypes', text: cat(id).name }));
  return el('article', { class: 'player' + (featured ? ' featured' : ''), 'data-player': p.id },
    el('a', { class: 'launch', href, target: '_blank', rel: 'noopener', 'aria-label': 'Open ' + p.title + ' in a new tab' },
      p.preview && el('img', { src: p.preview, loading: 'lazy', alt: '', width: 640, height: 400 }),
      el('span', { class: 'playerTitle' },
        featured && el('small', { text: 'Default' }),
        el('b', { text: p.title })),
      el('span', { class: 'arrow', 'aria-hidden': 'true', text: '↗' })),
    links.length > 0 && el('div', { class: 'related' },
      links.length > 3 ? el('details', {}, el('summary', { text: plural(links.length, 'module') }), links) : links));
}
function prototypeTab(m) {
  return [
    el('div', { class: 'playerBar' }, plural(m.prototypes.length, 'prototype'),
      el('a', { href: '#prototypes', text: 'Browse all prototypes →' })),
    m.prototypes.map(id => prototypeCard(players.get(id), m)),
  ];
}

let playerQuery = '', subject = 'all';
function renderLibrary() {
  const box = $('#library');
  const search = el('input', { type: 'search', placeholder: 'Search names, modules or versions', value: playerQuery,
    'aria-label': 'Search prototypes' });
  const results = el('div', { class: 'groups' });
  const tabs = el('div', { class: 'tabs' }, ['all', ...subjects].map(s =>
    el('button', { 'data-subject': s, text: subjectName(s) },
      el('span', { text: C.prototypes.filter(p => s === 'all' || p.subject === s).length }))));
  function filter() {
    const q = playerQuery.trim().toLowerCase();
    for (const t of tabs.children) {
      const current = t.dataset.subject === subject;
      t.classList.toggle('on', current);
      t.setAttribute('aria-pressed', String(current));
    }
    const sections = [];
    for (const s of subjects) {
      if (subject !== 'all' && subject !== s) continue;
      const list = C.prototypes.filter(p => p.subject === s &&
        [p.title, p.subject, p.id, ...p.modules.map(id => cat(id).name)].join(' ').toLowerCase().includes(q));
      if (list.length) sections.push(el('section', {},
        el('h2', {}, subjectName(s), el('span', { class: 'cnt', text: list.length })),
        el('div', { class: 'players' }, list.map(p => prototypeCard(p)))));
    }
    if (!sections.length) sections.push(el('p', { class: 'empty', text: 'No matching prototypes.' }));
    results.replaceChildren(...sections);
  }
  search.addEventListener('input', () => { playerQuery = search.value; filter(); });
  tabs.addEventListener('click', e => {
    const button = e.target.closest('button');
    if (button) { subject = button.dataset.subject; filter(); }
  });
  box.replaceChildren(el('div', { class: 'lhead' }, el('h1', { text: 'Prototypes' }),
    el('p', { class: 'lead', text: 'Open a study in a new tab, or choose a module below it to compare versions.' }),
    el('div', { class: 'lh' }, search, tabs)), results);
  filter();
}

// ---------------------------------------------------------------- fabrication history

function runTable(r, uploads, label) {
  const boardName = b => {
    const [id, ...parts] = b.module.split(' ');
    return [cat(id)?.name || id, ...parts].join(' ');
  };
  const manifest = u => {
    const owner = u.original ? C.runs.find(lot => lot.id === u.original) : r;
    return el('a', { href: `${owner.source}/submissions/${u.number}/manifest.json`, target: '_blank',
      rel: 'noopener', title: u.job, text: u.number + ' ↗' });
  };
  return el('table', { 'aria-label': label + ' for ' + r.id },
    el('thead', {}, el('tr', {}, ['Upload', 'Board', 'Rev', 'Qty', 'Marking on board'].map(text => el('th', { scope: 'col', text })))),
    uploads.map(u => el('tbody', {}, u.boards.map((b, i) => el('tr', {},
      i === 0 && el('th', { rowspan: u.boards.length, scope: 'rowgroup' },
        manifest(u),
        u.original && el('small', { class: 'original' }, 'Reused from ', el('a', { href: '#orders/' + u.original, text: u.original })),
        u.panels != null && el('small', { text: plural(u.panels, 'panel') })),
      el('th', { scope: 'row', text: boardName(b) }),
      el('td', { text: b.revision || '—' }), el('td', { text: u.each ?? '—' }),
      el('td', { text: b.printed || '—' }))))));
}

function runCard(r) {
  const modules = r.modules.map(cat);
  const position = m => ({ left: -1, right: 1 }[m.expands?.side] || 0);
  const fronts = modules.filter(m => m.stage !== 'idea').sort((a, b) => position(a) - position(b));
  return el('article', { class: 'run', 'data-run': r.id },
    el('header', {},
      el('div', { class: 'runMeta' }, el('a', { href: '#orders/' + r.id, text: r.id }),
        el('span', { text: r.supplier }), el('time', { datetime: r.sent, text: RACK.runDate(r) }),
        el('span', { class: 'badge' }, el('i', { class: 'dot' }), RACK.runStatus(r))),
      el('h2', {}, modules.map((m, i) => [i ? ' + ' : '', el('a', { href: '#' + m.id, text: m.name })]))),
    el('div', { class: 'shipment' },
      el('div', { class: 'lot' },
        fronts.length > 0 && el('div', { class: 'fronts', title: 'Current catalogue fronts' }, fronts.map(m =>
          el('a', { href: '#' + m.id, style: 'flex:' + RACK.panelWidth(m) },
            el('img', { alt: m.name, src: `panels/${m.id}${m.bare ? '-bare' : ''}.webp`, loading: 'lazy' })))),
        el('div', { class: 'amount' }, r.sets != null && el('strong', { text: plural(r.sets, 'set') }),
          plural(r.uploads.length, 'upload')),
        r.uploads.some(u => u.assemblyUnknown) && el('p', { text: 'Assembled quantity unknown' }),
        r.sets && RACK.partsLink(Object.fromEntries(r.modules.map(id => [id, r.sets])), 'Parts for this lot'),
        el('a', { href: r.source + '/events.md', target: '_blank', rel: 'noopener', text: 'Event log ↗' })),
      runTable(r, r.uploads, 'Uploads')),
    r.superseded?.length && el('details', { class: 'superseded' },
      el('summary', { text: plural(r.superseded.length, 'superseded upload') + ' · excluded from this order' }),
      runTable(r, r.superseded, 'Superseded uploads')));
}

function renderOrders(id) {
  const box = $('#orders');
  const search = el('input', { type: 'search', placeholder: 'Module, supplier, lot or marking', 'aria-label': 'Search orders' });
  const results = el('div', { class: 'runs' });
  const count = el('p', { class: 'lead', 'aria-live': 'polite' });
  function filter() {
    const q = search.value.trim().toLowerCase();
    const matches = C.runs.filter(r => [r.id, r.sent, r.status, r.supplier, ...r.modules, ...r.modules.map(m => cat(m).name),
      ...r.uploads.flatMap(u => [u.job, ...u.boards.flatMap(b => [b.module, b.revision, b.printed])])]
      .join(' ').toLowerCase().includes(q));
    const orders = matches.filter(r => r.ordered), other = matches.filter(r => !r.ordered);
    count.textContent = plural(orders.length, 'order') + ' · ' + plural(new Set(orders.flatMap(r => r.modules)).size, 'module');
    results.replaceChildren(...orders.map(runCard));
    if (!orders.length) results.append(el('p', { class: 'empty', text: q ? 'No matching order.' : 'No orders recorded.' }));
    if (other.length) results.append(el('h2', { text: 'Other submissions' }), ...other.map(runCard));
  }
  search.value = id || '';
  search.addEventListener('input', () => {
    const q = search.value.trim();
    history.replaceState(history.state, '', q ? '#orders/' + encodeURIComponent(q) : '#orders');
    filter();
  });
  box.replaceChildren(el('div', { class: 'lhead' },
    el('div', {}, el('h1', { text: 'Orders' }), count), el('div', { class: 'lh' }, search)), results);
  box.scrollTop = 0;
  filter();
}

function experiments(m) {
  const list = experimentsOf(m), now = benches[m.id]?.experiment;
  return [
    el('p', { class: 'lead', text: `${m.name} is live on the bench, between a source of test signals and a scope. `
      + 'Set up an experiment: it patches the cables, sets the controls and switches the power on. Then turn anything. Every jack and control works as in the rack.' }),
    list.length ? list.map(x => el('article', { class: `card xp${x.id === now ? ' now' : ''}`, 'data-x': x.id },
      el('div', { class: 'xh' }, el('h4', { text: x.title }),
        el('button', { class: `btn${x.id === now ? '' : ' pri'}`, text: x.id === now ? 'Set up again' : 'Set up', onclick: () => setUp(m, x) })),
      x.needs?.length ? el('p', { class: 'meta', text: `With ${x.needs.map(id => cat(id).name).join(' and ')} on the bench` }) : '',
      el('div', { class: 'md' }, md(x.text))))
      : el('p', { class: 'empty', text: 'No experiment is written for this module yet. Patch the Source into its inputs and its outputs into the Scope.' }),
    el('h4', { class: 'sub', text: 'Patch' }),
    RACK.patchList(),
  ];
}

function views(m) {
  return viewsOf(m).map(v => {
    const made = v.chart ? plot(v.chart(lab)) : v.draw(lab);
    mounted.push(made);
    return el('article', { class: 'card view', 'data-v': v.id }, el('h4', { text: v.title }), el('div', { class: 'md' }, md(v.text)), made.el,
      v.table && el('details', { class: 'values' }, el('summary', { text: 'Values' }),
        el('div', { class: 'tw' }, el('table', {}, el('thead', {}, el('tr', {}, v.table.head.map(h => el('th', { text: h })))),
          el('tbody', {}, v.table.rows.map(r => el('tr', {}, r.map(c => el('td', { text: c })))))))));
  });
}

const KINDS = [['jack', 'Jacks'], ['pot', 'Knobs'], ['fader', 'Faders'], ['encoder', 'Encoders'], ['switch', 'Switches'], ['button', 'Buttons'], ['display', 'Displays'], ['led', 'Lights']];
function panel(m) {
  const map = controlsOf(m), known = new Set(KINDS.map(k => k[0]));
  const groups = [...KINDS, ['other', 'Other holes']].map(([kind, name]) => [name, map.list.filter(c => kind === 'other' ? !known.has(c[0]) : c[0] === kind)]).filter(g => g[1].length);
  return [
    el('p', { class: 'lead', text: map.partial ? 'The jacks its engine drives. Point at a line to find the jack on the front.'
      : `Every hole of the front, ${map.list.length} of them, from the control map of the design. Point at a line to find it on the front.` }),
    groups.map(([name, list]) => [
      el('h4', { class: 'sub', text: `${name} · ${list.length}` }),
      el('table', { class: 'holes' }, el('tbody', {}, list.map(([, label, x, y, note]) => el('tr', {
        onpointerenter: () => spot(m.id, x / map.width, y / PH), onpointerleave: () => spot(),
      }, el('td', {}, el('b', { text: label })), el('td', { text: note }), el('td', { class: 'num', text: `${x.toFixed(1)}, ${y.toFixed(1)} mm` }))))),
    ]),
  ];
}

function document_(m) {
  const list = SHELF[m.id].docs, id = list.some(d => d[0] === at.sub) ? at.sub : list[0][0], box = el('div', { class: 'md doc' }, el('p', { class: 'empty', text: 'Loading…' }));
  const draw = d => box.replaceChildren(
    el('p', { class: 'from' }, 'From ', el('code', { text: d.source }), ` in ${d.repo}${d.branch === 'main' ? '' : `, branch ${d.branch}`}, ${d.state}, copied ${d.copied}. `,
      d.url && el('a', { href: d.url, target: '_blank', rel: 'noopener', text: 'Open on GitHub ↗' })),
    md(d.md));
  // One that was read before is there at once: Back needs the height of the page to return to its place.
  if (docs[id]) draw(docs[id]);
  else loadDoc(id).then(draw, err => box.replaceChildren(el('p', { class: 'empty', text: err.message })));
  return [
    list.length > 1 && el('div', { class: 'tabs' }, list.map(([d, name]) => el('a', { class: d === id ? 'on' : null, href: `#${m.id}/doc/${d}`, text: name }))),
    box,
  ];
}

function pictures(m) {
  return el('div', { class: 'gallery' }, SHELF[m.id].pictures.map(([src, w, h, caption]) =>
    el('figure', {}, el('img', { class: 'zoom', src, alt: caption, width: w, height: h, loading: 'lazy' }), el('figcaption', { text: caption }))));
}

function renderSide() {
  const m = cat(at.id), side = $('#side');
  if (!m) return;
  const tabs = tabsOf(m), tab = tabs.find(t => t.id === at.tab) || tabs[0];
  const top = side.scrollTop, same = side.dataset.at === `${m.id}/${tab.id}/${at.sub}`;
  mounted = [];
  spot();
  side.dataset.at = `${m.id}/${tab.id}/${at.sub}`;
  side.replaceChildren(
    el('header', { class: `mh st-${m.stage}` },
      el('div', { class: 'ih' }, el('h1', { text: m.name }), el('span', { class: 'badge' }, el('i', { class: 'dot' }), STAGE[m.stage])),
      el('p', { class: 'meta', text: `${size(m)} · ${collection(m.collection)}` }),
      el('p', { class: 'desc', text: m.desc })),
    el('nav', { class: 'tabs big' }, tabs.map(t => el('a', { class: t === tab ? 'on' : null, href: `#${m.id}${t === tabs[0] ? '' : '/' + t.id}`, text: t.name }))),
    el('section', { class: `tab t-${tab.id} st-${m.stage}` }, tab.draw(m)));
  // Drawn again for a cable or a knob, the side stays where it was read.
  side.scrollTop = same ? top : 0;
}

// ---------------------------------------------------------------- the list

/** A front at the scale of the wall, with what is known of it laid over it. */
function card(m) {
  const mm = RACK.panelWidth(m), marks = tabsOf(m).filter(t => t.mark).map(t => t.mark);
  if (RACK.ordered.has(m.id)) marks.unshift('ordered');
  const facts = `${STAGE[m.stage]} · ${m.mm ? `${m.mm} mm` : `${m.hp} HP`}`;
  return el('a', { class: `mc st-${m.stage}${mm < 25 ? ' nar' : ''}`, href: `#${m.id}`, 'data-id': m.id, style: `--mm:${mm}`, 'aria-label': `${m.name}, ${facts}. ${m.desc || ''}` },
    m.stage === 'idea' ? ideaFace(m) : el('img', { src: `panels/${m.id}.webp`, alt: '', loading: 'lazy' }),
    el('span', { class: 'mt' },
      el('b', { text: m.name }),
      el('span', { class: 'tm' }, el('i', { class: 'dot' }), facts),
      el('span', { class: 'md1', text: m.desc }),
      marks.length ? el('span', { class: 'has' }, marks.map(text => el('i', { text }))) : ''));
}
/** The overlay of a narrow front is wider than the front: near the right edge it moves left to stay on the page. */
function keepInside(e) {
  const front = e.target.closest('.mc');
  if (!front) return;
  const over = front.offsetLeft + front.querySelector('.mt').offsetWidth - front.parentNode.offsetLeft - front.parentNode.clientWidth;
  front.style.setProperty('--shift', `${-Math.max(0, over)}px`);
}
function renderList() {
  const box = $('#list'), q = query.trim().toLowerCase();
  const onShelf = (m, id) => id === 'ordered' ? RACK.ordered.has(m.id) : id === 'all' || m.collection === id;
  const match = m => onShelf(m, shelf) && (!q || `${m.name} ${m.desc || ''} ${STAGE[m.stage]} ${m.reverse || ''}`.toLowerCase().includes(q));
  const groups = C.collections.map(c => [c, C.modules.filter(m => m.collection === c.id && match(m))]).filter(g => g[1].length);
  const body = el('div', { class: 'groups' }, groups.length ? groups.map(([c, list]) => el('section', {},
    el('h2', {}, c.name, el('span', { class: 'cnt', text: list.length })), el('div', { class: 'cards' }, list.map(card))))
    : el('p', { class: 'empty', text: 'No module matches.' }));
  // Only the cards are drawn again while the search is typed in, so the field keeps the focus.
  if (box.firstChild) return box.lastChild.replaceWith(body);
  const search = el('input', { type: 'search', placeholder: 'Search all modules', value: query, 'aria-label': 'Search all modules' });
  search.addEventListener('input', () => { query = search.value; renderList(); });
  const shelves = [{ id: 'all', name: 'All' }, ...C.collections, { id: 'ordered', name: 'Ordered' }];
  const tabs = el('div', { class: 'tabs' }, shelves.map(c => el('button', { class: c.id === shelf ? 'on' : null, 'data-shelf': c.id, text: c.name },
    el('span', { text: C.modules.filter(m => onShelf(m, c.id)).length }))));
  tabs.addEventListener('click', e => {
    const b = e.target.closest('[data-shelf]');
    if (!b) return;
    shelf = b.dataset.shelf;
    for (const t of tabs.children) t.classList.toggle('on', t === b);
    renderList();
  });
  for (const type of ['pointerover', 'focusin']) box.addEventListener(type, keepInside);
  box.replaceChildren(el('div', { class: 'lhead' }, el('div', { class: 'lh' }, search, tabs)), body);
}

// ---------------------------------------------------------------- pages

function renderBar() {
  const m = cat(at.id), i = C.modules.indexOf(m), n = C.modules.length;
  $('#app').dataset.side = details ? 'open' : 'closed';           // a narrow window has the side under the stage, always
  const step = (d, text, title) => { const to = C.modules[(i + d + n) % n]; return el('a', { class: 'btn sq', href: `#${to.id}`, title: `${title}: ${to.name}`, text }); };
  $('#crumbs').replaceChildren(...(m ? [el('a', { class: 'btn', href: '#', text: '‹ All modules' }), el('span', { class: 'grp' }, step(-1, '‹', 'Previous'), step(1, '›', 'Next')),
    el('button', { class: `btn toDetails${details ? ' pri' : ''}`, 'aria-expanded': String(details), title: 'Show or hide the text beside the module', text: 'Details',
      onclick: () => { details = chosen = !details; renderBar(); $('.toDetails').focus(); } })] : []));
}
/** Whether a module stands as tall with the side open as without it. If not, the module goes first. */
function roomy(m) {
  if (narrow()) return false;     // the text is under the module there. Turned on its side, a tablet starts with the module
  const tall = side => { $('#app').dataset.side = side; return hasBench(m) ? bench.fits() : fitStill(); };
  return tall('open') >= tall('closed');
}

function showList(id, sub) {
  if (at.id) { bench.power(false); bench.open(); }
  at = { id: null, tab: 'about', sub: '' };
  const page = id === 'prototypes' ? 'library' : id === 'orders' ? 'orders' : 'list';
  $('#app').dataset.page = page;
  document.title = 'MODUL.ARCORE · ' + ({ library: 'Prototypes', orders: 'Orders', list: 'Modules' })[page];
  renderBar();
  if (page === 'orders') renderOrders(sub);
  else if (page === 'library') renderLibrary();
  else if (!$('#list').firstChild) renderList();      // it draws itself again when the search or the shelf changes
}
function showModule(m, tab, sub) {
  const arrives = at.id !== m.id;
  at = { id: m.id, tab: tab || 'about', sub: sub || '' };
  const app = $('#app');
  app.dataset.page = 'module';
  app.dataset.stage = hasBench(m) ? 'bench' : 'still';
  document.title = `${m.name} · MODUL.ARCORE`;
  if (arrives) {
    bench.power(false);
    if (hasBench(m)) { $('#still').replaceChildren(); bench.open(benchOf(m)); }
    else { bench.open(); renderStill(m); }
  }
  // An address with a tab asks for the side. Without one it opens when there is room, or as the button left it.
  if (arrives || tab) details = !!tab || (chosen ?? roomy(m));
  renderBar();
  renderBenchBar();
  renderSide();
}
/** On a narrow window the page scrolls as a whole. Each entry of the history keeps the place where it was left,
    because the browser goes back to it before the page it belongs to is drawn. */
function place() {
  clearTimeout(placing);
  history.replaceState({ y: scrollY }, '');
  if ($('#app').dataset.page === 'list') listAt = scrollY;
}
function route() {
  clearTimeout(placing);          // it was for the page that is left
  let address = '';
  try { address = decodeURIComponent(location.hash.slice(1)); } catch { /* not an address of this page: the list */ }
  const [id, tab, sub] = address.split('/'), m = cat(id), arrives = m && at.id !== m.id, y = history.state?.y;
  if (m) showModule(m, tab, sub); else showList(id, address.slice(id.length + 1));
  if (!narrow()) return;
  // Back and Forward return to where the page was read. Otherwise a module opens at its front, a tab at its text, and the list where it was left.
  if (y != null) window.scrollTo(0, y);
  else if (m && tab && (arrives || tab === 'prototypes')) $('#side').scrollIntoView();
  else if (arrives || !m) window.scrollTo(0, $('#app').dataset.page === 'list' ? listAt : 0);
}

function start() {
  benches = stored();
  // Another tab kept a bench: this one has it too, but for the bench that is open here.
  addEventListener('storage', e => { if (e.key === STORE) benches = { ...stored(), ...(benches[at.id] && { [at.id]: benches[at.id] }) }; });
  bench = RACK.bench({
    render() {
      if (!at.id) return;
      renderBenchBar();
      if (at.tab === 'bench') renderSide();
      for (const v of mounted) v.update?.();
    },
    save(rack) {
      // The bench says whose it is. One that was cleared has no name, and is nobody's.
      if (!cat(rack.name)) return;
      benches[rack.name] = { ...benches[rack.name], rack };
      keep(rack.name);
    },
    control() { for (const v of mounted) v.update?.(); },
  });
  // A picture opens large, and a link to a heading scrolls to it: the address belongs to the page.
  document.addEventListener('click', e => {
    if (e.target.closest('a[href^="#"]')) place();
    const big = $('#lightbox');
    if (e.target.closest('#lightbox')) return big.replaceChildren();
    const img = e.target.closest('img.zoom'), jump = e.target.closest('a[data-jump]');
    if (img) {
      e.preventDefault();
      big.replaceChildren(el('img', { src: img.src, alt: img.alt }), img.alt && el('p', { text: img.alt }));
    } else if (jump) {
      // A heading of the text the link is in. Without one the address is left to work when it names a module, and nothing happens when it does not.
      const head = jump.closest('.md')?.querySelector(`[data-anchor="${CSS.escape(jump.dataset.jump)}"]`);
      if (head) head.scrollIntoView({ behavior: 'smooth', block: 'start' });
      if (head || !cat(jump.dataset.jump)) e.preventDefault();
    }
  });
  addEventListener('keydown', e => { if (e.key === 'Escape') $('#lightbox').replaceChildren(); });
  addEventListener('hashchange', route);
  addEventListener('scroll', () => { clearTimeout(placing); placing = setTimeout(place, 200); }, { passive: true });
  new ResizeObserver(fitStill).observe($('#still'));
  route();
}

return {
  start, doc,
  /** What a module shows beyond its facts: { views: [...], experiments: [...] }. README.md describes both. */
  add(id, extra) { extras[id] = { ...extras[id], ...extra }; },
  // For the scripts of focus/: scope settings, an axis and a legend they share.
  lanes, percent, legend,
  /** A look inside, for checks and for the console. setUp() takes an experiment, one of the list or a variant of it. */
  get state() { const m = cat(at.id); return { lab, experiments: m ? experimentsOf(m) : [], setUp: x => setUp(m, x) }; },
};
})();
