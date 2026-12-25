#!/usr/bin/env node
// Export the library picture of Cogneuse at the 8 px per mm of panels.py. The engine draws the front, Chrome renders it.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('node:url');
const path = require('node:path'), fs = require('node:fs');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const page = await browser.newPage({ viewport: { width: 1000, height: 1100 }, deviceScaleFactor: 2 });
    await page.goto(pathToFileURL(path.resolve(__dirname, '../cogneuse.html')).href);
    const webp = await page.evaluate(async () => {
      const W = 975, H = 1028, svg = document.querySelector('#panel svg').cloneNode(true);
      svg.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      svg.setAttribute('width', 2 * W); svg.setAttribute('height', 2 * H); svg.removeAttribute('style');
      // A picture stands on its own: it carries the shared drawing parts with it.
      svg.prepend(document.querySelector('#hw-cap').closest('defs').cloneNode(true));
      const img = new Image();
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(svg));
      await img.decode();
      const c = document.createElement('canvas'), g = c.getContext('2d');
      c.width = W; c.height = H; g.imageSmoothingQuality = 'high';
      g.drawImage(img, 0, 0, W, H);
      return c.toDataURL('image/webp', .92).split(',')[1];
    });
    fs.writeFileSync(path.resolve(__dirname, '../panels/cogneuse.webp'), Buffer.from(webp, 'base64'));
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
