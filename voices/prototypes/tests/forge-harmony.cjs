// Exercise the shared DSP and the real four-output player. Use --live after Pages publishes.
const {chromium,webkit}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');
const file=join(__dirname,'../forge.html'),html=readFileSync(file,'utf8');
const core=html.split('<script id="core">')[1].split('</script>')[0];
const recipesText='const recipes=['+html.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {engine,backing,patch,chords,intervals,recipes,applyRecipe}=Function(core+recipesText+
 ';return {engine,backing,patch,chords,intervals,recipes,applyRecipe}')();
const b=backing(0);
const run=(p,volts=[0,0,0,0],n=16000)=>{
 const e=engine(p,b),out=new Float32Array(n),stems=Array.from({length:6},()=>new Float32Array(n));
 e.setCV(volts);e.step(out,stems);assert(out.every(Number.isFinite));
 return {...e.info(),upper:stems[4],sub:stems[5]};
};
function dsp(){
 const p=patch();p.hold=true;
 const base=run(p);
 for(const [j,[name,steps]] of chords.entries()){
  p.harmony.chord=j;
  const a=run(p);
  assert.deepEqual(a.notes,j===10?[0,3,7,10]:steps,name);
  assert.deepEqual(a.sub,base.sub);
  if(j)assert.notDeepEqual(a.upper,base.upper);
 }
 p.harmony.chord=2;p.harmony.inversion=1;
 assert.deepEqual(run(p).notes,[3,7,12]);
 p.harmony.voicing=1;assert.deepEqual(run(p).notes,[3,19,12]);
 p.harmony.voicing=2;assert.deepEqual(run(p).notes,[3,7,24]);
 p.harmony.chord=0;assert.deepEqual(run(p).upper,base.upper);
 p.harmony.musical=true;
 for(const [i,n] of intervals.entries()){
  p.knobs[1]=i;assert.equal(run(p,undefined,128).ratio,2**(n/12));
 }
 p.knobs[1]=2;p.knobs[4]=64;
 Object.assign(p.harmony,{inversion:0,voicing:0,chord:2});
 assert.deepEqual(p.motion.inputs.map(r=>r.dest),[45,46,47,20]);
 p.motion.inputs.forEach((r,i)=>Object.assign(r,{src:i+6,depth:35}));
 const normal=run(p,[5,-5,5,-5]);
 for(const [j,{dest}]of p.motion.inputs.entries()){
  const min=j<2?-100:0,max=100;
  const target=Math.min(max,Math.max(min,p.knobs[dest]+(j%2?-1:1)*.35*(max-min)));
  assert(Math.abs(normal.k[dest]-target)<.001,'default drive from CV '+(j+1));
 }
 p.motion.inputs.forEach((r,i)=>Object.assign(r,{dest:['chord','inversion',7,'interval'][i],depth:100}));
 const a=run(p,[1,1.25,2.5,-2.5]);
 assert.deepEqual(a.ports,[.2,.25,.5,-.5]);
 assert.equal(a.chord,4);assert.deepEqual(a.notes,[2,7,12]);
 assert(Math.abs(a.k[7]-50)<.001);assert(Math.abs(a.ratio-.5)<.001);
 assert.deepEqual(a.sub,base.sub);
 for(let i=0;i<4;i++){
  const volts=[1,1.25,2.5,-2.5];volts[i]=0;
  assert.notDeepEqual(run(p,volts).upper,a.upper);
 }
 assert.deepEqual(run(p,[6,-8,8,7]).ports,[1,-1,1,1]);
 const x=patch();x.motion.amp=2;
 Object.assign(x.motion.env[1],{attack:10,decay:20,sustain:50,release:200});
 const gate=backing(0,{...b.score,notes:[[0,.5,0]]});
 const e=engine(x,gate);
 e.step(new Float32Array(1800));assert.equal(e.info().source[7],.5);
 e.step(new Float32Array(2000));assert(e.info().source[7]>0&&e.info().source[7]<.5);
 e.step(new Float32Array(10000));assert.equal(e.info().source[7],0);
 const added=recipes.slice(128,152).map((_,i)=>applyRecipe(patch(),128+i));
 assert.equal(added.length,24);
 assert.equal(new Set(added.map(p=>p.harmony.chord)).size,chords.length);
 assert.equal(new Set(added.flatMap(p=>p.motion.lfo.map(l=>l.shape))).size,6);
 assert(added.filter(p=>p.motion.inputs.every(r=>r.src)).length>=4);
 console.log('Chord pitches, inversions, all interval steps, root isolation, four simultaneous CV inputs and ADSR release passed');
}
async function browserTest(){
 const safari=process.argv.includes('--webkit'),live=process.argv.includes('--live');
 const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1310,height:940},hasTouch:true,acceptDownloads:true});
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.setDefaultTimeout(7500);
  const local=pathToFileURL(file),url=live?new URL('https://cgestes.github.io/Eurorack-modules/prototypes/voices/forge.html'):local;
  if(live)url.searchParams.set('v',process.env.FORGE_VERSION||Date.now());
  url.hash='four-hands';
  const response=await page.goto(url.href);if(live)assert.equal(await response.text()===html,true,'deployed Forge differs');
  const click=id=>page.click('#'+id),select=(id,i)=>page.selectOption('#'+id,{value:String(i)});
  await page.waitForFunction(()=>activeRecipe===146&&info.ports?.length===4);
  // An explicit audition demonstrates a different patch. Editing just one
  // amount must not install the rest of that patch as a personal CV map.
  await click('socket4');await page.fill('#amount0','-61');await click('close');
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem(jackKey))),
   [45,46,47,20].map((dest,i)=>({dest,depth:i?35:-61})));
  const checkPositions=()=>page.evaluate(()=>[...document.querySelectorAll('#metal [data-part=pot],#metal [data-part=fader],#metal [data-part=route]')].filter(e=>{
   const v=+e.getAttribute('aria-valuenow');
   return e.dataset.part==='route'?v!==2-P.wiring[e.id.slice(7)]:v!==P.knobs[Number(e.id.replace(/\D/g,''))];
  }).map(e=>e.id));
  for(const i of [2,17,0,146]){
   await select('recipe',i);assert.deepEqual(await checkPositions(),[]);
   assert(await page.isDisabled('#align'));
  }
  await click('pageVOICE');await click('shiftKey');await click('enc0');
  assert.equal(await page.locator('#unison,#detune').count(),0);
  await select('chord',10);await select('toneCount',3);
  await page.fill('#tone4','17');await select('layout',2);
  assert(await page.evaluate(()=>P.harmony.custom[4]===17&&P.harmony.voicing===2));
  await select('tuning',0);await select('interval',7);
  assert(await page.evaluate(()=>!P.harmony.musical&&P.knobs[1]===7));
  await select('tuning',1);assert(await page.evaluate(()=>P.harmony.musical&&P.knobs[1]===14));
  await click('exprTab2');await select('env0trigger',0);await select('env0kind',1);
  await page.fill('#env0release','670');await select('ampEnv',1);
  await click('exprTab3');await select('lfo0sync',0);await page.fill('#lfo0hz','3.41');
  await click('exprTab1');await select('cable0',5);await page.fill('#volts0','2.5');
  await click('close');
  await click('store');await page.locator('#slots button').first().click();
  const original=await page.evaluate(()=>capture(P));
  await select('recipe',0);
  await page.locator('#slots button').first().click();
  assert.deepEqual(await page.evaluate(()=>capture(P)),original);
  await select('recipe',146);
  if(!safari){await click('play');await page.waitForFunction(()=>running&&info.total>15000)}
  for(const id of [4,5,10,11]){
   await click('socket'+id);assert.equal(await page.locator('#exprTab1').getAttribute('aria-pressed'),'true');
   if(id!==11)await click('close');
  }
  await click('connectRast');
  await page.waitForFunction(()=>signalLive&&incoming.some(v=>Math.abs(v)>.2));
  const first=await page.evaluate(()=>incoming);
  await page.waitForFunction(v=>v.some((x,i)=>Math.abs(incoming[i]-x)>.1),first);
  const cables=await page.evaluate(()=>P.motion.inputs);
  await click('editRast');
  const child=page.frameLocator('#rastBox iframe');
  assert.equal(await child.locator('#presets').inputValue(),'6');
  await child.locator('#presets').selectOption('2');
  await child.locator('#pause').click();
  await click('rastClose');
  if(!safari){
   await page.waitForFunction(()=>info.ports.every((v,i)=>Math.abs(v*5-incoming[i])<.0001));
   assert.equal(await page.textContent('#save'),'Record 2 bars');
   // The worklet must receive the moving voltages even with both dialogs closed.
   const before=await page.evaluate(()=>info.ports);
   await click('editRast');await child.locator('#pause').click();await click('rastClose');await click('close');
   const saved=page.waitForEvent('download',{timeout:14000});
   await click('save');
   await page.waitForFunction(v=>info.ports.some((x,i)=>Math.abs(x-v[i])>.05),before);
   const download=await saved,bytes=readFileSync(await download.path());
   assert.equal(bytes.toString('ascii',0,4),'RIFF');
   assert.equal(bytes.length,44+2*await page.evaluate(()=>getBank(P.scene).n));
   assert(bytes.subarray(44).some(Boolean));
   await download.delete();await click('socket4');
  }
  for(const [w,h] of [[320,680],[390,844],[844,390],[568,272]]){
   await page.setViewportSize({width:w,height:h});
   for(const i of [0,1,2,3]){
    await click('exprTab'+i);
    assert(await page.evaluate(()=>$('modal').scrollWidth<=$('modal').clientWidth+1),w+' / tab '+i);
   }
  }
  await page.setViewportSize({width:1310,height:940});
  await click('close');await select('recipe',147);await click('initEncoders');
  assert.deepEqual(await page.evaluate(()=>P.motion.inputs),cables);
  await click('socket4');await click('disconnectCV');await click('close');
  assert(await page.evaluate(()=>!signalLive&&!rastFrame&&P.motion.inputs.every(r=>r.src===0)));
  if(!safari)await click('play');
  await select('recipe',152);
  assert.deepEqual(await checkPositions(),[]);
  await click('envKey');
  await page.locator('#enc0').press('End');
  assert.equal(await page.evaluate(()=>P.motion.vca[0]),3);
  await click('envKey');await page.locator('#enc0').press('Home');
  await click('shiftKey');await page.locator('#enc3').press('End');
  assert(await page.evaluate(()=>P.motion.env[0].attack===0&&P.motion.env[0].curve===100));
  await click('cvKey');await page.locator('#enc1').press('Home');
  assert.equal(await page.evaluate(()=>P.motion.inputs[1].depth),-100);
  await click('shiftKey');await page.locator('#enc1').press('End');
  assert(await page.evaluate(()=>P.motion.inputs[1].dest===FOLD));
  await click('enc1');
  assert(await page.evaluate(()=>P.motion.inputs[1].dest===PD_B&&P.motion.inputs[1].depth===-100));
  await click('socket5');await click('exprTab2');await select('vca2',2);
  assert.equal(await page.evaluate(()=>P.motion.vca[2]),2);await click('close');
  for(const [id,m] of [['rawA',8],['rawB',9],['resOut',10]]){
   await click('socket'+id);assert.equal(await page.evaluate(()=>P.monitor),m);
   await click('socket'+id);assert.equal(await page.evaluate(()=>P.monitor),0);
  }
  for(const id of ['expm','resIn','sync','bpitch']){
   await click('socket'+id);await page.locator('#options button').nth(id==='bpitch'?25:3).click();
  }
  await select('recipe',0);
  assert.deepEqual(await page.evaluate(()=>P.inlets),{pm:3,res:3,sync:3,pitch:0});
  await click('pot25');await click('close');
  assert.match(await page.getAttribute('#lcd','aria-label'),/EXT MOD replaces C/);
  await page.goto('about:blank');url.hash='instrument';await page.goto(url.href);
  await click('pageWAVE');await page.locator('#enc3').press('End');
  await page.locator('#pot3').press('End');await page.locator('#switch-ab').press('Home');
  await page.reload();await page.waitForFunction(()=>info.outputs);
  assert(await page.evaluate(()=>P.knobs[FOLD]===100&&P.knobs[3]===init[3]&&P.wiring.ab===0));
  await checkJackMemory(page);
  assert.deepEqual(errors,[]);
  console.log((live?'Live ':'')+(safari?'WebKit':'Chrome')+' · panel recall, four sockets, saved motion, CV stream, embedded Rastouille controls and phone layouts passed');
 }finally{await browser.close()}
}
async function checkJackMemory(page){
 const read=()=>page.evaluate(()=>P.motion.inputs);
 const click=id=>page.click('#'+id);
 await click('socket4');await click('resetCV');
 assert.deepEqual((await read()).map(r=>[r.dest,r.depth]),[[45,35],[46,35],[47,35],[20,35]]);
 await click('chordRoute');await page.fill('#amount1','-73');
 await page.selectOption('#cable0','5');await page.fill('#volts0','1.75');await click('close');
 const live=await read();
 assert.deepEqual(live.map(r=>r.dest),['chord','inversion',7,'interval']);
 await click('store');await page.locator('#slots button').last().click();
 assert(await page.evaluate(()=>!('inputs' in slots[3].sound.motion)));
 await click('cvKey');await click('enc0');
 const target=await read();
 assert.deepEqual(target,[{...live[0],dest:45},...live.slice(1)]);
 await page.check('#follow');
 await page.selectOption('#recipe','147');await page.selectOption('#modPreset','151');
 await click('revert');await click('modRevert');
 assert.deepEqual(await read(),target);
 await click('initEncoders');
 assert.deepEqual(await read(),target);
 await page.locator('#slots button').last().click();
 assert.deepEqual(await read(),target);
 assert.deepEqual(await page.evaluate(()=>{
  const before=JSON.stringify(P.motion.inputs),changed=[];
  for(let i=0;i<recipes.length;i++){
   const ref=String(i);
   applyPart(ref,moduleKeys);applyPart(ref,modKeys);
   if(JSON.stringify(P.motion.inputs)!==before)changed.push(programNumber(i));
  }
  return changed;
 }),[]);
 await page.reload();await page.waitForFunction(()=>info.outputs);
 assert.deepEqual(await read(),target.map(r=>({...r,src:0,volts:0})));
 await click('socket4');await click('resetCV');await click('close');
 await page.reload();await page.waitForFunction(()=>info.outputs);
 assert.deepEqual((await read()).map(r=>[r.dest,r.depth]),[[45,35],[46,35],[47,35],[20,35]]);
 // A pre-upgrade manual start may contain cables. Only import destinations and depths.
 await page.addInitScript(rows=>{
  localStorage.removeItem('modularcore.forge.cv.1');
  const legacy=JSON.parse(localStorage.getItem('modularcore.forge.instrument.1'));
  legacy.motion.inputs=rows;
  legacy.muted=[true,true,true,false,true,true]; // Stored before Strike, Res and Sub became audition-only.
  localStorage.setItem('modularcore.forge.instrument.1',JSON.stringify(legacy));
 },live);
 await page.reload();await page.waitForFunction(()=>info.outputs);
 assert.deepEqual(await read(),live.map(r=>({...r,src:0,volts:0})));
 assert.deepEqual(await page.evaluate(()=>P.muted),[true,false,false,false,true,false]);
 console.log('Jack normals, independent assignments, Init, A–D and power cycle passed');
}
dsp();browserTest().catch(e=>{console.error(e);process.exitCode=1});
