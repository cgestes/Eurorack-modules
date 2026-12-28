#!/usr/bin/env node
// Exercise the offline workflow without touching real browser storage or purchasing anything.
const { PAGE, STORE, run, ok } = require('./harness.cjs');
const fs = require('node:fs/promises');

run(async ({ page, context, shot, watch }) => {
  await context.setOffline(true);
  page.setDefaultTimeout(5000);
  const open = async sel => { await page.click(sel); await page.waitForSelector('#picker[open]'); };
  const tab = view => page.click('#views [data-view="' + view + '"]');
  const row = id => page.locator('[data-part="' + id + '"]');
  const input = (id, index) => row(id).locator('.grid input').nth(index);
  const n = async (id, selector = '.balance') => +(await row(id).locator(selector).textContent()).replaceAll(',', '');
  const clickAction = id => row(id).locator('.action button').click();
  const stats = () => page.locator('.stat strong').allTextContents().then(values => values.join('/'));
  const load = async obj => page.setInputFiles('#upload', {
    name: 'parts-plan.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(obj)) });
  const file = async sel => {
    const [download] = await Promise.all([page.waitForEvent('download'), page.click(sel)]);
    return fs.readFile(await download.path(), 'utf8');
  };
  await page.goto(PAGE);
  await page.click('header a[href="parts.html"]');
  await page.waitForSelector('#overview .stat');
  ok('Parts opens offline from the rack', await page.isVisible('#edit'));
  await open('#edit');
  await page.click('#apply');
  ok('applying an unchanged selection keeps the repository plan', await page.isDisabled('#undo') &&
    await page.textContent('#saved') === 'Repository plan');
  ok('From rack skips invalid and duplicate items just like the rack', await page.evaluate(key => {
    const raw = localStorage.getItem(key), db = JSON.parse(raw);
    const before = RACK.rackCounts(), items = db.racks[db.current].items;
    items.push(items[0], null);
    try {
      localStorage.setItem(key, JSON.stringify(db));
      return JSON.stringify(before) === JSON.stringify(RACK.rackCounts());
    } finally { localStorage.setItem(key, raw); }
  }, STORE));
  await open('#fromRack');
  ok('rack lists unsupported modules for review', await page.isVisible('#missing') && (await page.innerText('#missing')).includes('Rastouille X'));
  await page.click('#cancel');

  // Use a known fixture, independent of the current committed purchase quantities.
  const modules = Object.fromEntries(['doseur','doseur-cv','doseur-send','clonk','gargler','rat','wavefolder','wavefreaker'].map(id => [id, 5]));
  await page.click('#files');
  await load({ version: 1, modules, parts: {} });
  await page.waitForSelector('#backup', { state: 'hidden' });
  ok('December batch includes 3,730 board parts and 65 build supplies', await stats() === '3,795/0/0/3,795' &&
    (await page.innerText('#results')).includes('3,730 board parts') && await page.locator('.item').count() === 127);
  ok('the mixer dual-gang and shared jack totals agree', await n('mixA10K') === 95 && await n('PJ301M12') === 295);
  const buildCount = page.locator('#selected [data-module=doseur] input');
  await buildCount.fill('9');
  await page.click('#selected [data-module=doseur] .more');
  ok('first plus click after typing increments the new quantity', await buildCount.inputValue() === '10');
  await page.click('#undo');
  await page.click('#undo');
  await buildCount.fill('0');
  await page.click('#selected [data-module=doseur-send] .more');
  ok('zeroing a row keeps the click on the next module', await buildCount.count() === 0 &&
    await page.inputValue('#selected [data-module=doseur-send] input') === '6');
  await page.click('#undo');
  await page.click('#undo');
  await page.getByRole('button', { name: 'Stock', exact: true }).click();
  await input('PJ301M12', 0).fill('256');
  await input('PJ301M12', 0).press('Tab');
  ok('editing a sorted row keeps Tab inside the row', await input('PJ301M12', 1).evaluate(e => document.activeElement === e));
  await input('PJ301M12', 1).blur();
  ok('stock is sorted again on leaving the row', await page.locator('.item').first().getAttribute('data-part') === 'PJ301M12');
  await page.click('#undo');
  await tab('factory');
  ok('factory placements are read-only and excluded', await page.locator('.item').count() === 49 &&
    (await page.innerText('#results')).includes('4,845') && await page.locator('#list input').count() === 0 && await stats() === '3,795/0/0/3,795');
  await tab('extras');
  ok('extras start outside totals', await page.locator('.item').count() === 13);
  await clickAction('knob');
  ok('include knobs', await n('knob') === 310 && await stats() === '4,105/0/0/4,105');
  await page.click('#undo');
  await tab('buy');
  await page.selectOption('#family', 'Jacks');
  await page.click('#batch');
  ok('bulk orders affect only visible shortages', await stats() === '3,795/0/300/3,495');
  await page.click('#undo');
  await tab('build');
  await shot('parts');
  await row('mixA10K').locator('.part').click();
  ok('breakdown shows 90 Send controls and five headphones', (await row('mixA10K').innerText()).includes('5 × 18 = 90'));
  await input('mixA10K', 0).fill('5');
  await input('mixA10K', 0).press('Tab');
  ok('ordinary Tab reaches the order field', await input('mixA10K', 1).evaluate(e => document.activeElement === e));
  await input('mixA10K', 1).fill('22');
  await row('mixA10K').getByLabel('Purchase note').fill('=test, batch "one"');
  ok('partial quantities recalculate immediately', await n('mixA10K') === 68 && await stats() === '3,795/5/22/3,768');
  await page.reload();
  await tab('ordered');
  ok('restores quantities across reload', await page.locator('.item').count() === 1 && await n('mixA10K') === 68);
  await row('mixA10K').locator('.part').click();
  await page.getByLabel('Quantity received').fill('7');
  await row('mixA10K').getByLabel('Purchase note').fill('=test, batch "one" · seven received');
  ok('editing a note preserves a pending partial receipt', await page.getByLabel('Quantity received').inputValue() === '7');
  await page.getByText('Move to stock').click();
  ok('partial receipt moves units once', await stats() === '3,795/12/15/3,768');
  await clickAction('mixA10K');
  ok('receiving the rest clears the open order', await stats() === '3,795/27/0/3,768' && await page.locator('.item').count() === 0);
  await tab('buy');
  await page.fill('#find', 'batch');
  ok('search includes purchase notes', await page.locator('.item').count() === 1);
  const csv = await file('#csv');
  ok('CSV respects filters, quotes and spreadsheet formula safety', csv.trim().split('\n').length === 2 &&
    csv.includes("'=test, batch ") && csv.includes('""one""') && csv.includes('"68"'));
  await clickAction('mixA10K');
  ok('mark ordered fills only the shortage', await stats() === '3,795/27/68/3,700');
  await page.click('#files');
  const plan = JSON.parse(await file('#download'));
  ok('plan includes all module counts and purchases', plan.parts.mixA10K.ordered === 68 && plan.modules.rat === 5);
  await load({ version: 1, modules, parts: { mixA10K: { stock: -1 } } });
  await page.waitForSelector('#feedback:not(:empty)');
  ok('invalid imports leave the plan intact', (await page.innerText('#feedback')).includes('Invalid component') && await stats() === '3,795/27/68/3,700');
  await page.click('#close');

  await open('#edit');
  ok('editing an existing build cannot accidentally double it', !(await page.isVisible('#add')));
  await page.click('#clear');
  await page.click('#mix');
  await page.fill('#choices [data-module=doseur-send] input', '3');
  await page.click('#choices [data-module=doseur-send] .less');
  ok('picker applies a typed count and a single minus click', await page.textContent('#pickCount') === '4 modules');
  await page.click('#apply');
  ok('repeat Send and CV share their parts', await n('mixA10K', '.num') === 37 && await n('PJ301M12') === 38 && await n('mixA10K') === 0);
  await open('#edit');
  await page.click('#clear');
  await page.fill('#moduleSearch', 'rat');
  await page.click('#choices [data-module=rat] .more');
  await page.click('#apply');
  ok('one RAT gets four 22 nF and six 10 kΩ', await n('Ceramic0.022uF') === 4 && await n('R10K') === 6);
  await tab('ordered');
  ok('removing a module preserves outstanding orders', await n('mixA10K', '.num') === 0 && await input('mixA10K', 1).inputValue() === '68');
  await page.click('#files');
  await load(plan);
  await page.waitForSelector('#backup', { state: 'hidden' });
  ok('JSON round trip', await stats() === '3,795/27/68/3,700');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.emulateMedia({ colorScheme: 'dark' });
  await row('mixA10K').locator('.part').click();
  await shot('parts-phone');
  const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  ok('parts fit a phone', await fits());
  await open('#edit');
  ok('module picker fits a phone', await page.evaluate(() => { const d = document.querySelector('#picker'); return d.scrollWidth <= d.clientWidth; }));
  await page.click('#cancel');
  await page.click('a[href="modules.html#orders"]');
  await open('[data-run="F2026-0001"] a[href^="parts.html?"]');
  ok('lot opens the 15-module subset for review', (await page.textContent('#pickCount')) === '15 modules');
  await page.click('#apply');
  ok('lot excludes factory and Toil purchases', (await page.textContent('#results')).includes('595 board parts') && await n('PJ301M12') === 160);
  await page.goto(PAGE.replace('index.html', 'modules.html#rat'));
  await open('#side a[href^="parts.html?"]');
  await page.click('#add');
  ok('module links can augment a build', await n('PJ301M12') === 164);
  await page.setViewportSize({ width: 1500, height: 940 });
  await page.goto(PAGE);
  await page.click('.mod[data-u=m1]');
  await page.click('.mod[data-u=m2]', { modifiers: ['Shift'] });
  await open('#insp a[href^="parts.html?"]');
  ok('inspector passes the two selected modules', (await page.textContent('#pickCount')) === '2 modules');
  await page.click('#apply');
  ok('the clock pair aggregates 25 jacks', await n('PJ301M12') === 25);

  const store = 'modul.arcore.parts.v1';
  await page.waitForFunction(() => document.querySelector('#saved').textContent !== 'Saving…');
  const other = watch(await context.newPage());
  await other.goto(page.url());
  await input('PJ301M12', 0).fill('16');
  await other.waitForFunction(() => document.querySelector('[data-part=PJ301M12] input').value === '16', null, { timeout: 3000 });
  ok('other tabs follow saved stock changes', await other.isDisabled('#undo'));
  // Hold back notifications in one tab so an edit predictably races a newer saved plan.
  await other.addInitScript(() => window.addEventListener('storage', e => e.stopImmediatePropagation()));
  await other.goto(page.url());
  await input('PJ301M12', 0).fill('18');
  await page.waitForFunction(() => document.querySelector('#saved').textContent === 'Saved locally');
  await other.locator('[data-part=PJ301M12] .grid input').first().fill('9');
  await other.waitForSelector('#warning:not([hidden])', { timeout: 3000 });
  ok('a stale tab keeps its edit for export without overwriting newer stock',
    await other.textContent('#saved') === 'Session only' &&
    await other.locator('[data-part=PJ301M12] .grid input').first().inputValue() === '9' &&
    await page.evaluate(k => JSON.parse(localStorage.getItem(k)).plan.parts.PJ301M12.stock === 18, store));
  await other.close();
  await page.evaluate(k => window.dispatchEvent(new StorageEvent('storage', { key: k, newValue: null })), store);
  ok('late storage events cannot reverse a newer save', await input('PJ301M12', 0).inputValue() === '18');
  // Hold the lock that a save waits for, so the edit is still waiting when the page goes away.
  await page.evaluate(k => new Promise(held => {
    navigator.locks.request(k, () => { held(); return new Promise(() => {}); });
  }), store);
  await input('PJ301M12', 0).fill('21');
  const waiting = await page.textContent('#saved');
  await page.reload();
  ok('an edit still waiting to be saved is kept when the page goes away', waiting === 'Saving…' &&
    await input('PJ301M12', 0).inputValue() === '21');
  await page.evaluate(k => {
    const prior = { version: 1, modules: { rat: 2 }, parts: {} };
    localStorage.setItem(k, JSON.stringify({ plan: prior, base: prior }));
  }, store);
  await page.reload();
  ok('a previously reset plan follows the current repository default', await page.evaluate(() =>
    document.querySelector('#saved').textContent === 'Repository plan' &&
    Object.entries(RACK_PARTS.plan.modules).every(([id, n]) =>
      document.querySelector('#selected [data-module="' + id + '"] input')?.valueAsNumber === n)));
});
