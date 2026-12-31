// node …/check-download.cjs [--webkit] : download mode and the library's ↓ WAV, against renders made here.
// The strip itself is checked in voices/prototypes/tests/forge-download.cjs.
const assert=require('node:assert/strict'),{readFileSync}=require('node:fs'),{resolve}=require('node:path');
const {Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const page0=resolve(__dirname,'../../../../prototypes/bambam-widths.html'),html=readFileSync(page0,'utf8');
const synth=html.split('<script id="synth">')[1].split('</script>')[0];
const {renderMix,patchAt,soundNames,rate}=Function(synth+';return {renderMix,patchAt,soundNames,rate}')();
const {trimOneShot,oneShotWav,oneShotFile}=Function(readFileSync(resolve(__dirname,'../../../../shared/oneshot.js'),'utf8')+';return {trimOneShot,oneShotWav,oneShotFile}')();
const cutOf=(s,mono)=>trimOneShot({channels:mono?[s.audio]:[s.left,s.right],rate});
const peak=x=>x.reduce((m,v)=>Math.max(m,Math.abs(v)),0);
function everyPatch({from,of}){
 const out=[];
 for(let i=from;i<soundNames.length;i+=of){
  const p=patchAt(i),name=soundNames[i],cut=cutOf(renderMix(p)),bytes=Buffer.from(oneShotWav(cut,true));
  const n=cut.channels.length,pcm=new Int16Array(bytes.buffer.slice(bytes.byteOffset+44,bytes.byteOffset+bytes.length));
  assert(Math.abs(peak(pcm)-29204)<2,name+' level');
  for(let k=0;k<n;k++)assert.equal(pcm.at(-1-k),0,name+' end');
  // Sound within 2 ms of the start, whatever the Gap.
  assert(peak(pcm.slice(0,Math.round(.002*rate)*n))>20,name+' starts late');
  out.push([n,pcm.length/n/rate]);
 }
 return out;
}
if(!isMainThread)parentPort.postMessage(everyPatch(workerData));
else(async()=>{
 const engines=Promise.all([0,1,2,3].map(from=>new Promise((done,fail)=>new Worker(__filename,{workerData:{from,of:4}}).once('message',done).once('error',fail))));
 const safari=process.argv.includes('--webkit'),{chromium,webkit}=require(process.env.PLAYWRIGHT||'playwright-core');
 const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
 try{
  const page=await browser.newPage({viewport:{width:1420,height:900}}),errors=[];
  page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(e.message));await page.goto('file://'+page0);
  const settled=()=>page.waitForFunction(()=>!queued);
  const save=async(key='.os-save')=>{
   const event=page.waitForEvent('download');await page.click(key);const file=await event;
   return {name:file.suggestedFilename(),bytes:readFileSync(await file.path())};
  };
  const patch=()=>page.evaluate(()=>structuredClone(p));
  const same=(file,p,{mono=false,full=true}={})=>assert(file.bytes.equals(Buffer.from(oneShotWav(cutOf(renderMix(p),mono),full))),file.name+' differs from its render');
  // Opening it stops the loop and keeps the sound that was playing.
  await page.click('#repeat');await page.waitForFunction(()=>running&&player.current);
  await page.click('#oneShot');assert.equal(await page.evaluate(()=>running),false);await settled();
  let file=await save();assert.equal(file.name,'BAMBAM-Brown-tail.wav');same(file,patchAt(12));
  await page.click('.os-full');same(await save(),patchAt(12),{full:false});await page.click('.os-full');
  // An edit, saved at once.
  await page.evaluate(()=>{set('a0',72);refresh()});file=await save();const edited=await patch();
  assert.equal(edited.a[0],72);same(file,edited);
  // One voice, then mono.
  await page.evaluate(()=>{p.on=[true,false,false];refresh()});await settled();
  file=await save();assert.equal(file.name,'BAMBAM-Brown-tail-A.wav');same(file,await patch());
  await page.evaluate(()=>{p.on=[true,true,true];refresh()});await page.click('#mono');await settled();
  file=await save();assert.equal(file.name,'BAMBAM-Brown-tail.wav');assert.equal(file.bytes.readUInt16LE(22),1);same(file,await patch(),{mono:true});
  await page.click('#mono');
  await page.evaluate(()=>{p.on=[false,false,false];refresh()});await settled();
  assert(await page.isDisabled('.os-save'));assert.equal(await page.textContent('.os-wave output'),'Silent');
  // Stepping plays the next patch once.
  await page.click('[aria-label="Next sound"]');await settled();
  assert.deepEqual(await page.evaluate(()=>[preset,running,!!player.current&&!player.current.source.loop]),[13,false,true]);
  same(await save(),patchAt(13));
  // A texture that varies: the file is the hit you just heard, and the next hit is another one.
  const varied=await page.evaluate(()=>soundNames.findIndex((_,i)=>varies(patchAt(i))));
  assert(varied>=0);await page.evaluate(i=>choose(i),varied);
  await page.click('.os-hit');await settled();const one=await save(),p1=await patch();same(one,p1);
  await page.click('.os-hit');await settled();const two=await save(),p2=await patch();same(two,p2);
  assert.equal(p2.textureHit,p1.textureHit+1);assert(!one.bytes.equals(two.bytes));
  // With the loop running, the file still has the whole tail. Eclipse loses 15 ms of it in the loop.
  const tail=soundNames.indexOf('Eclipse');await page.evaluate(i=>choose(i),tail);await page.click('#repeat');
  await page.waitForFunction(()=>running&&sound.cycle&&!queued);file=await save();const hits=await patch();
  assert([0,1,2].some(k=>file.bytes.equals(Buffer.from(oneShotWav(cutOf(renderMix({...hits,textureHit:(hits.textureHit||0)-k})),true)))),'Eclipse saved from a loop');
  await page.click('.os-hit');assert.equal(await page.evaluate(()=>running),false);
  await page.focus('.os-hit');await page.keyboard.press('Escape');assert.equal(await page.isVisible('#oneShotStrip'),false);
  console.log('Loop, edits, voices, mono, silence, stepping and varied hits passed');
  // The library saves the preview and leaves the editor alone.
  const kept=await patch();
  await page.evaluate(()=>{location.hash='library'});await page.waitForSelector('#sounds[open]');
  await page.click('#sounds [data-sound="83"]');file=await save('#s-save');
  assert.equal(file.name,oneShotFile('BAMBAM',soundNames[83]));same(file,patchAt(83));
  assert.match(await page.textContent('#sounds footer'),/^Saved BAMBAM-/);
  await page.click('#s-close');assert.deepEqual(await patch(),kept);
  await page.goto('file://'+page0+'?download=1#foudre');await page.waitForFunction(()=>!queued&&oneShot.open);
  assert.match(await page.textContent('.os-wave b'),/Foudre/);
  assert.deepEqual(errors,[]);console.log('Library and direct link passed');
  for(const [width,height] of [[844,390],[667,375],[390,844]]){
   const phone=await browser.newContext({viewport:{width,height},hasTouch:true,isMobile:true}),t=await phone.newPage();
   t.setDefaultTimeout(15000);t.on('pageerror',e=>errors.push(e.message));await t.goto('file://'+page0);
   if(width>height)await t.tap('#stageMore');
   await t.tap('#oneShot');await t.waitForFunction(()=>oneShot.open&&!queued);await t.waitForTimeout(150);
   const fit=await t.evaluate(()=>{
    const box=e=>e.getBoundingClientRect(),s=box(oneShotStrip);
    return {bottom:s.bottom,over:box(document.querySelector('#device svg.face')).bottom-s.top,menu:document.documentElement.classList.contains('stageMenu'),
     keys:[...oneShotStrip.querySelectorAll('button')].map(b=>[b.textContent,box(b).left>=0&&box(b).right<=innerWidth&&box(b).bottom<=innerHeight+.5&&box(b).height>=42&&box(b).width>=38&&b.scrollWidth<=b.clientWidth+1])};
   });
   assert.equal(Math.round(fit.bottom),height);assert.deepEqual(fit.keys.filter(k=>!k[1]),[]);
   if(width>height){assert(fit.over<=1,'the strip covers the panel by '+fit.over);assert.equal(fit.menu,false)}
   const event=t.waitForEvent('download');await t.tap('.os-save');assert.equal((await event).suggestedFilename(),'BAMBAM-Brown-tail.wav');
   if(width>height){
    const tall=()=>t.evaluate(()=>document.querySelector('#device svg.face').getBoundingClientRect().height),small=await tall();
    await t.tap('.os-close');await t.waitForTimeout(150);assert(await tall()>small+40);
   }
   await phone.close();
  }
  assert.deepEqual(errors,[]);console.log('Phone in landscape and portrait passed');
  const all=(await engines).flat();assert.equal(all.length,soundNames.length);
  console.log(all.length+' patches at −1 dB, clean at both ends · '+all.filter(x=>x[0]===2).length+' stereo · '+Math.min(...all.map(x=>x[1])).toFixed(2)+' to '+Math.max(...all.map(x=>x[1])).toFixed(2)+' s');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
