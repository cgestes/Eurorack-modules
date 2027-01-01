// node voices/prototypes/tests/forge-download.cjs [--webkit] : download mode, against renders made here.
// The strip itself is percussion/shared/oneshot.js. BAMBAM's checks are in its panels/widths/check-download.cjs.
const assert=require('node:assert/strict'),{readFileSync}=require('node:fs'),{join,resolve}=require('node:path');
const {Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const page0=resolve(__dirname,'../forge.html'),html=readFileSync(page0,'utf8');
const strip=readFileSync(resolve(__dirname,'../../../percussion/shared/oneshot.js'),'utf8');
const core=html.split('<script id="core">')[1].split('</script>')[0];
const recipesText='const recipes=['+html.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {patch,scenes,backing,printLoop,gateMs,recipes,applyRecipe,SR}=Function(core+recipesText+';return {patch,scenes,backing,printLoop,gateMs,recipes,applyRecipe,SR}')();
const {trimOneShot,oneShotWav,oneShotFile}=Function(strip+';return {trimOneShot,oneShotWav,oneShotFile}')();
const shot=scenes.findIndex(s=>s.once),peak=x=>x.reduce((m,v)=>Math.max(m,Math.abs(v)),0);
const render=(p,score)=>trimOneShot({channels:[printLoop({...patch(),...p,scene:shot},backing(shot,score))],rate:SR});
const read=b=>({channels:b.readUInt16LE(22),rate:b.readUInt32LE(24),bits:b.readUInt16LE(34),pcm:new Int16Array(b.buffer.slice(b.byteOffset+44,b.byteOffset+b.length))});
// Every factory sound as the ‹ › keys load it: audible, at full level, starting and ending in silence.
function everySound({from,of}){
 const lines=[];
 for(let i=from;i<recipes.length;i+=of){
  const {external=0,inlets,hold,scene=0}=recipes[i][5],score=structuredClone(scenes[shot]);
  score.notes[0][1]=(hold?2000:gateMs(scenes[scene]))/100;
  const p=applyRecipe(patch(),i);Object.assign(p,{monitor:1,hold:false,external,inlets:{...patch().inlets,...inlets}});
  const cut=render(p,score);
  assert(cut&&cut.peak>.02,recipes[i][0]+' is silent');
  const {pcm}=read(Buffer.from(oneShotWav(cut,true)));
  assert(Math.abs(peak(pcm)-32767*10**(-1/20))<2,recipes[i][0]+' level');
  assert.equal(pcm.at(-1),0);assert(Math.abs(pcm[0])<400,recipes[i][0]+' starts with a click '+pcm[0]);
  // Long arc opens with a 4.984 s gate. Longer gates keep 1.2 s of release.
  assert(pcm.length<=Math.round(SR*Math.max(3.2,gateMs(score)/1000+1.2)),recipes[i][0]);
  lines.push(pcm.length/SR);
 }
 return lines;
}
if(!isMainThread)parentPort.postMessage(everySound(workerData));
else(async()=>{
 assert(html.includes('/* begin download strip */\n'+strip+'/* end download strip */'),'Run node percussion/shared/oneshot-embed.mjs');
 const N=600,tone=Float32Array.from({length:4*N},(_,i)=>i<N||i>=3*N?0:.5*Math.sin(i/9));
 const cut=trimOneShot({channels:[tone,tone],rate:48000});
 assert.equal(cut.channels.length,1);assert(Math.abs(cut.channels[0].length-(2*N+48+480))<20);
 const wide=trimOneShot({channels:[tone,tone.map(x=>x/2)],rate:48000});assert.equal(wide.channels.length,2);
 assert.equal(trimOneShot({channels:[new Float32Array(900)],rate:48000}),null);
 const loud=read(Buffer.from(oneShotWav(wide,true))),plain=read(Buffer.from(oneShotWav(wide,false)));
 assert.deepEqual([loud.channels,loud.rate,loud.bits],[2,48000,16]);
 assert(Math.abs(peak(loud.pcm)-29204)<2);assert(Math.abs(peak(plain.pcm)-16384)<20);
 assert.equal(oneShotFile('Forge','013','Été · C♯1 / B♭'),'Forge-013-Ete-Cs1-Bb.wav');
 const long=structuredClone(scenes[shot]);
 for(const [ms,n] of [[200,3.2],[2000,3.2],[4000,5.2],[8000,9.2]]){long.notes[0][1]=ms/100;assert.equal(backing(shot,long).n,Math.round(n*SR))}
 console.log('Trim, level, mono folding, names and gates up to 8 s passed');
 const engines=Promise.all([0,1,2,3].map(from=>new Promise((done,fail)=>new Worker(__filename,{workerData:{from,of:4}}).once('message',done).once('error',fail))));

 const safari=process.argv.includes('--webkit'),{chromium,webkit}=require(process.env.PLAYWRIGHT||'playwright-core');
 const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
 try{
  const page=await browser.newPage({viewport:{width:1400,height:900}}),errors=[];
  page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(e.message));
  await page.goto('file://'+page0+'?pattern=dubstep');
  const ready=()=>page.waitForFunction(()=>!oneShotStrip.classList.contains('busy')&&!oneShotStrip.hidden);
  const save=async()=>{
   const event=page.waitForEvent('download');await page.click('.os-save');const file=await event;
   return {name:file.suggestedFilename(),bytes:readFileSync(await file.path())};
  };
  const state=()=>page.evaluate(()=>structuredClone({p:P,score:scores[shotScene],scene:P.scene}));
  const same=(file,{p,score},full=true)=>assert(file.bytes.equals(Buffer.from(oneShotWav(render(p,score),full))),file.name+' differs from its render');
  // A loop becomes its first note. Closing gives the loop back.
  await page.evaluate(()=>{P.gateMode=1;P.monitor=0;scores[1].notes[0]=[0,6,5];banks.delete(1);changed()});
  await page.click('#oneShot');await ready();
  let now=await state();
  assert.equal(now.scene,shot);assert.equal(now.p.monitor,1);assert.equal(now.score.key,35);
  assert.equal(now.score.bpm,140);assert.equal(gateMs(now.score),640);
  let file=await save();assert.equal(file.name,'Forge-013-Neuro-Split-pulse-B1.wav');same(file,now);
  assert.match(await page.textContent('.os-wave output'),/^Saved Forge-013/);
  await page.click('.os-full');same(await save(),now,false);await page.click('.os-full');
  // Hit plays the same note through the live engine and stops by itself.
  await page.click('.os-hit');await page.waitForFunction(()=>running&&info.gate&&info.inputMidi===35);
  await page.waitForFunction(()=>!running);
  // Save straight after an edit waits for the new render.
  await page.evaluate(()=>{P.knobs[8]=7;P.knobs[20]=80;edit()});
  file=await save();now=await state();same(file,now);assert.equal(now.p.knobs[8],7);
  // Next sound loads its modulation, plays, and sets a length until you choose one.
  await page.click('[aria-label="Next sound"]');await page.waitForFunction(()=>running);await ready();
  now=await state();assert.equal(await page.evaluate(()=>activeRecipe),13);
  assert.deepEqual(now.p.motion.routes,applyRecipe(patch(),13).motion.routes);assert.deepEqual(now.p.knobs,applyRecipe(patch(),13).knobs);
  await page.evaluate(()=>{loadModule('33',true)});await ready();assert.equal(gateMs((await state()).score),2000);
  await page.click('[aria-label="Gate up"]');await page.click('[aria-label="Note down"]');await ready();
  now=await state();assert.equal(gateMs(now.score),3000);assert.equal(now.score.key,34);
  file=await save();same(file,now);assert.equal(file.name,'Forge-034-Pad-Dusk-Bb1.wav');assert(file.bytes.length>2*3*48000);
  await page.click('[aria-label="Previous sound"]');await ready();assert.equal(gateMs((await state()).score),3000);
  // A processor arrives with its example input.
  const processor=recipes.findIndex(r=>r[5].external);
  await page.evaluate(i=>{loadModule(String(i-1),true)},processor);await page.click('[aria-label="Next sound"]');await ready();
  now=await state();assert.equal(now.p.external,recipes[processor][5].external);same(await save(),now);
  // One monitor tap at a time.
  await page.evaluate(()=>{P.monitor=6;changed()});await ready();file=await save();assert.match(file.name,/-Upper\.wav$/);same(file,await state());
  await page.click('.os-close');now=await state();
  assert.equal(now.scene,1);assert.equal(now.p.gateMode,1);assert.equal(now.p.monitor,0);assert.deepEqual(now.score,scenes[shot]);
  console.log('Loop to one shot and back, saves, edits, stepping, note, gate, inputs and monitor passed');
  // Any other pattern leaves the mode. The One shot pattern keeps its own settings.
  await page.click('#oneShot');await page.selectOption('#scene','3');
  assert.equal(await page.isVisible('#oneShotStrip'),false);assert.equal((await state()).scene,3);
  await page.selectOption('#scene',String(shot));await page.fill('#shotGate','500');await page.locator('#shotGate').blur();
  await page.click('#oneShot');await ready();assert.equal(gateMs((await state()).score),500);
  await page.focus('.os-hit');await page.keyboard.press('Escape');
  assert.equal(await page.isVisible('#oneShotStrip'),false);assert.equal((await state()).scene,shot);
  // Bank loads stay in the mode.
  await page.click('#oneShot');await page.click('#findSound');await page.selectOption('#soundMode','demo');
  await page.click('#soundResults [data-program="029"]');await ready();
  now=await state();assert.equal(now.scene,shot);assert.equal(now.p.hold,false);same(await save(),now);
  await page.evaluate(()=>{P.external=5;changed()});assert.equal(await page.textContent('.os-save'),'Record hit');
  await page.click('.os-save');assert.match(await page.textContent('#hint'),/Connect the live input/);
  await page.goto('file://'+page0+'?download=1#minor-stab');await page.reload();await ready();
  assert.match(await page.textContent('.os-wave b'),/Minor stab/);
  assert.deepEqual(errors,[]);console.log('Pattern menu, sound bank, live input and direct link passed');
  // On a phone the panel gives up the height of the strip. Nothing overlaps.
  for(const [width,height] of [[844,390],[667,375],[390,844]]){
   const phone=await browser.newContext({viewport:{width,height},hasTouch:true,isMobile:true}),t=await phone.newPage();
   t.setDefaultTimeout(15000);t.on('pageerror',e=>errors.push(e.message));await t.goto('file://'+page0);
   if(width>height){await t.tap('#stageMore');await t.tap('#stageShot')}else await t.tap('#oneShot');
   await t.waitForFunction(()=>!oneShotStrip.hidden&&!oneShotStrip.classList.contains('busy'));await t.waitForTimeout(150);
   const fit=await t.evaluate(()=>{
    const box=e=>e.getBoundingClientRect(),s=box(oneShotStrip);
    return {bottom:s.bottom,over:document.querySelector('#plate').getBoundingClientRect().bottom-s.top,menu:document.documentElement.classList.contains('stageMenu'),
     keys:[...oneShotStrip.querySelectorAll('button')].map(b=>[b.textContent,box(b).left>=0&&box(b).right<=innerWidth&&box(b).bottom<=innerHeight+.5&&box(b).height>=42&&box(b).width>=34&&b.scrollWidth<=b.clientWidth+1])};
   });
   assert.equal(Math.round(fit.bottom),height);assert.deepEqual(fit.keys.filter(k=>!k[1]),[]);
   if(width>height){assert(fit.over<=1,'the strip covers the panel by '+fit.over);assert.equal(fit.menu,false)}
   const event=t.waitForEvent('download');await t.tap('.os-save');assert.match((await event).suggestedFilename(),/^Forge-013.*wav$/);
   if(width>height){
    const tall=()=>t.evaluate(()=>document.querySelector('#plate').getBoundingClientRect().height),small=await tall();
    await t.tap('.os-close');await t.waitForTimeout(150);assert(await tall()>small+40);
   }
   await phone.close();
  }
  assert.deepEqual(errors,[]);console.log('Phone in landscape and portrait passed');
  const lengths=(await engines).flat();assert.equal(lengths.length,recipes.length);
  console.log(lengths.length+' sounds audible, −1 dB, clean at both ends · '+Math.min(...lengths).toFixed(2)+' to '+Math.max(...lengths).toFixed(2)+' s');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
