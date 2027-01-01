const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1380,height:980},acceptDownloads:true,hasTouch:true});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  await page.goto(pathToFileURL(join(__dirname,'../forge.html')).href+'#editor');
  await page.waitForFunction(()=>info.scope?.length===768);
  await page.waitForSelector('#cvLane16');
  if(process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'../media/forge.png'),fullPage:true});
  const group=(id,i)=>page.locator('#'+id+' button').nth(i).click();
  const bounds=id=>page.locator('#'+id).boundingBox();
  const drag=async(id,a,b)=>{
   await page.locator('#'+id).scrollIntoViewIfNeeded();
   const r=await bounds(id);
   const move=([x,y])=>page.mouse.move(r.x+r.width*x,r.y+r.height*y,{steps:5});
   await move(a);await page.mouse.down();await move(b);await page.mouse.up();
  };
  await page.click('#play');
  await page.waitForFunction(()=>workletReady&&info.total>2048&&ac.state==='running');
  await page.evaluate(()=>{
   window.firstNode=playing.node;
   const tap=ac.createAnalyser();
   master.connect(tap);
   window.peak=()=>{
    const x=new Float32Array(tap.fftSize);tap.getFloatTimeDomainData(x);
    return x.reduce((p,v)=>Math.max(p,Math.abs(v)),0);
   };
  });
  const audible=()=>page.waitForFunction(()=>window.peak()>.001);
  await audible();
  await page.click('#hold');await page.check('#follow');
  const sounds=await page.locator('#recipe option').count();
  assert.equal(sounds,228);
  for(const id of ['recipe','modPreset','reference']){
   assert.deepEqual(await page.locator('#'+id+' optgroup').evaluateAll(groups=>
    groups.map(g=>[g.label,g.children.length])),[
    ['Originals',28],['Atmospheres',25],['Transitions',25],['Hardcore leads',25],['Processors',25],['Harmony',12],['Motion',6],['Four inputs',6],['Operators',4],['Patch cables',4],['Wavetables',20],['Cross modulation',36],['Mean kicks',8],['Body voices',4]]);
  }
  for(let i=0;i<sounds;i++){
   await page.selectOption('#recipe',String(i));
   await page.waitForFunction(i=>activeRecipe===i&&P.knobs.every((v,n)=>v===recipes[i][1][n]),i);
   await audible();
  }
  await page.selectOption('#recipe','5');
  for(let i=0;i<22;i++){
   const k=await page.evaluate(i=>P.knobs[i],i);
   if(i===5||i===6)await page.click('#knob'+i);
   else await drag('knob'+i,[.5,.5],[.5,.14]);
   assert(await page.evaluate(([i,k])=>P.knobs[i]!==k,[i,k]),'knob '+i);
  }
  await page.dblclick('#knob0');assert.equal(await page.evaluate(()=>P.knobs[0]),78);
  await page.click('#revert');
  for(let i=0;i<6;i++){
   await page.click('#solo'+i);await audible();
   assert.equal(await page.evaluate(()=>P.monitor),i+2);
   await page.click('#bypass'+i);
   assert(await page.evaluate(i=>P.muted[i],i));
   await page.click('#bypass'+i);await page.click('#solo'+i);
   assert.equal(await page.evaluate(()=>P.monitor),0);
  }
  for(let i=0;i<14;i++){
   if(i===2)await page.selectOption('#modPreset','0');
   if(i===10)await page.evaluate(()=>{
    for(const r of P.motion.routes)if(r.dest!==7)Object.assign(r,emptyRoute());
    changed();
   });
   await page.click('#jack'+i);
   await group('options',1);
   if(await page.locator('#modal').isVisible()){
    await page.locator('#cvDepth').fill('-21');await page.click('#close');
   }
   assert.equal(await page.locator('#jack'+i).getAttribute('aria-pressed'),'true');
  }
  assert(await page.evaluate(()=>routeTo(P,7)?.depth===-21&&routeTo(P,7)?.src===8&&P.exciter===1&&routeTo(P,41)?.src===8&&routeTo(P,42)?.src===8));
  for(const [i,m] of [[14,6],[15,7],[16,1]]){
   await page.click('#jack'+i);assert.equal(await page.evaluate(()=>P.monitor),m);await audible();
  }
  assert(await page.evaluate(()=>playing.node===window.firstNode&&info.total>2048));
  await page.click('#reset');await page.check('#follow');
  await page.selectOption('#recipe','2');
  await page.click('#knob17',{button:'right'});await group('options',2);await page.click('#close');
  await page.click('#store');await group('slots',0);
  await page.selectOption('#recipe','3');await group('slots',0);
  assert(await page.evaluate(()=>activeRecipe===2&&routeTo(P,17)?.src===9));
  for(const i of await page.evaluate(()=>scenes.flatMap((s,i)=>s.once?[]:[i]))){
   await page.selectOption('#scene',String(i));
   await page.waitForFunction(i=>playing.scene===i&&info.pos<.5,i);
   await audible();
  }
  await page.selectOption('#recipe','5');await page.selectOption('#scene','0');
  await group('listen',1);await page.locator('#knob21').focus();
  for(let n=0;n<4;n++)await page.keyboard.press('ArrowDown');
  const promise=page.waitForEvent('download');await page.click('#save');
  const file=await promise,bytes=readFileSync(await file.path());
  const ref=readFileSync(join(__dirname,'../media/forge-six-patches.wav'));
  assert.equal(bytes.length,44+(ref.length-44)/6);assert.equal(bytes.readUInt32LE(24),48000);
  let max=0;
  for(let i=44;i<bytes.length;i+=2)max=Math.max(max,Math.abs(bytes.readInt16LE(i)-ref.readInt16LE(i+4*(bytes.length-44))));
  console.log('WAV max difference vs Node',max,'LSB');
  assert(max<=2);
  await page.click('#play');await page.waitForFunction(()=>!running&&playing===null&&window.peak()<.0001);
  await page.reload();await group('slots',0);assert(await page.evaluate(()=>activeRecipe===2&&routeTo(P,17)?.src===9));
  for(const width of [320,375,390,430,600,768,856,950,1080,1130,1280,1650]){
   await page.setViewportSize({width,height:855});
   const overflow=await page.evaluate(()=>[document.body,...document.querySelectorAll('#bench, #bench button, #taps button,header, .actions')].filter(e=>e.scrollWidth-e.clientWidth>2).map(e=>[e.id||e.textContent.slice(0,22),e.scrollWidth-e.clientWidth]));
   assert.deepEqual(overflow,[],String(width)+' px '+JSON.stringify(overflow));
  }
  await page.setViewportSize({width:390,height:860});
  await page.tap('#mobile');await page.waitForFunction(()=>info.total>1024);
  await page.tap('#knob6');assert(await page.evaluate(()=>P.knobs[6]===1));
  await page.tap('#zoom');assert(await page.evaluate(()=>document.querySelector('.viewport').scrollLeft>0));
  await page.tap('#mobile');
  // Listening links recall a complete sound and a suggested pattern once.
  const demos=await page.evaluate(()=>recipes.flatMap((r,index)=>{
   const {slug,scene=0,hold=false,external=0}=r[5];
   const setup={index,scene,hold,external,inlets:{...patch().inlets,...r[5].inlets}};
   const examples=[{...setup,hash:programNumber(index)}];
   if(slug)examples.push({...setup,hash:slug});
   return examples;
  }));
  assert.equal(demos.length,436);
  const player=pathToFileURL(join(__dirname,'../forge.html')).href;
  for(const {index,hash,scene,hold,external,inlets} of demos){
   await page.goto('about:blank');
   await page.goto(player+'#'+hash);
   assert(await page.evaluate(i=>activeRecipe===i&&$('follow').checked&&!running&&
    $('recipe').value===String(i)&&$('modPreset').value===String(i)&&
    $('reference').querySelector('option[value="'+i+'"]')?.text.endsWith(recipes[i][0]),index),hash);
   assert.deepEqual(await page.evaluate(()=>P),await page.evaluate(({index,scene,hold,external,inlets})=>
    ({...applyRecipe(patch(),index),monitor:1,scene,hold,external,inlets}),{index,scene,hold,external,inlets}),hash);
  }
  // Changing the module alone keeps the modulation. Changing modulation
  // alone keeps the new controls. Both keep the selected pattern.
  await page.click('#toEditor');
  await page.uncheck('#follow');
  const original=await page.evaluate(()=>P);
  await page.selectOption('#recipe','20');
  const changed=await page.evaluate(()=>P);
  for(const key of ['motion','exciter','scene','external','hold','inlets'])assert.deepEqual(changed[key],original[key]);
  await page.selectOption('#modPreset','23');
  const hybrid=await page.evaluate(()=>P);
  for(const key of ['knobs','muted','trim','wiring','operators','scene','external','hold','inlets'])assert.deepEqual(hybrid[key],changed[key]);
  assert.equal(hybrid.exciter,1);assert.deepEqual(hybrid.motion.lfo.map(l=>l.beats),[4,4]);
  await page.check('#follow');
  assert.deepEqual(await page.evaluate(()=>P),await page.evaluate(({scene,external,hold,inlets})=>
   ({...applyRecipe(patch(),20),scene,monitor:1,external,hold,inlets}),original));
  console.log(demos.length+' listening links and independent module, modulation and pattern recall passed');
  // Exercise the iPhone media route on a fresh context. Check the order on
  // the user gesture, before audio can start, and release it again on Stop.
  await page.goto('about:blank');
  await page.addInitScript(()=>{
   window.sessionEvents=[];
   Object.defineProperty(navigator,'audioSession',{configurable:true,value:{type:'auto'}});
   window.AudioContext=class extends AudioContext{
    constructor(options){
     sessionEvents.push(['create',navigator.audioSession.type,navigator.userActivation.isActive]);
     super(options);
    }
    resume(){
     sessionEvents.push(['resume',navigator.audioSession.type,navigator.userActivation.isActive]);
     return super.resume();
    }
   };
  });
  await page.goto(pathToFileURL(join(__dirname,'../forge.html')).href+'#pd');
  await page.tap('#play');
  await page.waitForFunction(()=>running&&info.total>2048&&$('play').textContent==='Stop');
  assert.deepEqual(await page.evaluate(()=>sessionEvents),[['create','playback',true],['resume','playback',true]]);
  await page.tap('#play');
  assert.equal(await page.evaluate(()=>navigator.audioSession.type),'auto');
  await page.tap('#play');
  assert.deepEqual(await page.evaluate(()=>sessionEvents.at(-1)),['resume','playback',true]);
  await page.tap('#play');
  // A read-only session must not block synthesis. A pending resume must
  // return to Play and leave the next tap usable.
  await page.evaluate(()=>{
   Object.defineProperty(navigator.audioSession,'type',{get:()=> 'auto',set:()=>{throw Error('read only')}});
   ac.resume=()=>new Promise(()=>{});
  });
  await page.tap('#play');
  await page.waitForFunction(()=>!running&&$('hint').textContent.includes('did not start'),null,{timeout:6500});
  await page.evaluate(()=>delete ac.resume);
  await page.tap('#play');await page.waitForFunction(()=>running&&info.total>2048);
  await page.tap('#play');
  console.log('Mobile media session on first tap and restart, release on Stop, stalled startup and read-only session passed');
  assert.deepEqual(errors,[]);
  console.log('Chrome passed · worklet signal, 22 controls, taps, bypasses, all 17 editor jacks, storage, WAV, 16 patterns, touch, 12 widths');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
