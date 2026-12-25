#!/usr/bin/env node
// Run with the same Chrome setup as check-rastouille.cjs. RACK_URL can point at the deployed page.
const { PAGE, ok, near, run } = require('./harness.cjs');
const url = process.env.RACK_URL || PAGE;
run(async ({ page, context, watch, rack, sleep, centre, drag, shot, jack }) => {
  const wait = () => page.waitForFunction(() => RACK.state.mods.get('stick')?.view?.el.contentWindow?.rastouilleJ
    && RACK.state.mods.get('mod')?.view?.el.contentDocument?.querySelector('#panel')?.childElementCount);
  const stick = page.frameLocator('[data-u=stick] iframe');
  const control = id => stick.locator('#' + id);
  const read = () => page.evaluate(() => RACK.state.mods.get('stick').view.levels);
  const power = async () => {
    await page.click('#power');
    await page.waitForFunction(() => RACK.state.audio.on && RACK.state.mods.get('mod').audio);
    await sleep(350);
  };
  const measure = () => page.evaluate(async () => {
    const { audio, mods } = RACK.state;
    const outs = mods.get('mod').audio.out;
    const nodes = [outs.out1, outs.out2, outs.out3, outs.out4, audio.speaker].map(source => {
      const meter = new AnalyserNode(audio.ctx, { fftSize: 16384 });
      source.connect(meter);
      return { source, meter };
    });
    await new Promise(resolve => setTimeout(resolve, 540));
    return nodes.map(({ source, meter }, i) => {
      const buf = new Float32Array(meter.fftSize);
      meter.getFloatTimeDomainData(buf);
      source.disconnect(meter);
      return i === 4 ? Math.max(...buf.map(Math.abs)) : buf.at(-1);
    });
  });
  const point = async (x, y) => {
    const b = await control('hardware').boundingBox();
    return [b.x + b.width * x / 60.6, b.y + b.height * y / 128.5];
  };
  await page.goto(url + '#rastouille-j');
  await wait();
  const initial = await rack();
  ok('drum mix links the 12 HP joystick on the right, with eight cables', initial.cables.length === 8 &&
    await page.evaluate(() => {
      const { view, mods } = RACK.state, j = mods.get('stick');
      return view === 'play' && j.api.mod.hp === 12 && j.api.parent() === mods.get('mod');
    }));
  await power();
  const center = await measure();
  ok('centred Vector gives 1.25 V at all four physical outputs', center.slice(0,4).every(n => near(n,1.25,.002)), center);
  ok('speaker carries a signal below full scale', center[4] > .01 && center[4] < 1, center[4]);
  await control('cap').click();
  await drag(await point(30.3,54), await point(44.3,40));
  const held = await measure();
  ok('upper right isolates the high bongo', held.slice(0,4).every((v,i)=>near(v,i===1?5:0,.08)), held);
  await shot('joystick');
  await control('rotate').press('End');
  const rot = await measure();
  ok('twisting 90 degrees moves the mix to the low bongo', rot[3] > 4.9 && rot[1] < .1, rot);
  await control('map').click();
  const direct = await measure();
  ok('Direct sends X, Y, twist and reach to the four channels', direct.slice(0,4).every((x,i)=>near(x,i<2?Math.sqrt(12.5):5,.12)), direct);
  await sleep(410);
  await page.reload();
  await wait();
  await page.click('#views [data-v=play]');
  const back = await read();
  ok('held direction, twist and map return after reload', back.every((v,i)=>near(v,direct[i]/5,.002)), back);
  await power();
  await control('axes').click();
  await control('latch').click();
  await drag(await point(30.3,101), await point(30.3,97));
  const pad = await measure();
  ok('4D pressure moves only OUT4', pad[3] > 3.5 && pad[3] < 4 && pad.slice(0,3).every(v=>Math.abs(v)<.001),pad);
  await control('axes').click();
  await control('record').click();
  await page.mouse.move(...await point(30.3,54));
  await page.mouse.down();
  await page.mouse.move(...await point(44,54));
  await sleep(230);
  await page.mouse.up();
  await sleep(240);
  await control('record').click();
  const moving = await page.evaluate(async () => {
    const a = [];
    for(let i = 0; i < 21; i++){
      a.push(RACK.state.mods.get('stick').view.levels[0]);
      await new Promise(r=>setTimeout(r,45));
    }
    return Math.max(...a)-Math.min(...a);
  });
  ok('record and replay a gesture', moving>.95, moving);
  await control('record').click();
  await control('map').click();
  // Check real cable drags, then supply calibrated DC instead of the two percussive sources.
  await drag(await jack('kick','o0'), await jack('stick','cv5'), 24);
  await drag(await jack('bongo','o0'), await jack('stick','cv6'), 24);
  ok('both jacks take cables', (await rack()).cables.slice(8).map(c=>c.b.join('.')).join() === 'stick.cv5,stick.cv6');
  await page.click('#undo');
  await page.click('#undo');
  const dc = (id, offset) => page.evaluate(([id, offset]) => {
    const { audio, mods } = RACK.state, a=mods.get('stick').audio;
    const source = new ConstantSourceNode(audio.ctx, { offset });
    source.connect(a.in[id]); source.start(); a.plugged(id,true);
  },[id,offset]);
  await dc('cv5',2);
  const single = await measure();
  ok('one cable scales all four',single.slice(0,4).every(v=>near(v,.5,.005)),single);
  await dc('cv6',-4);
  const pair = await measure();
  ok('two cables split CV5 and CV6',pair.slice(0,4).every((v,i)=>near(v,i<2 ? .5 : -1,.005)),pair);
  await page.click('#views [data-v=build]');
  ok('catalogue and image available',await page.locator('.tile[data-id=rastouille-j] img').evaluate(img=>img.naturalWidth>0));
  await page.click('#rackbtn');
  await page.click('#rackpop button:has-text("Full system")');
  // Wait for this rack before switching away. On Pages a fast switch cancels in-flight panel downloads.
  await page.waitForLoadState('networkidle');
  ok('full system images loaded', await page.evaluate(() => [...document.images].every(i => i.complete && i.naturalWidth)));
  ok('original rack is still available', (await rack()).items.some(i=>i.id==='rastouille-x'));
  await page.click('#rackbtn');
  await page.click('#rackpop button:has-text("Try Rastouille J")');
  await wait();
  ok('rack menu opens a new example without replacing edits', (await rack()).name.endsWith(' 2'));
  // Swap the two real modules, leaving their saved control positions alone.
  const swap = { name: 'Swap J and X', rows: 1, hp: 44, items: [
    { u: 'mod', id: 'rastouille', x: 0, row: 0 },
    { u: 'x', id: 'rastouille-x', x: 16, row: 0 },
    { u: 'stick', id: 'rastouille-j', x: 20, row: 0 },
  ] };
  await page.goto(url + '#rack=' + Buffer.from(JSON.stringify(swap)).toString('base64url'));
  await page.reload();
  await wait();
  await page.click('#views [data-v=play]');
  const frame = page.frameLocator('[data-u=mod] iframe');
  await frame.locator('[data-i="0"][data-j="3"]').press('End', {timeout:3000});
  await sleep(180);
  const xState = () => page.evaluate(() => RACK.state.mods.get('mod').view.el.contentWindow.eval('[xShown,channels[0].p[3]]'));
  const before = await xState();
  ok('X works while the joystick sits one module away',before[0] && before[1]===1 && await page.isHidden('[data-u=stick] iframe'));
  await page.click('#views [data-v=build]');
  const hp = await page.evaluate(()=>RACK.state.mods.get('mod').api.unit*RACK.HP);
  const move = async (id, steps) => {
    const a=await centre('.mod[data-u='+id+']');
    await drag(a,[a[0]+steps*hp,a[1]]);
  };
  await move('x', 24);
  await move('stick', -4);
  await page.click('#views [data-v=play]');
  ok('J fits in place of X', !(await xState())[0] && await page.isVisible('[data-u=stick] iframe'));
  await control('map').click();
  await control('latch').click();
  await drag(await point(30.3,54), await point(17,54));
  ok('the replacement stick reaches the running engine',(await read())[0] < -.9);
  await page.click('#undo');
  await page.click('#undo');
  ok('returning to X restores the old MOD position',JSON.stringify(await xState())===JSON.stringify(before) && await page.isHidden('[data-u=stick] iframe'));
  const mobile = watch(await context.newPage());
  await mobile.setViewportSize({width:390,height:860});
  await mobile.goto(url+'#rastouille-j');
  await mobile.waitForSelector('[data-u=stick] iframe');
  const bounds = await mobile.locator('[data-u=stick]').boundingBox();
  ok('phone uses two rows and keeps the joystick visible',await mobile.evaluate(()=>RACK.state.rack.rows===2)&&bounds.x+bounds.width<=390,bounds);
  await mobile.waitForLoadState('networkidle');
  await mobile.close();
});
