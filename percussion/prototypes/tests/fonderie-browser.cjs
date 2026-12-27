#!/usr/bin/env node
// The Fonderie page in Chrome, offline. Give it a folder to keep screenshots.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright-core');
const render = require('../src/fonderie/engine.js')();
const url = pathToFileURL(path.resolve(__dirname, '../fonderie.html')).href, shots = process.argv[2];

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', args: ['--disable-audio-output'] });
  try {
    const context = await browser.newContext({ offline: true, viewport: { width: 1200, height: 900 } }), errors = [];
    context.on('page', p => { p.on('pageerror', e => errors.push(e.message)); p.on('request', r => { if (/^https?:/.test(r.url())) errors.push(r.url()); }); });
    // Listen to what reaches the speakers.
    await context.addInitScript(() => {
      const connect = AudioNode.prototype.connect;
      AudioNode.prototype.connect = function (to, ...rest) {
        if (to === this.context.destination) { window.ear = this.context.createAnalyser(); connect.call(this, window.ear); }
        return connect.call(this, to, ...rest);
      };
      window.level = () => { const a = new Float32Array(ear.fftSize); ear.getFloatTimeDomainData(a); return Math.max(...a.map(Math.abs)); };
    });
    const page = await context.newPage(), state = () => page.evaluate(() => JSON.parse(document.getElementById('text').value));
    // Wait until the page shows the side level that the engine gives in Node for the settings on screen.
    const settled = async () => {
      const st = await state(), v = render({ ...st, seconds: 240 / st.bpm }).wide;
      const text = v == null ? 'none' : (v > 0 ? '+' : '−') + Math.abs(v).toFixed(1) + ' dB';
      await page.waitForFunction(t => document.getElementById('wide').textContent === t, text);
      return text;
    };
    await page.goto(url);
    await settled();
    await page.click('#play');
    await page.waitForFunction(() => window.ear && level() > .02);
    await page.waitForSelector('.steps .now');

    const kits = page.locator('#kits button');
    assert.equal(await kits.count(), 8);
    for (let i = 1; i < 8; i++) { await kits.nth(i).click(); await settled(); await page.waitForFunction(() => level() > .02); }
    await kits.first().click();
    await page.waitForFunction(() => document.querySelector('#kits button').getAttribute('aria-pressed') === 'true');

    // A knob by mouse, then undo. A step. Both circuit choices.
    const knob = page.getByRole('slider', { name: 'HEAT sound A' }), before = (await state()).a.heat, box = await knob.boundingBox();
    await page.mouse.move(box.x + box.width / 2, box.y + 20); await page.mouse.down(); await page.mouse.move(box.x + box.width / 2, box.y - 40, { steps: 6 }); await page.mouse.up();
    assert((await state()).a.heat > before);
    await page.click('#undo');
    assert.equal((await state()).a.heat, before);
    await page.locator('#pa button').nth(1).click();
    assert.equal((await state()).pa[1], 1);
    const levels = {};
    for (const id of ['shared', 'own', 'before', 'after', 'monoOn', 'stereoOn']) {
      await page.click('#' + id);
      assert.equal(await page.locator('#' + id).getAttribute('aria-pressed'), 'true');
      levels[id] = await settled();
    }
    assert(levels.shared !== levels.own && levels.before !== levels.after && levels.monoOn === levels.stereoOn);

    // Settings as text: refused, clamped, then remembered after a reload.
    await page.fill('#text', '{"nope":1}'); await page.click('#load');
    assert.match(await page.locator('#say').innerText(), /isn’t a Fonderie setting/);
    await page.fill('#text', '{"kit":"zaag","bpm":9999,"a":{"heat":"x","tune":-5},"b":{}}'); await page.click('#load');
    const kept = await state();
    assert.equal(kept.bpm, 260); assert.equal(kept.a.tune, 20); assert.equal(kept.a.heat, 14);
    await page.reload();
    await settled();
    assert.deepEqual(await state(), kept);

    for (const [width, colorScheme] of [[1200, 'light'], [1200, 'dark'], [820, 'dark'], [360, 'light']]) {
      await page.setViewportSize({ width, height: 900 }); await page.emulateMedia({ colorScheme });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + ' px overflows');
      if (shots) await page.screenshot({ path: path.join(shots, `fonderie-${width}-${colorScheme}.png`), fullPage: true });
    }
    assert.deepEqual(errors, []);
    console.log('Fonderie page passed: sound, 8 kits, knobs, steps, choices, settings, 360 to 1200 px');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
