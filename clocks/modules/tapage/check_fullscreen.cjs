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
    for (const e of document.querySelectorAll('#instrument button:not([hidden]),#lcd,#deck .port')) {
      const {x,y,right,bottom,width:w,height:h}=box(e);
      const name=e.id||e.title||e.textContent;
      if (!w||!h||x<-1||right>innerWidth+1||y<-1||bottom>innerHeight+1) errors.push(name+' cropped');
      const hit=document.elementFromPoint(x+w/2,y+h/2);
      if (e.matches('button') && !e.contains(hit)) errors.push(name+' covered');
      if (!e.matches('button') && hit?.closest('button,[role=button]')) errors.push(name+' points to a control');
      if (e.matches('.pad,#encoder') && Math.abs(w-h)>.5) errors.push(name+' distorted');
    }
    for (const id of ['screenSlice','keySlice']) {
      const slice=$(id), bounds=box(slice);
      for (const child of slice.querySelectorAll('button,#lcd,.keycap,.pm,.pad b')) {
        const r=box(child);
        if (r.top<bounds.top-1 || r.bottom>bounds.bottom+1 || r.left<bounds.left-1 || r.right>bounds.right+1)
          errors.push(id+' clips '+(child.id||child.outerHTML.slice(0,40)));
      }
    }
    for (const e of [document.documentElement,$('instrument'),$('deck'),$('strips'),$('stagePorts'),$('gestures')]) {
      if (e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)
        errors.push((e.id||e.title)+' overflow '+[e.scrollWidth-e.clientWidth,e.scrollHeight-e.clientHeight]);
    }
    return errors;
  });
  assert.deepEqual(faults,[],width+' × '+height+' '+faults.join(', '));
}

async function center(page,selector) {
  const b=await page.locator(selector).boundingBox();
  return {x:b.x+b.width/2,y:b.y+b.height/2};
}

// Observe the real hit target, even on surfaces with pointer-events turned off.
async function passive(page,paired) {
  const coords=await page.evaluate(()=>{
    const points=[];
    for (const el of document.querySelectorAll('#deck .jack,#deck .lamp,#deck .dome,#lcd,#keySlot .pad>*')) {
      const {x,y,width,height}=el.getBoundingClientRect();
      points.push([x+width/2,y+height/2]);
    }
    return points;
  });
  assert.equal(coords.length,10+10+1+12+(paired?15+6:0)); // sockets, lamps, LCD, legends, expander
  const snapshot=()=>page.evaluate(()=>[t.running,t.goal,t.phase,t.length,when,bars,selected,outMode,ratioDraft,draft,
    liveSettings(),t.clocks.map(c=>c.pending),document.querySelector('dialog[open]')?.id,
    document.activeElement.tagName==='INPUT',typeof ext!=='undefined' && ext]);
  const before=await snapshot();
  for (const [x,y] of coords) {
    await page.mouse.click(x,y);
    assert.deepEqual(await snapshot(),before,'click at '+[x,y]);
    await page.touchscreen.tap(x,y);
    assert.deepEqual(await snapshot(),before,'tap at '+[x,y]);
  }
  for(const key of 'asdfgzxcvb') {
    await page.keyboard.press(key);
    assert.deepEqual(await snapshot(),before,'editor shortcut '+key+' in fullscreen');
  }
}

