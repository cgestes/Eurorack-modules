#!/usr/bin/env node
// Render BAMBAM at 8 px/mm. Retain the older Fracas drawing for saved racks.
const { chromium } = require('playwright-core');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs'), path = require('node:path');
const { pathToFileURL } = require('node:url');
const rack = path.resolve(__dirname, '..');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', args: ['--disable-audio-output'] });
  const scratch = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'rack-bambam-'));
  const png = path.join(scratch, 'panel.png');
  try {
    const page = await browser.newPage({ viewport: { width: 1760, height: 1140 }, deviceScaleFactor: 2, offline: true });
    for (const id of ['bambam', 'fracas']) {
      const current = id === 'bambam';
      const file = current ? 'bambam-widths.html' : 'bambam-fracas.html';
      const panel = pathToFileURL(path.join(rack, 'prototypes/percussion', file));
      await page.goto(panel.href + (current ? '' : '#sag-bite'));
      await page.waitForFunction(() => !!sound && !queued);
      await page.evaluate(() => document.fonts.ready);
      const face = page.locator('#device svg.face');
      const box = await face.boundingBox();
      const { w, left, width, height } = await face.evaluate((svg, current) => {
        const { width, height } = svg.viewBox.baseVal;
        const { w, x } = current ? { w: width, x: 0 } : m.plates[1];
        return { w, left: x, width, height };
      }, current);
      const clip = { x: box.x + left * box.width / width, y: box.y, width: w * box.width / width, height: box.height };
      await page.screenshot({ path: png, clip, animations: 'disabled' });
      execFileSync('cwebp', ['-quiet', '-q', '92', '-resize', String(Math.round(w * 8)), String(Math.round(height * 8)),
        png, '-o', path.join(rack, 'panels', id + '.webp')]);
    }
  } finally { fs.rmSync(scratch, { recursive: true }); await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
