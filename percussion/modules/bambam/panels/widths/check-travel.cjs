// Exercise the 64 HP controls, the independent phrase clock, and the actual
// filtered delta against an unchanged loop. No audio device is required.
const {chromium,webkit}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const safari=process.argv.includes('--webkit');
const file=pathToFileURL(path.resolve(__dirname,'../../../../prototypes/bambam-widths.html')).href;
const url=process.argv.includes('--live')?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-widths.html':file;

async function controls(page){
  await page.goto(url+'?fullscreen=0#foudre');
  await page.waitForSelector('#device .trace');
  const key=name=>page.locator('#device [aria-label="'+name+'"]').tap();
  const ctl=(action,i)=>page.evaluate(([action,i])=>m.controls.findIndex(c=>c.action===action&&(i==null||i===c.i)),[action,i]);
  const shift=await ctl('shift'),side=await ctl('page',4);
  const selector=page.locator('#device [aria-label="Travel mode"]');
  const tap=i=>page.tap('#device [data-n="'+i+'"]');
  assert.equal(await page.locator('#device .control[data-type=key]').count(),19);
  assert.equal(await page.locator('#device .control[data-type=encoder]').count(),5);
  const untouched=()=>page.evaluate(()=>JSON.stringify([p,bank,edit,slots,shafts,mono,running]));
  const before=await untouched();
  await selector.press('End');
  assert.equal(await selector.getAttribute('aria-valuetext'),'Rebound');
  await selector.press('ArrowUp');
  assert.equal(await selector.getAttribute('aria-valuetext'),'Kickback');
  assert.match(await page.textContent('#device .trace'),/TRAVEL\s+KICKBACK/);
  await selector.press('ArrowDown');
  assert.equal(await selector.getAttribute('aria-valuetext'),'Rebound');
  await selector.press('Home');
  await selector.dispatchEvent('wheel',{deltaY:-1});
  assert.equal(await selector.getAttribute('aria-valuetext'),'Slingshot');
  const {x,y,width,height}=await selector.boundingBox();
  await page.mouse.move(x+width/2,y+height/2);
  await page.mouse.down();await page.mouse.move(x+width/2,y+height/2-89);await page.mouse.up();
  assert.equal(await selector.getAttribute('aria-valuetext'),'Ping Pong');
  assert.equal(await untouched(),before);
  assert(await page.evaluate(()=>!travel.open&&!travel.active()));
  await selector.tap();
  await page.waitForSelector('#device .travelTrace');
  await selector.tap();
  assert(await page.evaluate(()=>!travel.open&&!travel.active()));
  assert.notEqual(await ctl('travel'),await ctl('monitor'));
  await key('Mono check');
  assert(await page.evaluate(()=>mono&&!travel.active()));
  await key('Mono check');
  await tap(shift);await tap(side);
  await page.waitForSelector('#device .travelTrace');
  const labels=()=>page.locator('#readerSlots .control').evaluateAll(nodes=>nodes.map(el=>el.getAttribute('aria-label')));
  await page.tap('#device .travelTrace');
  await page.waitForSelector('#reader[open]');
  const slot=i=>page.locator('#readerSlots .control').nth(i);
  const readerKey=action=>page.tap('#reader [data-action="'+action+'"]');
  assert.deepEqual(await labels(),['SYNC','LENGTH','DEPTH','FADE']);
  const travelSettings=()=>page.evaluate(()=>[travel.name(),...[false,true].flatMap(alt=>[0,1,2,3].map(i=>travel.control(i,alt).v))]);
  const initial=await travelSettings();
  await page.tap('#readerMode .control');
  assert.equal(await page.evaluate(()=>travel.name()),'Pinball');
  await readerKey('shift');
  assert.deepEqual(await labels(),['FADE IN','FADE OUT','FX PAN','FLIP']);
  await slot(0).press('End');await slot(1).press('Home');await slot(3).press('Home');
  await readerKey('shift');
  assert.equal(await slot(3).getAttribute('aria-valuetext'),'RISE');
  await page.tap('#readerInit');
  assert.deepEqual(await travelSettings(),initial);
  assert.deepEqual(await labels(),['SYNC','LENGTH','DEPTH','FADE']);
  await slot(0).press('Home');
  await readerKey('monitor');
  assert(await page.evaluate(()=>mono&&!travel.active()));
  await page.tap('#shut');
  if(safari)return;
  await key('Travel');
  await page.waitForFunction(()=>running&&travel.active());
  assert(await page.evaluate(()=>mono));
  await key('Mono check');
  assert(await page.evaluate(()=>!mono&&travel.active()));
  await key('Travel');
  await page.waitForFunction(()=>!travel.active()&&running);
  await page.tap('#repeat');
  await page.goto(url+'?fullscreen=1&travel=ping-pong#foudre');
  await page.waitForSelector('#device .travelTrace');
  await page.tap('#stagePlay');
  await page.waitForFunction(()=>running&&player.current);
  const anchor=await page.evaluate(()=>player.current.origin);
  await page.waitForTimeout(380);
  await page.evaluate(()=>{p.fx[0]=34;refresh()});
  await page.waitForFunction(()=>!queued);
  await page.tap('#stageTravel');
  await page.waitForSelector('#stageTravel[data-state=queued]');
  const beats=await page.evaluate(t=>(travel.active().start-t)*rate/travel.active().beat,anchor);
  assert(Math.abs(beats/4-Math.round(beats/4))<1e-6);
  await selector.press('ArrowUp');
  assert(await page.evaluate(()=>travel.name()==='Pinball'&&travel.active().spec.mode===19));
  await page.tap('#stageTravel');
  await page.waitForSelector('#stageTravel[data-state=idle]');
  assert.equal(await page.evaluate(()=>travel.name()),'Pinball');
  await selector.press('ArrowDown');
  await page.tap('#stageTravel');
  await page.waitForSelector('#stageTravel[data-state=live]');
  const start=await page.evaluate(()=>travel.active().start);
  await selector.press('Home');
  assert(await page.evaluate(()=>travel.name()==='Kickback'&&travel.active().spec.mode===19));
  assert.match(await page.textContent('#device .travelGraph'),/PING PONG.*NEXT\s+KICKBACK/);
  await page.locator('#device [data-type=encoder]').nth(2).press('Home');
  assert.equal(await page.evaluate(()=>travel.control(2).v),0);
  await page.locator('#device [data-type=encoder]').nth(2).press('End');
  await tap(await ctl('page',5));
  assert.equal(await page.evaluate(()=>travel.open),false);
  await page.evaluate(()=>{p.fx[0]=58;refresh()});
  await page.waitForFunction(()=>!queued);
  assert.equal(await page.evaluate(()=>travel.active().start),start);
  await page.tap('#stageTravel');
  await page.waitForSelector('#stageTravel[data-state=idle]');
  assert(await page.evaluate(()=>running));
  await page.tap('#stageTravel');
  assert(await page.evaluate(()=>travel.active().spec.mode===0));
  await page.tap('#stagePlay');
}

