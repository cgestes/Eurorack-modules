const { chromium } = require('playwright'),
  assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const p = await browser.newPage({
      viewport: { width: 1290, height: 940 },
      deviceScaleFactor: 1,
      reducedMotion: 'reduce',
    });
    const errors = [];
    p.on('pageerror', (err) => errors.push(String(err)));
    p.on('request', (req) => {
      if (!req.url().startsWith('file:')) errors.push('Network: ' + req.url());
    });
    const visit = () => p.goto(pathToFileURL(path.resolve(__dirname, 'Mini-Rastouille.html')).href);
    const open = async () => {
      await visit();
      await p.selectOption('#levelType', 'full');
    };
    const capture = async (suffix) => {
      if (!process.argv.includes('--png')) return;
      const box = await p.locator('.panels').boundingBox();
      await p.screenshot({
        path: path.join(__dirname, 'output/images', 'Mini-Rastouille' + suffix + '.png'),
        clip: { x: box.x - 24, y: box.y - 22, width: box.width + 48, height: box.height + 44 },
      });
    };
    const get = (code) => p.evaluate(code);
    await visit();
    assert.equal(await get("$('#levelType').value"), 'd9');
    assert.equal(await p.locator('.panel').count(), 1);
    assert.equal(await p.locator('[data-jack]').count(), 9);
    assert.equal(await p.locator('[data-pot]').count(), 6);
    assert.equal(await p.locator('#clockPath').textContent(), 'CLK → unpatched TRIGs');
    assert.equal(await p.locator('#cost2').textContent(), '£54.82');
    assert.equal(await p.locator('#cost3').isVisible(), false);
    await capture('-D9');
    await p.click('#plugs');
    await capture('-D9-patched');
    await p.click('#plugs');
    await p.emulateMedia({ media: 'print' });
    assert.deepEqual(
      await get(
        "all('.panel,.rule').map(e=>[e.getBoundingClientRect().width,e.getBoundingClientRect().height].map(x=>+(x*25.4/96).toFixed(2)))",
      ),
      [
        [40.34, 128.5],
        [50, 3],
      ],
    );
    if (process.argv.includes('--pdf')) {
      const directory = path.resolve(__dirname, 'output/pdf');
      require('node:fs').mkdirSync(directory, { recursive: true });
      await p.pdf({
        path: path.join(directory, 'Mini-Rastouille-D9-fit.pdf'),
        preferCSSPageSize: true,
        printBackground: true,
        displayHeaderFooter: false,
        scale: 1,
      });
    }
    await p.emulateMedia({ media: 'screen' });
    await p.selectOption('#levelType', 'duos');
    assert.deepEqual(await get("all('#costs b').map(b=>b.textContent)"), ['£54.82', '£53.30']);
    await capture('-8HP');
    await p.click('#plugs');
    await capture('-patched');
    assert.equal(await get("all('.overlap').length"), 0);
    for (const [id, pots, gaps] of [
      [9, 6, ['6.02 mm', '5.62 mm', '1.00 mm']],
      [10, 4, ['6.50 mm', '3.98 mm', '1.10 mm']],
    ]) {
      await p.click('[data-choice="' + id + '"]');
      const panel = p.locator('#panel' + id);
      assert.equal(await panel.locator('[data-pot]').count(), pots);
      const labels = await panel
        .locator('[data-jack]')
        .evaluateAll((nodes) => nodes.map((el) => el.dataset.jack).sort());
      assert.deepEqual(
        labels,
        [
          'TRIG 1',
          'TRIG 2',
          'CV 1',
          'CV 2',
          'EOR 1',
          'EOR 2',
          'OUT 1',
          'OUT 2',
          'CLK',
          ...(id === 10 ? ['RST'] : []),
        ].sort(),
      );
      assert.deepEqual(await get("all('.measurements strong').map(x=>x.textContent)"), gaps);
      assert.deepEqual(await get('current().voices.map(v=>v.peak)'), [2000, 2676]);
      assert.equal(await p.locator('.eor').count(), 2);
      await p.press('body', '3');
      assert.equal(await p.locator('[data-voice]').count(), 2);
      await p.press(id === 10 ? '[data-edit="10"]' : '#p902', 'ArrowDown');
      assert.equal(await get('Math.round(selected().p[2]*100)'), 96);
      await p.click('[data-key="' + id + '-1"]');
      assert.equal(await get('current().channel'), 1);
      for (let k = 1; k <= 2; k++) {
        await p.selectOption('#preset', { index: k });
        assert.ok(
          await get('current().voices.length===2 && current().voices.every(v=>v.samples.some(x=>x!==0))'),
        );
      }
    }
    await p.selectOption('#barrel', '10');
    assert.equal(await p.locator('.overlap').count(), 0);
    await p.selectOption('#barrel', '10.5');
    assert.equal(await p.locator('.overlap').count(), 14);
    assert.equal(await p.locator('.collision strong').textContent(), '0.20 mm');
    await p.click('[data-choice="9"]');
    assert.equal(await p.locator('.collision strong').textContent(), '0.30 mm');
    await p.emulateMedia({ media: 'print' });
    assert.deepEqual(
      await get(
        "all('.panel,.rule').map(e=>[e.getBoundingClientRect().width,e.getBoundingClientRect().height].map(x=>+(x*25.4/96).toFixed(2)))",
      ),
      [
        [40.34, 128.5],
        [40.34, 128.5],
        [50, 3],
      ],
    );
    assert.equal(await get("getComputedStyle($('.wires')).display"), 'none');
    await p.emulateMedia({ media: 'screen' });
    await open();
    const options = [
      ['full', '£56.42', '£76.73', '4.14 mm', '3.65 mm'],
      ['micro', '£56.66', '£77.09', '5.29 mm', '4.80 mm'],
      ['trim', '£53.68', '£72.62', '7.38 mm', '6.95 mm'],
      ['edit', '£51.78', '£69.77', '11.75 mm', '13.38 mm'],
    ];
    for (const [v, a, b, duo, trio] of options) {
      await p.selectOption('#levelType', v);
      assert.deepEqual(await get("all('#costs b').map(b=>b.textContent)"), [a, b]);
      assert.equal(await get("all('[data-pot]').length"), v === 'edit' ? 10 : 15);
      for (const [n, gap] of [
        [3, trio],
        [2, duo],
      ]) {
        await p.click('[data-choice="' + n + '"]');
        assert.equal(await get("all('.measurements strong')[1].textContent"), gap);
      }
      if (v !== 'micro') await capture(v === 'full' ? '' : '-' + v);
    }
    await p.click('summary');
    await p.check('#reuse');
    assert.deepEqual(await get("all('#costs b').map(b=>b.textContent)"), ['£62.85', '£69.77']);
    await p.click('summary');
    await p.press('[data-edit="2"]', 'ArrowDown');
    assert.equal(await get('Math.round(selected().p[2]*100)'), 96);
    await p.press('[data-edit="2"]', 'Enter');
    await p.press('[data-edit="2"]', 'ArrowUp');
    assert.equal(await get('selected().value'), 5);
    await p.selectOption('#levelType', 'trim');
    assert.equal(await get('Math.round(selected().p[2]*100)'), 96);
    await p.press('#p202', 'ArrowUp');
    assert.equal(await get('Math.round(selected().p[2]*100)'), 97);
    await open();
    const slide = async (sel, dy) => {
      let b = await p.locator(sel).boundingBox(),
        x = b.x + b.width / 2,
        y = b.y + b.height / 2;
      await p.mouse.move(x, y);
      await p.mouse.down();
      await p.mouse.move(x, y - dy, { steps: 10 });
      await p.mouse.up();
    };
    assert.deepEqual(await get('current().voices.map(v=>v.peak)'), [2000, 2676]);
    await slide('#p201', 83);
    assert.ok(Math.abs((await get('selected().peak')) / 8 - 750) < 5);
    assert.equal(await get('current().voices[1].peak-current().voices[0].peak'), 676);
    console.log(
      'Default rise = 250 ms, drag →',
      await get('selected().peak/8'),
      'ms. Follower delay held at 676 samples',
    );
    await p.click('#reset');
    await p.click('[data-key="2-1"]');
    await p.click('[data-key="2-1"]');
    assert.equal(await get('selected().mode'), 4);
    await p.click('#reset');
    await p.click('[data-choice="3"]');
    await p.press('[data-edit="3"]', 'ArrowUp');
    assert.equal(await get('selected().value'), 5);
    await p.click('[data-edit="3"]');
    assert.equal(await get('current().field'), 1);
    await p.press('[data-edit="3"]', 'ArrowUp');
    assert.equal(await get('selected().mode'), 4);
    await p.click('#reset');
    await p.click('[data-trace="2"]');
    assert.equal(await get('current().channel'), 2);
    for (let n of [2, 3]) {
      await p.click('[data-choice="' + n + '"]');
      for (let k = 0; k < 3; k++) {
        await p.selectOption('#preset', { index: k });
        assert.equal(await get('current().preset'), k);
        assert.ok(
          await get('current().voices.every(v=>v.samples.some(x=>x!=0)&&v.samples.every(x=>Math.abs(x)<=5))'),
        );
      }
      await p.click('[data-voice="0"]');
      for (let i = 0; i < 5; i++) {
        await p.selectOption('[data-field=mode]', { index: i });
        assert.equal(await get('selected().mode'), i);
        if ([0, 1, 3].includes(i))
          for (let j = 0; j < 6; j++) {
            await p.selectOption('[data-field=model]', { index: j });
            assert.equal(await get('selected().model'), j);
            assert.ok(await get('selected().samples.every(Number.isFinite)'));
          }
      }
    }
    await p.press('#speed', 'Home');
    assert.equal(await get('selected().samples.length'), 32000);
    await p.press('#speed', 'End');
    assert.equal(await get('selected().samples.length'), 4 * 2667);
    await p.click('#pause');
    await p.waitForTimeout(140);
    assert.ok(await get('phase>0'));
    await open();
    await p.click('[data-choice="3"]');
    await p.click('#plugs');
    await p.selectOption('#preset', { index: 1 });
    assert.equal(await get("getComputedStyle($('.wires')).display"), 'block');
    await p.emulateMedia({ media: 'print' });
    const print = await get(
      "all('.panel,.rule').map(e=>[e.getBoundingClientRect().width,e.getBoundingClientRect().height].map(x=>+(x*25.4/96).toFixed(2)))",
    );
    console.log('Print mm', print);
    assert.deepEqual(print, [
      [40.34, 128.5],
      [60.66, 128.5],
      [50, 3],
    ]);
    assert.equal(await get("getComputedStyle($('.wires')).display"), 'none');
    await p.emulateMedia({ media: 'screen' });
    await open();
    for (const mode of ['d9', 'trim', 'duos'])
      for (let w of [320, 375, 390, 430, 600, 768, 1000, 1001, 1150, 1191, 1260, 1400]) {
        await p.setViewportSize({ width: w, height: 1024 });
        await p.selectOption('#levelType', mode);
        const result = await get(
          "({w:document.body.scrollWidth, gap:$('.inspector').getBoundingClientRect().left-all('.panel').at(-1).getBoundingClientRect().right})",
        );
        if (result.w > w || (w > 1000 && result.gap < 10)) errors.push([mode, w, result]);
      }
    assert.deepEqual(errors, []);
    console.log('Offline Chrome controls, presets, shapes, modes, views and print passed.');
  } finally {
    await browser.close();
  }
})();
