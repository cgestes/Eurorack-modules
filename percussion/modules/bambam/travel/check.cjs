// Test the offline listening page or the published copy with --live.
const {webkit, chromium} = require('playwright-core');
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const live = process.argv.includes('--live');
const url = live
  ? 'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-travel.html?v=' + Date.now()
  : pathToFileURL(path.resolve(__dirname, '../../../prototypes/bambam-travel.html')).href;

async function check(mobile, sizes) {
  const browser = mobile ? await webkit.launch() :
    await chromium.launch({channel:'chrome', args:['--disable-audio-output']});
  try {
    const page = await browser.newPage({offline:!live, isMobile:mobile, hasTouch:mobile, viewport:sizes[0]});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.setDefaultTimeout(15000);
    await page.goto(url);
    const press = q => mobile ? page.tap(q) : page.click(q);
    assert.equal(await page.locator('#kit option').count(), 3);
    assert.equal(await page.locator('#modes button').count(), 6);
    await press('#loop');
    await page.waitForFunction(() => playing && voice && ctx.state === 'running');
    for (const viewport of sizes) {
      await page.setViewportSize(viewport);
      await press('#modes button:nth-child(5)');
      assert(await page.evaluate(() => mode === 4 && playing));
      assert(await page.evaluate(() => {
        const buttons = document.querySelectorAll('button,select,input');
        return [...buttons].every(button => {
          const r = button.getBoundingClientRect();
          return r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight;
        });
      }), 'clipped controls at ' + viewport.width);
      await press('#ref');
      await press('#mono');
      assert(await page.evaluate(() => playing && ref && mono));
      await press('#mono');
      await page.locator('#depth').fill('61');
      assert(await page.evaluate(() => !mono && !ref && depth.value === '61'));
      await page.locator('#depth').fill('86');
    }
    await page.selectOption('#kit', '0');
    assert(await page.evaluate(() => id === 0 && playing && kits[id].i === 165));
    const count = await page.evaluate(() => {
      let count = 0;
      for (let i=0; i<kits.length; i++) {
        for (let j=0; j<types.length; j++) {
          id=i; mode=j; rebuild(false);
          const [original, moved, centre] = voice.tracks.map(({source}) => source.buffer);
          for (const buf of [original, moved]) {
            const l=buf.getChannelData(0), r=buf.getChannelData(1), y=centre.getChannelData(0);
            if (!l.every((v,k) => Math.abs(.5*(v+r[k])-y[k]) < 1e-7 && Math.max(Math.abs(v),Math.abs(r[k])) < .981))
              throw Error(kits[i].name + ' ' + types[j][0] + ' mono sum or peak');
          }
          if (!moved.getChannelData(0).some((v,k) => Math.abs(v-original.getChannelData(0)[k]) > .01))
            throw Error(kits[i].name + ' ' + types[j][0] + ' unchanged');
          count++;
        }
      }
      return count;
    });
    assert.equal(count, 18);
    await press('#loop');
    assert(await page.evaluate(() => !playing && !voice));
    assert.deepEqual(errors, []);
    console.log(mobile ? 'WebKit touch' : 'Chrome', live ? 'online' : 'offline', count, 'renders, controls, mono sums and peaks passed');
  } finally {
    await browser.close();
  }
}

(async () => {
  await check(false, [{width:1200,height:750}]);
  await check(true, [{width:390,height:844}, {width:844,height:390}, {width:667,height:320}]);
})().catch(err => {console.error(err); process.exitCode = 1});
