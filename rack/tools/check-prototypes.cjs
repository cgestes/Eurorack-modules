#!/usr/bin/env node
// Run from a standalone copy of rack/ to catch dependencies on the rest of the checkout.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const root = path.resolve(__dirname, '..');
const disk = file => pathToFileURL(path.join(root, file)).href;

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', args: ['--disable-audio-output'] });
  const errors = [];
  try {
    const context = await browser.newContext({ offline: true });
    context.on('page', p => p.on('pageerror', e => errors.push([p.url(), e.message])));
    context.on('requestfailed', r => {
      if (!r.url().startsWith('data:') && r.failure().errorText !== 'net::ERR_ABORTED')
        errors.push([r.url().slice(0, 140), r.failure().errorText]);
    });
    const main = await context.newPage();
    await main.goto(disk('modules.html'));
    const { modules, prototypes } = await main.evaluate(() => RACK_CATALOGUE);
    await main.click('.toPlayers');
    const cards = main.locator('#library .player');
    await cards.first().waitFor();
    assert.equal(await cards.count(), prototypes.length);
    await main.click('[data-subject="voices"]');
    assert.equal(await cards.count(), prototypes.filter(p => p.subject === 'voices').length);
    await main.fill('#library input', 'Chimère');
    assert.equal(await cards.count(), 1);
    await main.fill('#library input', '');
    await main.click('[data-subject="all"]');
    const popup = main.waitForEvent('popup');
    await main.click('[data-player="rastouille-j"] .launch');
    const joystick = await popup;
    await joystick.waitForLoadState();
    assert.equal(joystick.url(), disk('joystick.html'));
    await joystick.close();
    for (const m of modules.filter(m => m.prototypes)) {
      await main.goto(disk('modules.html') + '#' + m.id + '/prototypes');
      await main.waitForSelector('#side[data-at="' + m.id + '/prototypes/"]');
      const list = await main.locator('.t-prototypes .player').evaluateAll(nodes => nodes.map(n => n.dataset.player));
      assert.deepEqual(list, m.prototypes);
      assert.equal(await main.locator('.t-prototypes .featured').count(), 1);
    }
    // The integrated instrument and the archived analog study have different defaults.
    for (const id of ['bambam', 'fracas']) {
      await main.goto(disk('modules.html') + '#' + id + '/prototypes');
      const launch = main.locator(`#side[data-at="${id}/prototypes/"] .featured .launch`);
      const file=id==='bambam'?'bambam-widths':'bambam-fracas';
      assert.equal(await launch.getAttribute('href'), 'prototypes/percussion/'+file+'.html');
    }
    assert.equal(modules.find(m=>m.id==='bambam').hp,64);
    assert(!modules.find(m=>m.id==='fracas').expands);
    await main.goto(disk('modules.html') + '#fracas/doc/bambam-panels');
    const oldFront = main.locator('a[href="prototypes/percussion/bambam-fracas.html?fracas=24#sag"]');
    const opened = main.waitForEvent('popup');
    await oldFront.click();
    const pair = await opened;
    await pair.waitForSelector('#device svg.face');
    assert.match(await pair.locator('#sagPots').innerText(), /24 HP/);
    await pair.close();
    await main.goto(disk('modules.html') + '#grinder-4hp/prototypes');
    const chosen = main.locator('#side[data-at="grinder-4hp/prototypes/"] .featured .launch');
    assert.equal(await chosen.getAttribute('href'), 'prototypes/blanks/finishes.html#grinder-4hp');
    const study = main.waitForEvent('popup');
    await chosen.click();
    const finishes = await study;
    await finishes.waitForSelector('#pick');
    assert.match(await finishes.locator('#pick option:checked').innerText(), /Grinder/);
    await finishes.close();
    await main.setViewportSize({ width: 390, height: 844 });
    for (const hash of ['prototypes', 'rastouille/prototypes']) {
      await main.goto(disk('modules.html') + '#' + hash);
      await main.waitForSelector(hash === 'prototypes' ? '#library .launch' : '.t-prototypes .launch');
      assert(await main.evaluate(() => document.documentElement.scrollWidth <= innerWidth), hash + ' overflows');
    }
    const page = await context.newPage();
    for (const p of prototypes) {
      await page.goto(disk(p.href));
      assert(await page.title(), p.href);
      await page.waitForTimeout(100);
      assert(await page.evaluate(() => document.body.offsetHeight > 0), p.href);
      const links = await page.evaluate(() => [...document.links].map(a => a.href.split('#')[0]));
      for (const link of links.filter(u => u.startsWith('file:'))) {
        assert(link.startsWith(disk('') + '/') && require('node:fs').existsSync(new URL(link)), link);
      }
      console.log('ok', p.id);
    }
    assert.deepEqual(errors, []);
    console.log(prototypes.length + ' offline prototypes, module tabs and mobile layouts passed');
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
