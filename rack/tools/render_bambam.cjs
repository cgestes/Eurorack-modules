#!/usr/bin/env node
// Crop the two physical plates at 8 px/mm, omitting the 0.3 mm gap between them.
const { chromium } = require('playwright-core');
const { execFileSync } = require('node:child_process');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const rack = path.resolve(__dirname, '..');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', args: ['--disable-audio-output'] });
  try {
    const page = await browser.newPage({ viewport: { width: 1760, height: 1140 }, deviceScaleFactor: 2, offline: true });
    const panel = pathToFileURL(path.join(rack, 'prototypes/percussion/bambam-fracas.html'));
    await page.goto(panel.href + '#sag-bite');
    await page.waitForFunction(() => !!sound && !queued);
    await page.evaluate(() => document.fonts.ready);
    const box = await page.locator('#device svg.face').boundingBox();
    const { plates, width, height } = await page.evaluate(() => ({ plates: m.plates, width: m.width, height: H }));
    for (const [index, id] of ['bambam', 'fracas'].entries()) {
      const { x, w } = plates[index];
      const clip = { x: box.x + x * box.width / width, y: box.y, width: w * box.width / width, height: box.height };
      const png = await page.screenshot({ clip, animations: 'disabled' });
      execFileSync('cwebp', ['-quiet', '-q', '92', '-resize', String(Math.round(w * 8)), String(Math.round(height * 8)),
        '-o', path.join(rack, 'panels', id + '.webp'), '--', '-'], { input: png });
    }
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
