const {PAGE,ok,run}=require('./harness.cjs');
run(async({page,sleep,shot})=>{
  const url=process.env.RACK_URL||PAGE;
  await page.goto(url+'#rastouille-j');
  const mod=page.locator('[data-u=stick] iframe');
  const get=id=>page.frameLocator('[data-u=stick] iframe').locator('#'+id);
  await get('bankBtn').waitFor();
  await page.click('#power');
  await page.waitForFunction(()=>RACK.state.audio.on&&RACK.state.mods.get('mod').audio);
  await get('bankBtn').click();
  await get('length').selectOption('1');
  await get('source').selectOption('1');
  await get('closeLoop').click();
  await get('record').click();
  ok('J waits for real audio clock',await get('record').textContent()==='CANCEL');
  await page.evaluate(()=>{
    const {audio,mods}=RACK.state;
    const main=mods.get('mod').audio;
    main.plugged('clk',true);
    const src=new ConstantSourceNode(audio.ctx,{offset:0});
    src.connect(main.in.clk);src.start();
    for(let i=0;i<5;i++){
      const t=audio.ctx.currentTime+.18+.25*i;
      src.offset.setValueAtTime(5,t);src.offset.setValueAtTime(0,t+.05);
    }
    src.stop(audio.ctx.currentTime+1.6);
  });
  await sleep(420);await get('rotate').press('End');await sleep(330);await get('rotate').press('Home');
  await sleep(900);
  const state=()=>page.evaluate(()=>{
    const w=RACK.state.mods.get('stick').view.el.contentWindow;
    return w.eval('[mode,tape.size(),tape.barCount(),tempo(),tape.trace(100,2),tape.trace(210,2)]');
  });
  const a=await state();
  ok('one bar from five 240 BPM pulses',a[0]==='play'&&Math.abs(a[1]-250)<14&&a[2]===1&&a[3]===240&&a[4]>.95&&a[5]<-.95,a);
  await get('bankBtn').click();
  await get('dir').selectOption({label:'Reverse'});
  await get('speed').selectOption({label:'½×'});
  await get('dub2').click();
  ok('axis punch in rack',await get('dub2').getAttribute('aria-pressed')==='true');
  await get('dub2').click();
  await get('save').click();
  await sleep(320);
  ok('rack can save locally', (await get('note').textContent()).includes('Saved slot'));
  await get('loopbox').evaluate(el=>el.scrollTop=0);
  await shot('menu',await mod.boundingBox());
  await get('closeLoop').click();
  await get('record').click();
  await get('bankBtn').click();
  await get('load').click();await sleep(230);
  ok('rack can reload', (await state())[0]==='play');
  await page.setViewportSize({width:390,height:844});await sleep(300);
  const box=await get('loopbox').evaluate(el=>[el.clientWidth,el.scrollWidth]);
  ok('mobile menu fits horizontally',box[0]===box[1],box);
  await get('loopbox').evaluate(el=>el.scrollTop=0);
  await shot('small-menu',await mod.boundingBox());
});
