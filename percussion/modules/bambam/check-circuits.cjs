// node check-circuits.cjs [--reference /path/to/engine.js] [--browser] [--write]
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8').split('<script id="synth">')[1].split('</script>')[0];
const code=read('plus.html');
assert.equal(code,read('panels/index.html'));
const {patchAt,renderMix,rate,os,circuitExamples,driveProfiles,reanimate,biteDrive,sagStage,wav}=
  Function(code+';return {patchAt,renderMix,rate,os,circuitExamples,driveProfiles,reanimate,biteDrive,sagStage,wav}')();
const amp=x=>Math.sqrt(x.reduce((s,v)=>s+v*v,0)/x.length);
const db=x=>20*Math.log10(x);
const diff=(a,b)=>amp(a.map((x,i)=>x-b[i]));
const ref=process.argv.indexOf('--reference');
if(ref>=0){
  // Optional comparison against the original Fonderie playground. Same bus,
  // pitch, envelope and duration, before BAMBAM's return high-pass filter.
  const source=fs.readFileSync(process.argv[ref+1],'utf8');
  const {core,drive}=Function(source.replace('  const TAPS =','  return {core,drive};\n  const TAPS =')+';return engine()')();
  const D=.18,F=rate*os,n=Math.round(D*F),m={glide:.03},swp=2;
  const env=Float32Array.from({length:n},(_,i)=>Math.exp(-2*i/n));
  const x=Float32Array.from(env,(e,i)=>e*(.82*Math.sin(i*.012)+.5*Math.sin(i*.167)));
  let worst=0;
  for(const [profile,[,boost,q,tone]] of driveProfiles.entries()){
    for(const [fold,slope,motion,bite,heat,cut] of [[80,9,100,770,2,0],[25,19,46,900,15,-8],[0,2,0,590,20,-15],[100,60,85,8600,36,-18]]){
      const params=[fold,slope,motion,bite,heat,cut],s={fold,slope,motion,tune:57};
      const z=x.slice();core(z,s,env,m,swp,D);
      const y=drive(z,{heat,boost,q,tone,cut,bite,fold:0},0);
      const ramp=reanimate(params),hot=biteDrive(params,profile);
      for(let i=0;i<n;i++){
        const hz=s.tune*2**(swp*Math.exp(-i/F/m.glide));
        const v=Math.fround(ramp(x[i],env[i],hz,i/n));
        worst=Math.max(worst,Math.abs(v-z[i]),Math.abs(Math.fround(hot(v))-y[i]));
      }
    }
  }
  console.log('Fonderie reference, 36 cases. Largest sample error',worst);
  assert(worst<2e-6);
}
for(const [id,[title,base,opts]] of Object.entries(circuitExamples)){
  const p=patchAt(base),original=renderMix(p);
  Object.assign(p,structuredClone(opts));
  const s=renderMix(p);
  assert(s.left.every(v=>Number.isFinite(v)&&Math.abs(v)<.981));
  assert(s.right.every(v=>Number.isFinite(v)&&Math.abs(v)<.981));
  assert.equal(!!s.scope,p.fonderie);
  assert(diff(original.audio,s.audio)>.004,title);
  const delta=db(amp(s.audio)/amp(original.audio));
  console.log(title,'relative Mid RMS',delta.toFixed(2),'dB');
  for(const [key,flag] of [['ramp','fonderie'],['split','splitGrind']]){
    if(!p[flag])continue;
    const values=key==='ramp'?[92,49,10,3800,21,-12]:[91,2390,5,21,1300];
    const q=structuredClone(p);
    if(key==='ramp')q.ramp=[80,9,100,770,10,0];
    const a=renderMix(q);
    values.forEach((v,i)=>{
      const t=structuredClone(q);t[key][i]=v;
      assert(diff(a.audio,renderMix(t).audio)>1e-6,id+' inactive '+key+' '+i);
    });
  }
  p.stereo[0]=0;
  const mono=renderMix(p);assert(mono.left.every((x,i)=>x===mono.right[i]));
  assert.deepEqual(mono.audio,s.audio);
  p.fonderie=p.splitGrind=false;p.sag=0;
  assert.deepEqual(renderMix(p).audio,original.audio);
}
for(const n of [0,1,3,5,46,59]){
  const p=patchAt(n);
  p.bypass=p.muteGrind=true;
  const dry=renderMix(p);
  p.fonderie=p.splitGrind=true;
  assert.deepEqual(renderMix(p).left,dry.left);
}
// The peak stays put for two seconds, even at the shortest time. In
// this base-rate test 20 us is at most one sample, so the ratios are exact.
assert.equal(sagStage(0,120000),null);
for(const [amount,expected] of [[100,1],[40,.46],[-100,.016],[-300,0]]){
  const step=sagStage(amount,20,rate);
  assert.equal(step(1),1);
  assert(Math.abs(step(.1)-expected)<1e-6);
  assert.equal(step(1.5),1.5);
}
const instant=sagStage(300,20,rate);
instant(1);assert(Math.abs(instant(.00001)-.03070)<1e-6);
const held=sagStage(100,20,rate);
held(1);
for(let i=0;i<2*rate;i++)assert(Math.abs(held(.1)-1)<1e-6);
assert(held(.1)<1);
for(const [,base,opts] of Object.values(circuitExamples).filter(e=>e[2].sag)){
  const p={...patchAt(base),...opts},wet=renderMix(p),off=renderMix({...p,sag:0});
  assert(diff(wet.audio,off.audio)>.002);
  assert(diff(wet.audio,renderMix({...p,sagUs:2000000}).audio)>1e-5);
  const early=renderMix({...p,sagRoute:0});
  assert.deepEqual(renderMix({...p,sag:0,sagRoute:0}).audio,off.audio);
  assert.deepEqual(renderMix({...p,bypass:true,sagRoute:0}).audio,renderMix({...p,bypass:true}).audio);
  if(p.send.some(Boolean)&&!p.bypass&&p.fx[5])assert(diff(wet.send,early.send)>1e-4);
  const dry={...p,bypass:true,muteGrind:true};
  assert.deepEqual(renderMix(dry).left,renderMix({...dry,sag:0}).left);
}
for(const fonderie of [false,true])for(const splitGrind of [false,true]){
  const p={...patchAt(5),sag:160,sagUs:13000,fonderie,splitGrind};
  // No position can make F pump G. With SAG bypassed the switch must null.
  const g=renderMix({...p,bypass:true}).send,off=renderMix({...p,sag:0});
  const outputs=[];
  for(const sagRoute of [0,1,2]){
    const q={...p,sagRoute};
    assert.deepEqual(renderMix({...q,sag:0}).audio,off.audio);
    assert.deepEqual(renderMix({...q,bypass:true}).send,g);
    const both=renderMix(q).send,f=renderMix({...q,muteGrind:true}).send;
    assert(both.every((v,i)=>Math.abs(v-f[i]-g[i])<2e-6));
    for(const prev of outputs)assert(diff(prev,f)>1e-4);
    outputs.push(f);
  }
}
console.log('SAG attack, hold, release, gate, ceiling, dry path and bus independence passed');
// Four identical triggers before and after each change. Match stereo RMS
// per pair by trimming the louder one. The instruments retain their own gains.
function sagReel(){
  const blocks=[];
  let frames=0;
  for(const [name,id,options] of Object.values(circuitExamples)){
    if(!options.sag||options.sagRoute===2)continue; // The band demo has its own comparison reel.
    const p={...patchAt(id),...options};
    const pair=[renderMix({...p,sag:0}),renderMix(p)];
    const levels=pair.map(s=>Math.hypot(amp(s.audio),amp(s.side)));
    const times=[];
    for(const [i,s] of pair.entries()){
      times.push((frames/rate).toFixed(2));
      const gain=.82*Math.min(...levels)/levels[i];
      for(let hit=0;hit<4;hit++){
        blocks.push({at:frames,s,gain});
        frames+=s.audio.length;
      }
      frames+=Math.round(rate*(i?.45:.15));
    }
    console.log(name,'off',times[0],'on',times[1]);
  }
  const mid=new Float32Array(frames),side=new Float32Array(frames);
  for(const {at,s,gain} of blocks){
    for(let i=0;i<s.audio.length;i++){
      mid[at+i]=gain*s.audio[i];side[at+i]=gain*s.side[i];
      assert(Math.abs(mid[at+i])+Math.abs(side[at+i])<1);
    }
  }
  fs.writeFileSync(path.join(__dirname,'SAG-AB.wav'),wav(mid,side));
}
if(process.argv.includes('--write'))sagReel();
async function checkPages(){
  const browser=await require('playwright').chromium.launch({channel:'chrome',args:['--mute-audio']});
  try{
    for(const file of ['plus.html','panels/index.html']){
      const panel=file.includes('panels'),errors=[];
      const page=await browser.newPage({viewport:{width:1460,height:1090}});
      page.setDefaultTimeout(5000);
      page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
      page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
      const idle=()=>page.waitForFunction(()=>!!sound&&!(typeof queued==='number'?queued:pending));
      const click=async selector=>{await page.click(selector);await idle()};
      await page.goto(pathToFileURL(path.join(__dirname,file)).href+'#twin-bus');
      await idle();
      assert(await page.evaluate(()=>p.fonderie&&p.splitGrind&&!!sound.scope));
      if(panel){
        for(let i=0;i<3;i++)await click('#device [aria-label=View]');
        assert.equal(await page.locator('#device .curve polyline').count(),2);
      }
      if(process.argv.includes('--write'))await page.screenshot({path:path.join(__dirname,panel?'circuits.png':'../../../tmp/fx/editor.png')});
      const loop=panel?'#repeat':'#loop';
      await click(loop);
      const dial=key=>panel?page.locator('#device [data-n="'+key+'"]'):null;
      const knob=panel?dial(await page.evaluate(()=>m.controls.findIndex(c=>c.key==='r1'))):page.locator('#ramp .knob').nth(1);
      await knob.press('ArrowUp');await idle();
      const slope=await page.evaluate(()=>p.ramp[1]);assert.notEqual(slope,15);
      const flipF=panel?'#device [role=switch][aria-label=Reanimator]':null;
      const flipG=panel?'#device [role=switch][aria-label=Grind]':null;
      await click(flipF||'[data-f="0"]');
      assert(await page.evaluate(()=>!sound.scope&&p.splitGrind));
      await click(flipG||'[data-g="0"]');await click(flipF||'[data-f="1"]');
      assert.equal(await page.evaluate(()=>p.ramp[1]),slope);
      await page.selectOption('#circuits [aria-label="Drive profile"]','7');await idle();
      await page.locator('#circuits .shapeLine input').press('Home');await idle();
      assert.deepEqual(await page.evaluate(()=>[p.profile,p.ramp[5]]),[7,-18]);
      for(const id of Object.keys(circuitExamples)){
        await page.selectOption('#circuits select:first-of-type >> nth=0',id);await idle();
        assert(await page.evaluate(()=>player.current.source.loop&&sound.cycle&&sound.left.every(Number.isFinite)));
      }
      await click(loop);
      if(panel)await click('#sagPots'); // Original 24 HP plate uses sliders and the encoder page.
      await page.goto(pathToFileURL(path.join(__dirname,file)).href+'#sag');
      await page.waitForFunction(()=>p.sag===160&&p.sagRoute===1&&p.sagUs===3200);await idle();
      for(const stop of [0,2,1]){
        await click('#sagRoute [data-stop="'+stop+'"]');
        assert.equal(await page.evaluate(()=>p.sagRoute),stop);
      }
      assert.equal(await page.inputValue('#sagAmount'),'160');
      if(panel)assert.deepEqual(await page.evaluate(()=>pageKeys().slice(0,2)),['0+sag','0+sagUs']);
      if(process.argv.includes('--write'))await page.screenshot({path:path.join(__dirname,panel?'sag.png':'../../../tmp/fx/sag-editor.png')});
      await click('#sagAB');assert.equal(await page.evaluate(()=>p.sag),0);
      await click('#sagAB');assert.equal(await page.evaluate(()=>p.sag),160);
      await page.locator('#sagTime').press('Home');await idle();
      assert.equal(await page.evaluate(()=>p.sagUs),20);
      await page.locator('#sagTime').press('ArrowRight');await idle();
      assert(await page.evaluate(()=>p.sagUs>20));
      await page.locator('#sagTime').press('End');await idle();
      await page.locator('#sagAmount').press('Home');await idle();
      assert.deepEqual(await page.evaluate(()=>[p.sag,p.sagUs]),[-300,2000000]);
      if(panel){
        await click('#device [aria-label=Play]');await click('#device [aria-label=Play]');
        assert.equal(await page.evaluate(()=>bank),11);
        const row=page.locator('#device [data-type=encoder]');
        await row.nth(0).press('ArrowUp');await idle();
        assert.equal(await page.inputValue('#sagAmount'),'-299');
        await row.nth(1).press('Home');await idle();
        assert.equal(await page.inputValue('#sagTime'),'0');
      }
      await page.setViewportSize({width:375,height:820});
      await click('[data-g="1"]');
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      assert.deepEqual(errors,[]);
      console.log(file,'switches, retained edits, scope, loop examples, drive and phone layout passed');
      await page.close();
    }
  }finally{await browser.close()}
}
if(process.argv.includes('--browser'))checkPages().catch(e=>{console.error(e);process.exitCode=1});
