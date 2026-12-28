#!/usr/bin/env node
// From disk, exercise both ways into the order book and back to the modules.
const { PAGE, ok, run } = require('./harness.cjs');

run(async ({ context, page, shot }) => {
  await context.setOffline(true);
  await page.goto(PAGE);
  await page.click('.tile[data-id=doseur] .tn');
  const lot = 'F2026-0001';
  const link = `a[href="modules.html#orders/${lot}"]`;
  ok('the rack inspector links to the lot', await page.isVisible('#insp ' + link));
  await page.click('header a[href="modules.html#orders"]');
  const card = page.locator(`#orders [data-run="${lot}"]`);
  await card.waitFor();
  const orders = await page.evaluate(() => RACK_CATALOGUE.runs.filter(r => r.ordered));
  const modules = new Set(orders.flatMap(r => r.modules));
  ok('lots and distinct modules counted once', await page.innerText('#orders .lead') ===
    `${orders.length} order${orders.length === 1 ? '' : 's'} · ${modules.size} modules`);
  ok('Doseur has five sets, four uploads and nine boards', /5 sets/.test(await card.innerText()) &&
    await card.locator('tbody a').count() === 4 && await card.locator('tbody tr').count() === 9);
  ok('each upload links to its snapshot', (await card.locator('tbody a').evaluateAll(as => as.map(a => a.href)))
    .every((url, i) => url.endsWith(`/F2026-0001/submissions/0${i + 1}/manifest.json`)));
  await shot('orders');
  const search = page.getByRole('searchbox', { name: 'Search orders' });
  for (const q of ['A2.10 engine', 'doseur cv', 'JLCPCB', lot]) {
    await search.fill(q);
    ok('found by ' + q, await card.isVisible());
  }
  await search.fill('no-such-marking');
  ok('empty results', await page.isVisible('#orders .empty') && !await card.isVisible());
  await search.fill('');
  await page.click('.toModules');
  await page.click('[data-shelf=ordered]');
  const ids = await page.locator('#list .mc').evaluateAll(cards => cards.map(c => c.dataset.id));
  ok('Ordered filters across collections', ids.length === modules.size && ids.every(id => modules.has(id)));
  await page.click('#list .mc[data-id=doseur-cv]');
  await page.click('.toDetails');
  await page.click('#side ' + link);
  await card.waitFor();
  ok('the module opens its lot directly', await search.inputValue() === lot);
  const hash = () => page.evaluate(() => location.hash);
  const marking = 'DOSEUR / A2.10 ENGINE P5';
  await search.fill(marking);
  ok('search replaces the lot address', await hash() === '#orders/' + encodeURIComponent(marking));
  await page.reload();
  ok('a shared search survives reload including the slash', await search.inputValue() === marking && await card.isVisible());

  // A repeat and a replaced revision in browser memory only.
  await page.evaluate(id => {
    const base = RACK_CATALOGUE.runs.find(r => r.id === id);
    const current = { ...base.uploads[0], original: id };
    const old = { ...current, number: '02', original: undefined, boards: [
      { module: 'doseur Face', revision: 'old', printed: 'OBSOLETE-MARKING' }] };
    RACK_CATALOGUE.runs.unshift({ ...base, id: 'TEST-REPEAT', source: base.source.replace(id, 'TEST-REPEAT'),
      uploads: [current], superseded: [old] });
  }, lot);
  const repeat = page.locator('[data-run="TEST-REPEAT"]');
  await search.fill('TEST-REPEAT');
  ok('another lot replaces the previous selection', await hash() === '#orders/TEST-REPEAT' &&
    await repeat.isVisible() && !await card.isVisible());
  ok('the reused manifest and the new log belong to different lots',
    (await repeat.locator('.shipment tbody a').first().getAttribute('href')).endsWith('/' + lot + '/submissions/01/manifest.json') &&
    (await repeat.locator('.lot a[href$="events.md"]').getAttribute('href')).endsWith('/TEST-REPEAT/events.md'));
  ok('only the current upload is counted', (await repeat.locator('.amount').innerText()).includes('1 upload') &&
    !await repeat.locator('.superseded table').isVisible());
  await repeat.locator('summary').click();
  ok('the old revision can still be inspected', (await repeat.innerText()).includes('OBSOLETE-MARKING'));
  await search.fill('OBSOLETE-MARKING');
  ok('superseded markings cannot match orders', !await repeat.isVisible() && await page.isVisible('#orders .empty'));
  await search.fill('');
  ok('clearing search restores the list address', await hash() === '#orders' && await repeat.isVisible() && await card.isVisible());
  await card.locator('.runMeta a').click();
  await repeat.waitFor({ state: 'detached' });
  ok('selecting the original lot again restores its filter', await search.inputValue() === lot && await hash() === '#orders/' + lot);
  await page.setViewportSize({ width: 360, height: 800 });
  ok('the table fits a phone', await page.evaluate(() =>
    [document.documentElement, ...document.querySelectorAll('#orders,.run,.shipment')].every(e => e.scrollWidth <= e.clientWidth)));
  await card.locator('h2 a[href="#doseur-send"]').click();
  await page.waitForSelector('#side[data-at="doseur-send/about/"]');
  ok('the lot links back to a module', await page.isVisible('#side ' + link));
});
