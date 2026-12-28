/* MODUL.ARCORE rack: build a rack, patch it, play the functional modules.
   A classic script so the page opens from disk. Engines register with RACK.engine().
   index.html is the rack page: RACK.start(). Another page can hold one rack of its own, with no library and
   no saved racks: RACK.bench(), as modules.html does around a single module. */
window.RACK = (() => {
'use strict';

const C = window.RACK_CATALOGUE;
const HP = 5.08;            // mm per HP
const PH = 128.5;           // panel height, mm
const PAD = 4;              // mm: the margin under the last row
let TOP, PITCH;             // mm: the strip above each row for its label, and row to row. mountRack() sets both
const NS = 'http://www.w3.org/2000/svg';
const STORE = 'modul.arcore.rack.v1';
const COLORS = ['#f0c04a', '#ee7a3c', '#ea5a7c', '#52a9ff', '#a184ff', '#5fd0a0', '#ece8dc', '#ff9ecb'];
const BLANK = { id: 'blank', name: 'Blank', what: 'Finished fronts with nothing to prototype. They fill the gaps.' };
const STAGE = Object.fromEntries([...C.stages, BLANK].map(s => [s.id, s.name]));
const WIDTHS = [42, 60, 84, 104, 126, 168];

const $ = (q, root = document) => root.querySelector(q);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const clone = v => JSON.parse(JSON.stringify(v));
/** A narrow window scrolls as a whole. The style sheets have the same width. */
const narrow = () => matchMedia('(max-width:900px)').matches;

function make(ns, tag, attrs, kids) {
  const e = ns ? document.createElementNS(ns, tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'text') e.textContent = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat(9)) if (k != null && k !== false) e.append(k);
  return e;
}
const el = (tag, attrs, ...kids) => make(null, tag, attrs, kids);
const sv = (tag, attrs, ...kids) => make(NS, tag, attrs, kids);

// Physical orders are independent of how far the browser model has progressed.
const ordered = new Set((C.runs || []).filter(r => r.ordered).flatMap(r => r.modules));
const runDate = r => new Date(r.sent).toLocaleDateString('en-GB', { dateStyle: 'medium', timeZone: 'UTC' });
const runStatus = r => r.status.charAt(0).toUpperCase() + r.status.slice(1);
function orderInfo(m) {
  if (m.custom) return null;
  const runs = C.runs.filter(r => r.modules.includes(m.id));
  if (!runs.length) return 'No order recorded';
  return el('div', {}, !ordered.has(m.id) && 'No order recorded', runs.map(r =>
    el('div', {}, el('a', { href: `modules.html#orders/${r.id}`, title: r.id,
      text: [runStatus(r), runDate(r), r.sets != null && `${r.sets} ${r.sets === 1 ? 'set' : 'sets'}`].filter(Boolean).join(' · ') }))));
}

// ---------------------------------------------------------------- state

const catalogue = new Map(C.modules.map(m => [m.id, m]));
const engines = {};
let db, rack;
let sel = null;             // { us } for modules in the rack, { id } for one in the library, { fresh } for the new idea form
let view = 'build';
let fit = true, uPx = 2;    // the zoom: fitted to the window, or uPx pixels per mm
let tab = 'own', query = '';
let linked = new Map();     // u of an expander -> u of its module, from link()
const undo = [], redo = [];
const mods = new Map();     // u -> { el, api, view, audio, jacks, key }
let host = null;            // the page around a bench: { render(), save(rack), control(u, key, value) }. Null on the rack page.

function ideaAsModule(i) {
  return i && {
    id: i.id, name: i.name, hp: i.hp, note: i.note, collection: 'own', stage: 'idea', custom: true,
    desc: i.note || 'An idea of your own.',
    rack: `A name, a width and a note. It holds ${i.hp} HP while the design is open.`, next: 'Panel: draw the front.',
  };
}
const mod = id => catalogue.get(id) || ideaAsModule(rack.ideas.find(i => i.id === id));
const allModules = () => [...C.modules, ...rack.ideas.map(ideaAsModule)];
const item = u => rack.items.find(i => i.u === u);
const hpOf = i => mod(i.id).hp;
const endOf = i => i.x + hpOf(i);
const hpSum = its => its.reduce((n, i) => n + hpOf(i), 0);
/** The selection that is these modules of the rack: none of them is no selection. */
const selOf = us => us.length ? { us } : null;
/** The modules of the rack that are selected. */
const picked = () => (sel?.us || []).map(item).filter(Boolean);
/** What the inspector is about: those modules, the one of them when it is alone, and the id of the module it describes. */
function inspected() {
  const its = picked(), it = its.length === 1 ? its[0] : null;
  return { its, it, id: it?.id ?? sel?.id };
}
const colorOf = c => COLORS[c % COLORS.length];
const nextColor = () => rack.cables.length % COLORS.length;

/** A rack from storage, a file or a link, with every field in the shape the page relies on.
    It throws when there is no rack in it. Modules the catalogue does not know are left out. */
function tidy(r) {
  if (!r || !Array.isArray(r.items)) throw new Error('not a rack');
  const list = v => Array.isArray(v) ? v : [], text = v => typeof v === 'string' ? v : '';
  const whole = (v, lo, hi, or) => Number.isFinite(+v) ? clamp(Math.round(+v), lo, hi) : or;
  const ideas = list(r.ideas).filter(i => i && text(i.id) && !catalogue.has(i.id))
    .map(i => ({ id: i.id, name: text(i.name).slice(0, 28) || 'Idea', hp: whole(i.hp, 1, 60, 8), note: text(i.note).slice(0, 160) }));
  const known = id => catalogue.has(id) || ideas.some(i => i.id === id);
  const items = [];
  for (const i of r.items) {
    if (!i || !text(i.u) || !known(i.id) || items.some(o => o.u === i.u)) continue;
    items.push({ u: i.u, id: i.id, row: whole(i.row, 0, 7, 0), x: whole(i.x, 0, 999, 0), ...(i.flip ? { flip: true } : {}) });
  }
  const end = e => Array.isArray(e) && text(e[0]) && text(e[1]);
  const cables = list(r.cables).filter(c => c && end(c.a) && end(c.b)).map(c => ({ a: c.a.slice(0, 2), b: c.b.slice(0, 2), c: whole(c.c, 0, 99, 0) }));
  const ctl = Object.fromEntries(Object.entries(Object(r.ctl)).filter(([, v]) => v && typeof v === 'object'));
  // at: when it last changed, in ms. Two tabs on the same rack use it to tell which of them is ahead.
  return { name: text(r.name), rows: whole(r.rows, 1, 8, 3), hp: whole(r.hp, 1, 999, 84), items, ideas, cables, ctl, at: whole(r.at, 0, Number.MAX_SAFE_INTEGER, 0) };
}

function loadDb() {
  try {
    const d = JSON.parse(localStorage.getItem(STORE));
    tidy(d.racks[d.current]);
    return d;
  } catch { /* first visit, storage is off, or what was saved is not a rack */ }
  return { current: C.defaultRack.name, racks: { [C.defaultRack.name]: clone(C.defaultRack) } };
}

function rackCounts(items) {
  if (!items) {
    const saved = loadDb();
    items = tidy(saved.racks[saved.current]).items;
  }
  const counts = Object.create(null);
  for (const { id } of items) counts[id] = (counts[id] || 0) + 1;
  return counts;
}

function partsLink(counts, text = 'Parts') {
  const query = new URLSearchParams({ pick: new URLSearchParams(counts).toString() });
  return el('a', { class: 'btn link', href: 'parts.html?' + query, text });
}

let saveTimer = 0;
function save() {
  if (host) return host.save?.(rack);
  db.racks[db.current] = rack;
  try { localStorage.setItem(STORE, JSON.stringify(db)); } catch { /* private mode */ }
}
function saveSoon() { clearTimeout(saveTimer); saveTimer = setTimeout(() => { saveTimer = 0; save(); }, 300); }
/** Save now what waits to be saved. */
function saveNow() { if (saveTimer) { clearTimeout(saveTimer); saveTimer = 0; save(); } }
/** A front may hold a change back for a moment. It hands it in while its rack is still the one that is open. */
function handIn() { for (const rec of mods.values()) rec.view?.flush?.(); }

function freeName(base) {
  let name = base, n = 2;
  while (db.racks[name]) name = `${base} ${n++}`;
  return name;
}

const b64 = {
  to: s => btoa(String.fromCharCode(...new TextEncoder().encode(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''),
  from: s => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))),
};

