#!/usr/bin/env node
// Capture a new or changed player from the published folder. Run catalog.py again afterwards.
const { chromium } = require('playwright-core');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs'), path = require('node:path');
const { pathToFileURL } = require('node:url');
const root = path.resolve(__dirname, '..');
const ids = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', args: ['--disable-audio-output'] });
  const scratch = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'rack-preview-'));
  const png = path.join(scratch, 'page.png');
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 750 }, offline: true });
    const load = name => page.goto(pathToFileURL(path.join(root, name)).href);
    await load('modules.html');
    const pages = await page.evaluate(() => RACK_CATALOGUE.prototypes);
    fs.mkdirSync(path.join(root, 'previews'), { recursive: true });
    for (const { id, href } of pages) {
      if (ids.length && !ids.includes(id)) continue;
      await load(href);
      await page.evaluate(() => document.fonts.ready);
      // The lab draws its waveform and impulse response from a worker render.
      if (id === 'forge-resonators') await page.locator('#status:text-is("Ready")').waitFor();
      await page.waitForTimeout(300);
      // The sound picker and routing controls put the two plates below the fold.
      if (id === 'bambam-fracas') await page.locator('#device').evaluate(node => node.scrollIntoView({ block: 'center', behavior: 'instant' }));
      await page.screenshot({ path: png, animations: 'disabled' });
      execFileSync('cwebp', ['-quiet', '-q', '82', '-resize', '640', '400', png, '-o',
        path.join(root, 'previews', id + '.webp')]);
      console.log(id);
    }
  } finally { fs.rmSync(scratch, { recursive: true }); await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
