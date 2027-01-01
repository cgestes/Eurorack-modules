// Exercise both standalone players from disk. Pass --webkit to check the mobile WebKit layout.
const assert=require('node:assert/strict');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium,webkit}=require('playwright-core');
const safari=process.argv.includes('--webkit');
const base=process.env.CLOCK_URL || pathToFileURL(join(__dirname,'../../prototypes')+'/').href;
const sizes=[[320,568],[390,844],[768,1024],[568,255],[844,390],[932,285],[1024,768],[1280,760],[1920,1080]];

async function fit(p,width,height) {
  await p.setViewportSize({width,height});
  await p.waitForSelector('html.stage #stage #lcd');
  await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
  const faults=await p.evaluate(()=>{
    const box=el=>el.getBoundingClientRect();
    const errors=[];
    for (const e of document.querySelectorAll('#instrument button:not([hidden]),#lcd')) {
      const {x,y,right,bottom,width:w,height:h}=box(e);
      const name=e.id||e.title||e.textContent;
      if (!w||!h||x<-1||right>innerWidth+1||y<-1||bottom>innerHeight+1) errors.push(name+' cropped');
      if (!e.contains(document.elementFromPoint(x+w/2,y+h/2))) errors.push(name+' covered');
      if (e.matches('.pad,#encoder') && Math.abs(w-h)>.5) errors.push(name+' distorted');
    }
    const lcd=box($('screenSlot'));
    for (const el of document.querySelectorAll('#boundaryKeys .keycap')) {
      if (box(el).top<lcd.bottom) errors.push('LCD overlaps keys by '+(lcd.bottom-box(el).top));
    }
    for (const e of [document.documentElement,$('instrument'),$('ratioTitle'),...channels]) {
      if (e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)
        errors.push((e.id||e.title)+' overflow '+[e.scrollWidth-e.clientWidth,e.scrollHeight-e.clientHeight]);
    }
    return errors;
  });
  assert.deepEqual(faults,[],width+' × '+height+' '+faults.join(', '));
}