/** The rack a share link carries, or null. The link is used once: it leaves the address bar. */
function readSharedRack() {
  const hit = /[#&]rack=([\w-]+)/.exec(location.hash);
  if (!hit) return null;
  history.replaceState(null, '', location.pathname + location.search);
  try { return tidy(JSON.parse(b64.from(hit[1]))); } catch { toast('This link does not hold a rack'); return null; }
}

// ---------------------------------------------------------------- rack geometry

const rackW = () => rack.hp * HP;
const rackH = () => rack.rows * PITCH + PAD;
const used = row => hpSum(rack.items.filter(i => row == null || i.row === row));
/** Where a module sits in the rack, in mm: its left edge and the top of its panel. */
const leftOf = i => i.x * HP, topOf = i => TOP + i.row * PITCH;
/** The modules whose panel a box of the rack touches, in mm. A point is a box of no size. */
const under = (x, y, w = 0, h = 0) => rack.items.filter(i => leftOf(i) <= x + w && x < endOf(i) * HP && topOf(i) <= y + h && y < topOf(i) + PH);

/** The modules that stay where they are when these move, row by row. */
function restOf(its) {
  const moving = new Set(its.map(i => i.u)), rows = Array.from({ length: rack.rows }, () => []);
  for (const i of rack.items) if (!moving.has(i.u)) rows[i.row]?.push(i);
  return rows;
}
/** How far these modules can go before one of them leaves the case: rows up and down, HP left and right. */
function reach(its) {
  const rows = its.map(i => i.row);
  return { up: -Math.min(...rows), down: rack.rows - 1 - Math.max(...rows), left: -Math.min(...its.map(i => i.x)), right: rack.hp - Math.max(...its.map(endOf)) };
}
/** Whether these modules all have room `rows` rows and `hp` HP from where they are, each as far from the others as now.
    One that is not in the rack yet is { id, row: 0, x: 0 }: for it, rows and hp are a place. */
function roomFor(its, rows, hp, rest = restOf(its), far = reach(its)) {
  if (rows < far.up || rows > far.down || hp < far.left || hp > far.right) return false;
  return its.every(it => rest[it.row + rows].every(i => endOf(it) + hp <= i.x || it.x + hp >= endOf(i)));
}
/** How far in HP they can go `rows` rows away, as close to `want` as there is room. null when there is none. */
function nearestRoom(its, rows, want) {
  const rest = restOf(its), far = reach(its);
  for (let d = 0; want - d >= far.left || want + d <= far.right; d++) {
    for (const hp of d ? [want - d, want + d] : [want]) if (roomFor(its, rows, hp, rest, far)) return hp;
  }
  return null;
}
/** The smallest gap that takes w, so wide gaps stay free for wide modules. */
function bestGap(w) {
  let best = null;
  for (let row = 0; row < rack.rows; row++) {
    const taken = rack.items.filter(i => i.row === row).map(i => [i.x, endOf(i)]).sort((a, b) => a[0] - b[0]);
    let x = 0;
    for (const [a, b] of [...taken, [rack.hp, rack.hp]]) {
      if (a - x >= w && (!best || a - x < best.size)) best = { row, x, size: a - x };
      x = Math.max(x, b);
    }
  }
  return best;
}

// ---------------------------------------------------------------- changes

function change(fn) {
  undo.push(JSON.stringify(rack));
  if (undo.length > 100) undo.shift();
  redo.length = 0;
  fn();
  rack.at = Date.now();
  settle();
}
/** After any change to the rack: drop what no longer holds, save, and bring the screen and the sound in line. */
function settle() {
  // Ask the engines, not the fronts on screen. A module whose engine did not load keeps its cables.
  const jackOf = ([u, j], dir) => {
    const m = mod(item(u).id), eng = engines[m.engine];
    return eng ? eng.jacks(m).some(k => k.id === j && k.dir === dir) : !!m.engine;
  };
  rack.cables = rack.cables.filter(c => item(c.a[0]) && item(c.b[0]) && jackOf(c.a, 'out') && jackOf(c.b, 'in'));
  // An input may name the colour of its cable, as a scope does for the trace it draws.
  for (const c of rack.cables) {
    const m = mod(item(c.b[0]).id), color = engines[m.engine]?.jacks(m).find(k => k.id === c.b[1])?.color;
    if (color != null) c.c = color;
  }
  for (const u of Object.keys(rack.ctl)) if (!item(u)) delete rack.ctl[u];
  if (sel?.us) sel = selOf(sel.us.filter(item));
  linked = link();
  letGo();
  save();
  render();
  if (audio.on) buildGraph();
}
/** Open another rack. Every front is made again: its knobs and its engine belong to the rack that was open. */
function openRack(next) {
  const opened = tidy(next);       // it throws here, before anything is touched
  handIn();
  // A page keeps each of its racks apart: what waited to be saved is saved now, as the rack it belongs to.
  if (host) saveNow();
  rack = opened;
  for (const rec of mods.values()) discard(rec);
  mods.clear();
  settle();
}
/** Open one of the saved racks. */
function switchTo(name) {
  db.current = name;
  undo.length = redo.length = 0;
  sel = null;
  openRack(db.racks[name]);
}
/** Keep a rack under a name that is free, and open it. */
function addRack(name, data) {
  const next = tidy(data);       // it throws here, before anything is touched
  name = freeName(name);
  db.racks[name] = { ...clone(next), name };
  switchTo(name);
}
/** Undo and redo move modules, cables and the case. Knob positions and the name of the rack are not steps:
    they stay as they are now, and a module that comes back finds the ones it left with. */
function restore(from, to) {
  if (!from.length) return;
  to.push(JSON.stringify(rack));
  const past = JSON.parse(from.pop());
  rack = tidy({ ...past, name: rack.name, ctl: { ...past.ctl, ...rack.ctl }, at: Date.now() });
  settle();
}

const newU = () => { let n = rack.items.length + 1; while (item('m' + n)) n++; return 'm' + n; };
const place = (id, where) => { const u = newU(); rack.items.push({ u, id, row: where.row, x: where.x }); return u; };
const noRoom = m => toast(`No room for ${m.name}: it needs ${m.hp} HP free in one row`);

function addModule(id, where) {
  const m = mod(id);
  where ||= bestGap(m.hp);
  if (!where) return noRoom(m);
  change(() => { sel = { us: [place(id, where)] }; });
}
function removeItems(us) { change(() => { rack.items = rack.items.filter(i => !us.includes(i.u)); }); }
/** Move modules together, when they are all still there and all have room. */
function moveItems(us, rows, hp) {
  const its = us.map(item);
  if ((rows || hp) && its.every(Boolean) && roomFor(its, rows, hp)) change(() => { for (const it of its) { it.row += rows; it.x += hp; } });
}

// ---------------------------------------------------------------- engines

/** Link every expander to a module: u of the expander -> u of its module. One expander of a kind per module.
    "touching" in the catalogue is a link that holds only directly beside the module, on the side it names.
    Any other link is a ribbon: it reaches the nearest module, the one beside it first, then its row, then the rack. */
function link() {
  const pairs = [], out = new Map(), taken = new Set();
  for (const x of rack.items) {
    const l = mod(x.id).expands;
    for (const p of l ? rack.items.filter(i => i.id === l.of) : []) {
      const gap = l.side === 'left' ? p.x - endOf(x) : x.x - endOf(p);     // 0 where it belongs
      const far = Math.abs(gap) + 1000 * Math.abs(p.row - x.row);
      if (!far || !l.touching) pairs.push([far, x, p]);
    }
  }
  for (const [, x, p] of pairs.sort((a, b) => a[0] - b[0])) {
    const slot = `${p.u} ${x.id}`;
    if (out.has(x.u) || taken.has(slot)) continue;
    out.set(x.u, p.u);
    taken.add(slot);
  }
  return out;
}
const parentOf = it => item(linked.get(it.u)) || null;
/** A module runs when its engine is there. An expander that must touch its module is a picture anywhere else. */
const live = it => { const m = mod(it.id); return !!engines[m.engine] && !(m.expands?.touching && !parentOf(it)); };

const panelWidth = m => engines[m.engine]?.width?.(m) ?? m.mm ?? m.hp * HP;

/** What an engine gets to work with. It looks the item up each time, because undo replaces the rack. */
function apiFor(u) {
  return {
    get mod() { return mod(item(u).id); },
    /** A control value of this module, saved with the rack. */
    get: (k, d) => rack.ctl[u]?.[k] ?? d,
    set(k, v) {
      (rack.ctl[u] ||= {})[k] = v;
      rack.at = Date.now();
      mods.get(u)?.audio?.set?.(k, v);
      host?.control?.(u, k, v);
      saveSoon();
    },
    /** The record { api, view, audio } of the module this one expands, and of its own expander of a kind. */
    parent: () => mods.get(linked.get(u)) || null,
    expander: id => mods.get(rack.items.find(i => i.id === id && linked.get(i.u) === u)?.u) || null,
    /** Widen the front by this many mm over the module on its right, and lay it on top. 0 takes that back. */
    span(mm) {
      const e = mods.get(u)?.el;
      e?.style.setProperty('--span', mm);
      e?.classList.toggle('over', mm > 0);
    },
    get view() { return mods.get(u)?.view; },
    /** The running sound of this module, or null when the power is off. */
    get audio() { return mods.get(u)?.audio || null; },
    /** Panel width in mm: the width jack positions and drawings refer to. */
    get width() { return panelWidth(mod(item(u).id)); },
    /** Screen pixels per millimetre at the current zoom. */
    get unit() { return uPx; },
    get ctx() { return audio.ctx; },
    get speaker() { return audio.speaker; },
  };
}

// ---------------------------------------------------------------- hardware drawing for engines

// The gradients and the knob cap that hw draws with. A page gets them once, when its rack is mounted.
const HW_DEFS = `
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<linearGradient id="hw-lever"><stop stop-color="#656862"/><stop offset=".36" stop-color="#eeeee4"/><stop offset="1" stop-color="#747871"/></linearGradient>
<radialGradient id="hw-knob" cx=".42" cy=".34" r=".66"><stop stop-color="#343938"/><stop offset=".6" stop-color="#191c1c"/><stop offset="1" stop-color="#0b0c0c"/></radialGradient>
<linearGradient id="hw-steel" x2="1" y2="1"><stop stop-color="#eeeee5"/><stop offset=".26" stop-color="#838881"/><stop offset=".56" stop-color="#e4e6df"/><stop offset=".80" stop-color="#767a71"/><stop offset="1" stop-color="#bebfb6"/></linearGradient>
<radialGradient id="hw-red" cx=".4" cy=".36" r=".7"><stop stop-color="#ff7a58"/><stop offset="1" stop-color="#a81f12"/></radialGradient>
<radialGradient id="hw-green" cx=".4" cy=".36" r=".7"><stop stop-color="#7dffb2"/><stop offset="1" stop-color="#17a45c"/></radialGradient>
<g id="hw-cap">
<circle r="5.9" fill="url(#hw-knob)" stroke="#60625d" stroke-width=".16"/>
<circle r="5.53" stroke="#555854" stroke-dasharray=".16 .805" stroke-width=".46" fill="none"/>
<circle r="5.05" fill="#1c1e1e" stroke="#474c45" stroke-width=".16"/>
<circle r="4.48" fill="#2b2e2f" stroke="#101210" stroke-width=".2"/>
<path d="M0 -5.57 V-2.96" stroke="#f8f6ea" stroke-width=".46" stroke-linecap="round"/>
</g>
</defs></svg>`;

const hw = {
  svg: (w, ...kids) => sv('svg', { viewBox: `0 0 ${w} ${PH}`, preserveAspectRatio: 'none' }, kids),
  screw: (x, y) => sv('g', { transform: `translate(${x} ${y})` },
    sv('circle', { r: 2.5, fill: 'url(#hw-steel)', stroke: '#8d938f', 'stroke-width': .1 }),
    sv('path', { d: 'M-1.25 0H1.25M0-1.25V1.25', stroke: '#3d4341', 'stroke-width': .66 })),
  hexagon: r => Array.from({ length: 6 }, (_, a) => `${(r * Math.cos((a + .5) * Math.PI / 3)).toFixed(3)},${(r * Math.sin((a + .5) * Math.PI / 3)).toFixed(3)}`).join(' '),
  jack(x, y, big) {
    return sv('g', { transform: `translate(${x} ${y})` },
      sv('polygon', { transform: `scale(${big ? 5 / 4.3 : 1})`, points: hw.hexagon(4.3), fill: 'url(#hw-steel)', stroke: '#686b67', 'stroke-width': .12 }),
      sv('circle', { r: 3.45, fill: '#dbdbd1', stroke: '#333631', 'stroke-width': .2 }),
      sv('circle', { r: 2.94, fill: '#535651', stroke: '#fefdf5', 'stroke-width': .15 }),
      sv('circle', { r: 2.38, fill: '#080909', stroke: '#1b1e19', 'stroke-width': .34 }),
      sv('path', { d: 'M-1.42 1.68 Q0 2.7 1.42 1.68', fill: 'none', stroke: '#474842', 'stroke-width': .13 }));
  },
  /** A pot. value runs 0 to 1 over 300 degrees. Drag up or down, scroll, double-click to reset. */
  knob({ x, y, r = 5, value = 0, reset = value, title, onchange }) {
    const cap = sv('g', {}, sv('use', { href: '#hw-cap' }));
    const g = sv('g', { transform: `translate(${x} ${y})`, style: 'cursor:ns-resize;touch-action:none' },
      sv('title', { text: title }), sv('circle', { r: r + 1, fill: 'transparent' }), cap);
    const set = (v, tell) => {
      value = clamp(v, 0, 1);
      cap.setAttribute('transform', `rotate(${-150 + 300 * value}) scale(${r / 6})`);
      if (tell) onchange?.(value);
    };
    g.addEventListener('pointerdown', e => {
      e.preventDefault(); e.stopPropagation();
      let last = e.clientY;
      follow(e, 0, ev => { set(value + (last - ev.clientY) / (ev.shiftKey ? 900 : 180), true); last = ev.clientY; });
    });
    g.addEventListener('wheel', e => { e.preventDefault(); set(value - Math.sign(e.deltaY) * (e.shiftKey ? .005 : .025), true); }, { passive: false });
    g.addEventListener('dblclick', e => { e.stopPropagation(); set(reset, true); });
    set(value);
    return { el: g, set };
  },
  /** An ON-OFF-(ON) toggle. state is 'on', 'off' or 'temp'. Press below the centre for the momentary side. */
  toggle({ x, y, state = 'on', title, onchange }) {
    const lever = sv('path', { fill: 'url(#hw-lever)' }), tip = sv('circle', { r: 1.4, fill: 'url(#hw-steel)', stroke: '#696f6a', 'stroke-width': .15 });
    const g = sv('g', { transform: `translate(${x} ${y})`, style: 'cursor:pointer;touch-action:none' },
      sv('title', { text: title }),
      sv('polygon', { transform: 'scale(.97)', points: hw.hexagon(4.3), fill: 'url(#hw-steel)', stroke: '#626763', 'stroke-width': .12 }),
      sv('circle', { r: 2.6, fill: '#82877d', stroke: '#343734', 'stroke-width': .25 }),
      sv('circle', { r: 2.15, fill: '#191b18', stroke: '#aaa99e', 'stroke-width': .15 }), lever, tip,
      sv('rect', { x: -4.6, y: -6.5, width: 9.2, height: 13, fill: 'transparent' }));
    const set = (s, tell) => {
      state = s;
      const t = s === 'on' ? -3.88 : s === 'temp' ? 3.88 : 0;
      lever.setAttribute('d', `M-1.14 0L-1.4 ${t} H1.4 L1.14 0Q0 ${t > 0 ? -1.9 : 1.9} -1.14 0`);
      tip.setAttribute('cy', t);
      if (tell) onchange?.(state);
    };
    g.addEventListener('pointerdown', e => {
      e.preventDefault(); e.stopPropagation();
      const box = g.getBoundingClientRect();
      if (e.clientY > box.top + box.height * .58 && state !== 'on') {
        g.setPointerCapture(e.pointerId);
        set('temp', true);
        const up = () => { set('off', true); g.removeEventListener('pointerup', up); g.removeEventListener('pointercancel', up); };
        g.addEventListener('pointerup', up); g.addEventListener('pointercancel', up);
      } else set(state === 'on' ? 'off' : 'on', true);
    });
    set(state);
    return { el: g, set };
  },
  /** A panel light. set('green' | 'red' | null, 0 to 1). */
  led(x, y) {
    const glow = sv('circle', { r: 2.75, fill: 'none' }), dome = sv('circle', { r: 1.25, fill: '#252826', stroke: '#f5ddd0', 'stroke-width': .09 });
    const g = sv('g', { transform: `translate(${x} ${y})`, style: 'pointer-events:none' }, glow, dome,
      sv('circle', { cx: -.36, cy: -.4, r: .26, fill: '#fff', 'fill-opacity': .5 }));
    let shown = 0;
    return {
      el: g,
      set(color, level = 1) {
        // Sixteen steps of brightness, and no write when nothing changes: this runs on every frame.
        const step = color ? Math.round(Math.min(1, level) * 16) / 16 : 0, state = step && color + step;
        if (state === shown) return;
        shown = state;
        dome.setAttribute('fill', step ? `url(#hw-${color})` : '#252826');
        dome.setAttribute('fill-opacity', step ? .35 + .65 * step : 1);
        glow.setAttribute('fill', step ? (color === 'red' ? '#ff5a3c' : '#4dff9a') : 'none');
        glow.setAttribute('fill-opacity', .28 * step);
      },
    };
  },
};

// ---------------------------------------------------------------- render: rack

let rackEl, cablesEl;
const rowEls = [];

/** A narrow window has no room for a whole bench. It gets the module the bench is named after, and the rest is a swipe away. */
const subject = () => host && narrow() ? item(rack.name) : undefined;
function fitScale() {
  const stage = $('#stage'), one = subject(), { paddingLeft, paddingTop } = getComputedStyle(rackEl.parentNode);     // the same on both sides
  const w = (stage.clientWidth - 2 * parseFloat(paddingLeft)) / (one ? hpOf(one) * HP : rackW());
  const h = narrow() && !one ? w : (stage.clientHeight - 2 * parseFloat(paddingTop)) / rackH();
  return clamp(Math.min(w, h), 1.1, 8);
}
/** Size the rack on screen. The style sheet does the rest from --u, the pixels per mm. */
function scale() {
  if (fit) uPx = fitScale();
  rackEl.style.setProperty('--u', uPx + 'px');
  rackEl.style.setProperty('--w', rackW());
  rackEl.style.setProperty('--h', rackH());
}
/** Tell every front that the zoom or its neighbours may have changed. */
function layoutViews() { for (const rec of mods.values()) rec.view?.layout?.(); }
/** What is in the middle of the stage, in mm. */
function middle() {
  const r = $('#stage').getBoundingClientRect();
  return rackPoint({ clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 });
}
/** Scroll the stage sideways until this module is in the middle. */
function show(u, behavior) {
  const it = item(u);
  $('#stage').scrollBy({ left: (leftOf(it) + hpOf(it) * HP / 2 - middle().x) * uPx, behavior });
}

/** The picture of a front. In the rack an engine may draw the moving parts itself, over a picture without them. */
const picture = (m, it, bare) => `panels/${m.id}${it?.flip ? '-rev' : bare && m.bare && engines[m.engine] ? '-bare' : ''}.webp`;
function faceOf(m, it, bare) {
  if (m.stage === 'idea') return el('div', { class: 'ideaface' }, el('b', { text: m.name }), el('i', { text: `Idea · ${m.hp} HP` }), el('span', { text: m.note || '' }));
  if (m.drawn) return el('div', { class: 'face' });       // no picture: its engine draws all of it
  return el('img', { class: 'face', src: picture(m, it, bare), alt: m.name, draggable: 'false' });
}

/** What a front is made from. It is made again when this changes. */
const keyOf = it => { const m = mod(it.id); return JSON.stringify([it.id, !!it.flip, m.name, m.hp, m.note]); };

function buildModule(it) {
  const m = mod(it.id), eng = engines[m.engine];
  const slot = m.hp * HP, mm = m.mm || slot, off = (slot - mm) / 2, width = panelWidth(m);
  const e = el('div', { class: `mod st-${m.stage}${m.hp <= 6 ? ' nar' : ''}`, 'data-u': it.u, title: `${m.name} · ${m.hp} HP` });
  for (const [k, v] of Object.entries({ hp: m.hp, mm, off })) e.style.setProperty('--' + k, v);
  const ov = el('div', { class: 'ov' });
  e.append(faceOf(m, it, true), ov, el('span', { class: 'tag', text: STAGE[m.stage] }),
    el('button', { class: 'rm', title: 'Remove from the rack', text: '×' }));
  const api = apiFor(it.u), rec = { el: e, api, view: eng?.mount?.(api) || null, audio: null, jacks: new Map(), key: keyOf(it) };
  if (rec.view?.el) ov.append(rec.view.el);
  for (const j of eng ? eng.jacks(m) : []) {
    const x = off + j.x * mm / width;
    rec.jacks.set(j.id, { ...j, x });
    const b = el('button', { class: 'jk', 'data-j': j.id, 'data-dir': j.dir, title: `${j.label} · ${j.dir === 'in' ? 'input' : 'output'}` });
    b.style.setProperty('--jx', x);
    b.style.setProperty('--jy', j.y);
    e.append(b);
  }
  return rec;
}
/** Take a front off the screen, with its engine. */
function discard(rec) {
  rec.view?.dispose?.();
  rec.audio?.dispose?.();
  rec.el.remove();
  audio.built = null;
}

function renderRack() {
  scale();
  while (rowEls.length > rack.rows) rowEls.pop().remove();
  for (let r = 0; r < rack.rows; r++) {
    if (!rowEls[r]) {
      rowEls[r] = el('div', { class: 'row', style: `--row:${r}` }, el('div', { class: 'rl' }, el('span', { text: `Row ${r + 1}` }), el('span')));
      rackEl.prepend(rowEls[r]);
    }
    const n = used(r);
    rowEls[r].firstChild.lastChild.textContent = `${n} / ${rack.hp} HP · ${rack.hp - n} free`;
  }
  // Fronts that left or changed go first: the ones that stay are laid out among their real neighbours.
  for (const [u, rec] of mods) {
    const it = item(u);
    if (!it || rec.key !== keyOf(it)) { discard(rec); mods.delete(u); }
  }
  for (const it of rack.items) {
    let rec = mods.get(it.u);
    if (!rec) { mods.set(it.u, rec = buildModule(it)); rackEl.append(rec.el); }
    rec.el.style.setProperty('--row', it.row);
    rec.el.style.setProperty('--x', it.x);
    rec.el.classList.toggle('still', !live(it));
  }
  showPicked();
  rackEl.append(cablesEl);
  renderCables();
  layoutViews();
}

// ---------------------------------------------------------------- render: cables

function jackPos([u, j]) {
  const it = item(u), k = mods.get(u)?.jacks.get(j);
  return it && k ? { x: leftOf(it) + k.x, y: topOf(it) + k.y } : null;
}
function cablePath(p, q) {
  const dx = q.x - p.x, low = Math.max(p.y, q.y) + 12 + .08 * Math.abs(dx) + .04 * Math.abs(q.y - p.y);
  return `M${p.x.toFixed(1)} ${p.y.toFixed(1)} C${(p.x + dx * .18).toFixed(1)} ${low.toFixed(1)} ${(q.x - dx * .18).toFixed(1)} ${low.toFixed(1)} ${q.x.toFixed(1)} ${q.y.toFixed(1)}`;
}
/** A cable between two points of the rack, in mm. With an index it is one of the rack's, and can be clicked. */
function drawCable(p, q, color, index) {
  const d = cablePath(p, q), plug = pt => [
    sv('circle', { cx: pt.x, cy: pt.y, r: 3.3, fill: color, stroke: '#000', 'stroke-opacity': .55, 'stroke-width': .7 }),
    sv('circle', { cx: pt.x, cy: pt.y, r: 1.2, fill: '#000', 'fill-opacity': .45 })];
  return sv('g', {},
    sv('path', { d, fill: 'none', stroke: '#000', 'stroke-opacity': .45, 'stroke-width': 3.6, 'stroke-linecap': 'round' }),
    sv('path', { d, class: index == null ? null : 'c', 'data-i': index, fill: 'none', stroke: color, 'stroke-width': 2.3, 'stroke-linecap': 'round' },
      index == null ? null : sv('title', { text: 'Double-click to remove this cable' })),
    plug(p), plug(q));
}
function renderCables() {
  cablesEl.setAttribute('viewBox', `0 0 ${rackW()} ${rackH()}`);
  cablesEl.replaceChildren();
  rack.cables.forEach((c, i) => {
    const p = jackPos(c.a), q = jackPos(c.b);
    if (p && q) cablesEl.append(drawCable(p, q, colorOf(c.c), i));
  });
}

// ---------------------------------------------------------------- render: header, library, inspector

function renderHeader() {
  if (host) return host.render?.();
  const total = rack.rows * rack.hp, n = used();
  $('#app').dataset.view = view;
  $('#rackbtn').textContent = `${rack.name} ▾`;
  $('#rowsl').textContent = `${rack.rows} row${rack.rows > 1 ? 's' : ''} ×`;
  $('#hpsel').replaceChildren(...[...new Set([...WIDTHS, rack.hp])].sort((a, b) => a - b)
    .map(w => el('option', { value: w, selected: w === rack.hp, text: `${w} HP` })));
  $('#meter').replaceChildren(el('b', { text: n }), ` / ${total} HP · `, el('b', { text: total - n }), ' free');
  for (const b of $('#views').children) b.classList.toggle('on', b.dataset.v === view);
  $('#undo').disabled = !undo.length;
  $('#redo').disabled = !redo.length;
  $('#zoomfit').classList.toggle('pri', fit);
  const p = $('#power');
  p.classList.toggle('on', audio.on);
  p.textContent = audio.on ? '⏻ Sound on' : '⏻ Power';
}

function tile(m) {
  const n = rack.items.filter(i => i.id === m.id).length, wide = w => `width:${(w * .8).toFixed(1)}px`;
  const pic = m.stage === 'idea'
    ? el('span', { class: `pic idea${m.hp >= 10 ? ' wide' : ''}`, style: wide(m.hp * HP) }, el('b', { text: m.name }))
    : el('span', { class: 'pic', style: wide(m.mm || m.hp * HP) }, faceOf(m));
  return el('div', { class: `tile st-${m.stage}${sel?.id === m.id ? ' sel' : ''}`, 'data-id': m.id, title: 'Drag into the rack, or click to inspect' },
    pic, el('span', { class: 'tn', text: m.name }),
    el('span', { class: 'tm' }, el('i', { class: 'dot' }), m.mm ? `${m.mm} mm` : `${m.hp} HP`),
    el('button', { class: `tb${n ? ' in' : ''}`, 'data-add': m.id, title: 'Add to the first gap that fits', text: n ? `In rack${n > 1 ? ' ×' + n : ''} +` : '+ Add' }));
}

function renderLibrary() {
  const all = allModules(), shelf = el('div');
  const search = el('input', { type: 'search', placeholder: 'Search all modules', value: query, 'aria-label': 'Search all modules' });
  /** Only the shelf is drawn again while the search is typed in, so the field keeps the focus. */
  const show = () => {
    const q = query.trim().toLowerCase();
    const shown = all.filter(m => q ? `${m.name} ${m.desc || ''} ${STAGE[m.stage]}`.toLowerCase().includes(q) : m.collection === tab);
    const tiles = shown.map(tile);
    if (!q && tab === 'own') {
      tiles.push(el('div', { class: 'tile', 'data-new': '1', title: 'Hold space for a module that does not exist yet' },
        el('span', { class: 'pic idea', style: `width:${8 * HP * .8}px` }, el('span', { class: 'plus', text: '+' })),
        el('span', { class: 'tn', text: 'New idea' }), el('span', { class: 'tm', text: 'name + HP' })));
    }
    shelf.replaceChildren(
      q ? '' : el('div', { class: 'tabs' }, C.collections.map(c => el('button', { class: c.id === tab ? 'on' : null, 'data-tab': c.id, text: c.name },
        el('span', { text: all.filter(m => m.collection === c.id).length })))),
      tiles.length ? el('div', { class: 'shelf' }, tiles) : el('p', { class: 'empty', text: 'No module matches.' }));
  };
  search.addEventListener('input', () => { query = search.value; show(); });
  show();
  return [
    el('div', { class: 'lh' }, el('h2', { text: 'Library' }), search), shelf,
    el('p', { class: 'note', text: 'Drag a module into the rack. In the rack, drag to move it, press Delete to remove it, and use the arrow keys to nudge it one HP. Shift-click, or drag a box from beside the modules, to select several and move them together.' }),
  ];
}

function jackName([u, j]) {
  const it = item(u);
  return it ? [el('b', { text: mod(it.id).name }), ' ', mods.get(u)?.jacks.get(j)?.label || j] : '?';
}
/** The cables of the rack, each with a button that removes it, then what the engines in the rack say about themselves. */
function patchList() {
  // Each engine in the rack may say one thing about itself.
  const hints = [...new Set(rack.items.map(i => engines[mod(i.id).engine]?.hint).filter(Boolean))];
  return [
    rack.cables.length
      ? el('ul', { class: 'pl' }, rack.cables.map((c, i) => el('li', {},
        el('i', { class: 'cb', style: `--c:${colorOf(c.c)}` }),
        el('span', {}, jackName(c.a), ' → ', jackName(c.b)),
        el('button', { class: 'x', title: 'Remove this cable', text: '×', onclick: () => change(() => rack.cables.splice(i, 1)) }))))
      : el('p', { class: 'empty', text: 'No cables yet.' }),
    hints.map(text => el('p', { class: 'note', text })),
  ];
}
function renderPatch() {
  return [
    el('h2', { text: 'Patch' }),
    el('p', { class: 'lead', text: 'Modules with live jacks run when the power is on. Drag from one jack to another to patch a cable. Pull a cable off an input, or double-click it, to remove it.' }),
    patchList(),
  ];
}
function renderStages() {
  const all = allModules();
  const names = list => list.length <= 8 ? list.map(m => m.name).join(', ')
    : C.collections.map(c => [list.filter(m => m.collection === c.id).length, c.name]).filter(([n]) => n).map(([n, name]) => `${n} ${name}`).join(', ');
  return [
    el('h2', { text: 'Stages' }),
    el('p', { class: 'lead', text: 'Every module climbs the same four steps. The colour above each module in the rack shows where it stands.' }),
    [...C.stages, BLANK].map(s => {
      const list = all.filter(m => m.stage === s.id);
      return el('div', { class: `stg st-${s.id}` }, el('i', { class: 'dot' }),
        el('div', {}, el('b', { text: s.name }), el('span', { class: 'cnt', text: list.length }), el('p', { text: s.what }),
          s !== BLANK && el('p', { class: 'who', text: names(list) })));
    }),
  ];
}
function renderPane() {
  $('#pane').replaceChildren(...[view === 'build' ? renderLibrary() : view === 'play' ? renderPatch() : renderStages()].flat(9));
}

function ladder(stage) {
  if (stage === 'blank') return el('p', { class: 'nolad', text: 'A finished front. There is no stage to climb.' });
  const at = C.stages.findIndex(s => s.id === stage);
  return el('ol', { class: 'lad' }, C.stages.map((s, i) => el('li', { class: i < at ? 'd' : i === at ? 'n' : null, text: s.name })));
}

function showPicked() {
  const us = sel?.us || [];
  for (const [u, rec] of mods) rec.el.classList.toggle('sel', us.includes(u));
  rackEl.classList.toggle('many', us.length > 1);
}
/** Change what is selected, and draw again only what shows it. */
function select(next) {
  if (JSON.stringify(next) === JSON.stringify(sel)) return;
  sel = next;
  showPicked();
  if (host) return host.render?.();
  for (const t of $('#pane').querySelectorAll('.tile[data-id]')) t.classList.toggle('sel', t.dataset.id === sel?.id);
  renderInspector();
}

function renderInspector() {
  const box = $('#insp'), open = box.querySelector('.form[data-id]');
  const { its, it, id } = inspected();
  // The fields of an idea stay in place while the focus moves from one to the next: drawn again, they would lose it.
  // In any other case a field that is open is left first, which applies it.
  const keep = open && open === staying && open.dataset.id === id ? open : null;
  if (!keep && box.contains(document.activeElement)) document.activeElement.blur();
  const m = id ? mod(id) : null;
  box.className = `card${m ? ' st-' + m.stage : ''}`;
  if (sel?.fresh) return box.replaceChildren(...ideaForm());
  if (its.length > 1) return box.replaceChildren(...groupCard(its));
  if (!m) return box.replaceChildren(el('p', { class: 'lead', style: 'margin:0', text: 'Click a module to inspect it.' }));
  const idea = m.custom && rack.ideas.find(i => i.id === m.id);
  const rows = [['In the rack', m.rack], ['Next step', m.next], ['Source', m.source && el('code', { text: m.source })],
    ['Hardware', m.hardware], ['Orders', orderInfo(m)], ['Goes with', m.goesWith]].filter(r => r[1]);
  if (it) {
    const link = m.expands, p = parentOf(it), of = link && catalogue.get(link.of).name;
    if (link) rows.push(['Linked to', p ? `${mod(p.id).name} in row ${p.row + 1}` : link.touching ? `Nothing: it works directly ${link.side} of a ${of}` : `Nothing: add a ${of}`]);
    rows.push(['Position', `Row ${it.row + 1}, HP ${it.x + 1} to ${it.x + m.hp}`]);
  }
  const kids = [
    el('div', { class: 'ih' }, el('h3', { text: m.name }), el('span', { class: 'badge' }, el('i', { class: 'dot' }), STAGE[m.stage])),
    el('p', { class: 'meta', text: `${m.mm ? `${m.mm} mm, about ${m.hp} HP` : `${m.hp} HP`} · ${C.collections.find(c => c.id === m.collection).name}` }),
    el('p', { class: 'desc', text: m.desc }),
    ladder(m.stage),
    el('dl', {}, rows.map(([k, v]) => [el('dt', { text: k }), el('dd', {}, v)])),
    idea ? keep || ideaFields(idea) : '',
    el('div', { class: 'acts' },
      it ? el('button', { class: 'btn', 'data-act': 'remove', text: 'Remove from rack' }) : el('button', { class: 'btn pri', 'data-act': 'add', text: 'Add to rack' }),
      it && m.reverse ? el('button', { class: 'btn', 'data-act': 'flip', text: it.flip ? `Flip to ${m.name}` : `Flip to ${m.reverse}` }) : null,
      it ? el('button', { class: 'btn', 'data-act': 'copy', text: 'Duplicate' }) : null,
      idea ? el('button', { class: 'btn', 'data-act': 'forget', text: 'Delete idea' }) : null,
      // The page of the module, for the ones of the catalogue: documents, pictures, curves and a bench.
      m.custom ? null : el('a', { class: 'btn link', href: `modules.html#${m.id}`, title: 'Its documents, its pictures and, with an engine, a bench to experiment on', text: 'Deep dive' }),
      !m.custom && m.stage !== 'blank' && partsLink({ [m.id]: 1 }),
      m.prototypes?.length ? el('a', { class: 'btn link', href: `modules.html#${m.id}/prototypes`, text: 'Prototypes' }) : null,
      (m.links || []).map(([label, href]) => el('a', { class: 'btn link', href, target: '_blank', rel: 'noopener', text: `${label} ↗` }))),
  ];
  if (!keep) return box.replaceChildren(...kids);
  for (const k of [...box.childNodes]) if (k !== keep) k.remove();
  keep.before(...kids.slice(0, kids.indexOf(keep)));
  keep.after(...kids.slice(kids.indexOf(keep) + 1));
}

/** What the inspector shows for several modules. */
function groupCard(its) {
  const inOrder = [...its].sort((a, b) => a.row - b.row || a.x - b.x), rows = [...new Set(inOrder.map(i => i.row + 1))];
  return [
    el('div', { class: 'ih' }, el('h3', { text: `${its.length} modules` })),
    el('p', { class: 'meta', text: `${hpSum(its)} HP · row${rows.length > 1 ? 's' : ''} ${rows.join(', ')}` }),
    el('p', { class: 'desc', text: inOrder.map(i => mod(i.id).name).join(', ') }),
    el('p', { class: 'lead', text: 'Drag one of them, or press the arrow keys, to move them together.' }),
    el('div', { class: 'acts' }, el('button', { class: 'btn', 'data-act': 'remove', text: 'Remove from rack' }),
      partsLink(rackCounts(its), 'Parts for selection')),
  ];
}

/** The three fields of an idea, and what they hold. */
function ideaInputs(idea = {}) {
  const name = el('input', { name: 'name', value: idea.name, placeholder: 'Working name', maxlength: 28 });
  const hp = el('input', { name: 'hp', type: 'number', min: 1, max: 60, value: idea.hp ?? 8 });
  const note = el('textarea', { name: 'note', text: idea.note || '', placeholder: 'What it does, in a few words', maxlength: 160 });
  return {
    form: el('div', { class: 'form' }, el('label', { text: 'Name' }), name, el('label', { text: 'Width, HP' }), hp, el('label', { text: 'Note' }), note),
    name, hp,
    read: () => ({ name: name.value.trim(), hp: clamp(Math.round(+hp.value) || idea.hp || 8, 1, 60), note: note.value.trim() }),
  };
}
let staying = null;         // the fields of an idea, while the focus moves from one of them to another
function ideaFields(idea) {
  const f = ideaInputs(idea);
  f.form.dataset.id = idea.id;
  // A field is applied when it is left.
  f.form.addEventListener('focusout', e => {
    const next = f.read(), was = idea.hp;
    next.name ||= idea.name;
    if (next.name === idea.name && next.hp === was && next.note === (idea.note || '')) return;
    // Every copy of the idea in the rack takes the new width at once.
    idea.hp = next.hp;
    const ok = rack.items.every(i => i.id !== idea.id || roomFor([i], 0, 0));
    idea.hp = was;
    if (!ok) { f.hp.value = was; return toast(`No room to make it ${next.hp} HP where it sits`); }
    staying = f.form.contains(e.relatedTarget) ? f.form : null;
    change(() => Object.assign(idea, next));
    staying = null;
  });
  return f.form;
}
function ideaForm() {
  const f = ideaInputs();
  const go = () => {
    const idea = { id: 'idea-' + Date.now().toString(36), ...f.read() };
    if (!idea.name) return f.name.focus();
    const where = bestGap(idea.hp);
    change(() => { rack.ideas.push(idea); sel = where ? { us: [place(idea.id, where)] } : { id: idea.id }; });
    if (!where) noRoom(idea);
  };
  return [el('h2', { text: 'New idea' }), el('p', { class: 'lead', text: 'A name and a width are enough to hold space in the rack. It stays with this rack and travels in its share link.' }),
    f.form,
    el('div', { class: 'acts' }, el('button', { class: 'btn pri', onclick: go, text: 'Add to rack' }),
      el('button', { class: 'btn', onclick: () => select(null), text: 'Cancel' }))];
}

function render() {
  renderRack();
  renderHeader();
  if (host) return;         // the page around a bench draws the rest
  renderPane();
  renderInspector();
}

let toastTimer = 0;
function toast(text) {
  const t = $('#toast');
  t.textContent = text;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2600);
}

