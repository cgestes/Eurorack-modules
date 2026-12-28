/* Offline by design. A single shared inventory covers the whole build, including repeated modules. */
(() => {
'use strict';
const { el } = RACK;
const { modules, parts, plan: baseline } = RACK_PARTS;
const catalogue = new Map(RACK_CATALOGUE.modules.map(m => [m.id, m]));
const groups = ['Doseur', 'Toil', 'Clocks', 'Modulation', 'NLC'];
const ids = Object.keys(modules);
const entries = Object.entries(parts);
const $ = q => document.querySelector(q);
const num = n => n.toLocaleString('en-GB');
const sum = list => list.reduce((a, b) => a + b, 0);
const amount = (n, name) => num(n) + ' ' + name + (n === 1 ? '' : 's');
const total = counts => sum(Object.values(counts));
const nameOf = id => catalogue.get(id)?.name || id;
const button = (text, onclick, cls = '', attrs = {}) => el('button', { type: 'button', text, onclick, class: 'btn ' + cls, ...attrs });
const link = (href, text) => el('a', { href, text, target: '_blank', rel: 'noopener' });
const face = id => el('img', { alt: '', src: 'panels/' + id + (catalogue.get(id).bare ? '-bare' : '') + '.webp' });
const store = 'modul.arcore.parts.v1';
const record = x => x && typeof x === 'object' && !Array.isArray(x);
const whole = (n, max) => Number.isInteger(n) && n >= 0 && n <= max;
const editable = p => p.scope !== 'Factory';
const standard = p => p.scope === 'Board' || p.scope === 'Build';
const undo = [];
let editing;
let plan = structuredClone(baseline), writable = true, saved = false, draft;
let view = 'build', sort = '', direction = 1, expanded = null, timer;
const views = { build: 'Build', buy: 'To buy', ordered: 'On order', stock: 'In stock', extras: 'Extras', factory: 'Factory' };

// Reject unknown keys instead of dropping a purchase made with a different catalogue.
function validate(p) {
  if (!record(p) || p.version !== 1 || !record(p.modules) || !record(p.parts) || Object.keys(p).length !== 3)
    throw Error('Choose a Rackapp parts plan (version 1).');
  for (const [id, n] of Object.entries(p.modules)) {
    if (!ids.includes(id) || !whole(n, 999) || !n) throw Error('Invalid module or quantity for ' + id);
  }
  for (const [key, r] of Object.entries(p.parts)) {
    if (!Object.hasOwn(parts, key) || !editable(parts[key]) || !record(r) ||
        Object.keys(r).some(k => !['ordered', 'stock', 'include', 'note'].includes(k)) ||
        ['stock', 'ordered'].some(k => k in r && !whole(r[k], 999999)) ||
        ('include' in r && typeof r.include !== 'boolean') ||
        ('note' in r && (typeof r.note !== 'string' || r.note.length > 240)))
      throw Error('Invalid component record for ' + key);
  }
  return p;
}

function warn(text) {
  $('#warning').textContent = text;
  $('#warning').hidden = !text;
}
function restore(raw) {
  if (!raw) {
    plan = structuredClone(baseline);
    saved = false;
    return;
  }
  const local = JSON.parse(raw);
  plan = validate(local.plan);
  saved = true;
  if (JSON.stringify(local.base) !== JSON.stringify(baseline) && JSON.stringify(plan) !== JSON.stringify(baseline))
    warn('The repository plan changed. Your browser copy is still open. Save a JSON backup before switching plans.');
}
try { restore(localStorage.getItem(store)); }
catch {
  writable = false;
  warn('The saved plan could not be read. Showing the repository plan. Save a JSON copy to keep new edits.');
}

function notify(text, canUndo = false) {
  const box = $('#message');
  clearTimeout(timer);
  box.replaceChildren(text);
  if (canUndo) box.append(button('Undo', revert));
  box.hidden = false;
  timer = setTimeout(() => { box.hidden = true; }, 3600);
}
function save() {
  if (writable) {
    try {
      localStorage.setItem(store, JSON.stringify({ plan, base: baseline }));
      saved = true;
    } catch { writable = false; warn('Browser storage is unavailable. Save a JSON copy before leaving.'); }
  }
  $('#saved').textContent = !writable ? 'Session only' : saved ? 'Saved locally' : 'Repository plan';
  $('#undo').disabled = !undo.length;
}
function change(edit, message, field) {
  const next = structuredClone(plan);
  edit(next);
  try { validate(next); } catch (e) { notify(e.message); render(); return; }
  if (JSON.stringify(next) === JSON.stringify(plan)) return;
  if (!field || field !== editing) undo.push(plan);
  editing = field;
  if (undo.length > 60) undo.shift();
  plan = next;
  $('#message').hidden = true;
  save();
  if (field) renderList(field.closest('.item'));
  else render();
  if (message) notify(message, true);
}
function revert() {
  if (!undo.length) return;
  $('#message').hidden = true;
  plan = undo.pop();
  save();
  render();
}
$('#undo').onclick = revert;
window.addEventListener('storage', e => {
  if (e.key !== store || !writable) return;
  try {
    restore(e.newValue);
    undo.length = 0;
    render();
    notify('Updated from another tab.');
  } catch { warn('Another tab saved an unreadable plan. Save a copy before editing.'); }
});

// Commit build quantities on blur. Stock and order fields also save while typing.
function quantity(label, n, max, commit) {
  let initial = n;
  const input = el('input', { type: 'number', min: 0, max, step: 1, inputmode: 'numeric', value: n,
    'aria-label': label, onfocus: () => { initial = input.valueAsNumber; input.select(); }, onkeydown: e => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        input.value = initial;
        input.dispatchEvent(new Event('input'));
        input.blur();
      }
      if (e.key === 'Enter') input.blur();
    } });
  input.onchange = () => {
    const value = input.valueAsNumber;
    if (!whole(value, max)) {
      input.value = n;
      if (input.closest('dialog')) input.focus();
      else notify('Enter a whole number from 0 to ' + num(max) + '.');
    } else if (value !== n) commit(value);
  };
  return input;
}
function adjust(id, n, commit) {
  const name = nameOf(id);
  return el('span', { class: 'step' },
    button('−', () => commit(n - 1), '', { class: 'less', disabled: !n, 'aria-label': 'Remove one ' + name }),
    quantity(name + ' quantity', n, 999, commit),
    button('+', () => commit(n + 1), '', { class: 'more', disabled: n === 999, 'aria-label': 'Add one ' + name }));
}
function assign(counts, id, n) {
  if (n) counts[id] = n;
  else delete counts[id];
}
function moduleList(counts, picking) {
  const nodes = [], q = picking ? $('#moduleSearch').value.toLowerCase().trim() : '';
  for (const group of groups) {
    const members = ids.filter(id => modules[id].group === group && (picking || counts[id]) &&
      (nameOf(id) + ' ' + group + ' ' + modules[id].desc).toLowerCase().includes(q));
    if (!members.length) continue;
    const section = el('section', {}, el('h3', { class: 'section-title' }, group,
      !picking && el('small', { text: amount(sum(members.map(id => counts[id])), 'module') })));
    for (const id of members) {
      const row = el('div', { class: 'build-row', 'data-module': id }, picking && face(id),
        picking ? el('span', { class: 'name' }, nameOf(id), el('small', { text: modules[id].desc }))
          : el('a', { href: 'modules.html#' + id, text: nameOf(id), title: modules[id].desc }));
      const commit = n => {
        if (!picking) return change(p => assign(p.modules, id, n));
        assign(draft, id, n);
        row.lastChild.replaceWith(adjust(id, n, commit));
        pickCount();
      };
      row.append(adjust(id, counts[id] || 0, commit));
      section.append(row);
    }
    nodes.push(section);
  }
  return nodes;
}
function renderBuild() {
  const selected = groups.flatMap(group => ids.filter(id => modules[id].group === group && plan.modules[id]));
  $('#count').textContent = amount(total(plan.modules), 'module');
  $('#fronts').replaceChildren(...(selected.length ? selected.map(id => {
    const img = face(id);
    img.title = nameOf(id) + ' × ' + plan.modules[id];
    img.style.flex = catalogue.get(id).hp || 8;
    return img;
  }) : [el('span', { text: 'Choose a module to start' })]));
  $('#selected').replaceChildren(...moduleList(plan.modules, false));
  $('#sources').replaceChildren(...selected.map(id => link(modules[id].url, nameOf(id) + ' · ' + modules[id].desc + ' ↗')));
}

