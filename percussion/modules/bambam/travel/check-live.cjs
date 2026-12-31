// Check the shipped Web Audio graph, the phone layout, and trigger behaviour.
const {chromium,webkit} = require('playwright-core');
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const live = process.argv.includes('--live');
const url = live
  ? 'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-travel-live.html?v='+Date.now()
  : pathToFileURL(path.resolve(__dirname,'../../../prototypes/bambam-travel-live.html')).href;

// A late first press must have exactly the same phase as an immediate one.
// Run a second pass in the same context to check cleanup and re-arming.
async function delayedTest() {
  const k=data.kits[1], n=k.n;
  const spec={mode:0, bars:1, sync:2, grit:true};
  async function render(beats) {
    const ctx=new OfflineAudioContext(2,n*(beats.at(-1)+5),data.rate);
    const loop=transport(ctx,data,k,1,false);
    const events=beats.filter(beat=>beat>4).map(beat=>ctx.suspend(loop.origin+(beat-1.6)*loop.period).then(()=>{
      if(loop.launch(spec)?.beat!==beat)throw Error('Missed scheduled bar');
      return ctx.resume();
    }));
    if(beats[0]===4) {
      // The reference is armed before the audio clock runs.
      loop.launch(spec);
    }
    const [audio]=await Promise.all([ctx.startRendering(),...events]);
    return beats.map(beat=>{
      const start=Math.round(loop.origin*data.rate)+beat*n;
      return audio.getChannelData(0).slice(start,start+4*n);
    });
  }
  const [reference]=await render([4]);
  const later=await render([12,20]);
  return later.every(take=>take.every((v,i)=>Math.abs(v-reference[i])<1e-6));
}

async function renderTests(full) {
  let tested=0, peak=0, monoError=0, returnError=0;
  for(const k of data.kits) {
    const n=k.n,mid=unpack(k.pcm.mid);
    const length=full ? lengths : [1];
    // An unmodified downbeat precedes the gesture. Leave another beat after
    // it so a stuck automation lane cannot masquerade as a clean return.
    for(const bars of length)for(let mode=0;mode<phrases.length;mode++)for(const grit of [false,true]) {
      const sync=grit?2:1, lead=sync===2?4:1;
      const samples=n*bars*4;
      const offline=new OfflineAudioContext(2,n*(lead+1)+samples+2400,data.rate);
      const run=transport(offline,data,k,1,false);
      const shot=run.launch({mode,bars,sync,grit,reverse:grit});
      const start=Math.round(shot.start*data.rate), offset=Math.round(run.origin*data.rate);
      if(start!==offset+n*lead || Math.round(shot.duration*data.rate)!==samples)
        throw Error('Wrong launch frame or length');
      const buf=await offline.startRendering(),l=buf.getChannelData(0),r=buf.getChannelData(1);
      let delta=0, ref=0;
      for(let j=offset;j<buf.length;j++) {
        const a=(j-offset)%n, s=l[j]-l[offset+a];
        peak=Math.max(peak,Math.abs(l[j]),Math.abs(r[j]));
        monoError=Math.max(monoError,Math.abs((l[j]+r[j])*.5-.59*mid[a]));
        if(j>=start&&j<start+samples) {
          delta+=s*s;
          ref+=l[offset+a]**2;
        }else returnError=Math.max(returnError,Math.abs(s));
      }
      if(!(delta/ref>.001 && peak<.98 && monoError<1e-6 && returnError<1e-5))
        throw Error(JSON.stringify({name:k.name,mode,bars,grit,delta,ref,peak,monoError,returnError}));
      tested++;
    }
  }
  return {tested,peak,monoError,returnError};
}