async function audio(page){
  await page.goto(url+'?fullscreen=0&travel=ping-pong#foudre');
  await page.waitForSelector('#device .travelTrace');
  const results=await page.evaluate(async()=>{
    running=true;queued=SYNTHESIZE;rebuild(false);
    const length=sound.audio.length;
    const knob=i=>m.controls.find(c=>c.dial==='slot'&&c.slot===i);
    const set=(i,v)=>travel.change(knob(i),v);
    const results=[];
    set(1,1);
    set(0,1);
    const dial=m.controls.find(c=>c.dial==='mode');
    for(let i=0;i<16;i++){
      travel.change(dial,i);
      const ctx=audioCtx=new OfflineAudioContext(2,length*7,rate);
      master=ctx.createGain();master.gain.value=.5;master.connect(ctx.destination);
      player.play(master,sound.left,sound.right,true,false);
      travel.follow(false);
      const first=Math.round(player.current.origin*rate);
      await travel.trigger();
      const buf=await ctx.startRendering(),L=buf.getChannelData(0),R=buf.getChannelData(1);
      let monoError=0,energy=0,tail=0,peak=0;
      for(let j=first+length;j<L.length;j++){
        const k=(j-first)%length, diff=L[j]-R[j]-sound.side[k];
        monoError=Math.max(monoError,Math.abs(L[j]+R[j]-sound.audio[k]));
        peak=Math.max(peak,Math.abs(L[j]),Math.abs(R[j]));
        if(j>=first+5*length+1200)tail=Math.max(tail,Math.abs(diff));
        energy+=diff*diff;
      }
      results.push({name:travel.name(),monoError,rms:Math.sqrt(energy/buf.length),tail,peak});
      travel.clear();player.stop(ctx.currentTime);
    }
    return results;
  });
  assert.equal(new Set(results.map(r=>r.name)).size,16);
  for(const r of results)assert(r.monoError<1e-5&&r.rms>1e-5&&r.tail<1e-5&&r.peak<1,JSON.stringify(r));
  console.log('16 stereo moves on Foudre. Maximum mono error',Math.max(...results.map(r=>r.monoError)));
}

(async()=>{
 const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
 try{
   const page=await browser.newPage({offline:url===file,hasTouch:true,viewport:{width:1024,height:540}});
   const errors=[];
   page.on('pageerror',err=>{errors.push(err.message);console.error(err.message)});
   page.setDefaultTimeout(5000);
   await controls(page);
   await audio(page);
   assert.deepEqual(errors,[]);
   console.log(safari?'WebKit controls and offline audio passed':'Chrome controls, live playback and offline audio passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