// Pick from the catalogue, a live rack selection or a recorded fabrication run. Preview before applying.
function pickCount() {
  $('#pickCount').textContent = amount(total(draft), 'module');
  $('#add').disabled = !total(draft);
  $('#apply').disabled = !$('#missing').hidden && !total(draft);
}
function choices() {
  const nodes = moduleList(draft, true);
  $('#choices').replaceChildren(...(nodes.length ? nodes : [el('p', { text: 'No matching parts list.' })]));
  pickCount();
}
function pick(counts, title = 'Choose modules', additive = false) {
  const missing = Object.keys(counts).filter(id => !ids.includes(id));
  draft = Object.fromEntries(ids.filter(id => counts[id]).map(id => [id, counts[id]]));
  $('#moduleSearch').value = '';
  $('#pickTitle').textContent = title;
  $('#missing').hidden = !missing.length;
  $('#missing').textContent = 'No parts list for ' + missing.map(nameOf).join(', ') + '. These modules are excluded.';
  $('#add').hidden = !additive;
  choices();
  $('#picker').showModal();
  $('#choices').scrollTop = 0;
}
function apply(add) {
  const counts = { ...draft };
  if (add) {
    for (const [id, n] of Object.entries(plan.modules)) counts[id] = (counts[id] || 0) + n;
    if (Object.values(counts).some(n => n > 999)) return alert('The combined quantity exceeds 999 per module.');
  }
  $('#picker').close();
  resetFilters();
  change(p => { p.modules = counts; }, 'Build updated. Stock and open orders kept.');
  render();
}
function addSet(group) {
  for (const id of ids.filter(id => modules[id].group === group)) draft[id] = Math.min(999, (draft[id] || 0) + 1);
  $('#moduleSearch').value = '';
  choices();
}
$('#edit').onclick = () => pick(plan.modules);
$('#apply').onclick = () => apply(false);
$('#add').onclick = () => apply(true);
$('#cancel').onclick = () => $('#picker').close();
$('#moduleSearch').oninput = choices;
$('#mix').onclick = () => addSet('Doseur');
$('#toil').onclick = () => addSet('Toil');
$('#preset').onclick = () => { draft = { ...baseline.modules }; $('#moduleSearch').value = ''; choices(); };
$('#clear').onclick = () => { draft = {}; choices(); };
$('#fromRack').onclick = () => pick(RACK.rackCounts(), 'From rack', true);

