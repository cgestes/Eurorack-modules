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
    for(const bars of length)for(const mode of stereoPages.flatMap(p=>p.ids))
    for(const route of isBalance(mode)?[0,1,2]:[0])for(const grit of [false,true]) {
      const sync=grit?2:1, lead=sync===2?4:1;
      const samples=n*bars*4;
      const offline=new OfflineAudioContext(2,n*(lead+1)+samples+2400,data.rate);
      const run=transport(offline,data,k,1,false);
      const shot=run.launch({mode,bars,sync,grit,route,reverse:grit,fadeIn:grit?.25:0,fadeOut:grit?.25:0});
      const start=Math.round(shot.start*data.rate), offset=Math.round(run.origin*data.rate);
      if(start!==offset+n*lead || Math.round(shot.duration*data.rate)!==samples)
        throw Error('Wrong launch frame or length');
      const buf=await offline.startRendering(),l=buf.getChannelData(0),r=buf.getChannelData(1);
      // Check the actual bright content in each channel. The common sub
      // would hide a pan mistake in a full-band RMS comparison.
      if(bars===1&&route===0&&!grit&&[19,27].includes(mode)) {
        for(const beat of [1,2]) {
          const energy=x=>{
            let sum=0;
            for(let j=start+n*beat;j<start+n*(beat+.94);j++)sum+=(x[j]-x[j-1])**2;
            return sum;
          };
          const ratio=energy(l)/energy(r);
          if(!(mode===19&&beat===1?ratio<.1:ratio>10))
            throw Error('Wrong balance '+JSON.stringify({name:k.name,mode,beat,ratio}));
        }
      }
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
        throw Error(JSON.stringify({name:k.name,mode,bars,grit,route,delta,ref,peak,monoError,returnError}));
      tested++;
    }
  }
  return {tested,peak,monoError,returnError};
}

// Exercise the prepared binaural signal through the actual one-shot graph.
// Project the entire change (including the FIR tails) onto low kick harmonics.
async function roomTests(full) {
  let tested=0,peak=0,bassError=0,clubError=0,returnError=0;
  for(const k of (full?data.kits:[data.kits[1]]))for(const mode of listenerPages.flatMap(p=>p.ids)) {
    const n=k.n, sr=data.rate;
    const cases=full?[[.5,true,true],[4,false,false],[16,false,true]]:[[1,false,false]];
    for(const [bars,grit,chaos] of cases) {
      const spec={mode,bars,sync:2,grit,chaos,fadeIn:chaos?.5:0,fadeOut:chaos?.5:0};
      const take=await renderRoom(data,k,spec);
      const length=bars*4*n;
      for(const club of [false,true]) {
        const ctx=new OfflineAudioContext(2,length+6*n+2048,sr);
        const loop=transport(ctx,data,k,1,false);
        const shot=loop.launch({...spec,club,reverse:club},take);
        const start=Math.round(shot.start*sr);
        if(shot.beat!==4||Math.round(shot.duration*sr)!==length)
          throw Error('Room timing');
        const out=await ctx.startRendering(), l=out.getChannelData(0),r=out.getChannelData(1);
        let centre=0,stereo=0;
        const residual=new Float64Array(n);
        for(let i=0;i<length+2*n;i++) {
          const index=start-n+i,ref=start-3*n+i%n;
          const dl=l[index]-l[ref],dr=r[index]-r[ref];
          peak=Math.max(peak,Math.abs(l[index]),Math.abs(r[index]));
          centre+=(dl+dr)**2;
          stereo+=(dl-dr)**2;
          if(club)clubError=Math.max(clubError,Math.abs(dl+dr));
          if(i<n||i>=length+n)returnError=Math.max(returnError,Math.abs(dl),Math.abs(dr));
          residual[i%n]+=dl;
        }
        for(const harmonic of [8,17,35,48,64]) {
          if(harmonic*sr/n>240)continue;
          let re=0,im=0;
          for(let j=0;j<n;j++) {
            const a=j*harmonic*2*Math.PI/n;
            re+=residual[j]*Math.cos(a);
            im+=residual[j]*Math.sin(a);
          }
          bassError=Math.max(bassError,Math.hypot(re,im)/length);
        }
        if(!(peak<.95&&clubError<1e-5&&returnError<1e-5&&bassError<1e-6&&
             stereo/length>1e-5&&(club||centre/length>1e-5)))
          throw Error(JSON.stringify({k:k.name,mode,bars,club,peak,clubError,returnError,bassError,centre,stereo}));
        tested++;
      }
    }
  }
  return {tested,peak,bassError,clubError,returnError};
}

