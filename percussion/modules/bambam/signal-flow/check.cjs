// Run with Playwright available on NODE_PATH. Use --write to refresh both exports.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const file = path.join(__dirname, 'index.html');
const out = path.join(__dirname, 'BAMBAM-signal-flow');

async function check(page) {
  const {bank, editor} = await import('../firmware/bank.mjs');
  const patches = bank(editor());
  const errors = [];
  page.on('pageerror', err => errors.push(err.message));
  await page.goto(pathToFileURL(file).href);
  await page.evaluate(() => document.fonts.ready);
  for (const [key, name] of [['stress', 'Stress 27'], ['iron', 'Iron shell'], ['slide', 'Long slide']]) {
    const p = patches.find(patch => patch.name === name);
    assert(p, name);
    // Long Slide uses the saved bench edit, with the original sends.
    if (key === 'slide') { p.b[1] = 30; p.fx[0] = 93; p.stereo[0] = 97; }
    await page.locator('[data-patch="' + key + '"]').click();
    const matrix = await page.locator('[data-id="matrix"] text').allTextContents();
    const spread = [], widen = [];
    for (let i=0; i<3; ++i) {
      const q = p.channels[i];
      const routes = [q.direct, p.send[i], q.grind];
      const enabled = p.on[i] && [p.a, p.b, p.c][i].at(-1);
      const voices = enabled ? (q.stack ? q.count : 1) : 0;
      if (enabled && q.direct && q.levels[0]) {
        if (voices > 1 && q.pan && (i !== 2 || p.c[1] < 100)) spread.push('ABC'[i]);
        if (q.widen) widen.push('ABC'[i]);
      }
      const label = await page.locator('[data-id="' + ['punch','bass','texture'][i] + '"]').textContent();
      assert(label.includes(voices ? voices + ' voice' : 'muted'));
      routes.forEach((on, j) => {
        const gain = enabled && on ? q.levels[j] : 0;
        assert.equal(matrix[4 + j*4 + i], gain ? String(gain) : '–', key);
      });
    }
    const wet = matrix.slice(8).some(v => Number(v) > 0);
    const sources = [spread.length && 'Spread '+spread.join(' '), widen.length && 'Widen '+widen.join(' '),
      wet && 'FX Detune ±'+p.stereo[1]+' ct'].filter(Boolean).join(' · ');
    const shown = await page.locator('[data-id="sideSrc"] text').last().textContent();
    assert.equal(shown.replace(/\s+/g,' '), sources, key);
    const hit = await page.locator('[data-id="hit"]').textContent();
    assert(hit.includes(p.bpm + ' BPM · Gap ' + p.b[1] + '%'));
    assert(hit.includes('B +' + Math.round(6000*p.b[1]/p.bpm)/10 + ' ms'));
    assert((await page.locator('[data-id="side"]').textContent()).includes('Width ' + p.stereo[0] + '%'));
    assert((await page.locator('[data-id="fold"]').textContent()).includes('gain ' + p.fx[0]));
    assert.deepEqual(await page.locator('.node text').evaluateAll(nodes => nodes.filter(t => {
      const a = t.getBBox(), b = t.parentElement.querySelector('.box').getBBox();
      return a.x < b.x || a.x + a.width > b.x + b.width || a.y < b.y || a.y + a.height > b.y + b.height;
    }).map(t => t.textContent)), []);
  }
  for (const block of await page.locator('.node').all()) {
    await block.click();
    const pane = await block.evaluate(n => n.closest('.diagram').id);
    assert.equal(await page.locator('#' + pane + 'Info strong').innerText(), await block.getAttribute('aria-label'));
  }
  await page.locator('[data-id="adc"]').focus();
  await page.keyboard.press('Enter');
  assert.equal(await page.locator('#rackInfo strong').innerText(), 'Audio ADC');
  for (const width of [1150,940,390]) {
    await page.setViewportSize({width,height:930});
    await page.locator('[data-patch="slide"]').click();
    assert.equal(await page.evaluate(() => document.body.scrollWidth),width);
    await page.locator('[data-id="fold"]').click();
    assert.match(await page.locator('#liveInfo').innerText(),/wavefolder/);
  }
  assert.deepEqual(errors, []);
  console.log('Three patch routes, all block descriptions, keyboard and narrow views passed.');
}
(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const page = await browser.newPage();
    await check(page);
    if (process.argv.includes('--write')) {
      await page.setViewportSize({width:1440,height:1350});
      await page.mouse.move(0,0);
      await page.reload();
      await page.evaluate(() => document.fonts.ready);
      await page.locator('main').screenshot({path:out+'.png'});
      await page.pdf({path:out+'.pdf',printBackground:true,preferCSSPageSize:true});
    }
  } finally { await browser.close(); }
})().catch(err => {console.error(err); process.exitCode = 1;});
