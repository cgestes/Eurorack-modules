#!/usr/bin/env node
/* Drive Cogneuse in headless Chrome: its study page first, then the module in the rack.

       NODE_PATH=/path/to/node_modules node rack/tools/check-cogneuse.cjs [folder for screenshots]

   check-cogneuse-sound.cjs measures the voice itself. */
const { PAGE, ok, near, run } = require('./harness.cjs');
const STUDY = PAGE.replace('index.html', 'cogneuse.html');

run(async ({ page, context, watch, rack, sleep, jack, drag, shot }) => {
  // ------------------------------------------------------------ the study page
  /** Peak in volts at jacks of the voice, over 0.7 s. */
  const peaks = (...jacks) => page.evaluate(async jacks => {
    const { ctx, voice } = COGNEUSE.live, taps = jacks.map(j => { const a = new AnalyserNode(ctx, { fftSize: 32768 }); voice.out[j].connect(a); return a; });
    await new Promise(r => setTimeout(r, 750));
    return taps.map((a, i) => { const b = new Float32Array(32768); a.getFloatTimeDomainData(b); voice.out[jacks[i]].disconnect(a); return b.reduce((m, v) => Math.max(m, Math.abs(v)), 0); });
  }, jacks);
  const knob = id => page.locator(`#panel [data-c=${id}]`).boundingBox().then(b => [b.x + b.width / 2, b.y + b.height / 2]);
  const item = id => page.locator(`.item[data-id=${id}] button`);

  await page.goto(STUDY);
  const n = await page.evaluate(() => { const e = RACK.state.engines.cogneuse; return [Object.keys(e.defaults).length, e.inputs.length, e.outputs.length, document.querySelectorAll('#panel [data-dir]').length]; });
  ok('the front has the 13 inputs and 7 outputs of the manual', n[1] === 13 && n[2] === 7 && n[3] === 20, n.join(' '));
  await page.click('#hit');
  await page.waitForFunction(() => COGNEUSE.live?.cables);
  await page.keyboard.press('Tab');
  await page.evaluate(() => document.activeElement.blur());
  await page.keyboard.press('Space');
  ok('the space bar strikes', (await peaks('out'))[0] > 2);
  await sleep(700);
  ok('it is silent again after the decay', (await peaks('out'))[0] < .1);
  await page.click('#play');
  await sleep(2600);
  const v = await peaks('out', 'waves', 'noise', 'falling', 'clock');
  ok('the pattern plays, and every tap carries its signal', v[0] > 2 && v[0] < 9 && v[1] > 2 && v[2] > 3.5 && v[2] < 8 && near(v[3], 5, .2) && v[4] === 5, v.map(x => x.toFixed(2)).join(' '));
  ok('the scope keeps the hits', await page.evaluate(() => COGNEUSE.hits.length > 3));
  await shot('cogneuse-study');

  await drag(await knob('drive'), (await knob('drive')).map((c, i) => c - 60 * i), 6);
  const drive = await page.evaluate(() => COGNEUSE.ctl.drive);
  ok('a knob turns with a drag', near(drive, .2 + 60 / 180, .03), drive);
  await page.locator('#panel [data-c=wave1]').click();
  ok('the wave key steps to the triangle', await page.evaluate(() => COGNEUSE.ctl.wave1) === 1);
  await page.locator('#panel [data-j=noise]').click();
  ok('a click on an output listens to it', await page.inputValue('#listen') === 'noise');
  await page.locator('#panel [data-j=gritcv]').click();
  ok('a click on an input patches cable 1', await page.evaluate(() => COGNEUSE.slots[0].to === 'gritcv' && COGNEUSE.slots[0].from === 'lfo'));
  const loop = await page.evaluate(async () => {
    // FALL into SCAN CV: a loop through the module. It must keep running.
    Object.assign(COGNEUSE.slots[0], { from: 'falling', to: 'scancv', depth: 1 });
    document.querySelector('#listen').dispatchEvent(new Event('change'));
    return true;
  });
  ok('sounds load', loop && await page.evaluate(async () => { for (const b of document.querySelectorAll('#sounds button')) { b.click(); if (b.getAttribute('aria-pressed') !== 'true') return false; } return true; }));

  /** How much the first 12 ms of the kept hits differ, as part of their size. */
  const differ = async () => {
    await page.evaluate(() => { COGNEUSE.hits.length = 0; });
    await page.waitForFunction(() => COGNEUSE.hits.length >= 6, null, { timeout: 9000 });
    return page.evaluate(() => {
      const h = COGNEUSE.hits.slice(1).map(x => x.slice(0, 576)), m = h[0].map((_, i) => h.reduce((s, x) => s + x[i], 0) / h.length);
      let d = 0, t = 0;
      for (const x of h) x.forEach((v, i) => { d += (v - m[i]) ** 2; t += v * v; });
      return Math.sqrt(d / t);
    });
  };
  await item('phase').nth(0).click();
  // Free oscillators can meet every hit at nearly the same phase for a while: about one window in fourteen stays under .3.
  let free = 0;
  for (let i = 0; i < 4 && free <= .3; i++) free = Math.max(free, await differ());
  await shot('cogneuse-free');
  await item('phase').nth(1).click();
  const locked = await differ();
  await shot('cogneuse-reset');
  ok('the card shows the attacks where the button is', await page.isVisible('.item[data-id=phase] canvas'));
  ok('the two versions of the attack show on the scope', free > .3 && locked < .1, `${free.toFixed(2)} against ${locked.toFixed(2)}`);
  await item('trigger').nth(1).click();
  ok('the split version adds a noise lane', await page.locator('#seq [aria-label^=noise]').count() === 16 && await page.evaluate(() => COGNEUSE.ctl.split));
  await item('trigger').nth(0).click();
  ok('and takes it away again', await page.locator('#seq [aria-label^=noise]').count() === 0);
  for (const id of ['scan', 'noise', 'tune', 'filter']) {
    await item(id).first().click();
    const [p] = await peaks('out');
    ok(`demo "${id}" sounds`, p > 1 && p < 13.5 && await page.evaluate(id => document.querySelector(`.item[data-id=${id}]`).classList.contains('now'), id), p.toFixed(1) + ' V');
  }
  // The untriggered drone shares a voice with the snare above. Start it on a fresh page
  // so the snare's envelope tail cannot be mistaken for a new hit at OUT.
  await page.reload();
  await item('drone').first().click();
  await page.waitForFunction(() => COGNEUSE.running && COGNEUSE.live?.cables);
  await sleep(300);
  const d = await peaks('waves', 'out');
  ok('the drone runs at WAVES with nothing at OUT', d[0] > 1 && d[1] < .3, d.map(x => x.toFixed(2)).join(' '));
  await item('drone').first().click();
  ok('a second press stops a demo', !await page.evaluate(() => COGNEUSE.running));
  const phone = watch(await context.newPage());
  await phone.setViewportSize({ width: 390, height: 844 });
  await phone.goto(STUDY);
  ok('a phone has no sideways scroll', await phone.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await phone.close();

  // ------------------------------------------------------------ the rack
  await page.click('#sounds [data-id=snare]');
  await page.click('#torack');
  await page.waitForFunction(() => window.RACK?.state.rack?.items.length === 3);
  let r = await rack();
  ok('a sound of the study opens in the rack', r.ctl.voice.grit === .8 && !('split' in r.ctl.voice) && r.cables.length === 2);
  // From a published copy the picture arrives after the module.
  ok('its picture is there', await page.waitForFunction(() => document.querySelector('.mod[data-u=voice] .face').naturalWidth === 975, null, { timeout: 8000 }).then(() => true, () => false));
  await page.goto(PAGE + '#cogneuse');
  await page.reload();
  await page.waitForFunction(() => window.RACK?.state.rack?.items.some(i => i.u === 'snare') && RACK.state.mods.get('clock')?.view);
  r = await rack();
  ok('the example has its six cables', r.cables.length === 6 && r.name.startsWith('Cogneuse · Kick and scanned snare'), r.name);
  await sleep(700);
  await page.click('#power');
  await page.waitForFunction(() => RACK.state.audio.on && RACK.state.mods.get('kick').audio);
  const level = (u, j, ms = 750) => page.evaluate(async ([u, j, ms]) => {
    const { audio, mods } = RACK.state, a = new AnalyserNode(audio.ctx, { fftSize: 32768 });
    mods.get(u).audio.out[j].connect(a);
    await new Promise(r => setTimeout(r, ms));
    const b = new Float32Array(32768);
    a.getFloatTimeDomainData(b);
    return b.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
  }, [u, j, ms]);
  await page.evaluate(() => { const s = RACK.state.mods.get('kick').api; s.audio.strike(true); });
  ok('the kick sounds in the rack', await level('kick', 'out') > 2);
  await page.evaluate(() => RACK.state.mods.get('snare').api.audio.strike(false));
  ok('the snare sounds with FALL patched into its own SCAN CV', await level('snare', 'out') > 2 && await level('mix', 'mainL') > .3);
  await drag(await jack('kick', 'noise'), await jack('snare', 'gritin'), 16);
  ok('an output takes a cable to another Cogneuse', (await rack()).cables.some(c => c.a.join() === 'kick,noise' && c.b.join() === 'snare,gritin'));
  await shot('cogneuse-rack');
});