// Turn the encoder with a second finger, then release PTN without choosing it.
async function lengthGesture(page) {
  const session=await page.context().newCDPSession(page);
  const ptn={id:1,...await center(page,'[data-when=ptn]')};
  const dial={id:2,...await center(page,'#encoder')};
  const touch=(type,...touchPoints)=>session.send('Input.dispatchTouchEvent',{type,touchPoints});
  await touch('touchStart',ptn);
  await touch('touchStart',ptn,dial);
  await touch('touchMove',ptn,{...dial,y:dial.y-26});
  await touch('touchEnd',ptn);
  await touch('touchEnd');
  await session.detach();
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
  assert.deepEqual(await read(()=>[...document.querySelectorAll('#deck button,#deck input,#deck [tabindex],#deck [role=button]')]
      .map(e=>e.id||e.dataset.when)),['beat','bar','ptn','ramp','run','out','minus','plus','encoder']);
  assert.equal(await page.locator('#deck .port').count(),paired?25:10);
  assert.equal(await page.locator('#stage [data-channel],#stage [data-ratio],#stage [data-bars],#stage [data-jack],#stage [data-input]').count(),0);
  assert.equal(await page.locator('#lcd').getAttribute('role'),'img');
  await tap('#run');
  await passive(page,paired);
  await tap('#encoder');
  assert.deepEqual(await read(()=>[outMode,editingRatio]),[true,false]);
  await fit(page,320,568);
  await fit(page,844,390);
  await tap('#out');
  await tap('#stageListen');
  assert.deepEqual(await read(()=>[t.running,monitor]),[false,'click']);
  await tap('#stageListen');
  assert.deepEqual(await read(()=>[t.running,monitor]),[false,'off']);

  if (!safari) await lengthGesture(page);
  else await page.keyboard.press('3+ArrowUp');
  assert.deepEqual(await read(()=>[t.length,when,lengthHeld,draft]),[16,'bar',false,null]);
  await page.keyboard.press('3+ArrowUp');
  for (let i=0;i<3;i++) await tap('#ramp');
  await tap('[data-when=ptn]');
  await tap('#plus');
  assert.deepEqual(await read(()=>[t.running,t.bpm,t.length,bars,when]),[false,129,32,4,'ptn']);

  // The first turn selects a channel. Neither pressing into the ratio row nor
  // leaving it untouched changes a clock.
  await page.click('#out');
  await page.keyboard.press('ArrowUp');
  assert.deepEqual(await read(()=>[selected,editingRatio,ratioDraft]),[paired?7:1,false,null]);
  await page.keyboard.press('Enter');
  assert.deepEqual(await read(()=>[outMode,editingRatio,ratioDraft]),[true,true,null]);
  await page.keyboard.press('Enter');
  assert.deepEqual(await read(()=>[editingRatio,current().ratio.label]),[false,paired?'÷8':'×2']);
  await page.keyboard.press('ArrowDown');
  for (let i=0;i<(paired?6:0);i++) await tap('#minus');
  assert.equal(await read(()=>selected),0);
  await tap('#minus');
  const output=paired?11:5;
  assert.equal(await read(()=>selected),output);
  await tap('#plus');
  assert.equal(await read(()=>selected),0);
  // A non-shortcut ratio requires a turn followed by a push.
  const {x,y}=await center(page,'#encoder');
  async function drag(dy) {
    await page.mouse.move(x,y);
    await page.mouse.down();await page.mouse.move(x,y-dy);await page.mouse.up();
  }
  await drag(17);
  assert.equal(await read(()=>selected),1);
  await drag(-17);
  await tap('#encoder');
  await drag(49);
  assert.deepEqual(await read(()=>[current().ratio.label,ratioDraft.label]),['×1','7:4']);
  await passive(page,paired);
  await tap('#encoder');
  assert.deepEqual(await read(()=>[current().ratio.label,ratioDraft]),['7:4',null]);
  assert.equal(await read(()=>editingRatio),false);
  await tap('#encoder');
  await drag(-49);
  await tap('#encoder');
  assert.equal(await read(()=>current().ratio.label),'×1');
  await page.click('#minus');
  await page.keyboard.press('Space');
  assert(await read(()=>t.running));
  await page.keyboard.press('1');
  assert.deepEqual(await read(()=>[when,selected,current().pending.at,current().pending.ratio.label]),['ptn',output,128,'÷4']);
  await tap('[data-fast="÷4"]');
  assert.equal(await read(()=>current().pending),null);
  await tap('[data-fast="×4"]');
  assert.equal(await read(()=>current().pending.ratio.label),'×4');
  await tap('#out');
  await page.keyboard.press('Shift+ArrowUp');
  assert.equal(await read(()=>draft),130);
  await page.keyboard.press('ArrowDown');
  await drag(48);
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
  await tap('#face [data-jack="1"]');
  assert.equal(await read(()=>selected),1);
  await tap('#lcd');
  await tap('#pixelView button');
  if (paired) {
    await tap('#night [data-input="0"]');
    assert(await read(()=>ext));
  }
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
  await tap('#out');
  await tap('[data-fast="×2"]');
  await page.waitForFunction(()=>current().ratio.label==='×2' && !current().pending);
  assert(await read(()=>$('stagePorts').children[3].classList.contains('on')));
  if (paired) {
    await tap('#stageMore');
    await tap('[data-tab=patchSlot]');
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
  // Test physical and keyboard holds. Opening Config must never issue a short
  // push, even with a tempo preview armed or after an interrupted drag.
  await tap('#out');
  await page.keyboard.press('ArrowUp');
  const preview=await read(()=>draft);
  const holdKnob=async()=>{
    const {x,y}=await center(page,'#encoder');
    await page.mouse.move(x,y);await page.mouse.down();
    await page.waitForFunction(()=>config!==null);
    await page.mouse.up();
    assert.equal(await read(()=>config.row),0);
  };
  await holdKnob();
  await page.keyboard.press('ArrowDown');
  await tap('#out');
  assert.deepEqual(await read(()=>[draft,config,t.beats]),[preview,null,4]);
  if (!safari) {
    const session=await page.context().newCDPSession(page);
    const point=await center(page,'#encoder');
    const touch=(type,...touchPoints)=>session.send('Input.dispatchTouchEvent',{type,touchPoints});
    await touch('touchStart',point);
    await page.waitForFunction(()=>config!==null);
    await touch('touchEnd');
    assert.equal(await read(()=>config.row),0);
    await tap('#out');
    await touch('touchStart',point);
    await touch('touchCancel');
    await page.waitForTimeout(600);
    assert.deepEqual(await read(()=>[drag,config,draft]),[null,null,preview]);
    await session.detach();
  }
  await tap('#run');
  await page.keyboard.down('Enter');
  await page.waitForFunction(()=>config!==null);
  await page.keyboard.up('Enter');
  assert.equal(await read(()=>config.row),0);
  await fit(page,390,844);
  await fit(page,844,390);
  await tap('#minus');
  assert.equal(await read(()=>config.row),1);
  await tap('#plus');
  assert.equal(await read(()=>config.row),0);
  await page.keyboard.press('3');
  assert.equal(await read(()=>config.row),0);
  await page.keyboard.press('ArrowDown');
  await tap('#encoder');
  await page.keyboard.press('ArrowUp');
  assert.deepEqual(await read(()=>[config.values,t.meter,$('pushHint').textContent]),[[3,9],[4,8],'Save']);
  await tap('#encoder');
  assert.deepEqual(await read(()=>[config,t.meter,t.nextPattern]),[null,[3,9],27]);
  assert.deepEqual(await read(()=>JSON.parse(localStorage.getItem(meterKey))),[3,9]);
  await tap('#run');
  await holdKnob();
  await page.keyboard.press('ArrowUp');
  await tap('#ramp');
  assert.deepEqual(await read(()=>[config,t.beats,t.nextBeats,t.nextPattern]),[null,3,4,27]);
  await open('?fullscreen=1');
  assert.deepEqual(await read(()=>[t.meter,t.nextPattern]),[[4,9],36]);
  // An old one-pattern repeat must not reset the pattern count on reload.
  await read(()=>localStorage.setItem(meterKey,JSON.stringify([7,3,1])));
  await open('?fullscreen=1');
  assert.deepEqual(await read(()=>[t.meter,t.nextPattern,t.followingPattern]),[[7,3],21,2]);
  assert.deepEqual(errors,[]);
  await page.close();
  console.log(name+' passed rotation, '+sizes.length+' viewports, controls, print, exit and fallback'+(safari?'':', native fullscreen and audio'));
}

(async()=>{
  const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
  try {await check(browser,false);await check(browser,true)}
  finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