// ---------------------------------------------------------------- drags

/** Follow the pointer from a press until it is released. Under `slop` pixels of travel it stays a click:
    neither move nor done is called, but click. done(false) says that the system took the pointer away: nothing was dropped. */
function follow(e, slop, move, done, click) {
  const stop = new AbortController();
  // Another finger is not this pointer.
  const on = (type, fn) => addEventListener(type, ev => { if (ev.pointerId === e.pointerId) fn(ev); }, { signal: stop.signal });
  let moved = false;
  on('pointermove', ev => {
    if (!moved && Math.hypot(ev.clientX - e.clientX, ev.clientY - e.clientY) < slop) return;
    moved = true;
    move(ev);
  });
  on('pointerup', () => { stop.abort(); if (moved) done?.(true); else click?.(); });
  on('pointercancel', () => { stop.abort(); if (moved) done?.(false); });
}
/** Where the pointer is in the rack, in mm. */
function rackPoint(ev) {
  const r = rackEl.getBoundingClientRect();
  return { x: (ev.clientX - r.left) / uPx, y: (ev.clientY - r.top) / uPx };
}

/** Drag modules from a press on a tile or on a module in the rack. `its` are the ones that move, the one under
    the pointer first: modules of the rack, which stay as far from each other as they are, or { id, row: 0, x: 0 }
    for one from the library. */
