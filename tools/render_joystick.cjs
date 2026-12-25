#!/usr/bin/env node
// Export the same 8 px/mm library picture as panels.py, using Chrome's SVG and WebP renderers.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const page = await browser.newPage({ viewport: { width: 510, height: 1060 }, deviceScaleFactor: 2 });
    await page.goto(pathToFileURL(path.resolve(__dirname, '../joystick.html')).href);
    await page.addStyleTag({ content: `
      body{background:#101112} #hardware{position:fixed;inset:0;margin:0;height:1028px;width:484.8px;filter:none}
      #rack{background:none;border:none} main{padding:0} header,#variant,#desk,#rack>.row,.bottom{display:none}` });
    const panel = await page.locator('#hardware').screenshot();
    const webp = await page.evaluate(async data => {
      const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d'), img = new Image();
      canvas.width = 485; canvas.height = 1028;
      img.src = 'data:image/png;base64,' + data;
      await img.decode();
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL('image/webp', .92).split(',')[1];
    }, panel.toString('base64'));
    fs.writeFileSync(path.resolve(__dirname, '../panels/rastouille-j.webp'), Buffer.from(webp, 'base64'));
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