// Amounts on order are still in transit. Receiving moves them to stock exactly once.
function lines() {
  return entries.map(([id, p]) => {
    const r = plan.parts[id] || {}, stock = r.stock || 0, ordered = r.ordered || 0;
    const use = Object.keys(p.per).filter(mid => plan.modules[mid]);
    const need = sum(use.map(mid => p.per[mid] * plan.modules[mid]));
    const include = r.include ?? standard(p);
    return { id, p, use, need, stock, ordered, include, note: r.note || '',
      buy: include ? Math.max(0, need - stock - ordered) : 0 };
  });
}
function setPart(id, patch, message, field) {
  change(next => {
    const r = { ...next.parts[id], ...patch };
    if (r.include === standard(parts[id])) delete r.include;
    for (const key of ['stock', 'ordered', 'note']) if (!r[key]) delete r[key];
    if (Object.keys(r).length) next.parts[id] = r;
    else delete next.parts[id];
  }, message, field);
}
function summary(all) {
  const active = all.filter(x => x.include);
  const needed = sum(active.map(x => x.need));
  const stock = sum(active.map(x => Math.min(x.need, x.stock)));
  const buy = sum(active.map(x => x.buy));
  const ordered = needed - stock - buy;
  const stat = (title, n, cls = '') => el('div', { class: 'stat ' + cls }, el('span', { text: title }), el('strong', { text: num(n) }));
  const bar = n => el('i', { style: 'width:' + (needed ? n / needed * 100 : 0) + '%' });
  $('#overview').replaceChildren(el('div', { class: 'stats', title: 'Quantities allocated to this build, excluding surplus and factory placements' },
    stat('Needed', needed), stat('In stock', stock, 'stock'), stat('On order', ordered, 'ordered'), stat('To buy', buy, 'buy')),
    el('div', { class: 'progress', hidden: !needed }, bar(stock), bar(ordered)));
}
function matches(x, tab) {
  switch (tab) {
    case 'build': return x.need && x.include;
    case 'buy': return x.buy > 0;
    case 'ordered': return x.ordered > 0;
    case 'stock': return x.stock > 0;
    case 'extras': return x.need && editable(x.p) && (!standard(x.p) || !x.include);
    case 'factory': return x.need && !editable(x.p);
  }
}
function filtered(all) {
  const q = $('#find').value.toLowerCase().trim().split(/\s+/), family = $('#family').value;
  const result = all.filter(x => {
    if (!matches(x, view) || (family && x.p.family !== family)) return false;
    const s = [x.id, x.p.name, x.p.spec, x.p.family, x.note, x.p.note,
      ...(x.use.length ? x.use : Object.keys(x.p.per)).map(nameOf)].join(' ').toLowerCase();
    return q.every(word => s.includes(word));
  });
  if (sort) result.sort((a, b) => direction * (sort === 'name' ? a.p.name.localeCompare(b.p.name, 'en', { numeric: true }) : a[sort] - b[sort]));
  return result;
}
function details(x) {
  const { p, id, use } = x;
  const content = el('div', {},
    el('b', { text: p.family + ' · ' + p.scope }),
    el('div', { class: 'usage' }, use.length ? use.map(mid => el('span', {},
      el('a', { href: 'modules.html#' + mid, text: nameOf(mid) }), ' ' + plan.modules[mid] + ' × ' + p.per[mid] + ' = ' + num(plan.modules[mid] * p.per[mid])))
      : 'Outside this build'),
    el('p', { text: p.note }), p.url && link(p.url, 'Part reference ↗'));
  if (!editable(p)) return el('div', { class: 'details' }, content, el('p', { text: 'Included in the assembly BOM. Verify the supplier’s final placements.' }));
  const input = el('input', { value: x.note, maxlength: 240, type: 'text', placeholder: 'Supplier, order date, pack size…' });
  input.oninput = () => setPart(id, { note: input.value }, null, input);
  input.onkeydown = e => { if (e.key === 'Enter') input.blur(); };
  return el('div', { class: 'details' }, content, el('div', {},
    el('label', {}, 'Purchase note', input),
    detailActions(x)));
}
function detailActions(x) {
  const box = el('div', { class: 'detail-actions' },
    button(x.include ? 'Exclude from build' : 'Include in build', () => setPart(x.id, { include: !x.include }, 'Inclusion updated.')));
  if (x.ordered) {
    const n = el('input', { type: 'number', min: 1, max: x.ordered, value: x.ordered, required: true,
      'aria-label': 'Quantity received', inputmode: 'numeric' });
    box.append(el('div', { class: 'line partial' }, n, button('Move to stock', () => {
      if (n.reportValidity()) receiveQuantity(x, n.valueAsNumber);
    })));
  }
  return box;
}
function order(x) {
  return button('Mark ordered', () => setPart(x.id, { ordered: x.ordered + x.buy },
    'Marked ' + num(x.buy) + ' × ' + x.p.name + ' on order.'), '', { title: 'Record all remaining units. No purchase will be sent.' });
}
function receive(x) {
  return button('Receive ' + num(x.ordered), () => receiveQuantity(x, x.ordered), 'receive');
}
function receiveQuantity(x, n) {
  setPart(x.id, { ordered: x.ordered - n, stock: x.stock + n }, 'Moved ' + num(n) + ' × ' + x.p.name + ' to stock.');
}
function action(x) {
  if (!x.include) return button('Include', () => setPart(x.id, { include: true }, 'Included in build.'));
  if (x.ordered && (view === 'ordered' || !x.buy)) return receive(x);
  if (x.buy) return order(x);
  return el('span', { class: 'ready', text: x.need ? 'In stock' : 'Unused' });
}
function item(x) {
  const { p, id } = x, factory = !editable(p);
  const input = key => {
    const field = quantity(p.name + ' ' + key, x[key], 999999);
    field.oninput = () => {
      if (field.validity.valid && field.value !== '') setPart(id, { [key]: field.valueAsNumber }, null, field);
    };
    field.onchange = () => {
      if (!field.validity.valid || field.value === '') {
        field.value = plan.parts[id]?.[key] || 0;
        notify('Enter a whole number from 0 to 999,999.');
      }
    };
    return field;
  };
  const name = el('button', { class: 'part', 'aria-expanded': expanded === id ? 'true' : 'false',
    onclick: () => { expanded = expanded === id ? null : id; renderList(); } },
    el('b', {}, p.name, el('em', { text: p.family + (x.note ? ' • note' : '') })), el('small', { text: p.spec }));
  const number = el('span', { class: 'num', text: num(x.need) });
  return el('article', { class: 'item', 'data-part': id },
    el('div', { class: 'grid' + (factory ? ' factory' : '') }, name,
      factory ? [number, el('span', { class: 'action' }, link(p.url, 'JLCPCB ↗'))] : [
        ['Needed', 'Stock', 'On order', 'To buy'].map(text => el('span', { class: 'mobile', text })),
        number, input('stock'), input('ordered'),
        el('strong', { class: 'balance' + (x.buy ? ' buy' : ''), text: x.include ? num(x.buy) : '—' }),
        el('span', { class: 'action' }, action(x))]),
    expanded === id && details(x));
}
function columns() {
  const head = (key, label) => button(label + (sort === key ? direction === 1 ? ' ↑' : ' ↓' : ''), () => {
    direction = sort === key ? -direction : key === 'name' ? 1 : -1;
    sort = key;
    renderList();
  }, '', { class: 'sort' });
  return el('div', { class: 'th grid' + (view === 'factory' ? ' factory' : '') }, head('name', 'Component'),
    head('need', 'Needed'), view === 'factory' ? el('span', { text: 'Reference' }) :
      [head('stock', 'Stock'), head('ordered', 'On order'), head('buy', 'To buy'), el('span', { text: 'Action' })]);
}
function resetFilters() {
  view = 'build';
  sort = '';
  $('#find').value = '';
  $('#family').value = '';
  expanded = null;
}
function renderList(keep) {
  const all = lines();
  summary(all);
  const choices = Object.keys(views).map(k =>
    button('', () => { resetFilters(); view = k; renderList(); showTop(); },
      '', { class: 'tab', 'aria-pressed': String(view === k), 'data-view': k }));
  choices.forEach(b => {
    const k = b.dataset.view;
    b.append(views[k], el('small', { text: all.filter(x => matches(x, k)).length }));
  });
  $('#views').replaceChildren(...choices);
  const family = $('#family'), pick = family.value;
  const families = [...new Set(all.filter(x => matches(x, view)).map(x => x.p.family))].sort();
  if (pick && !families.includes(pick)) families.push(pick);
  family.replaceChildren(el('option', { value: '', text: 'All families' }),
    ...families.map(f => el('option', { value: f, text: f, selected: f === pick })));
  family.hidden = view === 'factory';
  const visible = filtered(all);
  const info = {
    build: num(sum(all.filter(x => x.p.scope === 'Board' && x.include).map(x => x.need))) + ' board parts · ' +
      num(sum(all.filter(x => x.p.scope === 'Build' && x.include).map(x => x.need))) + ' build supplies',
    buy: num(sum(visible.map(x => x.buy))) + ' units left to buy',
    ordered: 'All open orders, including items outside this build',
    stock: 'All stock, including surplus and unused parts',
    extras: 'Optional parts, fittings and excluded lines',
    factory: num(sum(visible.map(x => x.need))) + ' planned placements · excluded from shopping'
  };
  $('#results').textContent = amount(visible.length, 'line') + ' · ' + info[view];
  $('#csv').disabled = !visible.length;
  $('#csv').title = 'Download the visible lines and quantities';
  $('#batch').hidden = view !== 'buy' || visible.length < 2;
  $('#batch').textContent = 'Mark ' + visible.length + ' lines ordered';
  const noRows = $('#find').value || pick ? 'No parts match these filters.' :
    ({ buy: 'Nothing left to buy for the included lines.', stock: 'No stock recorded.', ordered: 'No open orders recorded.',
      factory: 'No factory placements for this selection.', extras: 'No extras for this selection.' })[view] || 'No included parts. Choose modules or include lines from Extras.';
  // Keep the focused input in the DOM even if this keystroke just satisfied the filter.
  if (keep instanceof HTMLElement) {
    const x = all.find(line => line.id === keep.dataset.part);
    const balance = keep.querySelector('.balance');
    balance.textContent = x.include ? num(x.buy) : '—';
    balance.classList.toggle('buy', !!x.buy);
    keep.querySelector('.action').replaceChildren(action(x));
    keep.querySelector('.detail-actions')?.replaceWith(detailActions(x));
    keep.classList.toggle('outside', !visible.includes(x));
    return;
  }
  $('#list').replaceChildren(...(visible.length ? [columns(), ...visible.map(item)] :
    [el('div', { class: 'empty' }, noRows, button('Back to build', () => { resetFilters(); renderList(); }))]));
}
function render() {
  $('#saved').textContent = !writable ? 'Session only' : saved ? 'Saved locally' : 'Repository plan';
  $('#undo').disabled = !undo.length;
  renderBuild();
  renderList();
}
$('#list').addEventListener('focusout', e => {
  editing = null;
  const row = e.target.closest('.outside');
  if (row && !row.contains(e.relatedTarget)) {
    row.remove();
    if (!$('#list .item')) renderList();
  }
});
function showTop() {
  // Return to the first result when switching tabs or filtering deep in a long list.
  const top = $('#overview').getBoundingClientRect().bottom;
  if (top < 0) window.scrollBy(0, top);
}
$('#find').oninput = $('#family').onchange = () => { renderList(); showTop(); };
$('#batch').onclick = () => {
  const rows = filtered(lines()).filter(x => x.buy);
  if (view !== 'buy' || !rows.length) return;
  const count = amount(sum(rows.map(x => x.buy)), 'unit') + ' across ' + amount(rows.length, 'line');
  if (!confirm('Record ' + count + ' as ordered? This updates your tracker only.')) return;
  change(next => {
    for (const x of rows) (next.parts[x.id] ??= {}).ordered = x.ordered + x.buy;
  }, 'Recorded ' + count + '.');
};
new ResizeObserver(([entry]) => document.documentElement.style.setProperty('--pin', entry.target.offsetHeight + 'px')).observe($('.filters'));

