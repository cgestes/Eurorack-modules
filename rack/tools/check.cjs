#!/usr/bin/env node
/* Drive rack/index.html from disk in headless Chrome: build a rack with the mouse, patch it, and measure the sound.

   It needs playwright-core and an installed Chrome:

       NODE_PATH=/path/to/node_modules node rack/tools/check.cjs [folder for screenshots]

   The exit code is 1 when a check fails. */
const { PAGE, STORE, ok, near, run } = require('./harness.cjs');
const dB = x => 20 * Math.log10(Math.max(x, 1e-9));

run(async ({ browser, context, page, watch, answer, shot, rack, selected, box, centre, drag }) => {
  const find = async id => (await rack()).items.filter(i => i.id === id);
  const unit = () => page.evaluate(() => parseFloat(getComputedStyle(document.querySelector('#rack')).getPropertyValue('--u')));
  const saved = p => p.evaluate(key => Object.keys(JSON.parse(localStorage.getItem(key)).racks), STORE);
  /** Peak and RMS in volts on named jacks, over about 0.7 s. */
  const listen = (names, wait = 900) => page.evaluate(async ([names, wait]) => {
    const s = RACK.state, ctx = s.audio.ctx, buf = new Float32Array(32768), out = {};
    const taps = names.map(n => {
      const [u, dir, jack] = n.split('.'), a = new AnalyserNode(ctx, { fftSize: 32768 });
      (u === 'speaker' ? s.audio.speaker : s.mods.get(u).audio[dir][jack]).connect(a);
      return [n, a];
    });
    await new Promise(r => setTimeout(r, wait));
    for (const [n, a] of taps) {
      a.getFloatTimeDomainData(buf);
      let peak = 0, sq = 0;
      for (const v of buf) { peak = Math.max(peak, Math.abs(v)); sq += v * v; }
      out[n] = { peak, rms: Math.sqrt(sq / buf.length) };
      a.disconnect();
    }
    return out;
  }, [names, wait]);

  // ------------------------------------------------------------ build
  await page.goto(PAGE);
  await page.waitForTimeout(500);
  let r = await rack();
  ok('the fixture rack loads', r.items.length === 23 && r.cables.length === 6, `${r.items.length} modules, ${r.cables.length} cables`);
  const meter = (await page.textContent('#meter')).replace(/\s+/g, ' ');
  ok('HP meter', meter.includes('235 / 252') && meter.includes('17 free'), meter);
  const broken = await page.evaluate(() => [...document.images].filter(i => !i.complete || !i.naturalWidth).map(i => i.getAttribute('src')));
  ok('every picture loads', broken.length === 0, broken.join(' '));
  const missing = await page.evaluate(() => RACK_CATALOGUE.modules.filter(m => m.engine && !RACK.state.engines[m.engine]).map(m => m.id));
  ok('every engine named in the catalogue exists', missing.length === 0, missing.join(' '));
  await shot('build');

  // The gain laws against the tables in mixers/shared/circuits/README.md.
  const laws = await page.evaluate(() => {
    const L = RACK.state.engines.doseur.law, d = x => 20 * Math.log10(x);
    return { level: [0, .25, .5, .75, .9, 1].map(x => d(L.levelGain(x))), cv: [5, 4, 2.5, 1, .5, 0].map(v => d(L.cvGain(v))) };
  });
  ok('level knob law', [-101, -26.4, -14.4, -8.8, -5.3, 0].every((want, i) => near(laws.level[i], want, .06)), laws.level.map(x => x.toFixed(1)).join(' '));
  ok('VCA law', [0, -1.7, -4.6, -7.5, -24.9, -98.3].every((want, i) => near(laws.cv[i], want, .06)), laws.cv.map(x => x.toFixed(1)).join(' '));

  // Remove with the keyboard, undo.
  await page.mouse.click(...await centre('.mod[data-u=m10]'));
  ok('click selects', await selected() === 'm10' && (await page.textContent('#insp h3')) === 'Hazmat');
  ok('the inspector shows only text it was given', !/null|undefined/.test(await page.textContent('#insp')));
  ok('the mixer in the rack is the picture without its knobs, and its tile the whole picture',
    (await page.getAttribute('.mod[data-u=m22] .face', 'src')).endsWith('doseur-bare.webp') && (await page.getAttribute('.tile[data-id=doseur] img', 'src')).endsWith('doseur.webp'));
  await page.keyboard.press('Delete');
  ok('Delete removes', (await rack()).items.length === 22);
  await page.click('#undo');
  ok('undo restores', (await rack()).items.length === 23);

  // Expanders and their links.
  await page.mouse.click(...await centre('.mod[data-u=m2]'));
  ok('Nocturne beside Tapage is linked to it', /Linked to\s*Tapage in row 1/.test(await page.textContent('#insp dl')));
  await page.click('.tile[data-id=rastouille-x] .tb');
  const loose = (await find('rastouille-x')).at(-1);
  ok('an expander that must touch is linked to nothing away from its module',
    (await page.textContent('#insp dl')).includes('Nothing: it works directly right of a Rastouille') && await page.evaluate(u => RACK.state.mods.get(u).el.classList.contains('still'), loose.u));
  await page.click('.tile[data-id=doseur-cv] .tb');
  ok('a second Doseur CV finds the mixer taken', (await page.textContent('#insp dl')).includes('Nothing: add a Doseur'));
  await page.click('#undo');
  await page.click('#undo');

  // A module of the library selected, then a press on an empty part of the rack.
  await page.click('.tile[data-id=doseur] .tn');
  ok('a tile selects its module', (await page.textContent('#insp h3')) === 'Doseur' && await page.isVisible('[data-act=add]'));
  const empty = await box('.mod[data-u=m18]');
  await page.mouse.click(empty.x + empty.width + 60, empty.y + empty.height / 2);
  ok('a press on an empty part of the rack clears the inspector', (await page.textContent('#insp')).includes('Click a module') && !await page.isVisible('[data-act=add]'));

  // Several modules selected, and moved together. Row 1 is free from HP 67 on. Rows 0 and 2 are full.
  const u = await unit(), hp = 5.08 * u;
  const front = v => centre(`.mod[data-u=${v}]`);
  const click = async (v, shift) => { if (shift) await page.keyboard.down('Shift'); await page.mouse.click(...await front(v)); if (shift) await page.keyboard.up('Shift'); };
  const undo = async times => { while (times--) await page.click('#undo'); };
  /** Check where modules sit: "row:HP" of each, in the order given. */
  const sits = async (name, us, want, also = true) => {
    const items = (await rack()).items, got = us.map(v => { const i = items.find(o => o.u === v); return `${i.row}:${i.x}`; }).join(' ');
    ok(name, got === want && also, got);
  };
  await click('m17');
  await click('m18', true);
  ok('Shift-click adds a module to the selection', await selected() === 'm17,m18' && (await page.textContent('#insp h3')) === '2 modules'
    && await page.locator('.mod.sel').count() === 2 && await page.locator('.mod.sel .rm:visible').count() === 0);
  let c = await front('m18');
  await drag(c, [c[0] + 5 * hp, c[1]], 8, async () =>
    ok('a drag shows every module that moves', await page.locator('.ghost').count() === 2 && await page.locator('.mod.dragging').count() === 2));
  await sits('a drag on one of them moves them all, as far from each other as they were', ['m17', 'm18'], '1:66 1:70', await selected() === 'm17,m18');
  await page.keyboard.press('ArrowRight');
  await sits('the arrow keys nudge them together', ['m17', 'm18'], '1:67 1:71');
  await drag(await front('m17'), await front('m5'));
  await sits('they stay where they are when one of them has no room', ['m17', 'm18'], '1:67 1:71');
  await undo(2);
  await sits('each move of several is one step to undo', ['m17', 'm18'], '1:61 1:65', await selected() === 'm17,m18');
  await click('m17', true);
  ok('Shift-click takes a selected module out', await selected() === 'm18' && await page.locator('.mod.sel .rm:visible').count() === 1);
  await click('m17', true);
  await click('m17');
  ok('a plain click on one of several selects that one', await selected() === 'm17');

  // A box dragged from beside the modules.
  const rat = await box('.mod[data-u=m16]');
  await drag([empty.x + empty.width + 60, empty.y + empty.height * .7], [rat.x + rat.width / 2, rat.y + rat.height * .4], 8, async () =>
    ok('a box selects the modules it touches', await selected() === 'm16,m17,m18' && await page.isVisible('.pick'), await selected()));
  ok('and keeps them selected when it is let go', await selected() === 'm16,m17,m18' && !await page.isVisible('.pick'));
  await page.keyboard.press('ArrowRight');
  await page.keyboard.press('ArrowRight');
  await sits('three modules move as one', ['m16', 'm17', 'm18'], '1:55 1:63 1:67');
  await page.keyboard.press('ArrowUp');
  await sits('and stay out of a row that has no room for them', ['m16', 'm17', 'm18'], '1:55 1:63 1:67');
  await page.keyboard.press('Delete');
  ok('Delete removes all of them', (await rack()).items.length === 20 && await selected() === '');
  await undo(1);
  ok('and one undo brings them back', (await rack()).items.length === 23);
  await undo(2);

  // Modules of two rows. Without Doseur Send, row 2 has room at its end.
  await click('m23');
  await page.keyboard.press('Delete');
  await click('m18');
  await click('m22', true);
  c = await front('m22');
  await drag(c, [c[0] + 3 * hp, c[1]]);
  await sits('modules of two rows move together', ['m18', 'm22'], '1:68 2:63');
  await drag([c[0] + 3 * hp, c[1]], [c[0] + 17 * hp, c[1]]);
  await sits('and stop at the end of the case', ['m18', 'm22'], '1:79 2:74');
  await undo(3);
  await page.keyboard.press(process.platform === 'darwin' ? 'Meta+a' : 'Control+a');
  ok('the select-all key takes every module', (await selected()).split(',').length === 23 && (await page.textContent('#insp h3')) === '23 modules');
  const stamp = (await rack()).at;
  await page.keyboard.press('ArrowRight');
  ok('a full rack does not move', (await rack()).at === stamp);
  await page.keyboard.press('Escape');
  ok('Escape lets go of them', await selected() === '' && JSON.stringify((await rack()).items) === JSON.stringify(r.items));

  // A scroll bar of the stage is not the space around the rack: dragging it leaves the selection alone.
  for (let i = 0; i < 4; i++) await page.click('#zoomin');
  await page.evaluate(() => document.querySelector('#stage').scrollTo(0, 0));     // the zoom kept the middle, and m1 is in the corner
  await click('m1');
  const edge = await box('#stage'), bar = edge.x + edge.width - 6;
  await page.mouse.move(bar, edge.y + 40);
  await page.mouse.wheel(0, 30);                 // a bar that lies over the rack shows while the stage scrolls
  await page.waitForTimeout(120);
  await drag([bar, edge.y + 30], [bar, edge.y + 230], 8);
  const scrolled = await page.evaluate(() => document.querySelector('#stage').scrollTop);
  ok('dragging a scroll bar of the stage scrolls it and leaves the selection alone', scrolled > 200 && await selected() === 'm1', scrolled);
  await page.click('#zoomfit');
  await page.keyboard.press('Escape');

  // Add from the library, then drag it.
  await page.click('.tile[data-id=mini-duo] .tb');
  let [duo] = await find('mini-duo');
  ok('Add puts it in the free gap', duo && duo.row === 1 && duo.x === 67, duo);
  c = await centre(`.mod[data-u=${duo.u}]`);
  await drag(c, [c[0] + 9 * hp, c[1]]);
  [duo] = await find('mini-duo');
  ok('drag moves by whole HP', duo.x === 76, duo);
  await drag(await centre(`.mod[data-u=${duo.u}]`), await centre('.mod[data-u=m5]'));
  [duo] = await find('mini-duo');
  ok('a full row refuses the drop', duo.row === 1 && duo.x === 76, duo);
  await drag(await centre(`.mod[data-u=${duo.u}]`), [c[0] - 3 * hp, c[1]]);
  [duo] = await find('mini-duo');
  ok('a drop on a neighbour snaps to the nearest free place', duo.row === 1 && duo.x === 67, duo);

  // A blank dragged from the library, flipped.
  await page.click('[data-tab=blanks]');
  const blank = await page.evaluate(() => RACK_CATALOGUE.modules.find(m => m.collection === 'blanks' && m.hp === 2 && m.reverse && m.id !== 'la-vie-cest-bam-bam-2hp').id);
  const row1 = await box('.mod[data-u=m11]');
  await drag(await centre(`.tile[data-id=${blank}] .pic`), [row1.x + 82.5 * hp, row1.y + row1.height / 2], 20);
  let [bl] = await find(blank);
  ok('a tile dragged from the library lands where it is dropped', bl && bl.row === 1 && near(bl.x, 81, 1), bl);
  await page.mouse.click(...await centre(`.mod[data-u=${bl.u}]`));
  await page.click('[data-act=flip]');
  [bl] = await find(blank);
  ok('a blank flips to its reverse', bl.flip === true && (await page.getAttribute(`.mod[data-u=${bl.u}] img`, 'src')).endsWith('-rev.webp'));

  // An idea of one's own.
  await page.click('[data-tab=own]');
  await page.click('.tile[data-new]');
  await page.fill('#insp input >> nth=0', 'Test idea');
  await page.fill('#insp input[type=number]', '4');
  await page.click('#insp .btn.pri');
  r = await rack();
  const idea = r.ideas[0], placed = idea && r.items.find(i => i.id === idea.id);
  ok('a new idea holds space', idea && idea.hp === 4 && placed && placed.row === 1, placed);
  await page.fill('#insp input[type=number]', '6');
  await page.press('#insp input[type=number]', 'Tab');
  ok('an idea can be widened', (await rack()).ideas[0].hp === 6);
  await page.keyboard.type('two');
  await page.keyboard.press('Backspace');
  r = await rack();
  ok('the next field has the focus, and its keys are not shortcuts of the rack', await page.evaluate(() => document.activeElement.name) === 'note'
    && await page.inputValue('#insp textarea') === 'tw' && r.items.some(i => i.id === r.ideas[0].id));
  await page.fill('#insp input[type=number]', '40');
  await page.press('#insp input[type=number]', 'Tab');
  ok('but not into its neighbours', (await rack()).ideas[0].hp === 6);

  // Zoom.
  const fit = await unit();
  await page.click('#zoomin');
  ok('zoom in enlarges the rack', near(await unit(), fit * 1.25, .01), `${fit.toFixed(2)} to ${(await unit()).toFixed(2)} px per mm`);
  await page.click('#zoomfit');
  ok('Fit goes back', near(await unit(), fit, .01));

  // The case.
  await page.click('#rowsup');
  ok('add a row', (await rack()).rows === 4);
  await page.click('#rowsdown');
  await page.click('#rowsdown');
  ok('a row with modules cannot be removed', (await rack()).rows === 3);
  await page.selectOption('#hpsel', '60');
  ok('the case cannot shrink under its modules', (await rack()).hp === 84 && await page.inputValue('#hpsel') === '84');
  await page.keyboard.press('Escape');
  await shot('build-edited');

  // Saved in the browser, and carried by a link.
  const before = await rack();
  await page.reload();
  await page.waitForTimeout(400);
  ok('the rack survives a reload', JSON.stringify(await rack()) === JSON.stringify(before));
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', { value: { writeText: async t => { window.copied = t; } } }));
  await page.click('#share');
  const link = await page.evaluate(() => window.copied);
  const other = await (await browser.newContext()).newPage();
  watch(other);
  await other.goto(link);
  await other.waitForTimeout(400);
  const shared = await other.evaluate(() => JSON.parse(JSON.stringify(RACK.state.rack)));
  ok('a share link rebuilds the rack elsewhere', JSON.stringify({ ...shared, name: 0 }) === JSON.stringify({ ...before, name: 0 }) && shared.name === 'Full system 2', `${link.length} characters`);
  // A link whose rack has the wrong shape in places, then one with no rack in it.
  const b64 = v => Buffer.from(JSON.stringify(v)).toString('base64url');
  await other.goto('about:blank');
  await other.goto(`${PAGE}#rack=${b64({ name: 7, rows: 'two', items: [{ u: 'a', id: 'doseur', row: 'x' }, { u: 'b', id: 'gone' }, null], cables: 'none', ideas: 4, ctl: [1] })}`);
  await other.waitForTimeout(300);
  const odd = await other.evaluate(() => JSON.parse(JSON.stringify(RACK.state.rack)));
  ok('a link with a damaged rack opens what can be read', odd.name === 'Shared rack' && odd.items.length === 1 && odd.items[0].row === 0 && odd.rows === 3 && odd.cables.length === 0, odd);
  await other.goto('about:blank');
  await other.goto(`${PAGE}#rack=${b64({ items: 5 })}`);
  await other.waitForTimeout(300);
  ok('a link with no rack in it is refused', (await other.textContent('#toast')).includes('does not hold a rack') && await other.evaluate(() => RACK.state.rack.name) === 'Shared rack');
  await other.close();

  // The default rack of the catalogue, on a first visit.
  const first = watch(await (await browser.newContext({ viewport: { width: 1500, height: 940 } })).newPage());
  await first.goto(PAGE);
  await first.waitForTimeout(400);
  const real = await first.evaluate(() => {
    const want = RACK_CATALOGUE.defaultRack, got = RACK.state.rack, hp = i => RACK_CATALOGUE.modules.find(m => m.id === i.id).hp;
    const clash = got.items.filter(a => a.x + hp(a) > got.hp || a.row >= got.rows || got.items.some(b => b !== a && b.row === a.row && b.x < a.x + hp(a) && a.x < b.x + hp(b)));
    return { items: [got.items.length, want.items.length], cables: [got.cables.length, want.cables.length], clash: clash.map(i => i.u) };
  });
  ok('the default rack keeps all its modules and cables, and none overlap', real.items[0] === real.items[1] && real.cables[0] === real.cables[1] && !real.clash.length, real);
  await first.click('#views [data-v=play]');
  await first.click('#power');
  await first.waitForTimeout(1500);
  const heard = await first.evaluate(async () => {
    const a = new AnalyserNode(RACK.state.audio.ctx, { fftSize: 32768 }), buf = new Float32Array(32768);
    RACK.state.audio.speaker.connect(a);
    await new Promise(r => setTimeout(r, 800));
    a.getFloatTimeDomainData(buf);
    return Math.max(...buf.map(Math.abs));
  });
  ok('the default rack makes a sound', heard > .02 && heard < 1, heard.toFixed(2));
  await first.close();

  // Several racks: new, switch, export, import, delete.
  const menu = async label => { await page.click('#rackbtn'); await page.click(`#rackpop button:has-text("${label}")`); };
  await menu('New empty rack');
  r = await rack();
  ok('a new rack starts empty with the same case', r.name === 'New rack' && r.items.length === 0 && r.rows === 3 && r.hp === 84, r.name);
  await menu('Full system');
  ok('switching back finds the first rack as it was', JSON.stringify(await rack()) === JSON.stringify(before));
  await page.click('#rackbtn');
  const [file] = await Promise.all([page.waitForEvent('download'), page.click('#rackpop button:has-text("Export as a file")')]);
  await page.setInputFiles('#importfile', await file.path());
  await page.waitForTimeout(300);
  r = await rack();
  ok('an exported file imports as a new rack', r.name === 'Full system 2' && JSON.stringify({ ...r, name: 0 }) === JSON.stringify({ ...before, name: 0 }), `${file.suggestedFilename()} → ${r.name}`);
  await menu('Delete this rack');
  const names = await page.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('modul.arcore.rack.v1')).racks));
  ok('delete removes only that rack', names.join() === 'Full system,New rack' && (await rack()).name === 'Full system', names.join());
  await page.setInputFiles('#importfile', { name: 'broken.rack.json', mimeType: 'application/json', buffer: Buffer.from('{"items": 7}') });
  await page.waitForTimeout(200);
  ok('a file with no rack in it is refused', (await page.textContent('#toast')).includes('does not hold a rack') && (await saved(page)).join() === 'Full system,New rack');
  // Rename is not a step of undo.
  await page.keyboard.press('Escape');
  await page.mouse.click(...await centre('.mod[data-u=m10]'));
  await page.keyboard.press('Delete');
  answer('Renamed');
  await menu('Rename…');
  await page.click('#undo');
  r = await rack();
  ok('undo after a rename brings the module back and keeps the new name', r.name === 'Renamed' && r.items.some(i => i.u === 'm10') && (await saved(page)).join() === 'New rack,Renamed', await saved(page));
  answer('Full system');
  await menu('Rename…');

  // ------------------------------------------------------------ play
  await page.click('#views [data-v=play]');
  await page.dblclick('#power');
  await page.waitForTimeout(700);
  const live = await page.evaluate(() => ({ on: RACK.state.audio.on, t: RACK.state.audio.ctx.currentTime, n: [...RACK.state.mods.values()].filter(m => m.audio).length }));
  ok('two presses on Power start the sound once', live.on && live.t > .3 && live.n === 12, live);
  const notes = await page.locator('#pane .note').allTextContents();
  ok('the Patch pane includes the Duo added from the library', notes.length === 4 && notes.includes(
    await page.evaluate(() => RACK.state.engines['mini-duo'].hint)), notes);
  const voices = ['m12.out.o0', 'm13.out.o0', 'm13.out.o1', 'm13.out.o2', 'm14.out.o0', 'm8.out.o0'];
  let v = await listen([...voices, 'm22.out.mainL', 'm22.out.mainR', 'speaker']);
  ok('the six stand-in voices play', voices.every(n => v[n].peak > 2 && v[n].peak < 5.5), voices.map(n => v[n].peak.toFixed(1)).join(' '));
  ok('the mix reaches the main outputs and the speakers', v['m22.out.mainL'].rms > .3 && v['m22.out.mainR'].rms > .3 && v.speaker.peak > .02 && v.speaker.peak < 1,
    `L ${v['m22.out.mainL'].rms.toFixed(2)} V, R ${v['m22.out.mainR'].rms.toFixed(2)} V, speakers ${v.speaker.peak.toFixed(2)}`);
  /** The colours each Doseur light shows over 1.2 s. A light is dark between two hits of a drum. */
  const lights = () => page.evaluate(async () => {
    const seen = {};
    for (let i = 0; i < 40; i++) {
      for (const led of document.querySelectorAll('.mod[data-u=m22] [data-c^=sig], .mod[data-u=m22] [data-c^=meter]')) {
        const colour = /hw-(\w+)/.exec(led.children[1].getAttribute('fill'))?.[1];
        if (colour) (seen[led.dataset.c] ||= new Set()).add(colour);
      }
      await new Promise(r => setTimeout(r, 30));
    }
    return Object.fromEntries(Object.entries(seen).map(([k, v]) => [k, [...v].join('+')]));
  });
  let leds = await lights();
  ok('signal and output lights are green', Object.keys(leds).length === 8 && Object.values(leds).every(x => x === 'green'), leds);
  await shot('play');

  // Switches: all channels off but the first.
  for (const n of [2, 3, 4, 5, 6]) { const b = await box(`.mod[data-u=m22] [data-c=mode${n}]`); await page.mouse.click(b.x + b.width / 2, b.y + b.height * .3); }
  await page.waitForTimeout(300);
  leds = await lights();
  ok('muted channels turn red', leds.sig1 === 'green' && [2, 3, 4, 5, 6].every(n => leds['sig' + n] === 'red') && (await rack()).ctl.m22.mode4 === 'off', leds);
  v = await listen(['m22.in.in1L', 'm22.out.mainL', 'm22.out.mainR']);
  const level1 = dB(v['m22.out.mainL'].rms / v['m22.in.in1L'].rms);
  ok('one channel alone: the level knob sets its gain', near(level1, await page.evaluate(() => 20 * Math.log10(RACK.state.engines.doseur.law.levelGain(RACK.state.rack.ctl.m22.vol1))), .3), `${level1.toFixed(2)} dB`);
  ok('L feeds R while R is unplugged', near(v['m22.out.mainR'].rms, v['m22.out.mainL'].rms, .01 * v['m22.out.mainL'].rms));

  // Knobs with the mouse.
  const knob = async (mod, id) => centre(`.mod[data-u=${mod}] [data-c=${id}]`);
  c = await knob('m22', 'vol1');
  await drag(c, [c[0], c[1] + 260]);
  await page.waitForTimeout(150);
  v = await listen(['m22.out.mainL'], 800);
  ok('level knob dragged to zero closes the channel', (await rack()).ctl.m22.vol1 === 0 && v['m22.out.mainL'].peak < .001, v['m22.out.mainL'].peak.toExponential(1));
  await page.mouse.dblclick(...c);
  ok('double-click resets a knob', (await rack()).ctl.m22.vol1 === .75);

  // Doseur CV: balance knob, then a voltage on VCA CV.
  c = await knob('m21', 'bal1');
  await drag(c, [c[0], c[1] + 260]);
  await page.waitForTimeout(150);
  v = await listen(['m22.in.in1L', 'm22.out.mainL', 'm22.out.mainR']);
  const hard = { L: dB(v['m22.out.mainL'].rms / v['m22.in.in1L'].rms), R: dB(v['m22.out.mainR'].rms / v['m22.in.in1L'].rms) };
  ok('balance hard left closes the right side only', near(hard.L, -8.8, .3) && hard.R < -90, `L ${hard.L.toFixed(1)} dB, R ${hard.R.toFixed(0)} dB`);
  await page.mouse.dblclick(...c);
  await page.evaluate(() => {
    const cv = RACK.state.mods.get('m21').audio, src = new ConstantSourceNode(RACK.state.audio.ctx, { offset: 2.5 });
    src.connect(cv.in.vca1);
    src.start();
    cv.plugged('vca1', true);
    window.testCv = src;
  });
  v = await listen(['m22.in.in1L', 'm22.out.mainL']);
  const vca = dB(v['m22.out.mainL'].rms / v['m22.in.in1L'].rms) + 8.8;
  ok('2.5 V on VCA CV takes 4.6 dB off', near(vca, -4.6, .3), `${vca.toFixed(2)} dB`);
  await page.evaluate(() => { window.testCv.disconnect(); RACK.state.mods.get('m21').audio.plugged('vca1', false); });

  // Doseur Send.
  c = await knob('m23', 'aux1A');
  await drag(c, [c[0], c[1] - 260]);
  await page.waitForTimeout(150);
  v = await listen(['m22.out.mainL', 'm23.out.outAL', 'm23.out.outAR', 'm23.out.outBL']);
  ok('a send knob fully open copies the channel to its bus', near(v['m23.out.outAL'].rms, v['m22.out.mainL'].rms, .02 * v['m22.out.mainL'].rms) && near(v['m23.out.outAR'].rms, v['m23.out.outAL'].rms, .01) && v['m23.out.outBL'].peak === 0,
    `A ${v['m23.out.outAL'].rms.toFixed(3)} V, main ${v['m22.out.mainL'].rms.toFixed(3)} V`);

  // Cables with the mouse.
  await drag(await centre('.mod[data-u=m14] .jk[data-j=o0]'), await centre('.mod[data-u=m22] .jk[data-j=in1R]'), 20);
  r = await rack();
  ok('a cable dragged from an output to an input', r.cables.length === 7 && JSON.stringify(r.cables[6].a) === '["m14","o0"]' && JSON.stringify(r.cables[6].b) === '["m22","in1R"]', r.cables[6]);
  await page.waitForTimeout(200);
  v = await listen(['m22.out.mainL', 'm22.out.mainR', 'm14.out.o0']);
  ok('plugging R breaks the link from L', near(dB(v['m22.out.mainR'].rms / v['m14.out.o0'].rms), -8.8, .3), `${dB(v['m22.out.mainR'].rms / v['m14.out.o0'].rms).toFixed(2)} dB of the drone on R`);
  await shot('play-patched');
  c = await centre('.mod[data-u=m22] .jk[data-j=in1R]');
  await drag(c, [c[0] + 30, c[1] - 200], 20);
  ok('pulling a cable off an input removes it', (await rack()).cables.length === 6);
  const mid = await page.evaluate(() => {
    const p = document.querySelector('.cables .c[data-i="0"]'), q = p.getPointAtLength(p.getTotalLength() * .35).matrixTransform(p.getScreenCTM());
    return [q.x, q.y];
  });
  await page.mouse.dblclick(...mid);
  r = await rack();
  ok('double-click removes a cable', r.cables.length === 5 && !r.cables.some(k => k.b[1] === 'in1L'));
  await page.click('#undo');
  r = await rack();
  ok('undo brings the cable back, and leaves the knobs where they are', r.cables.length === 6 && r.ctl.m22.vol1 === .75 && r.ctl.m23.aux1A === 1, r.ctl.m22);

  // Mute timing, on a 1 kHz tone alone on the right side of channel 6.
  const ramp = await page.evaluate(async () => {
    const s = RACK.state, ctx = s.audio.ctx, mix = s.mods.get('m22'), rate = ctx.sampleRate;
    const osc = new OscillatorNode(ctx, { frequency: 1000 }), amp = new GainNode(ctx, { gain: 5 }), scope = new AnalyserNode(ctx, { fftSize: 32768 });
    osc.connect(amp).connect(mix.audio.in.in6R);
    osc.start();
    mix.audio.plugged('in6R', true);
    mix.audio.out.mainR.connect(scope);
    mix.api.set('mode1', 'off');
    mix.api.set('vol6', 1);
    const sleep = ms => new Promise(r => setTimeout(r, ms)), buf = new Float32Array(32768);
    /** Envelope in dB, one value per half millisecond, newest last. */
    const envelope = () => {
      scope.getFloatTimeDomainData(buf);
      const w = rate / 2000, out = [];
      for (let i = 0; i + w <= buf.length; i += w) { let p = 0; for (let j = i; j < i + w; j++) p = Math.max(p, Math.abs(buf[j])); out.push(20 * Math.log10(Math.max(p, 1e-7) / 5)); }
      return out;
    };
    const ms = (env, test) => env.findIndex(test) / 2;
    mix.api.set('mode6', 'on');
    await sleep(300);
    mix.api.set('mode6', 'off');
    await sleep(250);
    let e = envelope();
    const start = e.findLastIndex(x => x > -.3);
    e = e.slice(start);
    const close = { to20: ms(e, x => x < -20), to60: ms(e, x => x < -60) };
    await sleep(300);
    mix.api.set('mode6', 'on');
    await sleep(250);
    e = envelope();
    e = e.slice(e.findLastIndex(x => x < -80));
    const open = { to20: ms(e, x => x > -20), to3: ms(e, x => x > -3), to1: ms(e, x => x > -1) };
    osc.stop(); amp.disconnect(); scope.disconnect();
    mix.audio.plugged('in6R', false);
    return { close, open };
  });
  ok('mute closes like the circuit: −20 dB in 3.2 ms, −60 dB in 13.1 ms', near(ramp.close.to20, 3.2, 1.3) && near(ramp.close.to60, 13.1, 1.6), ramp.close);
  ok('and opens faster: −20 dB in 1.3 ms, −3 dB in 7 ms, −1 dB in 21.6 ms', near(ramp.open.to20, 1.3, 1.3) && near(ramp.open.to3, 7, 1.6) && near(ramp.open.to1, 21.6, 2), ramp.open);

  // A tab that is hidden gets no frames. The clock must go on.
  await page.evaluate(() => {
    Object.defineProperty(document, 'hidden', { get: () => true, configurable: true });
    window.keptFrames = window.requestAnimationFrame;
    window.requestAnimationFrame = () => 0;
  });
  await page.waitForTimeout(1500);
  v = await listen(['m1.out.a']);
  ok('Tapage keeps its pulses coming while the tab is hidden', v['m1.out.a'].peak > 4, `${v['m1.out.a'].peak.toFixed(1)} V`);
  await page.evaluate(() => { delete document.hidden; window.requestAnimationFrame = window.keptFrames; });

  // Structure changes while the sound is on.
  await page.click('#views [data-v=build]');
  ok('leaving Play switches the sound off', await page.evaluate(() => !RACK.state.audio.on && RACK.state.audio.ctx.state === 'suspended'));
  await page.click('#views [data-v=play]');
  await page.click('#power');
  await page.waitForTimeout(400);
  await page.evaluate(() => { const s = RACK.state; s.mods.get('m22').api.set('mode1', 'on'); });
  const send = await box('.mod[data-u=m23]');
  await page.mouse.click(send.x + send.width / 2, send.y + 7 * u);                 // on the title, clear of the knobs
  await page.click('[data-act=remove]');
  await page.waitForTimeout(300);
  v = await listen(['m22.out.mainL']);
  ok('removing an expander keeps the mixer playing', (await rack()).items.length === 25 && v['m22.out.mainL'].rms > .1, v['m22.out.mainL'].rms.toFixed(2));
  await page.click('#undo');
  await page.click('#views [data-v=stages]');
  await shot('stages');
  ok('Stages shows a tag on every module', await page.evaluate(() => [...document.querySelectorAll('.mod .tag')].every(t => getComputedStyle(t).display === 'grid')));

  // Two tabs on the same racks.
  const second = watch(await context.newPage());
  await second.goto(PAGE);
  await second.waitForTimeout(400);
  answer('Second');
  await second.click('#rackbtn');
  await second.click('#rackpop button:has-text("New empty rack")');
  await page.waitForTimeout(400);
  await page.click('#rowsup');                        // this tab saves after the other one did
  await page.click('#rackbtn');
  ok('a rack made in another tab is not lost, and shows in the menu here', (await saved(page)).join() === 'New rack,Full system,Second' && await page.isVisible('#rackpop button:has-text("Second")'), await saved(page));

  // The same rack open in both: each tab follows what the other changed last.
  await second.click('#rackbtn');
  await second.click('#rackpop button:has-text("Full system")');
  await second.waitForTimeout(400);
  const rows = (await rack()).rows, turned = () => page.locator('.mod[data-u=m22] g[transform^="rotate(-75)"]').count();
  const none = await turned();
  await second.click('#rowsup');
  await second.evaluate(() => RACK.state.mods.get('m22').api.set('vol1', .25));
  await page.waitForTimeout(800);
  r = await rack();
  ok('a row added and a knob turned on this rack in another tab show here', r.rows === rows + 1 && await page.locator('.rack .row').count() === rows + 1
    && r.ctl.m22.vol1 === .25 && none === 0 && await turned() === 1, `${r.rows} rows, level 1 at ${r.ctl.m22.vol1}`);
  await page.click('#rowsdown');
  await second.waitForTimeout(800);
  const theirs = await second.evaluate(() => ({ rows: RACK.state.rack.rows, drawn: document.querySelectorAll('.rack .row').length, vol1: RACK.state.rack.ctl.m22.vol1 }));
  ok('and the other tab follows the change made here after it', theirs.rows === rows && theirs.drawn === rows && theirs.vol1 === .25, theirs);
  await second.close();

  // The rack saves a change 300 ms after it. Leaving the page does not wait for that.
  await Promise.all([page.waitForURL('**/modules.html'), page.evaluate(() => {
    RACK.state.mods.get('m22').api.set('vol1', .6);
    document.querySelector('header a[href="modules.html"]').click();
  })]);
  await page.goto(PAGE);
  ok('a knob turned just before the page is left is saved', (await rack()).ctl.m22.vol1 === .6, (await rack()).ctl.m22.vol1);
});
