#!/usr/bin/env node
/* Drive rack/modules.html from disk in headless Chrome: open the list and every module, read every document and
   load every picture, then run the experiments of each bench and measure them with the Scope of the bench.
   What a text of rack/focus/ promises in figures is held to them here.

   It needs playwright-core and an installed Chrome:

       NODE_PATH=/path/to/node_modules node rack/tools/check-modules.cjs [folder for screenshots]

   The exit code is 1 when a check fails. It takes about three minutes: slow clocks need time to be measured. */
const { PAGE, STORE, ok, near, run } = require('./harness.cjs');
const MODULES = PAGE.replace(/index\.html$/, 'modules.html');
const BENCH = 'modul.arcore.bench.v1';
const fixed = (v, n = 2) => v == null ? '?' : (+v).toFixed(n);

// What a picture kept on another site gets for an answer: one transparent pixel.
const PIXEL = Buffer.from('R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==', 'base64');
const remote = src => /^https?:/.test(src);

run(async ({ context, page, watch, shot, sleep, jack, drag, centre }) => {
  // The check stays on this machine: some READMEs keep pictures on GitHub, and it has to pass without a network.
  await context.route(url => remote(url.href), route => route.fulfill({ contentType: 'image/gif', body: PIXEL }));
  const go = async (hash, wait = 80) => { await page.evaluate(h => { location.hash = h; }, hash); await sleep(wait); };
  /** Of these pictures, the ones that do not load. */
  const broken = list => page.evaluate(srcs => Promise.all(srcs.map(src => new Promise(done => {
    const i = new Image();
    i.onload = () => done(i.naturalWidth ? null : src);
    i.onerror = () => done(src);
    i.src = src;
  }))).then(all => all.filter(Boolean)), list);
  /** What the Scope reads, as [{ lo, hi, hz }] for its four channels. */
  const scope = () => page.evaluate(() => FOCUS.state.lab.scope);
  /** Set an experiment of the open module up with some controls changed, wait, and read the Scope. */
  const measure = (id, over, wait) => page.evaluate(async ([id, over, wait]) => {
    const s = FOCUS.state, x = s.experiments.find(e => e.id === id), set = JSON.parse(JSON.stringify(x.set || {}));
    for (const [u, values] of Object.entries(over)) set[u] = { ...set[u], ...values };
    await s.setUp({ ...x, set });
    await new Promise(r => setTimeout(r, wait));
    return s.lab.scope;
  }, [id, over, wait]);
  /** The bench: its modules from left to right, the number of its cables, whether the sound runs. */
  const order = () => page.evaluate(() => RACK.state.rack.items.map(i => i.u).join());
  const cables = () => page.evaluate(() => FOCUS.state.lab.cables().length);
  const powered = () => page.evaluate(() => RACK.state.audio.on);
  /** The cards of the list, and the experiments of the side. */
  const listed = () => page.locator('#list .mc').count();
  const experiments = () => page.locator('#side article.xp').count();
  const swing = c => c.hi - c.lo;
  /** A channel against channel 1, peak to peak, as the Scope prints it. */
  const dB = (s, c) => 20 * Math.log10(Math.max(swing(s[c]), 1e-9) / swing(s[0]));
  const show = s => s.map(c => `${fixed(c.lo)}…${fixed(c.hi)} V ${fixed(c.hz, 3)} Hz`).join(' | ');

  // ------------------------------------------------------------ the list
  await page.goto(MODULES);
  await sleep(500);
  const cat = await page.evaluate(() => ({
    modules: RACK_CATALOGUE.modules.map(m => ({ id: m.id, name: m.name, collection: m.collection, engine: !!RACK.state.engines[m.engine], idea: m.stage === 'idea', reverse: !!m.reverse })),
    collections: RACK_CATALOGUE.collections.map(c => c.id),
    // What docs.py wrote: a document for each tab of each module, the pictures of the galleries, the control maps.
    docs: Object.values(RACK_DOCS).reduce((n, shelf) => n + shelf.docs.length, 0),
    gallery: Object.values(RACK_DOCS).flatMap(shelf => shelf.pictures.map(p => p[0])),
    maps: Object.keys(RACK_DOCS).filter(id => RACK_DOCS[id].controls),
  }));
  let cards = await listed();
  ok('the list has a card for every module of the catalogue', cards === cat.modules.length, `${cards} of ${cat.modules.length}`);
  ok('grouped under the collections', await page.locator('#list .groups section').count() === cat.collections.length);
  ok('the bench instruments are not in the list', await page.locator('#list .mc[data-id^=bench-]').count() === 0);
  let bad = await broken(cat.modules.filter(m => !m.idea).flatMap(m => [`panels/${m.id}.webp`, ...(m.reverse ? [`panels/${m.id}-rev.webp`] : [])]));
  ok('every front has its picture', bad.length === 0, bad.join(' '));
  const marked = await page.evaluate(() => [...document.querySelectorAll('#list .mc')].filter(c => [...c.querySelectorAll('.has i')].some(i => i.textContent === 'bench')).map(c => c.dataset.id));
  ok('the cards say which modules have a bench', marked.join() === cat.modules.filter(m => m.engine).map(m => m.id).join(), marked.join(' '));
  await shot('modules-list');
  // Fronts share one scale unless a single plate is wider than the available row.
  const wall = await page.evaluate(() => {
    const list = document.querySelector('#list'), all = [...document.querySelectorAll('#list .mc')].map(c => ({ id: c.dataset.id, r: c.getBoundingClientRect() }));
    const gaps = all.slice(1).map((c, i) => [c.r, all[i].r]).filter(([b, a]) => b.top === a.top).map(([b, a]) => b.left - a.right);
    const tall = Math.max(...all.map(c => c.r.height)), row = list.querySelector('.cards').getBoundingClientRect().width;
    const off = all.filter(({ id, r }) => {
      const ratio = RACK.panelWidth(RACK_CATALOGUE.modules.find(m => m.id === id)) / 128.5;
      return Math.abs(r.height - Math.min(tall, row / ratio)) > .5 || Math.abs(r.width / r.height - ratio) > .002;
    }).map(c => c.id);
    return { tall, gap: Math.max(...gaps), first: all[0].r.bottom, wide: list.scrollWidth - list.clientWidth, off };
  });
  ok('fronts keep their proportions and full height up to the width of the row', wall.tall > 700 && wall.first <= 940 && !wall.off.length, wall);
  ok('and close together', wall.gap <= 5 && wall.wide <= 0, `${fixed(wall.gap)} px`);
  // The overlay of every front, the narrow ones near the right edge too, stays on the page.
  const lost = [];
  for (const m of cat.modules) {
    await page.hover(`#list .mc[data-id="${m.id}"]`);
    const tip = await page.evaluate(id => {
      const t = document.querySelector(`#list .mc[data-id="${id}"] .mt`), r = t.getBoundingClientRect(), l = document.querySelector('#list');
      return { w: r.width, h: r.height, in: r.left >= 0 && r.right <= l.clientWidth && l.scrollWidth <= l.clientWidth, name: t.querySelector('b').textContent };
    }, m.id);
    if (!(tip.w >= 250 && tip.h < 160 && tip.in && tip.name === m.name)) lost.push(`${m.id} ${JSON.stringify(tip)}`);
  }
  ok('pointing at a front lays a small overlay with its name over it', lost.length === 0, lost.join(' '));
  await page.mouse.move(700, 20);
  ok('which goes with the pointer', await page.locator('#list .mt:visible').count() === 0);

  await page.fill('#list input[type=search]', 'clock');
  cards = await listed();
  ok('the search narrows the list and keeps the focus', cards > 0 && cards < 8 && await page.locator('#list .mc[data-id=tapage]').count() === 1
    && await page.evaluate(() => document.activeElement?.type === 'search'), `${cards} cards for "clock"`);
  await page.fill('#list input[type=search]', 'no such module');
  ok('a search without a match says so', await listed() === 0 && /No module matches/.test(await page.textContent('#list')));
  await page.fill('#list input[type=search]', '');
  await page.click('#list [data-shelf=nlc]');
  cards = await listed();
  ok('a collection tab shows that collection alone', cards === cat.modules.filter(m => m.collection === 'nlc').length, `${cards} NLC cards`);
  await page.click('#list [data-shelf=all]');
  await page.click('#list .mc[data-id=triple-sloth]');
  await sleep(150);
  ok('a card opens its module', await page.evaluate(() => location.hash) === '#triple-sloth' && (await page.textContent('#side h1')) === 'Triple Sloth'
    && await page.evaluate(() => document.querySelector('#app').dataset.page) === 'module');
  await page.click('#crumbs a[title^=Next]');
  await sleep(100);
  const next = cat.modules[cat.modules.findIndex(m => m.id === 'triple-sloth') + 1];
  ok('next and back to the list', (await page.textContent('#side h1')) === next.name);
  await page.click('#crumbs a.btn');
  await sleep(100);
  ok('the list is as it was left', await page.evaluate(() => document.querySelector('#app').dataset.page) === 'list' && await listed() === cat.modules.length);

  // ------------------------------------------------------------ every module, every tab, every document
  const visits = [];
  for (const m of cat.modules) {
    visits.push(await page.evaluate(async id => {
      const tick = (ms = 40) => new Promise(r => setTimeout(r, ms));
      const C = RACK_CATALOGUE, m = C.modules.find(x => x.id === id), shelf = RACK_DOCS[id] || {}, problems = [], out = { id, problems, pictures: [], docs: 0, holes: 0 };
      const main = m.expands ? m.expands.of : id, engine = RACK.state.engines[m.engine];
      const side = document.querySelector('#side');
      /** What the page wrote without having it. Code may say such words. */
      const odd = box => { const text = box.cloneNode(true); for (const code of text.querySelectorAll('code,pre')) code.remove(); return /\bnull\b|\bundefined\b|\bNaN\b|\[object/.exec(text.textContent)?.[0]; };
      location.hash = '#' + id;
      await tick();
      if (side.querySelector('h1')?.textContent !== m.name) problems.push('no title');
      if (odd(side)) problems.push('About: ' + odd(side));
      const tabs = out.tabs = [...side.querySelectorAll('nav.tabs.big a')].map(a => a.getAttribute('href').split('/')[1] || 'about');
      // The stage: a bench around the module, or its picture.
      if (engine) {
        const us = [...document.querySelectorAll('#rack .mod')].map(e => e.dataset.u);
        if (!['source', 'scope', main, id].every(u => us.includes(u))) problems.push('bench: ' + us.join(' '));
        if (document.querySelector('#app').dataset.stage !== 'bench') problems.push('the bench is not shown');
      } else {
        const pics = [...document.querySelectorAll('#still .pic')];
        if (pics.length !== (m.reverse ? 2 : 1)) problems.push(`${pics.length} pictures on the stage`);
        for (const img of document.querySelectorAll('#still img')) { await img.decode().catch(() => {}); if (!img.naturalWidth) problems.push('stage picture ' + img.getAttribute('src')); }
        if (pics.some(p => p.getBoundingClientRect().height < 200)) problems.push('the stage picture is small');
        if (document.querySelectorAll('#still .hole').length !== (shelf.controls?.list.length || 0)) problems.push('hotspots');
        if (document.querySelectorAll('#rack .mod').length) problems.push('a bench behind the picture');
      }
      for (const tab of tabs.slice(1)) {
        location.hash = `#${id}/${tab}`;
        await tick();
        const sec = side.querySelector('section.tab');
        if (!sec.classList.contains('t-' + tab)) { problems.push(`tab ${tab} did not open`); continue; }
        if (odd(sec)) problems.push(`${tab}: ${odd(sec)}`);
        if (tab === 'panel') {
          out.holes = sec.querySelectorAll('table.holes tr').length;
          const want = shelf.controls ? shelf.controls.list.length : engine.jacks(m).length;
          if (out.holes !== want) problems.push(`${out.holes} holes listed for ${want}`);
        } else if (tab === 'views') {
          for (const v of sec.querySelectorAll('article.view')) if (!v.querySelector('svg.plot path[stroke]')) problems.push('a curve is empty: ' + v.dataset.v);
          if (!sec.querySelector('article.view')) problems.push('no curve');
        } else if (tab === 'bench') {
          out.experiments = [...sec.querySelectorAll('article.xp')].map(a => a.dataset.x);
        } else if (tab === 'pictures') {
          out.pictures.push(...[...sec.querySelectorAll('img')].map(i => i.getAttribute('src')));
          if (sec.querySelectorAll('img').length !== shelf.pictures.length) problems.push('pictures');
        } else if (tab === 'doc') {
          for (const [doc, name] of shelf.docs) {
            location.hash = `#${id}/doc/${doc}`;
            // The address changes the page a moment later. Until then the document before this one is still there.
            let box = null;
            for (let i = 0; i < 80 && !(side.dataset.at === `${id}/doc/${doc}` && (box = side.querySelector('.doc'))?.querySelector('.from')); i++) await tick(25);
            if (!box?.querySelector('.from')) { problems.push(`document ${doc} did not load: ${box?.textContent.slice(0, 80)}`); continue; }
            out.docs++;
            if (!box.querySelector('h3,h4,h5')) problems.push(`document ${doc} has no heading`);
            if (box.textContent.length < 300) problems.push(`document ${doc} is nearly empty`);
            // Markdown that the page did not understand stays on it as signs.
            const text = box.cloneNode(true);
            for (const code of text.querySelectorAll('code,pre')) code.remove();
            const raw = /\*\*[^\s*]|\]\(|^#{1,6} |<\/?(details|summary|img|br|a)\b/m.exec(text.textContent);
            if (raw) problems.push(`document ${doc} shows raw Markdown: ${text.textContent.slice(Math.max(0, raw.index - 30), raw.index + 40).replace(/\s+/g, ' ')}`);
            out.pictures.push(...[...box.querySelectorAll('img')].map(i => i.getAttribute('src')));
            // A link inside the page leads to a module of the catalogue, or to a heading of the document.
            for (const a of box.querySelectorAll('a[href^="#"]')) {
              const to = a.getAttribute('href').slice(1);
              const jump = a.dataset.jump, heading = jump != null && box.querySelector(`[data-anchor="${CSS.escape(jump)}"]`);
              if (!heading && !C.modules.some(x => x.id === (jump ?? to.split('/')[0]))) problems.push(`document ${doc}: link to ${to} leads nowhere`);
            }
            for (const a of box.querySelectorAll('a:not([href^="#"])')) {
              const href = a.getAttribute('href');
              if (!/^https?:\/\//.test(href) && !C.prototypes.some(p => p.href === href.split(/[?#]/)[0])) {
                problems.push(`document ${doc}: link ${href}`);
              }
            }
            if (shelf.docs.length > 1 && [...side.querySelectorAll('.tabs:not(.big) a.on')].map(a => a.textContent).join() !== name) problems.push(`document tab ${name} is not lit`);
          }
        }
      }
      return out;
    }, m.id));
  }
  const failing = visits.filter(v => v.problems.length);
  ok('every module opens, with every tab it has', failing.length === 0, failing.map(v => `${v.id}: ${v.problems.join('; ')}`).join(' || '));
  const withBench = visits.filter(v => v.tabs.includes('bench')).map(v => v.id);
  ok('a bench for each module an engine drives, a picture for the others', withBench.join() === cat.modules.filter(m => m.engine).map(m => m.id).join(), withBench.join(' '));
  const docs = visits.reduce((n, v) => n + v.docs, 0), holes = visits.reduce((n, v) => n + v.holes, 0);
  ok('the documents render', docs === cat.docs, `${docs} of ${cat.docs} documents on ${visits.filter(v => v.docs).length} modules`);
  ok('the control maps list their holes', cat.maps.every(id => visits.find(v => v.id === id)?.holes), `${holes} holes on ${visits.filter(v => v.holes).length} modules`);
  const pictures = [...new Set(visits.flatMap(v => v.pictures))], copies = pictures.filter(src => !remote(src));
  bad = await broken(copies);
  ok('every picture of the documents and the galleries loads', cat.gallery.every(src => copies.includes(src)) && copies.every(src => src.startsWith('docs/img/')) && bad.length === 0,
    `${copies.length} copies, ${pictures.length - copies.length} on other sites not looked at${bad.length ? ', missing: ' + bad.join(' ') : ''}`);

  // One of each kind, looked at.
  await go('#triple-sloth/panel');
  await page.hover('table.holes tr:has-text("APATHY CV")');
  const ring = await page.evaluate(() => {
    const spot = document.querySelector('#still .spot'), pic = document.querySelector('#still .pic');
    if (!spot) return null;
    const s = spot.getBoundingClientRect(), p = pic.getBoundingClientRect(), map = RACK_DOCS['triple-sloth'].controls, [, , x, y] = map.list.find(c => c[1] === 'APATHY CV');
    return { dx: (s.x + s.width / 2 - p.x) / p.width - x / map.width, dy: (s.y + s.height / 2 - p.y) / p.height - y / 128.5 };
  });
  ok('pointing at a hole of the control map rings it on the picture', ring && near(ring.dx, 0, .01) && near(ring.dy, 0, .01), ring);
  await page.mouse.move(5, 5);
  ok('and the ring goes with the pointer', await page.locator('.spot').count() === 0);
  await shot('modules-panel');
  await go('#arc-1hp');
  ok('a blank shows its front and its reverse', await page.locator('#still figure').count() === 2 && /Reverse/.test(await page.textContent('#still')));
  await go('#cisaille');
  ok('an idea shows its placeholder, and its documents', await page.locator('#still .ideaface').count() === 1 && await page.locator('#side nav a[href="#cisaille/doc"]').count() === 1);
  await go('#doseur/doc/doseur-circuit', 600);
  ok('a second document of a module opens from its tab', /Circuit/.test(await page.textContent('#side .tabs:not(.big) a.on')) && await page.locator('#side .doc table').count() > 0
    && /mixers\/shared\/circuits\/README\.md/.test(await page.textContent('#side .doc .from')));
  const held = await page.getAttribute('#side .doc a[href^="#doseur/doc/"]', 'href').catch(() => null);
  await go('#doseur-cv/doc', 600);
  ok('a link to another document opens it on the module that is open', held === '#doseur/doc/doseur' && await page.locator('#side .doc a[href="#doseur-cv/doc/doseur-circuit"]').count() > 0, held);
  await go('#doseur/doc/doseur-circuit', 300);
  await shot('modules-doc');
  await page.click('#side .doc a[data-jump="before-layout"]');
  await sleep(900);
  const jumped = await page.evaluate(() => {
    const side = document.querySelector('#side').getBoundingClientRect(), head = document.querySelector('#side .doc [data-anchor="before-layout"]').getBoundingClientRect();
    return { hash: location.hash, from: Math.round(head.top - side.top), tall: Math.round(side.height) };
  });
  ok('a link to a heading scrolls to it and leaves the address alone', jumped.hash === '#doseur/doc/doseur-circuit' && jumped.from >= 0 && jumped.from < jumped.tall / 2, jumped);
  // An address that cannot be read is the list, not an empty page.
  await go('#100%');
  ok('an address that is not one shows the list', await page.evaluate(() => document.querySelector('#app').dataset.page) === 'list' && (await listed()) === cat.modules.length);
  await go('#tapage/pictures', 300);
  await page.click('#side .gallery img >> nth=0');
  ok('a picture opens large', await page.locator('#lightbox img').count() === 1);
  await page.keyboard.press('Escape');
  ok('and Escape closes it', await page.locator('#lightbox img').count() === 0);

  // ------------------------------------------------------------ the bench: Doseur
  await go('#doseur/bench', 300);
  ok('a bench opens with the power off and its first experiment patched', !(await powered()) && (await cables()) === 3
    && await experiments() === 4, await page.textContent('#power'));
  await page.click('[data-x=level] button');
  await sleep(1300);
  let s = await scope();
  ok('Set up switches the power on and the Scope measures the Source: ±5 V at 220 Hz', await powered() && near(s[0].lo, -5, .01) && near(s[0].hi, 5, .01) && near(s[0].hz, 220, .1), show(s));
  ok('Doseur, level: fully open the mixer has a gain of 1', near(dB(s, 1), 0, .02), `${fixed(dB(s, 1))} dB`);
  const readout = await page.evaluate(() => [...document.querySelectorAll('.mod[data-u=scope] svg text')].map(t => t.textContent).filter(Boolean));
  ok('the Scope prints levels, frequency and the level against channel 1', ['±5.00 V', '220 Hz', '0.0 dB re CH1'].every(t => readout.includes(t)), readout.filter(t => /V$|Hz|dB/.test(t)).join(' · '));
  ok('the experiment that is set up is marked, and its cables are listed', await page.locator('article.xp.now[data-x=level]').count() === 1 && await page.locator('#side .pl li').count() === 3
    && /Source Oscillator → Doseur/.test(await page.textContent('#side .pl')), (await page.textContent('#side .pl')).slice(0, 60));
  await shot('modules-bench');
  let got = [];
  for (const [vol, want] of [[.75, -8.8], [.5, -14.4], [.25, -26.4]]) { s = await measure('level', { doseur: { vol1: vol } }, 1300); got.push([dB(s, 1), want]); }
  ok('Doseur, level: −8.8 dB at three quarters, −14.4 dB at half, −26.4 dB at a quarter', got.every(([is, want]) => near(is, want, .1)), got.map(g => fixed(g[0])).join(' '));

  // By hand: a cable dragged on the bench, a knob turned, a cable removed from the list.
  s = await measure('normal', {}, 1300);
  ok('Doseur, normal: the left jack feeds both sides', near(swing(s[0]), 10, .02) && near(swing(s[1]), 10, .02) && near(s[1].hz, 220, .1), show(s));
  await drag(await jack('source', 'noise'), await jack('doseur', 'in1R'));
  await sleep(1300);
  s = await scope();
  ok('a cable dragged from NOISE to In 1 R: noise on the right, the sine stays on the left', (await cables()) === 4 && near(s[0].hz, 220, .1) && !near(s[1].hz, 220, 20) && swing(s[1]) > 3, show(s));
  await page.click('#side .pl li >> nth=3 >> button.x');
  await sleep(1300);
  s = await scope();
  ok('that cable removed from the list: the sine is back on both sides', (await cables()) === 3 && near(s[1].hz, 220, .1), show(s));

  // A voltage that does not move never crosses a trigger level: the Scope draws it all the same.
  const steady = await page.evaluate(async () => {
    const s = FOCUS.state;
    await s.setUp({ id: 'steady', cables: [['source.cv', 'scope.ch1']], set: { source: { cv: 3 } } });
    await new Promise(r => setTimeout(r, 1200));
    return { read: s.lab.scope[0], drawn: !!RACK.state.mods.get('scope').view.data };
  });
  ok('the Scope reads and draws a steady voltage', steady.drawn && near(steady.read.lo, 3, .01) && near(steady.read.hi, 3, .01), steady);
  // A hair under zero is printed as zero, without a minus.
  const zero = await page.evaluate(async () => {
    const s = FOCUS.state;
    await s.setUp({ id: 'zero', cables: [['source.cv', 'scope.ch1']], set: { source: { cv: -.001 } } });
    await new Promise(r => setTimeout(r, 1200));
    return [...document.querySelectorAll('.mod[data-u=scope] svg text')].map(t => t.textContent).filter(t => / V$/.test(t));
  });
  ok('the Scope prints a voltage a hair under zero as 0.00 V', zero.includes('0.00 V') && !zero.some(t => /−0\.0+ /.test(t)), zero.join(' · '));
  await drag(await jack('source', 'noise'), await jack('scope', 'ch3'));
  const traces = await page.evaluate(() => {
    const jacks = RACK.state.engines.bench.jacks({ id: 'bench-scope' }), cables = RACK.state.rack.cables;
    return ['ch1', 'ch3'].map(id => [cables.find(c => c.b.join('.') === 'scope.' + id)?.c, jacks.find(j => j.id === id).color]);
  });
  ok('a cable into the Scope takes the colour of its trace, set up or dragged', traces.every(([is, want]) => is === want) && traces[0][0] !== traces[1][0], traces);

  // After a silence the Scope does not count the silence as a period.
  const back = await page.evaluate(async () => {
    const s = FOCUS.state, wait = ms => new Promise(r => setTimeout(r, ms)), source = RACK.state.mods.get('source').api;
    await s.setUp({ id: 'silence', cables: [['source.osc', 'scope.ch1']] });
    await wait(900);
    source.set('level', 0);
    await wait(2600);
    const silent = s.lab.scope[0].hz;
    source.set('level', 5);
    const read = [];
    for (let i = 0; i < 24; i++) { await wait(50); read.push(s.lab.scope[0].hz); }
    return { silent, read: [...new Set(read.filter(Boolean).map(hz => Math.round(hz)))] };
  });
  ok('the Scope reads no wrong frequency when a signal comes back after a silence', back.silent === 0 && back.read.length === 1 && back.read[0] === 220, back);
  // HOLD keeps the screen through a zoom, is not saved, and the screen says when the power is off.
  const screen = () => page.evaluate(() => { const v = RACK.state.mods.get('scope').view; return { drawn: !!v.data && !v.hint, says: v.hint, run: v.run, saved: RACK.state.rack.ctl.scope?.run ?? null }; });
  await page.mouse.click(...await centre('.mod[data-u=scope] [data-o=hold]'));
  await page.click('#benchbar button[title="Zoom in"]');
  await sleep(300);
  const frozen = await screen();
  ok('HOLD keeps the screen when the bench is zoomed, and is not saved with the bench', frozen.run === 'hold' && frozen.drawn && frozen.saved === null, frozen);
  await page.mouse.click(...await centre('.mod[data-u=scope] [data-o=run]'));
  await page.click('#benchbar button[title^="Fit"]');
  await sleep(300);
  ok('RUN draws again', (await screen()).drawn);
  await page.click('#power');
  await sleep(100);
  const dark = await screen();
  ok('the power switched off: the screen of the Scope says so at once', dark.says === 'power is off' && !dark.drawn && !(await powered()), dark);

  s = await measure('mute', {}, 1500);
  ok('Doseur, mute: the channel plays', near(swing(s[1]), 10, .05), show(s));
  s = await measure('mute', { doseur: { mode1: 'off' } }, 1500);
  ok('Doseur, mute: OFF is silence', swing(s[1]) < .001, show(s));
  await page.click('#power');
  await sleep(100);
  ok('and so does a screen that scrolls', (await screen()).says === 'power is off', await screen());
  s = await measure('clip', {}, 1300);
  const law = await page.evaluate(() => { const L = RACK.state.engines.doseur.law; return { clip: L.clip, peak: L.peak, send50: 20 * Math.log10(L.sendGain(.5)) }; });
  ok('Doseur, clip: three channels at full level stop at the rail', near(s[1].hi, law.clip, .02) && near(s[1].lo, -law.clip, .02), `${show(s)}, rail ${law.clip} V`);
  s = await measure('clip', { doseur: { vol3: 0 } }, 1300);
  ok('Doseur, clip: two channels make 10 V, round again and still over the red light', near(s[1].hi, 10, .02) && s[1].hi < law.clip && s[1].hi >= law.peak, `${fixed(s[1].hi)} V, red from ${law.peak} V`);

  // The curves follow the bench.
  await go('#doseur/views', 200);
  const dots = () => page.evaluate(() => [...document.querySelectorAll('article[data-v=level] .dot')].map(d => +d.getAttribute('cx')));
  let before = await dots();
  ok('the level curve has a dot for each of the six level knobs', before.length === 6 && await page.locator('article[data-v=mute] svg.plot path[stroke]').count() === 2
    && await page.locator('article[data-v=mute] .legend span').count() === 2, before.map(x => x.toFixed(0)).join(' '));
  const c = await centre('.mod[data-u=doseur] [data-c=vol2]');
  await drag(c, [c[0], c[1] + 60], 6);
  let after = await dots();
  ok('a level knob turned on the bench moves its dot', after[1] < before[1] - 20 && after[0] === before[0], `${before[1].toFixed(0)} to ${after[1].toFixed(0)}`);
  const plotBox = await page.locator('article[data-v=level] svg.plot').boundingBox();
  await page.mouse.move(plotBox.x + plotBox.width / 2, plotBox.y + plotBox.height / 2);
  const tip = await page.textContent('article[data-v=level] .tip');
  ok('the crosshair reads the curve', /%/.test(tip) && /dB/.test(tip) && await page.locator('article[data-v=level] .tip:not([hidden])').count() === 1, tip);
  await page.click('article[data-v=level] details.values summary');
  ok('and the values are there as a table', await page.locator('article[data-v=level] details[open] tbody tr').count() === 6 && /−14\.4 dB/.test(await page.textContent('article[data-v=level] table')));
  await shot('modules-curves');

  // A bench is kept: its cables, its controls, the expanders on it.
  await go('#doseur/bench', 200);
  await page.click('#benchbar [data-with=doseur-cv]');
  await sleep(200);
  ok('an expander is put on the bench from the toolbar', await page.locator('#rack .mod[data-u=doseur-cv]').count() === 1 && (await order()) === 'source,doseur-cv,doseur,scope');
  const patched = await cables();
  await go('');
  await go('#doseur/bench', 300);
  ok('the bench is as it was after a look at the list', patched > 0 && (await cables()) === patched && (await order()) === 'source,doseur-cv,doseur,scope'
    && await page.locator('article.xp.now[data-x=clip]').count() === 1, `${await cables()} of ${patched} cables`);
  // A knob turned just before the bench is left is saved with it. The rack would save it 300 ms later.
  const knob3 = await centre('.mod[data-u=doseur] [data-c=vol3]');
  await drag(knob3, [knob3[0], knob3[1] - 40], 4);
  const turned = await page.evaluate(() => { const v = RACK.state.rack.ctl.doseur.vol3; location.hash = ''; return v; });
  await sleep(60);
  const savedAt = await page.evaluate(key => JSON.parse(localStorage.getItem(key)).doseur.rack.ctl.doseur.vol3, BENCH);
  ok('a knob turned just before the bench is left is saved', turned > 0 && savedAt === turned, `${turned} turned, ${savedAt} saved`);
  await go('#doseur/bench', 300);
  await sleep(400);
  const kept = await page.evaluate(key => JSON.parse(localStorage.getItem(key)).doseur, BENCH);
  ok('the bench is saved in the browser, apart from the racks', kept.rack.items.length === 4 && kept.rack.ctl.doseur.vol2 < .75 && kept.experiment === 'clip', Object.keys(kept.rack.ctl).join(' '));
  await page.reload();
  await sleep(500);
  ok('a reload brings it back, with the power off', (await order()) === 'source,doseur-cv,doseur,scope'
    && (await page.evaluate(() => RACK.state.rack.ctl.doseur.vol2)) === kept.rack.ctl.doseur.vol2 && !(await powered()) && await page.locator('article.xp.now[data-x=clip]').count() === 1);
  await Promise.all([page.waitForEvent('load'), page.evaluate(() => { RACK.state.mods.get('doseur').api.set('vol3', .33); location.reload(); })]);
  await sleep(500);
  ok('a knob turned just before the page is reloaded is saved', (await page.evaluate(() => RACK.state.rack.ctl.doseur.vol3)) === .33);
  ok('the racks of the rack page are untouched', await page.evaluate(key => Object.keys(JSON.parse(localStorage.getItem(key)).racks).length, STORE) === 1);
  // The page was just loaded, so the sound takes a moment to start. Leaving the bench meanwhile keeps it off.
  const late = await page.evaluate(async () => {
    const s = FOCUS.state, starting = s.setUp(s.experiments.find(x => x.id === 'clip'));
    location.hash = '#doseur-send/bench';
    await starting;
    await new Promise(r => setTimeout(r, 500));
    return { at: location.hash, on: RACK.state.audio.on, context: RACK.state.audio.ctx?.state };
  });
  ok('a bench that is left while the sound starts stays silent', late.at === '#doseur-send/bench' && !late.on && late.context !== 'running', late);
  await go('#doseur/bench', 300);
  // Two tabs. Each keeps the bench it has open and leaves the other one alone.
  const other = watch(await context.newPage());
  await other.goto(MODULES + '#tapage/bench');
  await other.waitForTimeout(500);
  await measure('normal', {}, 300);
  await other.evaluate(async () => { const s = FOCUS.state; await s.setUp(s.experiments.find(x => x.id === 'transport')); });
  const both = await page.evaluate(key => { const b = JSON.parse(localStorage.getItem(key)); return [b.doseur?.experiment, b.tapage?.experiment]; }, BENCH);
  await other.evaluate(() => { location.hash = '#doseur/bench'; });
  await other.waitForTimeout(400);
  ok('two tabs keep their own benches, and each learns of the other one', both.join() === 'normal,transport' && await other.locator('article.xp.now[data-x=normal]').count() === 1, both.join(' '));
  await other.close();

  // ------------------------------------------------------------ Doseur CV and Doseur Send
  await go('#doseur-cv/bench', 300);
  ok('the bench of an expander has its module on it', (await order()) === 'source,doseur-cv,doseur,scope' && await experiments() === 3);
  got = [];
  for (const [cv, want] of [[5, 0], [2.5, -4.6], [1, -7.5], [.5, -24.9]]) { s = await measure('vca', { source: { cv } }, 1300); got.push([dB(s, 1), want]); }
  ok('Doseur CV, VCA: 0 dB at 5 V, −4.6 dB at 2.5 V, −7.5 dB at 1 V, −24.9 dB at 0.5 V', got.every(([is, want]) => near(is, want, .1)), got.map(g => fixed(g[0])).join(' '));
  s = await measure('vca', { source: { cv: 0 } }, 1300);
  const closed = swing(s[1]);
  s = await measure('vca', { source: { cv: -3 } }, 1300);
  ok('Doseur CV, VCA: silence at 0 V and below', closed < .001 && swing(s[1]) < .001, `${closed.toExponential(1)} V and ${swing(s[1]).toExponential(1)} V`);
  s = await measure('balance', {}, 1300);
  ok('Doseur CV, balance: at the centre both sides are at 0 dB', near(dB(s, 1), 0, .02) && near(dB(s, 2), 0, .02), `${fixed(dB(s, 1))} and ${fixed(dB(s, 2))} dB`);
  const texts = await page.evaluate(() => Object.fromEntries(FOCUS.state.experiments.map(x => [x.id, x.text])));
  s = await measure('balance', { 'doseur-cv': { bal1: .75 } }, 1300);
  let quoted = +/right side stays at 0 dB and the left side goes down: −([\d.]+) dB at three quarters/.exec(texts.balance)?.[1];
  ok('Doseur CV, balance: clockwise the right side stays and the left side goes down, by what the text says', near(dB(s, 2), 0, .02) && near(dB(s, 1), -quoted, .06), `left ${fixed(dB(s, 1))} dB, the text says −${quoted} dB`);
  s = await measure('balance', { 'doseur-cv': { bal1: 1 } }, 1300);
  ok('Doseur CV, balance: fully clockwise the left side is silent', swing(s[1]) < .001 && near(dB(s, 2), 0, .02), show(s));
  s = await measure('balcv', {}, 4600);
  ok('Doseur CV, balance CV: the LFO takes the noise to each side in turn', swing(s[0]) > 8 && swing(s[1]) > 8, show(s));
  s = await measure('balcv', { 'doseur-cv': { bal1: 1 }, source: { level: 0 } }, 4600);
  ok('and with the knob to the right and no LFO the left side is closed', swing(s[0]) < .001 && swing(s[1]) > 8, show(s));

  await go('#doseur-send/bench', 300);
  s = await measure('post', {}, 1300);
  ok('Doseur Send, post: a send fully open carries the channel at 0 dB', near(dB(s, 1), 0, .02), `${fixed(dB(s, 1))} dB`);
  s = await measure('post', { doseur: { vol1: .5 } }, 1300);
  ok('Doseur Send, post: the send follows the level knob', near(dB(s, 1), -14.4, .1), `${fixed(dB(s, 1))} dB`);
  s = await measure('post', { doseur: { mode1: 'off' } }, 1300);
  ok('Doseur Send, post: and the mute', swing(s[1]) < .001, show(s));
  s = await measure('post', { 'doseur-send': { aux1A: .5 } }, 1300);
  quoted = +/It is an audio pot: −([\d.]+) dB at half a turn/.exec(await page.evaluate(() => FOCUS.state.experiments[0].text))?.[1];
  ok('Doseur Send, post: half a turn of the send knob is what the text says', near(dB(s, 1), law.send50, .05) && near(-quoted, law.send50, .06), `${fixed(dB(s, 1))} dB, the text says −${quoted} dB`);
  s = await measure('buses', {}, 1300);
  ok('Doseur Send, buses: the sine alone on A, the noise alone on B, both on the main mix', near(swing(s[0]), 10, .02) && near(s[0].hz, 220, .1) && swing(s[1]) > 2 && swing(s[1]) < 4 && swing(s[2]) > 11, show(s));
  s = await measure('buses', { 'doseur-send': { aux1B: 1 } }, 1300);
  ok('Doseur Send, buses: Send B of channel 1 adds the sine to bus B', swing(s[1]) > 11, show(s));

  // ------------------------------------------------------------ Tapage and Nocturne
  await go('#tapage/bench', 300);
  ok('Tapage has five experiments, three of them with Nocturne', await experiments() === 5 && (await page.locator('#side article.xp .meta').allTextContents()).join() === Array(3).fill('With Nocturne on the bench').join());
  s = await measure('ratios', {}, 6500);
  ok('Tapage, ratios: A ×1, B ×2, C ×4 and F ÷2 at 120 BPM, pulses of 5 V', [2, 4, 8, 1].every((hz, i) => near(s[i].hz, hz, .01) && near(s[i].hi, 5, .01) && near(s[i].lo, 0, .01)), show(s));
  ok('and the Scope counts A by the minute', (await page.evaluate(() => [...document.querySelectorAll('.mod[data-u=scope] svg text')].map(t => t.textContent))).includes('120.0 a minute'));
  await shot('modules-tapage');
  s = await measure('transport', {}, 8600);
  ok('Tapage, transport: RUN holds 5 V and BAR fires every two seconds', near(s[0].lo, 5, .01) && near(s[0].hi, 5, .01) && near(s[2].hz, .5, .005) && near(s[2].hi, 5, .01), show(s));
  s = await measure('tempo', {}, 6500);
  const bench = await order();
  ok('Tapage, tempo: Nocturne comes on the bench, and +4 V on TEMPO is 120 BPM', bench === 'source,tapage,nocturne,scope' && near(s[0].hz, 2, .01), `${bench}; ${show(s)}`);
  s = await measure('tempo', { source: { cv: 5 } }, 6500);
  ok('Tapage, tempo: +5 V is 140 BPM', near(60 * s[0].hz, 140, .5), `${fixed(60 * s[0].hz, 1)} BPM`);
  s = await measure('follow', {}, 6500);
  ok('Tapage, follow: 24 pulses a beat at 100 BPM on CLK give 100 BPM', near(60 * s[0].hz, 100, .5), `${fixed(60 * s[0].hz, 1)} BPM`);
  s = await measure('night', {}, 6500);
  ok('Tapage, night: A four, J six, K five and L seven pulses in a bar', [2, 3, 2.5, 3.5].every((hz, i) => near(s[i].hz, hz, .01)), show(s));
  await go('#tapage/views', 200);
  const rows = await page.evaluate(() => [...document.querySelectorAll('article[data-v=clocks] svg.plot g g')].map(g => [g.querySelector('title').textContent, +g.getAttribute('opacity'), g.querySelector('path').getAttribute('d').split('M').length - 1]));
  ok('Tapage, curves: twelve clocks against three bars, with the pulses their ratios give', rows.length === 12 && /Clock A · ×1 · 4 pulses in a bar/.test(rows[0][0]) && rows[0][2] === 12 && rows[1][2] === 24 && rows[5][2] === 6
    && /Clock K · 5:4/.test(rows[10][0]) && rows[10][2] === 15 && rows.every(r => r[1] === 1), rows.map(r => r[2]).join(' '));
  await go('#nocturne/bench', 300);
  ok('Nocturne has the three experiments that need it, on a bench with Tapage', (await page.locator('#side article.xp').evaluateAll(list => list.map(a => a.dataset.x).join())) === 'tempo,follow,night'
    && (await order()) === 'source,tapage,nocturne,scope');

  // ------------------------------------------------------------ Rastouille and Rastouille X
  await go('#rastouille/bench', 300);
  /** For each experiment whose text names its patch: the name it says, and the name the player page gives that number. */
  const patches = () => page.evaluate(async () => {
    const view = FOCUS.state.lab.view('rastouille');
    await view.ready;
    const names = new Map(view.patches());
    return FOCUS.state.experiments.map(x => [/The patch is \*\*(.+?)\*\*/.exec(x.text)?.[1], names.get(x.set.rastouille.patch)]).filter(p => p[0]);
  });
  let named = await patches();
  ok('Rastouille: each text names the patch that its experiment loads', named.length === 3 && named.every(([said, is]) => said === is), named.map(p => p.join(' = ')).join(', '));
  s = await measure('free', {}, 7000);
  ok('Rastouille, free: four outputs move, inside ±5 V', s.every(c => swing(c) > 2 && c.lo >= -5 && c.hi <= 5), show(s));
  await shot('modules-rastouille');
  s = await measure('clock', {}, 12500);
  ok('Rastouille, clock: at 120 BPM LFO 1 takes two beats, the AD starts on every beat and LFO 4 takes four', [2, 1, 2, .5].every((hz, i) => near(s[i].hz, hz, .01)) && near(s[2].lo, 0, .01) && s[2].hi > 4.5, show(s));
  s = await measure('ping', {}, 9000);
  ok('Rastouille, ping: one envelope every two beats, a second one turned over, and an LFO restarted on every beat', [2, 1, 1, 2].every((hz, i) => near(s[i].hz, hz, .01)) && near(s[1].lo, 0, .01) && s[1].hi > 4.5 && near(s[2].hi, 0, .01) && s[2].lo < -4, show(s));
  s = await measure('cv', {}, 6500);
  const panel = await page.evaluate(() => RACK.state.rack.ctl.rastouille.panel?.ch[1]);
  ok('Rastouille, CV: channel 2 is set to CV mode without slew, and OUT 2 copies the square', panel?.[5] === 4 && panel[0] === 0 && panel[1] === 0 && panel[2] === 1
    && near(s[1].lo, -5, .01) && near(s[1].hi, 5, .01) && near(s[1].hz, 1, .005), `${show(s)}; channel 2: ${panel?.slice(0, 6).join(' ')}`);
  // A second set-up pressed before the first one is done gets its own panel, not the one of the first.
  const second = await page.evaluate(async () => {
    const s = FOCUS.state, by = id => s.experiments.find(x => x.id === id);
    s.setUp(by('cv'));
    await s.setUp(by('free'));
    await new Promise(r => setTimeout(r, 1500));
    const c = RACK.state.rack.ctl.rastouille;
    return { mode: c.panel ? RACK.state.engines.rastouille.channel(c.panel.ch[1]).mode : null, edit: c.edit ?? null };
  });
  ok('Rastouille: a set-up pressed right after another one keeps its own panel', second.mode !== 4 && second.edit === null, second);
  await measure('cv', {}, 2500);
  await go('#rastouille/views', 200);
  const marks = await page.locator('article[data-v=rate] .dot').count();
  ok('Rastouille, curves: the RATE lines, with a dot for each LFO, random and AD channel of the panel', marks === 3 && await page.locator('article[data-v=rate] svg.plot path[stroke]').count() === 2, `${marks} dots`);

  await go('#rastouille-x/bench', 300);
  ok('Rastouille X is live on its bench, over the frame of its Rastouille', (await order()) === 'source,rastouille,rastouille-x,scope'
    && await page.evaluate(() => RACK.state.mods.get('rastouille').el.classList.contains('over') && !RACK.state.mods.get('rastouille-x').el.classList.contains('still')));
  named = await patches();
  ok('Rastouille X: and so do its texts', named.length === 2 && named.every(([said, is]) => said === is), named.map(p => p.join(' = ')).join(', '));
  // Nobody pressed Set up here. The bench came with its first experiment, MOD knobs and all, and the power is off.
  await sleep(600);
  const first = await page.evaluate(() => { const c = RACK.state.rack.ctl.rastouille, ch = (c.panel?.ch || []).map(RACK.state.engines.rastouille.channel); return { mod: [ch[0]?.mod, ch[3]?.mod], edit: c.edit ?? null }; });
  ok('Rastouille X: the bench opens with the panel its first experiment describes', first.mod.join() === '1,0' && first.edit === null && !(await powered())
    && await page.locator('article.xp.now[data-x=mod]').count() === 1, first);
  // The first thing this bench does after that is to switch on with a steady voltage in CV 5.
  s = await measure('split', { scope: { time: 2 } }, 2200);
  ok('Rastouille X, split: +2 V on CV 5 puts OUT 1 and 2 at +1 V, OUT 3 and 4 at −1 V', [1, 1, -1, -1].every((v, i) => near(s[i].lo, v, .002) && near(s[i].hi, v, .002)), show(s));
  s = await measure('split', { scope: { time: 2 }, source: { cv: .2 } }, 2200);
  ok('Rastouille X, split: the outputs stop on semitones', near(s[0].hi, 1 / 12, .002) && near(s[3].hi, -1 / 12, .002), show(s));
  await drag(await jack('source', 'gate'), await jack('rastouille-x', 'cv6'));
  await sleep(1800);
  s = await scope();
  ok('Rastouille X, split: a cable in CV 6 takes OUT 3 and 4 away from CV 5', (await cables()) === 6 && near(s[0].hi, 1 / 12, .002) && near(s[2].hi, 0, .002) && near(s[3].lo, 0, .002), show(s));
  s = await measure('mod', {}, 9500);
  const free = s.map(c => c.hz);
  s = await measure('mod', { source: { cv: 1 } }, 11500);
  ok('Rastouille X, MOD: +1 V on CV 5 doubles the rate of LFO 1 and halves that of LFO 4', near(s[0].hz / free[0], 2, .02) && near(s[1].hz / free[1], .5, .01), `${fixed(free[0], 3)} to ${fixed(s[0].hz, 3)} Hz, ${fixed(free[1], 3)} to ${fixed(s[1].hz, 3)} Hz`);

  // X and J sit in the same place, directly right of Rastouille. The bench takes one of them at a time.
  await go('#rastouille/bench', 300);
  const seats = [];
  for (const id of ['rastouille-x', 'rastouille-j', 'rastouille-x']) {
    if (!(await page.locator(`#rack .mod[data-u=${id}]`).count())) await page.click(`#benchbar [data-with=${id}]`);
    await sleep(500);
    seats.push(await order());
  }
  ok('X and J take turns beside Rastouille: the one that comes on the bench sends the other off',
    seats.join(' ') === 'source,rastouille,rastouille-x,scope source,rastouille,rastouille-j,scope source,rastouille,rastouille-x,scope', seats.join(' '));
  await go('#rastouille-j/bench', 600);
  const stick = await page.evaluate(() => ({ live: !RACK.state.mods.get('rastouille-j').el.classList.contains('still'),
    offered: [...document.querySelectorAll('#benchbar [data-with]')].map(b => b.dataset.with).join() }));
  ok('Rastouille J is live on its bench, directly right of its Rastouille, and X is not offered beside it',
    (await order()) === 'source,rastouille,rastouille-j,scope' && stick.live && stick.offered === '', { order: await order(), ...stick });

  // A module nobody wrote an experiment for has its bench all the same. Cogneuse, patched by hand.
  await go('#cogneuse/bench', 300);
  const bare = [await order(), await experiments(), await cables()].join(' ');
  await drag(await jack('source', 'clock'), await jack('cogneuse', 'trig'));
  await drag(await jack('cogneuse', 'out'), await jack('scope', 'ch1'));
  await page.click('#power');
  await sleep(2500);
  s = await scope();
  ok('Cogneuse has a bench without an experiment, and sounds when the clock of the Source is patched into TRIG by hand',
    bare === 'source,cogneuse,scope 0 0' && (await cables()) === 2 && await powered() && swing(s[0]) > .5, `${bare}; ${show(s)}`);
  await page.click('#power');
  await sleep(200);

  // ------------------------------------------------------------ the stand-in voices, every experiment, leaving
  for (const id of ['clonk', 'bongo-fury', 'wavefreaker', 'hypster']) {
    await go(`#${id}/bench`, 300);
    s = await measure('standin', {}, 2200);
    const wired = await page.evaluate(() => [FOCUS.state.lab.cables().length, FOCUS.state.experiments[0].cables.length]);
    ok(`${id}: the stand-in experiment patches its cables and the Scope sees the voice`, wired[0] === wired[1] && swing(s[0]) > .5, `${wired[0]} cables; ${show(s)}`);
  }
  // No experiment names a jack or a module that is not there: the rack would drop the cable without a word.
  const loose = [];
  for (const id of withBench) {
    await go(`#${id}/bench`, 150);
    loose.push(...await page.evaluate(async id => {
      const out = [], s = FOCUS.state;
      for (const x of s.experiments) {
        await s.setUp(x);
        const on = new Set(RACK.state.rack.items.map(i => i.u)), cables = s.lab.cables().length;
        if (cables !== x.cables.length) out.push(`${id}/${x.id}: ${cables} of ${x.cables.length} cables`);
        for (const u of Object.keys(x.set || {})) if (!on.has(u)) out.push(`${id}/${x.id}: sets ${u}, which is not on the bench`);
        if (!RACK.state.audio.on) out.push(`${id}/${x.id}: the power is off`);
      }
      return out;
    }, id));
  }
  ok('every experiment keeps all its cables and sets only what is on its bench', loose.length === 0, loose.join('; '));
  await go('');
  ok('back on the list the sound is off and the bench is empty', !(await powered()) && (await page.evaluate(() => RACK.state.rack.items.length)) === 0
    && await listed() === cat.modules.length);

  // ------------------------------------------------------------ narrow, and the way from the rack page
  await page.setViewportSize({ width: 760, height: 900 });
  await go('#doseur/bench', 300);
  const narrow = await page.evaluate(() => ({ wide: document.documentElement.scrollWidth - innerWidth, front: document.querySelector('.mod[data-u=doseur]').getBoundingClientRect(), stage: document.querySelector('#stage').getBoundingClientRect(), side: document.querySelector('#side').getBoundingClientRect() }));
  ok('on a narrow window the module fills the stage above the text, and nothing sticks out', narrow.wide <= 0 && narrow.front.height > 600 && narrow.front.left >= 0 && narrow.front.right <= 760 && narrow.side.top >= narrow.stage.bottom - 1 && narrow.side.width > 300,
    `front ${Math.round(narrow.front.width)} by ${Math.round(narrow.front.height)} px`);
  await shot('modules-narrow');
  await page.setViewportSize({ width: 1500, height: 940 });
  await sleep(300);
  const fit = await page.evaluate(() => RACK.state.unit);
  await page.click('#benchbar button[title="Zoom in"]');
  const zoomed = await page.evaluate(() => RACK.state.unit);
  ok('Zoom in grows the bench from the size the window gave it', near(zoomed / fit, 1.25, .01), `${fixed(fit)} to ${fixed(zoomed)} px a mm`);
  await page.goto(PAGE);
  await sleep(500);
  ok('the rack page links to the modules page', await page.locator('header a[href="modules.html"]').count() === 1);
  await page.mouse.click(...await centre('.mod[data-u=m22]'));
  const deep = await page.getAttribute('#insp a.btn.link >> nth=0', 'href');
  ok('and the inspector of a module to its page', deep === 'modules.html#doseur', deep);
  ok('the inspector links to the module prototypes', await page.locator('#insp a[href="modules.html#doseur/prototypes"]').count() === 1);
  await page.click('#insp a[href="modules.html#doseur"]');
  await sleep(600);
  ok('which opens that module', /modules\.html#doseur$/.test(page.url()) && (await page.textContent('#side h1')) === 'Doseur' && await page.locator('#rack .mod[data-u=doseur]').count() === 1);
});