// A CSV is the visible slice. A JSON plan always preserves purchases outside that slice too.
function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = el('a', { href: url, download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
$('#csv').onclick = () => {
  const rows = [['ID', 'Family', 'Part', 'Specification', 'Scope', 'Needed', 'Stock', 'On order', 'To buy', 'Allocation', 'Purchase note', 'Fit note', 'URL']];
  for (const x of filtered(lines())) rows.push([x.id, x.p.family, x.p.name, x.p.spec,
    editable(x.p) && !x.include ? 'Excluded' : x.p.scope, x.need, editable(x.p) ? x.stock : '', editable(x.p) ? x.ordered : '',
    x.include ? x.buy : '', x.use.map(mid => nameOf(mid) + ' × ' + plan.modules[mid] * x.p.per[mid]).join(' / '), x.note, x.p.note, x.p.url]);
  const quote = v => '"' + String(v).replace(/^\s*[=+@-]/, a => "'" + a).replaceAll('"', '""') + '"';
  download('parts-' + view + '.csv', '\uFEFF' + rows.map(row => row.map(quote).join(',')).join('\r\n') + '\r\n', 'text/csv;charset=utf-8');
};
$('#files').onclick = () => {
  $('#feedback').textContent = '';
  $('#storage').textContent = writable ? 'Changes save automatically in this browser. Export a copy for safekeeping.' :
    'This session cannot save to browser storage. Save a JSON copy before leaving.';
  $('#backup').showModal();
};
$('#download').onclick = () => download('parts-plan.json', JSON.stringify(plan, null, 2) + '\n', 'application/json');
$('#close').onclick = () => $('#backup').close();
$('#load').onclick = () => $('#upload').click();
function replace(next) {
  $('#backup').close();
  resetFilters();
  change(p => { p.modules = next.modules; p.parts = next.parts; }, 'Plan loaded.');
  if (writable) warn('');
  render();
}
$('#reset').onclick = () => {
  if (confirm('Replace module counts, stock, orders and notes with the repository plan?')) replace(baseline);
};
$('#upload').onchange = async e => {
  const file = e.target.files[0];
  e.target.value = '';
  if (!file) return;
  try {
    if (file.size > 2000000) throw Error('Plan is too large.');
    const next = validate(JSON.parse(await file.text()));
    if (confirm('Load ' + amount(total(next.modules), 'module') + ' and replace your current quantities, stock, orders and notes?')) replace(next);
  } catch (err) { $('#feedback').textContent = 'Could not load plan. ' + err.message; }
};

render();
const request = new URLSearchParams(location.search);
if (request.has('pick')) {
  const counts = {};
  for (const [id, n] of new URLSearchParams(request.get('pick')))
    if (/^[a-z0-9-]+$/.test(id) && whole(+n, 999) && +n) counts[id] = +n;
  pick(counts, 'From selection', true);
  try { history.replaceState(null, '', location.pathname); } catch { /* local file */ }
}
})();
