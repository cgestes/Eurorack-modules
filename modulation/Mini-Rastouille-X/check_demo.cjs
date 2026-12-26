const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const fs = require('node:fs');

async function test() {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const p = await browser.newPage({ viewport: { width: 1290, height: 940 }, reducedMotion: 'reduce' });
    const errors = [];
    p.on('pageerror', (e) => errors.push(String(e)));
    p.on('request', (req) => {
      if (!req.url().startsWith('file:')) errors.push(req.url());
    });
    const main = fs.readFileSync(path.resolve(__dirname, '../Mini-Rastouille/Mini-Rastouille.html'), 'utf8');
    const preview = path.join(__dirname, 'Mini-Rastouille-X.html');
    assert.equal(
      fs.readFileSync(preview, 'utf8'),
      main.replace('<option value="d9x">', '<option value="d9x" selected>'),
    );
    await p.goto(pathToFileURL(preview).href);
    const get = (s) => p.evaluate(s);
    assert.equal(await get("$('#levelType').value"), 'd9x');
    assert.equal(await p.locator('[data-pot]').count(), 8);
    assert.equal(await p.locator('[data-jack]').count(), 12);
    const capture = async (suffix = '') => {
      if (!process.argv.includes('--png')) return;
      const box = await p.locator('.panels').boundingBox();
      const h = await p.locator('#panelX').boundingBox();
      await p.screenshot({
        path: path.join(__dirname, 'Mini-Rastouille-X' + suffix + '.png'),
        clip: { x: box.x - 18, y: box.y - 16, width: box.width + 36, height: h.height + 104 },
      });
    };
    await capture();
    await p.click('#plugs');
    assert.equal(await p.locator('.overlap').count(), 0);
    await capture('-patched');
    await p.click('#plugs');
    const dims = () =>
      get(
        "all('.panel,.rule').map(e=>[e.getBoundingClientRect().width,e.getBoundingClientRect().height].map(x=>+(x*25.4/96).toFixed(2)))",
      );
    await p.emulateMedia({ media: 'print' });
    assert.deepEqual(await dims(), [
      [20.02, 128.5],
      [40.34, 128.5],
      [50, 3],
    ]);
    const align = () =>
      get("Math.abs($('#panel9').getBoundingClientRect().top-$('#panelX').getBoundingClientRect().top)");
    assert.ok((await align()) < 0.1);
    assert.ok(
      await get(
        "Math.abs(($('#panel9').getBoundingClientRect().left-$('#panelX').getBoundingClientRect().right)*25.4/96-.3)<.01",
      ),
    );
    await p.emulateMedia({ media: 'screen' });
    const gateTimes = () =>
      get('current().voices.map(v=>Array.from(v.gates).flatMap((b,i)=>b&&!v.gates[i-1]?[i]:[]))');
    const shapes = () => get('current().voices.map(v=>v.path)');
    const initial = await shapes();
    const fall = await gateTimes();
    assert.deepEqual(fall[0], [0, 8000]);
    assert.equal(fall[1].length, 2);
    const pot = await p.locator('#xpot0').boundingBox();
    await p.mouse.move(pot.x + pot.width / 2, pot.y + pot.height / 2);
    await p.mouse.down();
    await p.mouse.move(pot.x + pot.width / 2, pot.y + pot.height / 2 - 50);
    await p.mouse.up();
    assert.notEqual((await shapes())[0], initial[0]);
    assert.equal(await p.locator('#depth1').textContent(), '38%');
    await p.click('#xJack');
    const idle = await shapes();
    assert.equal(await get('current().voices[0].peak'), 2000);
    assert.ok(await p.isDisabled('#cvx'));
    await p.keyboard.press('Tab');
    await p.focus('#xpot1');
    await p.keyboard.press('ArrowDown');
    assert.equal(await p.locator('#depth1').textContent(), '37%');
    assert.deepEqual(await shapes(), idle);
    await p.selectOption('#levelType', 'd9');
    assert.deepEqual(await shapes(), idle);
    assert.equal(await p.locator('.digital').count(), 0);
    await p.selectOption('#levelType', 'd9x');
    await p.click('#reset');
    assert.deepEqual(await shapes(), initial);
    await p.selectOption('#gate0', { index: 1 });
    const rise = await gateTimes();
    assert.equal(rise[0][0], await get('current().voices[0].peak'));
    assert.deepEqual(rise[1], fall[1]);
    await p.selectOption('#gate1', { index: 2 });
    assert.deepEqual((await gateTimes())[1], [0, 4000, 8000, 12000]);
    assert.ok(await get('current().voices[1].gates.every((v,i)=>v===+(i%4000<80))'));
    await p.selectOption('#gate1', { index: 3 });
    assert.ok(
      await get(
        'current().voices[1].gates.every((v,i)=>v===+(Math.abs(current().voices[1].samples[i])>2.5))',
      ),
    );
    await p.selectOption('#target0', { index: 2 });
    await p.fill('#cvx', '-5');
    assert.ok(await get('Math.max(...current().voices[0].samples)<2'));
    await p.fill('#cvx', '5');
    assert.ok(await get('Math.max(...current().voices[0].samples)>4.99'));
    await p.selectOption('#preset', { index: 2 });
    assert.ok(await p.isDisabled('#target1'));
    assert.equal(await get("$('#target1').selectedIndex"), 3);
    await p.selectOption('#preset', { index: 0 });
    for (const width of [1290, 1024, 810, 390, 320]) {
      await p.setViewportSize({ width, height: 820 });
      assert.ok((await align()) < 0.1);
      assert.ok(
        await get('document.documentElement.scrollWidth<=innerWidth'),
        'horizontal overflow ' + width,
      );
    }
    assert.deepEqual(errors, []);
    console.log(
      'Offline Chrome passed. 12 jacks, 8 controls, bipolar CV, unplug bypass, independent gates including exact 80-sample pulses, 1:1 panels and 5 viewport sizes.',
    );
  } finally {
    await browser.close();
  }
}
test().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