function trackDrag(e, its, grabMm, click) {
  const lead = its[0], fresh = !lead.u, far = reach(its);
  let ghosts = null, to = null, asked = '';
  follow(e, 5, ev => {
    const { x, y } = rackPoint(ev);
    if (!ghosts) {
      // A ghost of each where it is now, in one element: that is what moves.
      ghosts = el('div', { class: 'ghosts' }, its.map(it => el('div', { class: 'ghost', style: `--hp:${hpOf(it)};--row:${it.row};--x:${it.x}` }, faceOf(mod(it.id), it))));
      for (const it of its) mods.get(it.u)?.el.classList.add('dragging');
      rackEl.append(ghosts);
      document.body.style.cursor = 'grabbing';
    }
    // Where they would land is looked up again only when the pointer reaches another HP or another row.
    const over = x > -3 * HP && x < rackW() + 3 * HP && y > -PH / 4 && y < rackH() + PH / 4;
    const rows = clamp(Math.floor((y - TOP / 2) / PITCH) - lead.row, far.up, far.down);
    const want = clamp(Math.round((x - grabMm) / HP) - lead.x, far.left, far.right);
    const ask = over ? rows + ' ' + want : '';
    if (ask !== asked) {
      const hp = over ? nearestRoom(its, rows, want) : null;
      to = hp != null && Math.abs(hp - want) <= Math.max(6, hpOf(lead)) ? { rows, hp } : null;
      asked = ask;
    } else if (to) return;
    // With room they show where they would land. Without, they follow the pointer, over the whole page.
    ghosts.classList.toggle('float', !to);
    ghosts.style.transform = to ? `translate(calc(var(--u)*${to.hp * HP}),calc(var(--u)*${to.rows * PITCH}))`
      : `translate(${ev.clientX - (leftOf(lead) + grabMm) * uPx}px,${ev.clientY - (topOf(lead) + PH / 2) * uPx}px)`;
  }, dropped => {
    document.body.style.cursor = '';
    ghosts.remove();
    for (const it of its) mods.get(it.u)?.el.classList.remove('dragging');
    if (!dropped) return;
    if (!to) return fresh ? toast('Drop it on a free part of a row') : null;
    if (fresh) return addModule(lead.id, { row: to.rows, x: to.hp });
    moveItems(its.map(i => i.u), to.rows, to.hp);
  }, click);
}

