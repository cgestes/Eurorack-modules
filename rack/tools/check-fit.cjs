#!/usr/bin/env node
/* How large the modules page shows its modules, on a computer, a phone and a tablet, and what a finger can do there:
   open a module at its front, come back to the same place, swipe the bench and patch it.

       NODE_PATH=/path/to/node_modules node rack/tools/check-fit.cjs [folder for screenshots]

   The exit code is 1 when a check fails. It takes about thirty seconds. */
const { PAGE, ok, near, on, run } = require('./harness.cjs');
const MODULES = PAGE.replace(/index\.html$/, 'modules.html');

run(async ({ browser, watch }) => {
  const open = async (width, height, touch, hash = '') => {
    const context = await browser.newContext({ viewport: { width, height }, hasTouch: touch, isMobile: touch });
    const page = watch(await context.newPage()), does = on(page);
    await page.goto(MODULES + hash);
    await does.sleep(500);
    return {
      ...does, page, context,
      go: async (h, wait = 120) => { await page.evaluate(h => { location.hash = h; }, h); await does.sleep(wait); },
      sideways: () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth),
      /** A front on the bench, against the stage it is in: how tall, how far off the middle, what of it the stage cuts off, and what is under the window. */
      front: u => page.evaluate(u => {
        const f = document.querySelector(`.mod[data-u="${u}"]`).getBoundingClientRect(), s = document.querySelector('#stage').getBoundingClientRect();
        return { tall: Math.round(f.height), off: Math.round(f.left + f.width / 2 - s.left - s.width / 2),
          cut: Math.round(Math.max(0, s.left - f.left, f.right - s.right, s.top - f.top, f.bottom - s.bottom)), under: Math.round(Math.max(0, f.bottom - innerHeight)) };
      }, u),
      benches: () => page.evaluate(() => RACK_CATALOGUE.modules.filter(m => RACK.state.engines[m.engine]).map(m => m.id)),
    };
  };

  const computer = async () => {
    const { page, go, front, benches, shot, sleep } = await open(1500, 940, false, '#doseur');
    const side = () => page.isVisible('#side'), unit = () => page.evaluate(() => RACK.state.unit);
    const whole = async m => { const all = await Promise.all(['source', m, 'scope'].map(front)); return all.every(f => f.cut === 0 && f.under === 0); };
    const alone = await front('doseur');
    ok('computer: a bench takes the window, with the side closed', !(await side()) && alone.tall > 740 && await whole('doseur'), alone);
    await page.focus('.toDetails');
    await page.keyboard.press('Enter');
    await sleep(150);
    ok('Details opens the side, and the whole bench stays in view', await side() && (await front('doseur')).tall > 530 && await whole('doseur'), await front('doseur'));
    await page.keyboard.press('Enter');
    ok('the button keeps the focus: the same key closes it', !(await side()));
    await page.click('.toDetails');
    await go('#tapage');
    ok('and it stays open on the next module', await side());
    await page.click('.toDetails');
    await go('#doseur/views');
    ok('an address with a tab opens it', await side() && await page.isVisible('#side article.view'));
    await go('#doseur');
    ok('the About tab does not close it', await side());
    await page.click('.toDetails');
    await go('#triple-sloth');
    await page.reload();
    await sleep(300);
    ok('a front that leaves room has its text beside it', await side() && await page.evaluate(() => document.querySelector('#still .pic').getBoundingClientRect().height) > 780);
    const small = [];
    for (const id of await benches()) { await go('#' + id); const f = await front(id); if (f.tall < 550 || !(await whole(id))) small.push(`${id} ${f.tall}`); }
    ok('every module with a bench stands at least 550 px tall, with the Source and the Scope in view', small.length === 0, small.join(', '));
    await go('#doseur');
    const from = await unit();
    await page.click('#benchbar button[title="Zoom in"]');
    const zoomed = await front('doseur'), to = await unit();
    ok('Zoom in keeps the middle of the bench in the middle', to > from * 1.2 && Math.abs(zoomed.off) < 1.3 * Math.abs(alone.off) + 4, `${zoomed.off} px, from ${alone.off}`);
    await shot('fit-computer');
    await page.click('#benchbar button[title^="Fit"]');

    // The side opens by itself only when the module stands as tall without it.
    const wrong = [];
    for (const [w, h] of [[1000, 800], [1280, 800], [1500, 940], [2560, 1300]]) {
      await page.setViewportSize({ width: w, height: h });
      for (const id of ['doseur', 'compactor-12hp', 'derailleur', 'cisaille', 'triple-sloth', 'dumpster-fire-20hp']) {
        await go('');
        await page.reload();
        await go('#' + id, 200);
        const tall = () => page.evaluate(() => Math.round(document.querySelector('#app').dataset.stage === 'bench' ? RACK.state.unit * 128.5 : document.querySelector('#still .pic').getBoundingClientRect().height));
        const opens = await side(), first = await tall();
        await page.click('.toDetails');
        await sleep(100);
        const other = await tall(), [withText, without] = opens ? [first, other] : [other, first];
        if (opens !== withText >= without) wrong.push(`${id} at ${w}: ${opens ? 'open' : 'closed'}, ${withText} px with the text and ${without} without`);
      }
    }
    ok('the side opens by itself where the module stands as tall with it, and only there', wrong.length === 0, wrong.join('; '));

    // A scroll bar that takes room, and came and went with the size of the module, would size it again and again.
    await page.addStyleTag({ content: '::-webkit-scrollbar{width:15px;height:15px}' });
    const turns = [];
    for (const [hash, w, heights] of [['#doseur', 800, [570, 576, 582]], ['#dumpster-fire-20hp', 800, [620, 626, 632]], ['#doseur', 900, [626, 632, 638]]]) {
      await go(hash);
      for (const h of heights) {
        await page.setViewportSize({ width: w, height: h });
        await sleep(100);
        const n = await page.evaluate(() => new Promise(done => {
          let n = -1, last = '';
          const t0 = performance.now(), look = () => {
            const u = document.querySelector('#rack').style.getPropertyValue('--u') + document.querySelector('#still').style.getPropertyValue('--u');
            if (u !== last) { n++; last = u; }
            if (performance.now() - t0 < 250) requestAnimationFrame(look); else done(n);
          };
          look();
        }));
        if (n) turns.push(`${hash} at ${w} by ${h}: ${n}`);
      }
    }
    ok('a narrow window with scroll bars settles on one size', turns.length === 0, turns.join(', '));
  };

  const phone = async () => {
    const { page, context, go, front, benches, shot, sleep, sideways, jack, box } = await open(390, 664, true);
    const y = () => page.evaluate(() => Math.round(scrollY)), left = () => page.evaluate(() => Math.round(document.querySelector('#stage').scrollLeft));
    const wall = await page.evaluate(() => { const r = [...document.querySelectorAll('#list .mc')].slice(0, 2).map(c => c.getBoundingClientRect()); return { row: r[0].top === r[1].top, tall: Math.round(r[0].height), right: Math.round(r[1].right), bar: document.querySelector('header.bar').offsetHeight }; });
    ok('phone: two fronts side by side, large, under a bar of one line', wall.row && wall.tall > 480 && wall.right <= 390 && wall.bar < 60 && await sideways() <= 0, wall);
    await shot('fit-phone-list');
    const to = async at => { await page.evaluate(at => scrollTo(0, at), at); await sleep(80); }, back = async () => { await page.goBack(); await sleep(250); };
    const lost = [];
    for (const id of ['doseur-cv', 'tapage', 'triple-sloth', 'gargler', 'waste-sorter-24hp']) {
      await page.evaluate(id => document.querySelector(`#list .mc[data-id="${id}"]`).scrollIntoView({ block: 'center' }), id);
      await sleep(80);
      const was = await y();
      await page.tap(`#list .mc[data-id="${id}"]`);
      await sleep(200);
      const opened = await y(), hash = await page.evaluate(() => location.hash);
      await back();
      if (hash !== '#' + id || opened !== 0 || !near(await y(), was, 1)) lost.push(`${id}: ${was} opened at ${opened}, back at ${await y()}`);
    }
    ok('a tap opens a module at its front, and Back returns to the same place', lost.length === 0, lost.join('; '));

    // Each page keeps its own place, whichever way it is left and found again.
    const list = await y(), places = [];
    await page.tap('#list .mc[data-id="waste-sorter-24hp"]');
    await sleep(200);
    await to(500);
    await sleep(250);
    await back();
    places.push(['the list', list, await y()]);
    await page.goForward();
    await sleep(250);
    places.push(['the module, by Forward', 500, await y()]);
    await back();
    places.push(['the list again', list, await y()]);
    await to(0);
    await page.tap('.toOrders');
    await sleep(200);
    await to(300);
    await sleep(250);
    await go('');
    places.push(['the top of the list, by its address', 0, await y()]);
    await back();
    places.push(['the orders', 300, await y()]);
    await go('#doseur/doc', 600);
    await to(1500);
    const link = '#side .md.doc a[href^="#"]:not([data-jump])', linked = await page.locator(link).count();
    if (!linked) await page.evaluate(() => document.querySelector('#side .md.doc').append(Object.assign(document.createElement('a'), { href: '#tapage', textContent: 'Tapage' })));
    await page.evaluate(link => document.querySelector(link).click(), link);
    await sleep(250);
    const away = await page.evaluate(() => location.hash);
    await back();
    places.push([`a document, from ${away}`, 1500, await y()]);
    ok('every page is found again where it was left', away !== '#doseur/doc' && places.every(([, a, b]) => near(a, b, 1)), places.map(p => p.join(' ')).join(', '));
    await go('#orders');
    const search = await page.evaluate(() => { const s = getComputedStyle(document.querySelector('#orders input')); return [s.fontSize, s.height]; });
    ok('the search of the orders is as large as the others', search.join() === '16px,36px', search);

    const small = [];
    for (const id of await benches()) { await go('#' + id); const f = await front(id); if (f.tall < 380 || f.cut || f.under || !near(f.off, 0, 2) || await sideways() > 0) small.push(`${id} ${JSON.stringify(f)}`); }
    ok('every module with a bench is whole, in the middle and at least 380 px tall', small.length === 0, small.join(', '));
    await go('#dumpster-fire-20hp');
    const faces = await page.evaluate(() => { const s = document.querySelector('#still'); return { tall: Math.round(s.querySelector('.pic').getBoundingClientRect().height), more: s.scrollWidth - s.clientWidth }; });
    ok('a wide blank takes the width, and its reverse is a swipe away', faces.tall > 400 && faces.more > 200, faces);
    await page.evaluate(() => { document.querySelector('#still').scrollLeft = 999; });
    await go('#waste-sorter-24hp');
    ok('the next blank opens at its front', await page.evaluate(() => document.querySelector('#still').scrollLeft) === 0);

    // Real touches, so that the browser scrolls when the page lets it.
    const cdp = await context.newCDPSession(page);
    const send = (type, ...points) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([x, y, id = 0]) => ({ x, y, id })) });
    const glide = async (a, b) => { for (let i = 1; i <= 12; i++) { await send('touchMove', [a[0] + (b[0] - a[0]) * i / 12, a[1] + (b[1] - a[1]) * i / 12]); await sleep(16); } };
    const swipe = async (a, b, hold = 0) => { await send('touchStart', a); await glide(a, b); await sleep(hold); await send('touchEnd'); await sleep(250); };
    const tap = async (u, j) => { await page.touchscreen.tap(...await jack(u, j)); await sleep(150); };
    const cables = () => page.evaluate(() => FOCUS.state.lab.cables().map(c => c.join('>')));
    const has = async c => (await cables()).includes(c), held = () => page.locator('.jk.held').count();
    const jump = async u => { await page.tap(`[data-jumpto="${u}"]`); await sleep(700); };
    const unplug = async () => { await page.evaluate(() => [...document.querySelectorAll('#benchbar button')].find(b => b.textContent === 'Unplug all').click()); await sleep(100); };

    await go('#tapage');
    let was = await left();
    await swipe([250, 260], [90, 262]);
    ok('a swipe over the front of a player moves the bench', await left() > was + 80, `${was} to ${await left()}`);
    await go('#doseur');
    was = await left();
    await jump('scope');
    const scope = await left();
    await page.evaluate(() => document.querySelector('#side a[href="#doseur/views"]').click());
    await sleep(200);
    ok('a tab leaves the bench where it is', await left() === scope, `${scope}, ${await left()}`);
    await to(0);
    await jump('doseur');
    ok('the buttons of the bar go to the Scope and back', scope > was + 100 && near(await left(), was, 2), `${was}, ${scope}, ${await left()}`);
    await unplug();

    await jump('source');
    const noise = await jack('source', 'noise'), wide = (await box('.mod[data-u=source] .jk[data-j=noise]')).width;
    ok('a jack is as wide as a fingertip', wide >= 30, `${Math.round(wide)} px`);
    was = [await y(), await left()];
    // To the right edge, held there until the module has come in, and dropped beside the jack.
    await send('touchStart', noise);
    await glide(noise, [375, noise[1]]);
    for (let i = 0; i < 100 && (await jack('doseur', 'in1L'))[0] > 240; i++) await sleep(20);
    for (let i = 0; i < 2; i++) { const [x, y] = await jack('doseur', 'in1L'); await send('touchMove', [x - 12, y + 12]); await sleep(60); }
    await send('touchEnd');
    await sleep(200);
    ok('a cable dragged to the edge brings the module in, and plugs into the jack nearest to the finger', await has('source.noise>doseur.in1L') && await left() > was[1] + 40 && await y() === was[0], (await cables()).join(' '));

    await jump('doseur');
    await tap('doseur', 'mainL');
    ok('a tapped jack is marked', await held() === 1);
    await swipe([250, 130], [60, 130]);
    await jump('scope');
    await tap('scope', 'ch1');
    ok('and a tap on another one, after a swipe, plugs the cable', await has('doseur.mainL>scope.ch1') && await held() === 0, (await cables()).join(' '));
    await jump('doseur');
    await shot('fit-phone-bench');
    const in1 = await jack('doseur', 'in1L'), aside = [in1[0] + 60, in1[1] + 95];
    await send('touchStart', in1);
    await glide(in1, aside);
    await send('touchCancel');
    await sleep(150);
    ok('a pull that the system takes away leaves the cable in', await has('source.noise>doseur.in1L') && await page.evaluate(() => [...document.querySelectorAll('.cables > g')].every(g => g.style.display !== 'none') && document.querySelectorAll('.cables > g').length === 2), (await cables()).join(' '));
    await swipe(in1, aside);
    ok('a cable pulled off a jack is unplugged, and the page says so', !(await has('source.noise>doseur.in1L')) && /unplugged/.test(await page.textContent('#toast')), (await cables()).join(' '));

    await unplug();
    const main = await jack('doseur', 'mainL');
    await send('touchStart', main);
    await send('touchCancel');
    await sleep(100);
    ok('a press that the system takes away marks no jack', await held() === 0);
    await tap('doseur', 'mainL');
    await swipe(main, in1);
    const after = await held();
    await tap('doseur', 'in3L');
    ok('a drag lets go of the jack that was tapped before', after === 0 && (await cables()).join() === 'doseur.mainL>doseur.in1L', (await cables()).join(' '));
    await unplug();
    // One finger holds a cable in the middle of nowhere while another one touches a jack that it fits.
    const nowhere = [195, 8];
    await send('touchStart', main);
    await glide(main, nowhere);
    await send('touchStart', nowhere, [in1[0], in1[1] + 24, 1]);
    await send('touchMove', nowhere, [in1[0], in1[1] + 22, 1]);
    await send('touchEnd', [in1[0], in1[1] + 22, 1]);
    await sleep(150);
    const early = await cables();
    await send('touchCancel');
    ok('a second finger does not take the cable of the first', early.length === 0, early.join(' '));

    await go('#cogneuse', 300);
    await unplug();
    was = await left();
    const trig = await jack('cogneuse', 'trig'), edge = Math.min(trig[0], 390 - trig[0]);
    await swipe(await jack('cogneuse', 'out'), trig, 300);
    ok('a finger rests on a jack near the edge, and the bench stays', edge < 44 && near(await left(), was, 14) && await has('cogneuse.out>cogneuse.trig'), `${Math.round(edge)} px from the edge, ${was} to ${await left()}, ${(await cables()).join(' ')}`);

    await go('#doseur/bench', 300);
    await page.tap('[data-x=level] button');
    await sleep(900);
    ok('Set up shows the bench it patched', (await cables()).length === 3 && await y() < 60 && (await front('doseur')).cut === 0, `scrolled to ${await y()}`);
  };

  /** Other windows: the bar in one line, nothing sticks out, and the module of a bench is whole in its stage. On its side
      a phone is too low for a front one can patch, so there the page scrolls to the end of it. It is also so wide that the
      bench ends before the module is in the middle. */
  const others = [[360, 560, 'a small phone'], [750, 340, 'a phone on its side'], [820, 1100, 'a tablet']].map(([w, h, name]) => async () => {
    const { page, go, front, sideways, shot, sleep } = await open(w, h, true);
    const bar = () => page.evaluate(() => document.querySelector('header.bar').offsetHeight), list = [await bar(), await sideways()];
    await go('#prototypes', 300);
    const library = [await bar(), await sideways()];
    await go('#doseur', 300);
    const f = await front('doseur'), one = [await bar(), await sideways()];
    ok(`${name}: one line of buttons, nothing sticks out, the module whole${w > h * 2 ? ' in a page that scrolls' : ''}`,
      [list, library, one].every(([b, s]) => b < 60 && s <= 0) && f.tall > 330 && f.cut === 0 && (f.under === 0 || w > h * 2) && near(f.off, 0, w > h * 2 ? 200 : 2), { list, library, one, f });
    await shot('fit-' + name.replace(/ /g, '-'));
    if (name !== 'a tablet') return;
    await page.setViewportSize({ width: h, height: w });
    await sleep(300);
    ok('a tablet that is turned keeps the module first', !(await page.isVisible('#side')) && (await front('doseur')).cut === 0, await front('doseur'));
  });

  await Promise.all([computer(), phone(), ...others.map(f => f())]);
});