async function check(browser,paired) {
  const name=paired?'Nocturne':'Tapage';
  const page=await browser.newPage({offline:base.startsWith('file:'),isMobile:true,hasTouch:true,viewport:{width:390,height:844}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(5000);
  const open=query=>{
    const url=new URL(name+'.html'+query,base);
    if (process.env.CLOCK_VERSION) url.searchParams.set('v',process.env.CLOCK_VERSION);
    return page.goto(url.href);
  };
  const tap=selector=>page.tap(selector);
  const read=fn=>page.evaluate(fn);
  const state=()=>read(()=>[t.running,t.goal,t.length,t.nextLength,when,bars,selected,draft,liveSettings(),t.clocks.map(c=>c.pending?.ratio.label)]);
  await open('');
  await page.waitForSelector('#showStage:not([hidden])');
  const initial=await state();
  await fit(page,844,390);
  await page.setViewportSize({width:390,height:844});
  await page.waitForSelector('html:not(.stage) #showStage');
  assert.deepEqual(await state(),initial);
  await open('?fullscreen=1');
  for (const size of sizes) await fit(page,...size);
  assert.deepEqual(await state(),initial);
  await fit(page,844,390);
  const pulses=()=>read(()=>[...document.querySelectorAll('#lanes path')].map(e=>e.getAttribute('d').split('M').length-1));
  await tap('#lcd');
  const large=await page.locator('#pixelCanvas').boundingBox();
  assert(large.width>(await page.locator('#lcd').boundingBox()).width);
  await tap('#pixelView button');
  await tap('#run');
  // Stop rewinds to the first bar, including the slow ÷8 and ÷16 pulses.
  assert.deepEqual(await pulses(),paired?[1,1,1,6,5,7]:[4,8,16,96,12,2]);
  await tap('#patternKey');
  await tap('[data-bars="32"]');
  await tap('#ramps button:nth-child(4)');
  await tap('#closeMenu');
  await tap('[data-when=ptn]');
  await tap('#plus');
  assert.deepEqual(await read(()=>[t.running,t.bpm,t.length,bars,when]),[false,129,32,4,'ptn']);
  await tap('#run');
  const output=paired?11:5;
  await tap('[data-channel="'+output+'"]');
  await tap('[data-ratio="÷16"]');
  assert.deepEqual(await read(()=>[selected,current().pending.at,current().pending.ratio.label]),[output,128,'÷16']);
  await tap('[data-ratio="÷16"]');
  assert.equal(await read(()=>current().pending),null);
  await tap('#lanes button:first-child');
  assert.equal(await read(()=>selected),paired?6:0);
  await tap('#out');
  await tap('#plus');
  await tap('[data-fast="×4"]');
  assert.equal(await read(()=>current().pending.ratio.label),'×4');
  await tap('#out');
  const dial=await page.locator('#encoder').boundingBox();
  const x=dial.x+dial.width/2,y=dial.y+dial.height/2;
  await page.mouse.move(x,y);
  await page.mouse.down();await page.mouse.move(x,y-48);await page.mouse.up();
  assert.equal(await read(()=>draft),137);
  await tap('#encoder');
  assert.deepEqual(await read(()=>[t.queued.target,t.queued.at,t.queued.bars]),[137,128,4]);
  const pending=await state();
  await fit(page,390,844);
  await read(()=>window.dispatchEvent(new Event('beforeprint')));
  await page.emulateMedia({media:'print'});
  assert(Math.abs((await page.locator('#face').boundingBox()).width*25.4/96-50.5)<.03);
  await page.emulateMedia({media:'screen'});
  await read(()=>window.dispatchEvent(new Event('afterprint')));
  // Let the browser return from A4 to the portrait viewport before rotating.
  await fit(page,390,844);
  await fit(page,844,390);
  await tap('#stageMore');await tap('#exitStage');
  assert.deepEqual(await state(),pending);
  assert.equal(await page.locator('#face .pad').count(),8);
  assert.equal(await page.locator('#rhythm [data-channel]').count(),paired?12:6);
  assert.equal(await page.locator('#rhythm [data-ratio]').count(),18);
  await open('?fullscreen=0');
  await page.waitForSelector('html:not(.stage) #showStage');
  if (!safari) {
    await tap('#showStage');
    await page.waitForFunction(()=>document.fullscreenElement && $('expandStage').hidden);
    await tap('#stageMore');await tap('#exitStage');
    await page.waitForFunction(()=>!document.fullscreenElement && $('stage').hidden);
  }
  await read(()=>Object.defineProperty(document,'fullscreenEnabled',{value:false}));
  await tap('#showStage');await tap('#fullscreenHelp button');
  await fit(page,844,390);
  const plus=await page.locator('#plus').boundingBox();
  await page.mouse.move(plus.x+plus.width/2,plus.y+plus.height/2);
  await page.mouse.down();
  await page.waitForFunction(()=>t.bend===1);
  await page.mouse.up();
  assert.deepEqual(await read(()=>[t.bend,t.goal]),[0,128]);
  await tap('[data-when=beat]');
  await tap('[data-ratio="7:4"]');
  await page.waitForFunction(()=>current().ratio.label==='7:4' && !current().pending);
  await page.waitForFunction(()=>t.beat===1);
  assert.equal((await pulses())[0],7);
  if (paired) {
    await tap('#inputKey');
    await tap('[data-gate="0"]');
    assert(await page.isDisabled('#cv0'));
    await tap('[data-gate="0"]');
    await tap('[data-gate="2"]');
    await page.locator('#cv0').evaluate(e=>{e.value=6;e.dispatchEvent(new Event('input'))});
    assert.equal(await read(()=>t.bpm),160);
    await tap('[data-gate="2"]');await tap('[data-gate="1"]');
    await tap('#closeMenu');
    assert.equal(await read(()=>t.pattern),1);
  }
  if (!safari) {
    const peak=()=>read(async()=>{
      const meter=audio.createAnalyser();
      master.connect(meter);
      const samples=new Float32Array(meter.fftSize);
      // A full analyser window must have passed since the previous monitor mode.
      const firstWindow=audio.currentTime+(meter.fftSize+128)/audio.sampleRate;
      let max=0;
      for(let i=0;i<34;i++) {
        await new Promise(done=>setTimeout(done,20));
        if (audio.currentTime<firstWindow) continue;
        meter.getFloatTimeDomainData(samples);
        for (const x of samples) max=Math.max(max,Math.abs(x));
      }
      if (audio.currentTime<firstWindow) throw Error('Stalled monitor');
      master.disconnect(meter);
      return max;
    });
    await tap('#stageListen');
    assert(await peak()>.01);
    await tap('#stageMore');await tap('[data-sound=groove]');await tap('#closeMenu');
    assert(await peak()>.01);
    await tap('#stageListen');
    assert.deepEqual(await read(()=>[monitor,voices.size]),['off',0]);
    assert(await peak()<.0001);
  }
  assert.deepEqual(errors,[]);
  await page.close();
  console.log(name+' passed rotation, '+sizes.length+' viewports, controls, print, exit and fallback'+(safari?'':', native fullscreen and audio'));
}

(async()=>{
  const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
  try {await check(browser,false);await check(browser,true)}
  finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