/** Drag a box from a press beside the modules, and select the ones it touches. `kept` stay selected. */
function trackBox(e, kept) {
  const from = rackPoint(e), frame = el('div', { class: 'pick' });
  follow(e, 4, ev => {
    const to = rackPoint(ev), x = Math.min(from.x, to.x), y = Math.min(from.y, to.y), w = Math.abs(to.x - from.x), h = Math.abs(to.y - from.y);
    const r = rackEl.getBoundingClientRect();
    Object.assign(frame.style, { left: r.left + x * uPx + 'px', top: r.top + y * uPx + 'px', width: w * uPx + 'px', height: h * uPx + 'px' });
    if (!frame.parentNode) document.body.append(frame);
    select(selOf([...new Set([...kept, ...under(x, y, w, h).map(i => i.u)])]));
  }, () => frame.remove(), () => select(selOf(kept)));
}

const cableAt = (u, j) => rack.cables.findIndex(c => c.b[0] === u && c.b[1] === j);
/** The jack under a point. Cables lie on top of the jacks they are plugged into, so look through them. */
const jackAt = (x, y) => document.elementsFromPoint(x, y).find(e => e.classList.contains('jk')) || null;
const jackOfButton = b => [b.closest('.mod').dataset.u, b.dataset.j];
/** A finger is wider than a jack: the nearest one of this direction, up to 26 pixels away. */
function jackNear(x, y, dir) {
  let near = null, least = 26;
  for (const b of rackEl.querySelectorAll(`.mod:not(.still) .jk[data-dir="${dir}"]`)) {
    const r = b.getBoundingClientRect(), d = Math.hypot(r.left + r.width / 2 - x, r.top + r.height / 2 - y);
    if (d < least) { near = b; least = d; }
  }
  return near;
}
/** Plug a cable from an output into an input, in place of the one that is there. */
function plug(a, b, c) {
  const there = cableAt(...b);                    // one cable per input
  if (there >= 0) rack.cables.splice(there, 1);
  rack.cables.push({ a, b, c });
}
/** By touch a cable also goes from one tap to the next, so the bench can be swiped in between. The first jack is held until then.
    A second tap on it lets it go, and so does any change of the rack. */