async function touchRooms(page,tap,status,clockRunning,sizes) {
  await page.goto('about:blank');
  await page.goto(url+'#listener');
  await page.waitForFunction(()=>prepared&&spec.mode===6&&level()===1);
  assert.equal(await page.locator('.pad').count(),3);
  for(const [width,height] of sizes) {
    await page.setViewportSize({width,height});
    assert(await page.evaluate(()=>[...document.querySelectorAll('main button,main select,input')].every(b=>{
      const r=b.getBoundingClientRect();
      return r.top>=0 && r.left>=0 && r.right<=innerWidth+.5 && r.bottom<=innerHeight+.5;
    })),'Listener clipped at '+width+'×'+height);
  }
  await tap('#loop');
  await page.waitForFunction(()=>!!player);
  await tap('#launch');
  await status('queued');
  assert(await page.evaluate(()=>player.current().beat%4===0&&$('#stereo').disabled));
  await tap('#launch');
  await status('ready');
  await tap('.pad:nth-child(2)');
  await tap('#length button:last-child');
  await tap('#launch');
  await page.waitForFunction(()=>waiting||player.current());
  await tap('#launch');
  await status('ready');
  await tap('.pad:nth-child(3)');
  await tap('#grit');
  await tap('#chaos');
  await tap('#club');
  await tap('#reverse');
  await tap('#length button:nth-child(4)');
  await tap('#sync button:first-child');
  await tap('#launch');
  await page.waitForFunction(()=>!!player.current());
  assert(await page.evaluate(()=>{
    const s=player.current().spec;
    return s.mode===8&&s.chaos&&s.grit&&s.club&&s.reverse&&s.bars===4&&
      prepared.mid.length===kit.n*16+prepared.half*2;
  }));
  if(clockRunning)await status('live');
  await page.locator('#depth').fill('45');
  await tap('#mono');
  assert(await page.evaluate(()=>mono&&level()===.45&&$('#club').disabled));
  await tap('#launch');
  await status('ready');
  await tap('#mono');
  await tap('#phones');
  await tap('#sync button:nth-child(2)');
  await tap('#launch');
  await page.waitForFunction(()=>player.current()?.buses.length===2);
  assert(await page.evaluate(()=>Number.isInteger(player.current().beat)));
  await tap('#loop');
  await tap('#stereo');
  assert(await page.evaluate(()=>!player&&spec.mode===0&&spec.grit&&level()===.45));
}

async function touchPages(page,tap,status) {
  await tap('#pages button:nth-child(2)');
  assert.equal(await page.locator('.pad').count(),4);
  await tap('.pad:nth-child(3)');
  await tap('#trail');
  await tap('#sync button:last-child');
  await tap('#launch');
  await status('queued');
  assert(await page.evaluate(()=>{
    const shot=player.current();
    return shot.spec.mode===19&&shot.spec.route===1&&shot.beat===4&&
      $('#follow').disabled&&$('#pages button').disabled;
  }));
  await tap('#launch');
  await status('ready');
  await tap('#loop');
  await tap('#oppose');
  await tap('#pages button:last-child');
  await tap('.pad:nth-child(4)');
  assert(await page.evaluate(()=>spec.mode===24&&balanceRoutes.hidden&&routes.hidden));
  await tap('#pages button:nth-child(2)');
  assert(await page.evaluate(()=>spec.mode===19&&spec.route===2));
  await tap('#listenerBank');
  for(const [index,pad,mode] of [[2,3,11],[3,1,12],[4,2,16]]) {
    await tap('#pages button:nth-child('+index+')');
    await tap('.pad:nth-child('+pad+')');
    assert(await page.evaluate(i=>spec.mode===i&&listening()&&!routes.hidden,mode));
  }
  await page.waitForFunction(()=>prepared&&requested.spec.mode===16);
  await tap('#stereo');
  assert(await page.evaluate(()=>spec.mode===19&&!prepared&&spec.route===2));
  await page.goto(url+'#scissors-x');
  await page.waitForFunction(()=>prepared&&spec.mode===12);
  await page.goto(url+'#ping-pong');
  await page.waitForFunction(()=>spec.mode===19&&!listening());
}

