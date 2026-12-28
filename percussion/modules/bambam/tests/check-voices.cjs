// Exercise the integrated voice tools in both instruments. Use --browser for
// the optional Chrome pass and --write to capture the panel in that pass.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const read=f=>fs.readFileSync(join(__dirname,'..',f),'utf8').split('<script id="synth">')[1].split('</script>')[0];
const code=read('plus.html');
assert(code===read('panels/index.html'));
const {patchAt,renderMix,rate,motionDefaults,motionFields,motionDemos,applyMotionDemo}=
  Function(code+';return {patchAt,renderMix,rate,motionDefaults,motionFields,motionDemos,applyMotionDemo}')();
const power=(a,start=0,end=a.length)=>a.subarray(start,end).reduce((s,v)=>s+v*v,0);
function demo(id){
  const p=patchAt(motionDemos[id][1]);
  applyMotionDemo(p,id);
  return p;
}
function checked(p,cycle=false){
  const s=renderMix(p,{cycle,captureLayers:true});
  for(const data of [s.left,s.right,s.audio,s.side,s.motion,...s.taps]){
    assert.equal(data.length,s.audio.length);
    assert(data.every(Number.isFinite));
  }
  for(const data of [s.left,s.right])assert(data.every(x=>Math.abs(x)<.981));
  assert(power(s.audio)>.1);
  return s;
}
const checks={
  2:['vstart','vend','vtime','formant','resonance'],
  4:['slide','glide','interval'],
  6:['sendB','echo','feedback','highpass','lowpass','division'],
  10:['choke','closeat'],
  11:['metal','rattle','tail'],
  13:['attack','curve']
};
const covered=new Set();
for(const [id,keys] of Object.entries(checks)){
  const p=demo(+id),a=checked(p),b=checked(p,true);
  assert.equal(b.audio.length%Math.round(rate*60/p.bpm),0);
  for(const k of keys){
    const q=structuredClone(p);
    const [,,min,max]=motionFields[k];
    q.mods[k]=q.mods[k]===min?max:min;
    const c=checked(q);
    assert(a.audio.some((x,i)=>Math.abs(x-(c.audio[i]||0))>.00001),k);
    covered.add(k);
  }
  if(id==='4'){
    assert.equal(a.audio.length,2*rate);
    assert(power(a.taps[1],rate)>1);
    assert.equal(power(a.taps[0],rate),0);
  }
  if(id==='6'){
    assert(a.period>3&&b.period<.5);
    assert(power(a.audio,rate)>1e-4);
    assert(a.audio.some((x,i)=>i<b.audio.length&&Math.abs(x-b.audio[i])>.001));
    p.mods.feedback=0;
    assert.equal(power(checked(p).audio,rate),0);
  }
  if(id==='10')assert.equal(power(a.taps[2],Math.ceil(rate*.277)),0);
  if(id==='11')assert(power(a.taps[2],Math.floor(rate*.7))>.01);
  if(id==='13')assert(power(b.taps[2],rate/2)>100*power(b.taps[2],0,rate/5));
}
for(const k of ['sendA','sendC']){
  const p=patchAt(16);p.mods=motionDefaults();p.mods[k]=80;
  const a=checked(p);
  assert(power(a.audio,Math.floor(rate*.32))>.001);
  covered.add(k);
}
assert.deepEqual([...covered].sort(),Object.keys(motionFields).sort());
const combined=patchAt(16);
combined.mods={...motionDefaults(),slide:2,formant:84,tail:260,rattle:76,attack:52,closeat:202,sendA:25,sendB:55,sendC:67,feedback:60};
const combo=checked(combined);
assert(combo.withoutC&&combo.audio.length===combo.withoutC.audio.length);
assert(combo.audio.some((x,i)=>Math.abs(x-combo.withoutC.audio[i])>.001));
combined.stereo[0]=0;
const mono=checked(combined);
assert.deepEqual(mono.left,combo.audio);
assert.deepEqual(mono.right,combo.audio);
console.log('All six sounds, all 23 parameters, combined routing, choke, tails, tempo and mono passed.');

async function chrome(){
  const {chromium}=require('playwright');
  const browser=await chromium.launch({channel:'chrome',args:['--mute-audio']});
  try{
    for(const url of ['plus.html','panels/index.html']){
      const page=await browser.newPage({viewport:{width:1440,height:1030}});
      const errors=[];
      page.setDefaultTimeout(7500);
      page.on('pageerror',e=>errors.push(e.message));
      page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
      const panel=url!=='plus.html';
      const idle=()=>page.waitForFunction(()=>!!sound&&!(typeof queued==='number'?queued:pending));
      const click=async selector=>{await page.click(selector);await idle()};
      await page.goto(pathToFileURL(join(__dirname,'..',url)).href+'#demo-11');
      await idle();
      assert.equal(await page.evaluate(()=>p.mods.tail),400);
      if(panel&&process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'../docs/images/voice-tools.png')});
      const loop=panel?'#repeat':'#loop';
      await click(loop);
      for(const id of [2,4,10,11,13,6]){
        await click('[data-demo="'+id+'"]');
        assert(await page.evaluate(()=>player.current.source.loop&&sound.cycle&&player.current.source.buffer.length===sound.audio.length));
        if(id===11){
          await click('.vcut');
          assert(await page.evaluate(()=>!!player.current.closed));
        }
      }
      await click('[data-tab="5"]');
      await page.selectOption('[data-field="division"]','3');await idle();
      assert.equal(await page.evaluate(()=>p.mods.division),3);
      if(panel){
        assert.deepEqual(await page.evaluate(()=>pageKeys()),['0+division','0+feedback','0+highpass','0+lowpass','0+echo']);
        await page.locator('#device [data-type=encoder]').nth(1).press('ArrowDown');await idle();
        assert.equal(await page.inputValue('[data-field="feedback"]'),'62');
      }else{
        const done=page.waitForEvent('download');await click('#save');
        const file=await done;
        const bytes=fs.readFileSync(await file.path());
        assert.equal(bytes.readUInt32LE(24),48000);
        assert.equal(bytes.length,44+Math.round(rate*60/140)*10*4);
      }
      await click(loop);
      await click('.vreset');
      assert(await page.evaluate(()=>JSON.stringify(p.mods)===JSON.stringify(motionDefaults())));
      await page.setViewportSize({width:375,height:844});
      await click('[data-demo="4"]');
      await page.selectOption('[data-field="slide"]','1');await idle();
      assert(await page.evaluate(()=>p.mods.slide===1&&document.documentElement.scrollWidth<=innerWidth));
      assert.deepEqual(errors,[]);
      console.log(url,'passed all demos, mixed playback, controls and phone width.');
    }
  }finally{await browser.close()}
}
if(process.argv.includes('--browser'))chrome().catch(err=>{console.error(err);process.exitCode=1});
