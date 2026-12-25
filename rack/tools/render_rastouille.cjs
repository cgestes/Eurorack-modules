// Render the Rastouille and Rastouille X fronts from the standalone player.
//   node rack/tools/render_rastouille.cjs <Rastouille-X.html> [out.png]
// Needs playwright-core and an installed Chrome. tools/panels.py crops the result.
const { chromium } = require('playwright-core');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');

(async () => {
  const [player, out = path.join(__dirname, '../../tmp/rastouille-panel.png')] = process.argv.slice(2);
  if (!player) throw new Error('Give the path to Rastouille-X.html');
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const browser = await chromium.launch({ channel: 'chrome' });
  // The panel is 455.6 CSS px wide for 101.3 mm, so a factor of 4 gives 18 px per mm.
  const page = await browser.newPage({ viewport: { width: 1400, height: 1400 }, deviceScaleFactor: 4 });
  await page.goto(pathToFileURL(path.resolve(player)).href);
  await page.waitForTimeout(1200);
  // Hide the selection outline and the plugged-cable marks.
  await page.addStyleTag({ content: '.sel,.xplug,.xjack .rim{display:none!important}#panel{box-shadow:none!important}' });
  await (await page.$('#panel')).screenshot({ path: out });
  await browser.close();
  console.log(out);
})();