// Compare both output channels with the original loop and an unfaded take.
// The fade multiplies the effect before the final high pass, so a small
// difference from post-filter multiplication is expected during ramps.
async function fadeTests() {
  const kit=data.kits[1], n=kit.n, sr=data.rate, lead=(data.kernel.length-1)/2;
  let worst=0;
  for(const [mode,club] of [[27,false],[12,false],[12,true]]) {
    const spec={mode,club,sync:2,bars:2};
    const take=isListener(mode)?await renderRoom(data,kit,spec):null;
    async function render(fades,releaseBeat) {
      const ctx=new OfflineAudioContext(2,n*14+2048,sr);
      const loop=transport(ctx,data,kit,1,false);
      const shot=loop.launch({...spec,...fades},take);
      let release=Infinity;
      const event=releaseBeat&&ctx.suspend(shot.start+releaseBeat*loop.period-lead/sr).then(()=>{
        release=(ctx.currentTime+lead/sr-shot.start)/loop.period;
        loop.release();
        if(Math.abs((shot.end-shot.start)/loop.period-Math.min(8,release+4))>1e-5)
          throw Error('Release moved the end of the phrase');
        return ctx.resume();
      });
      const [audio]=await Promise.all([ctx.startRendering(),event]);
      const first=Math.round(shot.start*sr);
      const change=[0,1].map(ch=>{
        const x=audio.getChannelData(ch);
        return x.slice(first,first+9*n).map((v,i)=>v-x[first-2*n+i%n]);
      });
      return {change,release};
    }
    const full=await render({});
    for(const beat of [0,1,6]) {
      const {change,release}=await render({fadeIn:.25,fadeOut:.5},beat);
      let error=0,energy=0;
      const curve=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
      for(let j=0;j<9*n;j++) {
        const t=j/n;
        const expected=t>release&&release<4?
          curve(release/2)*curve(1-(t-release)/4):curve(t/2)*curve((8-t)/4);
        for(let ch=0;ch<2;ch++) {
          const ref=full.change[ch][j]*expected;
          energy+=ref*ref;
          error+=(change[ch][j]-ref)**2;
        }
      }
      const relative=Math.sqrt(error/energy);
      if(!(relative<.003))throw Error('Fade tracking '+JSON.stringify({mode,club,beat,relative}));
      worst=Math.max(worst,relative);
    }
  }
  return worst;
}

async function touchFades(page,tap,sizes) {
  for(const [width,height] of sizes) {
    await page.setViewportSize({width,height});
    await tap('#fades');
    assert(await page.evaluate(()=>fadeEditor.open&&fadeEditor.scrollHeight<=fadeEditor.clientHeight+1));
    await tap('#fadePresets button:nth-child(4)');
    assert(await page.evaluate(()=>spec.fadeIn===.25&&spec.fadeOut===.25));
    await tap('#fadeDone');
  }
  await tap('#length button:nth-child(4)');
  await tap('#fades');
  assert.equal(await page.locator('#outTime').textContent(),'1 bar');
  await page.locator('#fadeIn').fill('2');
  await page.locator('#fadeOut').fill('6');
  assert(await page.evaluate(()=>spec.fadeIn===.125&&spec.fadeOut===.375));
  await tap('#fadeDone');
  await tap('#length button:nth-child(3)');
  await tap('#fades');
  assert.equal(await page.locator('#inTime').textContent(),'1 beat');
  assert.equal(await page.locator('#outTime').textContent(),'3 beats');
  await tap('#fadePresets button:last-child');
  assert(await page.evaluate(()=>spec.fadeIn===.5&&spec.fadeOut===.5));
  await tap('#fadePresets button:first-child');
  await tap('#fadeDone');
  assert(await page.evaluate(()=>!spec.fadeIn&&!spec.fadeOut));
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
    assert.equal(stats.tested,live?144:864);
    await touchRooms(page,tap,status,clockRunning,sizes);
    await touchPages(page,tap,status);
    await touchFades(page,tap,sizes);
    console.log('Fade tracking',await page.evaluate(fadeTests));
    const rooms=await page.evaluate(roomTests,!live);
    assert.equal(rooms.tested,live?24:216);
    console.log('Listener',JSON.stringify(rooms));
    assert.deepEqual(errors,[]);
    console.log(mobile?'WebKit touch':'Chrome',live?'online':'offline',JSON.stringify(stats));
  } finally {await b.close()}
}
(async()=>{await check(false);await check(true)})().catch(err=>{console.error(err);process.exitCode=1});