function tapJack(btn) {
  const was = rackEl.querySelector('.jk.held');
  letGo();
  if (was === btn) return;
  if (was && was.dataset.dir !== btn.dataset.dir) {
    const [a, b] = (btn.dataset.dir === 'in' ? [was, btn] : [btn, was]).map(jackOfButton);
    return change(() => plug(a, b, nextColor()));
  }
  btn.classList.add('held');
}
function letGo() { rackEl.querySelector('.jk.held')?.classList.remove('held'); }

/** Drag a cable from a press on a jack. The rack changes once, when the cable is dropped. */
function trackCable(e, btn) {
  // Pulling on a patched input moves that end of its cable.
  const old = btn.dataset.dir === 'in' ? rack.cables[cableAt(...jackOfButton(btn))] : undefined;
  const end = old ? old.a : jackOfButton(btn), want = old || btn.dataset.dir === 'out' ? 'in' : 'out', color = old ? old.c : nextColor();
  const touch = e.pointerType === 'touch', stage = $('#stage'), EDGE = 44;
  let hot = null, loose = null, hidden = null, last = null, frame = 0;
  const light = jack => {
    if (jack === hot) return;
    hot?.classList.remove('hot');
    (hot = jack)?.classList.add('hot');
  };
  /** Draw the loose cable up to the pointer. Returns whether that is right on a jack it fits. */
  const draw = ev => {
    if (!loose) {
      letGo();
      // Hidden, not taken out: a finger that pressed on the cable itself goes on reporting to it.
      hidden = cablesEl.querySelector(`.c[data-i="${rack.cables.indexOf(old)}"]`)?.parentNode;
      if (hidden) hidden.style.display = 'none';
      cablesEl.append(loose = sv('g'));
    }
    const jack = jackAt(ev.clientX, ev.clientY), on = jack?.dataset.dir === want;
    light(on ? jack : touch ? jackNear(ev.clientX, ev.clientY, want) : null);
    loose.replaceChildren(drawCable(jackPos(end), rackPoint(ev), colorOf(color)));
    return on;
  };
  // A finger at the edge of the stage brings the rest of the rack in, for as long as it stays there and there is more.
  const pan = () => {
    frame = 0;
    const r = stage.getBoundingClientRect(), x = last.clientX, was = stage.scrollLeft;
    stage.scrollLeft += clamp(Math.min(0, x - r.left - EDGE) + Math.max(0, x - r.right + EDGE), -EDGE, EDGE) / 4;
    if (stage.scrollLeft === was) return;
    frame = requestAnimationFrame(pan);
    draw(last);
  };
  follow(e, touch ? 8 : 4, ev => {
    const on = draw(last = ev);
    if (!touch) return;
    // A finger that has found its jack stays on it, even at the edge.
    if (on) { cancelAnimationFrame(frame); frame = 0; } else frame ||= requestAnimationFrame(pan);
  }, dropped => {
    cancelAnimationFrame(frame);
    const to = dropped && hot && jackOfButton(hot);
    light(null);
    if (!dropped || (!to && !old)) {        // taken away by the system, or a new cable dropped on nothing
      loose.remove();
      if (hidden) hidden.style.display = '';
      return;
    }
    change(() => {
      rack.cables = rack.cables.filter(c => c !== old);
      if (to) plug(...(want === 'in' ? [end, to] : [to, end]), color);
    });
    if (!to && touch) toast('Cable unplugged');
  }, () => { if (touch) tapJack(btn); });
}

// ---------------------------------------------------------------- sound

const audio = { ctx: null, on: false, speaker: null, worklets: [], frame: 0, built: null, wired: [] };
let starting = null, wanted = false;     // a start in progress, and whether the sound is still wanted when it ends

/** Make the audio context, once. Nothing of it is kept when the browser refuses a part. */
async function makeContext() {
  const ctx = new AudioContext({ latencyHint: 'interactive' });
  try {
    // A data URL, because a page opened from disk may not load a worklet from a file or a blob.
    await ctx.audioWorklet.addModule('data:text/javascript;charset=utf-8,' + encodeURIComponent(audio.worklets.join('\n')));
  } catch (err) { ctx.close(); throw err; }
  // Signals in the rack are in volts. 5 V peak is full scale at the speakers, behind a limiter.
  const speaker = new GainNode(ctx, { gain: .2 });
  speaker.connect(new DynamicsCompressorNode(ctx, { threshold: -6, knee: 6, ratio: 14, attack: .003, release: .15 })).connect(ctx.destination);
  // A hidden tab gets no frames. The audio thread keeps the engines going then: clocks must not stop.
  const beat = new AudioWorkletNode(ctx, 'rack-beat', { numberOfInputs: 0, numberOfOutputs: 1 });
  beat.connect(new GainNode(ctx, { gain: 0 })).connect(ctx.destination);
  beat.port.onmessage = () => { if (document.hidden) tick(); };
  Object.assign(audio, { ctx, speaker });
}
/** Two presses in a row share one start. A start takes a moment: the sound comes on only if it is still wanted then. */
function powerOn() {
  wanted = true;
  return starting ||= (async () => {
    if (!audio.ctx) await makeContext();
    await audio.ctx.resume();
    if (view !== 'play' || !wanted) return audio.ctx.suspend();     // the view was left, or the power switched off, meanwhile
    audio.on = true;
    buildGraph();
    cancelAnimationFrame(audio.frame);
    const frame = () => { tick(); if (audio.on) audio.frame = requestAnimationFrame(frame); };
    frame();
    renderHeader();
  })().finally(() => { starting = null; });
}
/** Switch the sound on, and say so when the browser refuses. Resolves to whether it runs. */
const switchOn = () => powerOn().then(() => audio.on, err => { console.error(err); toast('The browser refused to start the sound'); return false; });
function powerOff() {
  wanted = false;
  audio.on = false;
  dropGraph();
  audio.ctx?.suspend();
  for (const rec of mods.values()) rec.view?.idle?.();
  renderHeader();
}
/** Let every engine move its lights and do its housekeeping. */
function tick() { if (audio.on) for (const rec of mods.values()) rec.audio?.tick?.(); }

function dropGraph() {
  for (const rec of mods.values()) { rec.audio?.dispose?.(); rec.audio = null; }
  audio.wired.length = 0;
  audio.built = null;
}
/** Bring the sound in line with the rack. The engines are made again only when a module or a link changed.
    A cable that moves, or a module that slides along its row, leaves them running: only the cables are patched again. */
function buildGraph() {
  const want = JSON.stringify(rack.items.map(i => [i.u, linked.get(i.u)]));
  if (want !== audio.built) {
    dropGraph();
    // Modules first, then the expanders that reach into them.
    for (const it of [...rack.items].sort((a, b) => !!mod(a.id).expands - !!mod(b.id).expands)) {
      if (live(it)) mods.get(it.u).audio = engines[mod(it.id).engine].audio?.(mods.get(it.u).api) || null;
    }
    audio.built = want;
  }
  for (const [out, inp] of audio.wired.splice(0)) out.disconnect(inp);
  for (const c of rack.cables) {
    const out = mods.get(c.a[0])?.audio?.out?.[c.a[1]], inp = mods.get(c.b[0])?.audio?.in?.[c.b[1]];
    if (!out || !inp) continue;
    out.connect(inp);
    audio.wired.push([out, inp]);
  }
  for (const [u, rec] of mods) {
    if (!rec.audio?.plugged) continue;
    for (const [j, k] of rec.jacks) if (k.dir === 'in') rec.audio.plugged(j, cableAt(u, j) >= 0);
  }
}