async function check(mobile) {
  const b=mobile?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try {
    const sizes=mobile?[[320,568],[390,844],[667,320],[844,390]]:[[1200,750]];
    const page=await b.newPage({offline:!live,isMobile:mobile,hasTouch:mobile,viewport:{width:sizes[0][0],height:sizes[0][1]}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.setDefaultTimeout(12000);
    await page.goto(url);
    const tap=q=>mobile?page.tap(q):page.click(q);
    const status=value=>page.waitForFunction(v=>launch.dataset.status===v,value);
    assert.equal(await page.locator('#kit option').count(),3);
    assert.equal(await page.locator('.pad').count(),6);
    for(const [width,height] of sizes) {
      await page.setViewportSize({width,height});
      assert(await page.evaluate(()=>[...document.querySelectorAll('main button,main select,input')].every(b=>{
        const r=b.getBoundingClientRect();
        return r.top>=0 && r.left>=0 && r.right<=innerWidth+.5 && r.bottom<=innerHeight+.5;
      })),'controls clipped at '+width+'×'+height);
    }
    await tap('#help');
    await tap('#close');
    await tap('#launch');
    await status('queued');
    assert(await page.evaluate(()=>player.current().beat===4 && player.current().spec.mode===0));
    await tap('#launch');
    await status('ready');
    await tap('.pad:nth-child(2)');
    await tap('#length button:last-child');
    await tap('#sync button:first-child');
    await tap('#grit');
    await tap('#reverse');
    await tap('#launch');
    // On hosts with no WebKit output device, even an empty AudioContext
    // stays at frame 0 while reporting 'running'. Check the scheduled graph
    // there, and use actual OfflineAudioContext renders below in both browsers.
    const clockRunning=await page.evaluate(()=>ctx.currentTime>0);
    if(!clockRunning&&!mobile)throw Error('The Chrome audio clock did not start');
    if(clockRunning)await status('live');
    else console.log('WebKit clock at frame zero. Testing touch, scheduling and offline audio.');
    assert(await page.evaluate(()=>{
      const {mode,grit,bars,reverse}=player.current().spec;
      return mode===1 && bars===16 && grit && reverse && kitSelect.disabled;
    }));
    await page.locator('#depth').fill('36');
    await tap('#mono');
    assert(await page.evaluate(()=>mono&&level()===.36));
    await tap('#mono');
    await tap('#launch');
    await status('ready');
    await page.selectOption('#kit','180');
    await page.waitForFunction(()=>player && kit.i===180);
    await tap('.pad:nth-child(6)');
    await tap('#length button:first-child');
    await tap('#sync button:nth-child(2)');
    await tap('#launch');
    if(clockRunning)await status('live');
    else {
      await status('queued');
      assert(await page.evaluate(()=>player.current().beat===1));
      await tap('#launch');
    }
    const before=await page.evaluate(()=>player.origin);
    await status('ready');
    assert(await page.evaluate(t=>player.origin===t&&!player.current()&&!kitSelect.disabled,before));
    // Exercise the note / mod wheel parser without requesting MIDI access.
    assert(await page.evaluate(()=>{
      note({data:[176,1,127]});
      note({data:[144,60,90]});
      const a=player.current();
      note({data:[144,64,100]});
      return a && player.current()===a && a.beat%1===0 && level()===1;
    }));
    await tap('#loop');
    assert(await page.evaluate(()=>!player&&launch.dataset.status==='ready'));
    if(!mobile) {
      await page.keyboard.press('Digit4');
      await page.keyboard.press('Space');
      await page.waitForFunction(()=>!!player);
      await page.keyboard.press('t');
      await status('live');
      assert(await page.evaluate(()=>player.current().spec.mode===3));
      await page.keyboard.press('Escape');
      await status('ready');
      await page.keyboard.press('Space');
    }
    assert(await page.evaluate(delayedTest),'delayed or repeated trigger changed the kick phase');
    const stats=await page.evaluate(renderTests,!live);
    assert.equal(stats.tested,live?36:216);
    assert.deepEqual(errors,[]);
    console.log(mobile?'WebKit touch':'Chrome',live?'online':'offline',JSON.stringify(stats));
  } finally {await b.close()}
}
(async()=>{await check(false);await check(true)})().catch(err=>{console.error(err);process.exitCode=1});
