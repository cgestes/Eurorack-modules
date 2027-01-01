const assert=require('node:assert/strict');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const {chromium}=require('playwright');

(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const path=file=>join(__dirname,'..',file);
  const study=pathToFileURL(path('forge-wavetables.html')).href;
  const live=pathToFileURL(path('forge.html')).href;
  const p=await browser.newPage({offline:true,viewport:{width:1370,height:875},hasTouch:true,acceptDownloads:true});
  const errors=[];
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  await p.goto(study);
  const count=await p.locator('#banks button').count();
  assert.equal(count,14);
  assert.deepEqual(await p.locator('#banks b').allTextContents(),await p.evaluate(()=>names));
  await p.waitForFunction(()=>items.every(i=>i.takes?.length===2*names.length),null,{timeout:120000});
  for(const width of [320,375,390,540,680,820,910,1080,1520]){
   await p.setViewportSize({width,height:844});
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout '+width);
  }
  await p.setViewportSize({width:1370,height:875});
  await p.evaluate(()=>Object.defineProperty(navigator,'audioSession',{value:{type:'auto'}}));
  await p.tap('#play');
  await p.waitForFunction(()=>playing&&ac.state==='running');
  assert.equal(await p.evaluate(()=>navigator.audioSession.type),'playback');
  const links=[];
  const reel=readFileSync(path('media/forge-wavetables.wav')).subarray(44);
  let offset=0;
  for(let route=0;route<3;route++){
   await p.locator('#routes button').nth(route).click();
   const time=await p.evaluate(()=>start);
   for(let mode=0;mode<2;mode++){
    await p.locator('#motion button').nth(mode).click();
    for(let i=0;i<count;i++){
     await p.locator('#banks button').nth(i).click();
     await p.waitForFunction(j=>src.every(({gain},n)=>Math.abs(gain.gain.value-+(j===n))<.0001),mode*count+i);
     const state=await p.evaluate(()=>{
      const a=new Float32Array(analyser.fftSize);analyser.getFloatTimeDomainData(a);
      return {time:start,peak:Math.max(...a.map(Math.abs)),url:el('openForge').href};
     });
     assert.equal(state.time,time);
     assert(state.peak<1);
     links.push({...state,route,mode,i});
     if(mode&&(i===0||i===route+1)){
      const download=p.waitForEvent('download');await p.click('#save');
      const file=await download,data=readFileSync(await file.path()).subarray(44);
      // A one-bit tolerance accounts for browser/Node floating point differences.
      let diff=0;
      for(let j=0;j<data.length;j+=2)diff=Math.max(diff,Math.abs(data.readInt16LE(j)-reel.readInt16LE(offset+j)));
      assert(diff<=1,'reel differs by '+diff);
      offset+=data.length;await file.delete();
     }
    }
   }
  }
  assert.equal(offset,reel.length);
  assert(links.filter(a=>a.peak>.001).length>=18);
  await p.keyboard.press('1');await p.keyboard.press('m');
  assert(await p.evaluate(()=>bank===0&&scan===0));
  await p.keyboard.press('ArrowLeft');
  assert(await p.evaluate(()=>names[bank]==='Saw Teeth'));
  await p.keyboard.press('ArrowRight');
  assert(await p.evaluate(()=>bank===0));
  await p.keyboard.press('Space');assert(await p.evaluate(()=>!playing&&!src.length));
  assert.equal(await p.evaluate(()=>navigator.audioSession.type),'auto');
  await p.click('#openForge');
  await p.waitForURL(live+'#teeth-1-fixed');
  for(const {url,route,i,mode} of links){
   await p.goto(url);await p.reload();
   const ok=await p.evaluate(({route,i,mode})=>{
    const ref=applyRecipe(patch(),route+14);
    ref.scene=[0,2,3][route];ref.monitor=6;
    ref.knobs[route?BANK_B:BANK_A]=i+1;
    if(!mode)routeTo(ref,route?SHAPE_B:0).src=0;
    return JSON.stringify(P)===JSON.stringify(ref)&&$('follow').checked===!!mode;
   },{route,i,mode});
   assert(ok,url);
  }
  await p.goto(live+'#vowel');await p.reload();
  await p.waitForFunction(()=>info.outputs?.length===2048);
  await p.click('#enc0');await p.waitForTimeout(140);
  if(process.argv.includes('--write'))await p.screenshot({path:path('media/forge-bank.png')});
  await p.click('#waveListen');
  await p.waitForFunction(()=>running&&workletReady&&info.total>15000);
  const t=await p.evaluate(()=>info.total);
  const label=await p.getAttribute('#bankPlot','aria-label');
  await p.waitForFunction(l=>$('bankPlot').getAttribute('aria-label')!==l,label);
  await p.setViewportSize({width:375,height:720});
  await p.locator('#bankKeys button').getByText('Flange Chain Damped').tap();
  await p.tap('#close');await p.tap('#goScreen');await p.tap('#enc1');
  await p.locator('#bankKeys button').getByText('Riddim Growl II').tap();
  assert(await p.evaluate(t=>info.total>t&&P.knobs[43]===12&&P.knobs[44]===13&&$('modal').scrollWidth<innerWidth,t));
  await p.tap('#waveListen');await p.tap('#close');
  await p.tap('#toEditor');await p.click('#store');await p.locator('#slots button').first().click();
  await p.reload();await p.click('#toEditor');await p.locator('#slots button').first().click();
  assert(await p.evaluate(()=>P.knobs[43]===12&&P.knobs[44]===13&&routeTo(P,0)?.src===8&&P.motion.lfo[0].shape===0&&routeTo(P,0)?.depth===43));
  assert.deepEqual(errors,[]);
  console.log('84 bank comparisons, synchronized playback, six WAVs, all live links, CV, touch and saved banks passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