// ---------------------------------------------------------------- helpers for engines

const signal = {
  /** Options for a node that carries one signal, whatever is connected to it: a jack. */
  mono: { channelCount: 1, channelCountMode: 'explicit' },
  /** Stop a worklet node whose processor extends RackProcessor, and take it out of the graph. */
  release(node) { node.port.postMessage('stop'); node.disconnect(); },
  /** A voltage set from the page. Cables and audio parameters connect to .node. */
  source(ctx, volts = 0) {
    const node = new ConstantSourceNode(ctx, { offset: volts });
    node.start();
    return {
      node,
      glide(v, seconds = .02) { node.offset.setTargetAtTime(v, ctx.currentTime, seconds / 3); },
      dispose() { node.stop(); node.disconnect(); },
    };
  },
  /** Watch a signal from the page. read() returns its peak in volts over the last 20 ms or so; .level follows the peaks and decays. */
  meter(ctx, { size = 1024, decay = .86 } = {}) {
    const node = new AnalyserNode(ctx, { fftSize: size, ...signal.mono }), scope = new Float32Array(size);
    const m = {
      node, level: 0,
      read() {
        node.getFloatTimeDomainData(scope);
        let top = 0;
        for (let i = 0; i < size; i++) { const v = Math.abs(scope[i]); if (v > top) top = v; }
        m.level = Math.max(top, m.level * decay);
        return top;
      },
      dispose() { node.disconnect(); },
    };
    return m;
  },
  /** Read an input jack from the page. Cables connect to .node. .volts is what it carries, 50 times a second.
      rise and fall get the audio time of each edge: up through 1.5 V, down through 0.75 V. */
  probe(ctx, { rise, fall } = {}) {
    const node = new AudioWorkletNode(ctx, 'rack-probe', { numberOfInputs: 1, numberOfOutputs: 0, ...signal.mono });
    let volts = 0;
    node.port.onmessage = ({ data }) => {
      volts = data.v;
      if (data.rise != null) rise?.(data.rise);
      if (data.fall != null) fall?.(data.fall);
    };
    // Without the listener removed, the port keeps the node and everything its callbacks reach alive.
    return { node, get volts() { return volts; }, dispose() { node.port.onmessage = null; signal.release(node); } };
  },
};
audio.worklets.push(`
// The processors of the rack extend this one and return this.alive from process(): one that returns true runs on
// after its node is gone. RACK.signal.release(node) stops it. Any other message goes to message(data).
class RackProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.alive = true;
    this.port.onmessage = ({ data }) => { if (data === 'stop') this.alive = false; else this.message?.(data); };
  }
}
registerProcessor('rack-probe', class extends RackProcessor {
  constructor() {
    super();
    this.high = false; this.count = 0; this.sent = 0;
  }
  process(inputs) {
    const x = inputs[0][0];
    for (let i = 0; x && i < x.length; i++) {
      if (!this.high && x[i] > 1.5) { this.high = true; this.port.postMessage({ rise: currentTime + i / sampleRate, v: x[i] }); }
      else if (this.high && x[i] < .75) { this.high = false; this.port.postMessage({ fall: currentTime + i / sampleRate, v: x[i] }); }
    }
    const v = x ? x[x.length - 1] : 0;
    if ((this.count += 128) >= .02 * sampleRate && Math.abs(v - this.sent) > .001) { this.count = 0; this.sent = v; this.port.postMessage({ v }); }
    return this.alive;
  }
});
// About 23 times a second, for the engines of a tab that gets no frames.
registerProcessor('rack-beat', class extends AudioWorkletProcessor {
  constructor() { super(); this.blocks = 0; }
  process() { if (++this.blocks % 16 === 0) this.port.postMessage(0); return true; }
});`);

// Player pages copied from other branches live in rack/vendor as scripts, so they load from disk.
const vendor = {}, loading = {};
function need(name) {
  return loading[name] ||= new Promise((done, fail) => {
    if (vendor[name]) return done(vendor[name]);
    const s = el('script', { src: `vendor/${name}.js` });
    s.onload = () => vendor[name] ? done(vendor[name]) : fail(new Error(`vendor/${name}.js did not register "${name}"`));
    s.onerror = () => fail(new Error(`vendor/${name}.js is missing. Run rack/tools/vendor.py`));
    document.head.append(s);
  });
}
// Runs in a frame before its page does: the page gets its time and its storage from the engine that asked for them.
const BOOT = '<script>{const h=frameElement.host;if(h.now)performance.now=h.now;if(h.storage)Object.defineProperty(window,"localStorage",{value:h.storage})}</script>';
/** Show a vendored player page inside a module, in a frame the engine can reach into. css is added to the page.
    now() takes the place of the clock of the page, performance.now, and storage that of its localStorage,
    so that what the page saves goes into the rack. Returns { el, ready }, where ready resolves to its window. */
function embed(name, { css = '', now, storage } = {}) {
  const frame = el('iframe', { class: 'embed', title: name, scrolling: 'no', tabindex: '-1' });
  frame.host = { now, storage };
  const ready = need(name).then(html => new Promise(done => {
    frame.addEventListener('load', () => done(frame.contentWindow), { once: true });
    frame.srcdoc = html.replace('<head>', '<head>' + BOOT).replace('</head>', `<style>${css}</style></head>`);
  }));
  // A press inside the frame never reaches the rack. Select the module under it, as a press on a picture does.
  // The keys go to the page from then on, also when the press lands on a control that refuses the focus.
  ready.then(win => win.addEventListener('pointerdown', e => {
    const box = frame.getBoundingClientRect(), at = rackPoint({ clientX: box.left + e.clientX, clientY: box.top + e.clientY });
    const [hit] = under(at.x, at.y);
    if (hit) select({ us: [hit.u] });
    if (!win.document.hasFocus()) win.focus();
  }, true), err => { console.error(err); toast(err.message); });
  return { el: frame, ready };
}

// ---------------------------------------------------------------- rack menu

function openExample(engine) {
  const example = engine.example();
  addRack(example.name, example);
  setView('play');
}

function openMenu() {
  const menu = $('#rackmenu');
  const act = (text, fn, cls) => el('button', { class: cls, text, onclick: () => { menu.classList.remove('open'); fn(); } });
  const named = (ask, suggested, data) => { const name = prompt(ask, suggested)?.trim(); if (name) addRack(name, data); };
  $('#rackpop').replaceChildren(
    ...Object.keys(db.racks).map(n => n === db.current ? act('● ' + n, () => {}, 'cur') : act(n, () => switchTo(n))),
    el('hr'),
    ...Object.values(engines).filter(e => e.example).map(e => act('Try ' + e.exampleName, () => openExample(e))),
    act('New empty rack…', () => named('Name of the new rack', 'New rack', { rows: rack.rows, hp: rack.hp, items: [] })),
    act('Duplicate this rack…', () => named('Name of the copy', rack.name + ' copy', rack)),
    act('Rename…', () => {
      const name = prompt('Name of this rack', rack.name)?.trim();
      if (!name || name === rack.name) return;
      delete db.racks[db.current];
      rack.name = db.current = freeName(name);
      rack.at = Date.now();
      settle();
    }),
    act(`New copy of “${C.defaultRack.name}”`, () => addRack(C.defaultRack.name, C.defaultRack)),
    act('Delete this rack', () => {
      if (Object.keys(db.racks).length < 2) return toast('This is the only rack. Empty it or make a new one first.');
      if (!confirm(`Delete “${rack.name}”? This cannot be undone.`)) return;
      delete db.racks[db.current];
      switchTo(Object.keys(db.racks)[0]);
    }),
    el('hr'),
    act('Export as a file', () => {
      const a = el('a', { href: URL.createObjectURL(new Blob([JSON.stringify(rack, null, 1)], { type: 'application/json' })), download: rack.name.replace(/[^\w-]+/g, '-') + '.rack.json' });
      a.click();
      URL.revokeObjectURL(a.href);
    }),
    act('Import a file…', () => $('#importfile').click()));
  menu.classList.toggle('open');
}

async function share() {
  const url = location.href.split('#')[0] + '#rack=' + b64.to(JSON.stringify(rack));
  try { await navigator.clipboard.writeText(url); toast('Link copied. It holds the whole rack.'); }
  catch { prompt('Copy this link. It holds the whole rack.', url); }
}

// ---------------------------------------------------------------- events

function setView(v) {
  view = v;
  if (v !== 'play' && audio.on) powerOff();
  render();
}
/** Zoom to this many pixels per mm, or fit the window when none is given. */
function setZoom(px) {
  const was = middle();       // it stays there
  fit = !px;
  if (px) uPx = clamp(px, 1.1, 8);
  scale();
  const is = middle();
  $('#stage').scrollBy((was.x - is.x) * uPx, (was.y - is.y) * uPx);
  layoutViews();
  if (fit && subject()) show(rack.name);
  renderHeader();
}

