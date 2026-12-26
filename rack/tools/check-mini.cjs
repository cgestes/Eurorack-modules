#!/usr/bin/env node
// Exercise both fronts in Chrome and sample the actual worklet outputs in volts.
const { PAGE, STORE, near, ok, run } = require('./harness.cjs');
const MODULES = PAGE.replace('index.html', 'modules.html');

run(async ({ page, rack, sleep, centre, drag, shot }) => {
  const waitOn = () => page.waitForFunction(() => RACK.state.audio.on);
  // Read a common window for all jacks. Exclude pulses clipped by the ends
  // of the buffer when measuring the gate width.
  const read = (jacks, ms = 850) => page.evaluate(async ([jacks, ms]) => {
    const { audio, mods } = RACK.state, ctx = audio.ctx;
    const taps = jacks.split(' ').map(jack => {
      const [u, id] = jack.split('.'), out = mods.get(u).audio.out[id];
      const tap = new AnalyserNode(ctx, { fftSize: 32768 });
      out.connect(tap);
      return { tap, out };
    });
    await new Promise(resolve => setTimeout(resolve, ms));
    return taps.map(({ tap, out }) => {
      const data = new Float32Array(tap.fftSize);
      tap.getFloatTimeDomainData(data);
      out.disconnect(tap);
      const width = [];
      let start = -1, lo = Infinity, hi = -Infinity;
      for (let i = 0; i < data.length; ++i) {
        const v = data[i];
        lo = Math.min(lo, v);
        hi = Math.max(hi, v);
        if (v >= 2 && start < 0) start = i;
        if (v < 2 && start >= 0) {
          if (start > 0) width.push(1000 * (i - start) / ctx.sampleRate);
          start = -1;
        }
      }
      return { lo, hi, width, end: data.at(-1) };
    });
  }, [jacks, ms]);
  const pulse = v => v.lo === 0 && v.hi === 5 && v.width.length > 0 && v.width.every(t => near(t, 10, .15));
  const setup = async (id, changed = {}, cables) => page.evaluate(async ([id, changed, cables]) => {
    const s = FOCUS.state, x = s.experiments.find(e => e.id === id);
    const set = structuredClone(x.set);
    Object.assign(set['mini-duo'], changed);
    await s.setUp({ ...x, set, cables: cables || x.cables });
  }, [id, changed, cables]);

  await page.goto(PAGE + '#mini-duo');
  await sleep(600);
  const items = (await rack()).items;
  ok('the example keeps the existing rack and opens six cables in Play', (await rack()).cables.length === 6 &&
    await page.evaluate(key => RACK.state.view === 'play' && Object.keys(JSON.parse(localStorage.getItem(key)).racks).includes('Full system'), STORE));
  ok('Mini X gets its three jacks beside the nine on the host', items.find(i => i.u === 'duo').x - items.find(i => i.u === 'x').x === 4 &&
    await page.locator('[data-u=duo] .jk').count() === 9 && await page.locator('[data-u=x] .jk').count() === 3);
  await page.click('#power');
  await waitOn();
  await sleep(650);
  const example = await read('x.gate1 x.gate2 mix.mainL');
  ok('the example fires both gates and reaches the mixer', example[0].hi === 5 && example[1].hi === 5 && example[2].hi > .1, example);
  await shot('mini-rack');

  const mod = '[data-u=x] [data-pot="9-0-3"]', edit = '[data-u=duo] [data-edit]';
  const [x, y] = await centre(mod);
  await drag([x, y], [x, y + 54]);
  await page.click('[data-u=duo] [data-key="9-1"]');
  await page.click('[data-u=duo] [data-key="9-1"]');
  await page.click(edit);
  await page.locator(edit).press('ArrowUp');
  const ctl = (await rack()).ctl;
  ok('MOD 1, the channel key and EDIT change the patch', near(ctl.x.mod1, .3, .01) && ctl.duo.mode2 === 2 && ctl.duo.loop2 === 1, ctl.duo);
  await sleep(450);
  await page.reload();
  ok('knobs, edit values and mode survive a reload', JSON.stringify((await rack()).ctl) === JSON.stringify(ctl) &&
    await page.getAttribute(mod, 'aria-valuenow') === '30');
  await page.click('[data-v=build]');
  await page.click('[data-u=motion]');
  await page.keyboard.press('Delete');
  await page.click('[data-u=x]');
  await page.keyboard.press('ArrowLeft');
  await page.click('[data-v=play]');
  await page.click('#power');
  await waitOn();
  ok('one HP away Mini X is inactive and the Duo still runs', await page.evaluate(() => {
    const { mods } = RACK.state;
    return mods.get('x').el.classList.contains('still') && !mods.get('x').audio && !!mods.get('duo').audio;
  }));

  await page.goto(MODULES + '#mini-x/bench');
  await setup('depth');
  const duo = 'mini-duo.out1 mini-duo.out2';
  let v = await read(duo);
  ok('a shared 2 V gives 2 V and 1 V at the two depths', near(v[0].end, 2, .001) && near(v[1].end, 1, .001), v);
  await setup('depth', { gate1: 3, gate2: 3 }, [['source.cv', 'mini-x.cvx'], ['source.cv', 'mini-duo.cv1']]);
  v = await read(duo + ' mini-x.gate1 mini-x.gate2');
  ok('CV X sums with local CV and only the 4 V output crosses the threshold', near(v[0].end, 4, .001) && near(v[1].end, 1, .001)
    && v[2].end === 5 && v[3].end === 0, v);
  await page.mouse.click(...await centre('[data-u=mini-x] .jk[data-j=cvx]'), { button: 'right' });
  v = await read(duo, 200);
  ok('unplugging CV X restores the two local inputs', near(v[0].end, 2, .001) && v[1].end === 0, v);
  await setup('events');
  const events = 'mini-duo.eor1 mini-duo.eor2 mini-x.gate1 mini-x.gate2';
  v = await read(events, 1250);
  ok('linked AD gives two EOR and two EOF outputs at 5 V for 10 ms', v.every(pulse), v);
  await shot('mini-bench');
  await setup('events', { gate1: 2, gate2: 1, link2: 0 }, [['source.clock', 'mini-duo.clk'], ['source.gate', 'mini-duo.tr1']]);
  v = await read(events, 1150);
  ok('local low TRIG 1 overrides CLK while GATE 1 follows CLK and GATE 2 follows EOR', v[0].hi === 0 && v.slice(1).every(pulse), v);
  await setup('events', { link2: 0 }, [['source.clock', 'mini-duo.tr1']]);
  v = await read(events, 1150);
  ok('with CLK open, TRIG 1 feeds an empty TRIG 2', v.every(pulse), v);
  await setup('events', { mode1: 0, rate1: 1, shape1: 1 / 3, mode2: 2, rate2: 1 }, []);
  v = await read(duo);
  ok('LFO and random run without a clock', v[0].hi - v[0].lo > 9 && v[1].hi - v[1].lo > .5, v);
  await setup('events', { mode1: 3, mode2: 3, link2: 0, rate2: .5 });
  v = await read(duo, 1900);
  ok('both Ping channels lock to the shared clock', v.every(c => c.hi > 4.9 && c.lo < .1), v);
  await page.goto(MODULES + '#mini-duo/bench');
  await setup('link');
  v = await read(duo, 1200);
  ok('the Duo alone runs both linked envelopes', v.every(c => c.hi > 4.9 && c.lo === 0) && !await page.locator('[data-u=mini-x]').count(), v);
});