/** What a rack answers to on any page: presses on its modules, jacks and cables, the keys, and the size of its window. */
function wireRack() {
  // A press that starts on the page keeps its moves over a player frame, which would swallow them.
  for (const type of ['pointerdown', 'pointerup', 'pointercancel']) addEventListener(type, e => rackEl.classList.toggle('held', e.type === 'pointerdown'), true);

  // On the rack and on the space around it. A press on a scroll bar of the stage does not come here.
  rackEl.parentNode.addEventListener('pointerdown', e => {
    if (e.button) return;
    const jk = view === 'play' && jackAt(e.clientX, e.clientY);
    if (jk) { e.preventDefault(); return trackCable(e, jk); }
    if (e.target.closest('.rm')) return;
    const m = e.target.closest('.mod'), u = m?.dataset.u, one = u ? { us: [u] } : null;
    if (view !== 'build') return select(one);
    // In Build, Shift or the command key adds to what is selected, and takes a module that is selected out of it.
    const more = e.shiftKey || e.metaKey || e.ctrlKey, was = sel?.us || [], held = was.includes(u);
    if (!m) return e.pointerType === 'touch' ? select(null) : trackBox(e, more ? was : []);     // a finger scrolls the rack
    if (more && held) return select(selOf(was.filter(v => v !== u)));
    if (!held) select(more ? { us: [...was, u] } : one);
    // A drag takes everything that is selected, the module under the pointer first. A plain click on one of several selects that one.
    const lead = item(u), its = [lead, ...picked().filter(i => i !== lead)];
    trackDrag(e, its, (e.clientX - m.getBoundingClientRect().left) / uPx, () => { if (!more) select(one); });
  });
  // A finger on a jack patches and does not scroll. The style of the jack says so too, but a cable that is plugged in lies over it.
  rackEl.parentNode.addEventListener('touchstart', e => {
    const t = e.changedTouches[0];
    if (view === 'play' && jackAt(t.clientX, t.clientY)) e.preventDefault();
  }, { passive: false });
  rackEl.addEventListener('click', e => { const b = e.target.closest('.rm'); if (b) removeItems([b.closest('.mod').dataset.u]); });
  rackEl.addEventListener('dblclick', e => {
    const c = e.target.closest('.c');
    if (c) change(() => rack.cables.splice(+c.dataset.i, 1));
  });
  rackEl.addEventListener('contextmenu', e => {
    const jk = jackAt(e.clientX, e.clientY);
    if (!jk) return;
    e.preventDefault();
    const [u, j] = jackOfButton(jk), hit = c => (c.a[0] === u && c.a[1] === j) || (c.b[0] === u && c.b[1] === j);
    if (rack.cables.some(hit)) change(() => { rack.cables = rack.cables.filter(c => !hit(c)); });
  });

  addEventListener('keydown', e => {
    if (e.target.closest('input,textarea,select')) return;
    const cmd = e.metaKey || e.ctrlKey;
    if (cmd && e.key.toLowerCase() === 'z') { e.preventDefault(); return e.shiftKey ? restore(redo, undo) : restore(undo, redo); }
    if (e.key === 'Escape') return select(null);
    if (view !== 'build') return;
    if (cmd && e.key.toLowerCase() === 'a') { e.preventDefault(); return select(selOf(rack.items.map(i => i.u))); }
    const its = picked();
    if (!its.length) return;
    if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); return removeItems(sel.us); }
    const step = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
    if (!step) return;
    e.preventDefault();
    // One HP sideways. To the next row, as close to straight up or down as there is room.
    const [rows, hp] = step, by = rows ? nearestRoom(its, rows, 0) : hp;
    if (by != null) moveItems(sel.us, rows, by);
  });
  new ResizeObserver(() => {
    if (!fit) return;
    scale();
    layoutViews();
    if (subject()) show(rack.name);
  }).observe($('#stage'));
}

/** The header, the library and the inspector of the rack page, and the racks another tab saves. */
function wirePage() {
  $('#pane').addEventListener('pointerdown', e => {
    const t = e.target.closest('.tile[data-id]');
    if (!t || e.button || e.target.closest('.tb')) return;
    e.preventDefault();
    trackDrag(e, [{ id: t.dataset.id, row: 0, x: 0 }], mod(t.dataset.id).hp * HP / 2);
  });
  $('#pane').addEventListener('click', e => {
    const add = e.target.closest('[data-add]'), t = e.target.closest('.tile'), tabBtn = e.target.closest('[data-tab]');
    if (add) return addModule(add.dataset.add);
    if (tabBtn) { tab = tabBtn.dataset.tab; return renderPane(); }
    if (!t) return;
    select(t.dataset.new ? { fresh: true } : { id: t.dataset.id });
    if (t.dataset.new) $('#insp input').focus();
  });
  $('#pane').addEventListener('dblclick', e => { const t = e.target.closest('.tile[data-id]'); if (t && !e.target.closest('.tb')) addModule(t.dataset.id); });

  $('#insp').addEventListener('click', e => {
    const act = e.target.closest('[data-act]')?.dataset.act, { it, id } = inspected();
    if (act === 'remove') return removeItems(sel.us);
    if (!act || !id) return;
    if (act === 'add' || act === 'copy') addModule(id);
    if (act === 'flip') change(() => { if (it.flip) delete it.flip; else it.flip = true; });
    if (act === 'forget' && confirm('Delete this idea and take it out of the rack?')) {
      change(() => { sel = null; rack.items = rack.items.filter(i => i.id !== id); rack.ideas = rack.ideas.filter(i => i.id !== id); });
    }
  });

  $('#views').addEventListener('click', e => { const v = e.target.dataset.v; if (v) setView(v); });
  $('#power').addEventListener('click', () => audio.on ? powerOff() : switchOn());
  $('#rackbtn').addEventListener('click', e => { e.stopPropagation(); openMenu(); });
  addEventListener('click', e => { if (!e.target.closest('#rackmenu')) $('#rackmenu').classList.remove('open'); });
  $('#rowsdown').addEventListener('click', () => {
    if (rack.rows < 2) return;
    if (rack.items.some(i => i.row === rack.rows - 1)) return toast(`Row ${rack.rows} is not empty`);
    change(() => rack.rows--);
  });
  $('#rowsup').addEventListener('click', () => { if (rack.rows < 8) change(() => rack.rows++); });
  $('#hpsel').addEventListener('change', e => {
    const w = +e.target.value, widest = Math.max(0, ...rack.items.map(endOf));
    if (widest > w) { toast(`Modules reach HP ${widest}. Move them first.`); return renderHeader(); }
    change(() => { rack.hp = w; });
  });
  $('#zoomout').addEventListener('click', () => setZoom(uPx / 1.25));
  $('#zoomin').addEventListener('click', () => setZoom(uPx * 1.25));
  $('#zoomfit').addEventListener('click', () => setZoom());
  $('#undo').addEventListener('click', () => restore(undo, redo));
  $('#redo').addEventListener('click', () => restore(redo, undo));
  $('#share').addEventListener('click', share);
  $('#importfile').addEventListener('change', async e => {
    const file = e.target.files[0];
    e.target.value = '';
    if (!file) return;
    let data;
    try { data = tidy(JSON.parse(await file.text())); } catch { return toast('That file does not hold a rack'); }
    addRack(data.name || file.name.replace(/\.rack\.json$|\.json$/, ''), data);
  });

  // Another tab saved. Take its racks. The rack that is open here follows the tab where it changed last.
  addEventListener('storage', e => {
    if (e.key !== STORE || !e.newValue) return;
    let theirs, newer;
    try { theirs = JSON.parse(e.newValue).racks; newer = theirs[db.current] && tidy(theirs[db.current]); } catch { return; }
    db.racks = { ...theirs, [db.current]: rack };
    if (!newer || newer.at <= rack.at) return;
    // A front whose controls moved over there is made again, to show them.
    for (const [u, rec] of mods) if (JSON.stringify(newer.ctl[u]) !== JSON.stringify(rack.ctl[u])) rec.key = null;
    rack = newer;
    settle();
  });
}

/** Take the #rack of the page, inside its #stage. top is the strip above each row, in mm. */
function mountRack(top = 12) {
  TOP = top;
  PITCH = PH + TOP;
  rackEl = $('#rack');
  document.body.insertAdjacentHTML('beforeend', HW_DEFS);
  for (const [k, v] of Object.entries({ hpmm: HP, ph: PH, top: TOP, pitch: PITCH })) rackEl.style.setProperty('--' + k, v);
  cablesEl = sv('svg', { class: 'cables', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
  wireRack();
  // The page goes away: what was changed a moment ago is saved first.
  addEventListener('pagehide', () => { handIn(); saveNow(); });
}

/** The rack page. */
function start() {
  mountRack();
  db = loadDb();
  wirePage();
  // A named example opens as a new rack, just like a shared link. Leave the user's other racks intact.
  const engine = engines[location.hash.slice(1)];
  if (engine?.example) {
    history.replaceState(null, '', location.pathname + location.search);
    return openExample(engine);
  }
  const shared = readSharedRack();
  if (!shared) return switchTo(db.current);
  addRack(shared.name || 'Shared rack', shared);
  toast(`Opened “${rack.name}” from the link`);
}

/** One rack inside another page, always in Play: the page has #rack in #stage under an element with data-view="play",
    and #toast. It draws what it shows around the rack in page.render(), keeps the rack in page.save(rack), and hears
    of every control a hand moves in page.control(u, key, value). A narrow window is fitted to the module that the rack
    is named after. */
function bench(page) {
  const empty = () => ({ rows: 1, hp: 1, items: [] });
  host = page;
  view = 'play';
  rack = tidy(empty());       // nothing on the bench until open()
  mountRack(4);               // a row without a label gives the room to its modules
  return {
    /** Put this rack on the bench, or clear the bench. Every front is made again, with its engine. */
    open(next = empty()) {
      undo.length = redo.length = 0;
      sel = null;
      openRack(next);
      if (subject()) show(rack.name);
    },
    /** Change the rack on the bench, as one step for undo. fn gets the rack. */
    change(fn) { change(() => fn(rack)); },
    /** Switch the sound on or off. Resolves to whether it runs: the page is told when the browser refuses. */
    power: async on => on ? switchOn() : (powerOff(), false),
    /** Zoom to this many pixels per mm, or fit the stage when none is given. */
    zoom: setZoom,
    /** The pixels per mm that would fit the stage as it is now. */
    fits: fitScale,
    /** Bring the module with this u to the middle of the stage. behavior is the one of scrollBy(). */
    show,
  };
}

return {
  start, bench, hw, el, sv, clamp, narrow, HP, PH, signal, embed, rackCounts, partsLink,
  // What the modules page shows the way the rack does.
  COLORS, STAGE, ladder, toast, patchList, panelWidth, ordered, runDate, runStatus, orderInfo,
  /** Called by rack/vendor/<name>.js with the source of a player page. */
  vendor(name, html) { vendor[name] = html; },
  /** Register what drives a module: { jacks(module), mount(api), audio(api), width(module), hint }. */
  engine(name, def) { engines[name] = def; },
  /** One more module for the catalogue, outside the library: the instruments of a bench. */
  module(def) { catalogue.set(def.id, def); },
  /** Source of an AudioWorklet module, loaded when the sound first starts. */
  worklet(code) { audio.worklets.push(code); },
  /** { ctx, speaker } for a page that plays one engine without a rack. Call it from a click. */
  async sound() {
    if (!audio.ctx) await makeContext();
    await audio.ctx.resume();
    return audio;
  },
  /** A look inside, for checks and for the console. */
  get state() { return { rack, view, sel, audio, mods, engines, fit, unit: uPx }; },
};
})();
