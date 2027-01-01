// Forge mixer, storage migration, external routing, audio capture and choke.
// The live test uses a Web Audio sine routed into a MediaStream, never a device.
const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1380,height:980},hasTouch:true,acceptDownloads:true});
  page.setDefaultTimeout(9000);
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  await page.goto(pathToFileURL(join(__dirname,'../forge.html')).href+'#editor');
  const click=id=>page.click('#'+id);
  const index=(id,i)=>page.selectOption('#'+id,{index:i});
  const ready=()=>page.waitForFunction(()=>traceData&&!$('timeline').hasAttribute('aria-busy'));
  const checkPlay=()=>page.waitForFunction(()=>running&&workletReady&&info.total>2048&&ac.state==='running');
  const save=async()=>{
   const got=page.waitForEvent('download');await click('save');
   const file=await got,bytes=readFileSync(await file.path());await file.delete();
   assert.equal(bytes.toString('ascii',0,4),'RIFF');assert.equal(bytes.readUInt32LE(24),48000);
   assert(bytes.subarray(44).some(Boolean));
   return bytes;
  };
  const setExact=async(i,v)=>{
   await click('read'+i);
   await page.fill('#precise',String(v));await page.locator('#precise').press('Enter');
   assert(!await page.locator('#modal').isVisible());
  };
  await ready();
  assert.equal(await page.locator('#mixStrip .fader').count(),9);
  assert.equal(await page.locator('#controls .cell').count(),37);
  assert.equal(await page.locator('#operatorBar .bankField button').count(),3);
  await click('play');await checkPlay();await page.waitForFunction(()=>info.total>15000);
  assert(await page.evaluate(()=>info.meters.length===9&&info.meters.some(v=>v>0)));
  if(process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'../media/forge-expanded.png')});
  await click('read41');await page.locator('.waveKeys button').getByText('Square').click();
  assert(await page.evaluate(()=>P.knobs[0]===25&&P.knobs[41]===75));
  await click('knob43');await page.locator('#bankKeys button').getByText('Pair').click();
  await page.locator('#bankKeys button').getByText('Classic').click();
  await page.locator('.waveKeys button').getByText('Triangle').click();
  assert(await page.evaluate(()=>P.knobs[0]===25&&P.knobs[41]===75&&P.knobs[43]===1));
  await page.fill('#kickLevel','41');
  await setExact(38,63);
  assert(await page.evaluate(()=>P.knobs[38]===63&&P.kickLevel===41));
  for(let i=22;i<48;i++){
   const k=await page.evaluate(i=>P.knobs[i],i);
   if(i===43||i===44){
    await click('knob'+i);await page.locator('#bankKeys button').nth(i-41).click();await click('close');
   }else if([29,31,35,39].includes(i))await click('knob'+i);
   else await page.locator('#knob'+i).press(k>0?'ArrowDown':'ArrowUp');
   assert(await page.evaluate(([i,k])=>P.knobs[i]!==k,[i,k]),'knob '+i);
  }
  await setExact(45,76);await setExact(46,-43);
  await setExact(25,1.51);await setExact(26,3.8);await setExact(32,-47);
  assert(await page.evaluate(()=>P.knobs[25]===151&&P.knobs[26]===76&&P.knobs[32]===-47));
  await click('read38');await page.locator('#options').getByText('Patch CV').click();
  await page.locator('#options button').nth(1).click();
  await page.fill('#depthValue','19');await click('close');
  await page.waitForSelector('#cvLane38');
  await page.waitForSelector('#knob38 .cvPos');
  await page.locator('#knob28').click({button:'right'});
  await page.locator('#options').getByText('Note decay',{exact:true}).click();
  await page.fill('#depthValue','-26');await click('close');
  await page.waitForSelector('#cvLane28');
  await click('store');await page.locator('#slots button').nth(1).click();
  await click('reset');await page.fill('#kickLevel','72');
  await page.locator('#slots button').nth(1).click();
  assert.deepEqual(await page.evaluate(()=>P.knobs.slice(45,47)),[76,-43]);
  assert(await page.evaluate(()=>P.knobs[25]===151&&routeTo(P,28)?.src===4&&routeTo(P,28)?.depth===-26));
  assert(await page.evaluate(()=>P.knobs[38]===62&&routeTo(P,38)?.src===8&&routeTo(P,38)?.depth===19&&P.kickLevel===72));
  await page.check('#follow');await index('recipe',9);
  const before=await page.evaluate(()=>info.chokeCount);
  await click('chokeNow');await page.waitForFunction(n=>info.chokeCount>n,before);
  await index('choke',1);await ready();await page.waitForFunction(n=>info.chokeCount>n+1,before);
  await index('choke',2);await ready();await page.waitForSelector('#chokeLane');
  await index('choke',3);await ready();
  await page.locator('#chokeSteps button').nth(4).click();await ready();
  assert.deepEqual(await page.evaluate(()=>scores[P.scene].chokes),[4]);
  const choked=await save();
  await index('choke',0);assert(!(await save()).equals(choked));
  await click('play');
  console.log('Nine meters, mixer recall, precise settings, signed CV, manual and sequenced choke passed');

  // Run only external audio through the upper signal path.
  await click('reset');await page.locator('#knob10').press('Home');
  await page.locator('#drums button').first().click();await page.locator('#listen button').nth(2).click();
  await page.setInputFiles('#audioFile',join(__dirname,'../media/forge-six-patches.wav'));
  await page.waitForFunction(()=>P.external===4&&sample?.length===6*SR);await ready();
  await page.waitForSelector('#extLane');
  const file=await save();
  assert(await page.evaluate(()=>P.drums===0&&P.monitor===6&&P.knobs[10]===0&&P.knobs[11]===0&&P.knobs[22]===0));
  await click('play');await checkPlay();await page.waitForFunction(()=>info.peak>.001);
  await index('external',3);await ready();assert(!(await save()).equals(file));
  await index('external',1);await ready();assert.equal(await page.evaluate(()=>P.drums),0);
  await click('play');
  // Replace the microphone request in this isolated test page before connecting.
  await page.evaluate(()=>{
   window.testRequests=0;
   Object.defineProperty(navigator,'audioSession',{value:{type:'auto'}});
   Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>{
    if(navigator.audioSession.type!=='auto')throw Error('Playback route held during capture');
    testRequests++;
    const input=ac.createMediaStreamDestination(),sine=ac.createOscillator(),vca=ac.createGain();
    vca.gain.value=.18;sine.frequency.value=377;sine.connect(vca);vca.connect(input);sine.start();
    window.testStream=input.stream;window.testTone=sine;return input.stream;
   }}});
  });
  await index('external',5);await ready();
  assert.equal(await page.evaluate(()=>testRequests),0);
  await click('play');await checkPlay();
  assert.equal(await page.evaluate(()=>navigator.audioSession.type),'playback');
  await click('arm');await checkPlay();await page.waitForFunction(()=>info.peak>.02);
  assert.equal(await page.evaluate(()=>navigator.audioSession.type),'auto');
  const live=await save();
  assert.equal(live.length,file.length);assert(!live.equals(file));
  await click('arm');
  assert.equal(await page.evaluate(()=>navigator.audioSession.type),'playback');
  await click('play');
  assert.equal(await page.evaluate(()=>navigator.audioSession.type),'auto');
  assert(await page.evaluate(()=>!stream&&testRequests===1&&testStream.getAudioTracks()[0].readyState==='ended'));
  await page.evaluate(()=>testTone.stop());
  // Connecting while stopped starts playback in capture mode. Stop also
  // releases the stream when the user has not disconnected it manually.
  await click('arm');await checkPlay();await page.waitForFunction(()=>info.peak>.02);
  assert.equal(await page.evaluate(()=>navigator.audioSession.type),'auto');
  await click('play');
  assert(await page.evaluate(()=>!stream&&testRequests===2&&testStream.getAudioTracks()[0].readyState==='ended'));
  await page.evaluate(()=>testTone.stop());
  await index('scene',15);await ready();
  await click('arm');await page.waitForFunction(()=>running&&info.peak>.02);
  assert.equal(await page.textContent('#save'),'Record hit');
  const recorded=await save();
  assert.equal(recorded.length,44+48000*3.2*2);
  assert(recorded.subarray(44,44+4800).some(Boolean));
  await page.waitForFunction(()=>!playing&&!running&&!stream&&!recording);
  assert(await page.evaluate(()=>testStream.getAudioTracks()[0].readyState==='ended'));
  await page.evaluate(()=>testTone.stop());
  await index('scene',0);await ready();
  console.log('Live hit recording starts at the retrigger, runs once and closes its stream');
  console.log('Local file, saw and kick inputs, synthetic MediaStream through worklet, live WAV and disconnect passed');

  await page.evaluate(()=>{
   function legacy(index,n){
    const {knobs,trim,muted,exciter,motion}=applyRecipe(patch(),index);
    const rate=2;
    const cv=knobs.map(()=>0),depth=knobs.map(()=>35);
    for(const r of motion.routes.filter(connected)){
     cv[r.dest]=r.src>=8?motion.lfo[r.src-8].shape+1:r.src;depth[r.dest]=r.depth;
    }
    return {sound:{knobs:knobs.slice(0,n),cv:cv.slice(0,n),depth:depth.slice(0,n),trim,muted,rate,exciter},index};
   }
   const twin=legacy(9,38);
   twin.sound.cv[34]=2;twin.sound.depth[34]=17;
   const previous=legacy(11,41);
   previous.sound.cv[0]=3;previous.sound.depth[0]=-23;
   localStorage.removeItem(memoryKey);
   localStorage.setItem('modularcore.forge.sounds.1',JSON.stringify([legacy(2,22),twin,previous,legacy(12,44)]));
  });
  await page.reload();await ready();await page.locator('#slots button').first().click();
  assert(await page.evaluate(()=>P.knobs.length===48&&P.knobs[22]===0&&P.knobs[30]===57&&routeTo(P,17)?.depth===-29));
  await page.locator('#slots button').nth(1).click();
  assert(await page.evaluate(()=>P.knobs[38]===100&&P.knobs[39]===1&&P.knobs[40]===100-P.knobs[34]&&routeTo(P,40)?.src===routeTo(P,34)?.src&&P.motion.lfo[routeTo(P,40)?.src-8].shape===1&&routeTo(P,40)?.depth===-17));
  await page.evaluate(()=>{
   localStorage.setItem('modularcore.forge.sounds.2',localStorage.getItem('modularcore.forge.sounds.1'));
   localStorage.removeItem('modularcore.forge.sounds.1');
  });
  await page.reload();await ready();await page.locator('#slots button').nth(2).click();
  assert(await page.evaluate(()=>P.knobs[41]===68&&P.knobs[42]===0&&P.knobs[43]===0&&P.knobs[44]===0&&P.motion.routes.some(r=>r.dest===41&&r.depth===-23&&r.src===routeTo(P,0)?.src)&&P.motion.lfo[routeTo(P,0)?.src-8].shape===2&&!routeTo(P,23)&&!$('routeWarning').hidden));
  await page.evaluate(()=>localStorage.setItem('modularcore.forge.sounds.3',localStorage.getItem('modularcore.forge.sounds.2')));
  await page.reload();await ready();await page.locator('#slots button').nth(3).click();
  assert(await page.evaluate(()=>P.knobs[43]===1&&P.knobs[44]===1&&P.knobs[41]===86));
  // An old save can combine a separate cycle with one or both editable LFOs.
  await page.evaluate(()=>{
   const a=capture(patch());a.sound.rate=3;delete a.sound.motion.routes;
   a.sound.cv=control.map(()=>0);a.sound.depth=control.map(()=>35);
   Object.assign(a.sound.motion.lfo[0],{sync:0,hz:2.75,shape:4});
   Object.assign(a.sound.cv,{0:8,2:2,3:3});
   const b=structuredClone(a);b.sound.cv[7]=9;
   localStorage.setItem('modularcore.forge.sounds.4',JSON.stringify([a,b,null,null]));
  });
  await page.reload();await ready();
  await page.locator('#slots button').nth(0).click();
  assert(await page.evaluate(()=>!('rate' in P)&&P.motion.lfo[0].hz===2.75&&routeTo(P,0)?.src===8&&
   routeTo(P,2)?.src===9&&P.motion.lfo[1].beats===1&&P.motion.lfo[1].shape===1&&!routeTo(P,3)));
  await page.locator('#slots button').nth(1).click();
  assert(await page.evaluate(()=>routeTo(P,0)?.src===8&&routeTo(P,7)?.src===9&&P.motion.lfo[0].hz===2.75&&
   P.motion.lfo[1].beats===4&&!routeTo(P,2)&&!routeTo(P,3)));
  assert.match(await page.textContent('#feedback'),/Needs Triangle.*Needs Rise/);
  await click('route3');
  assert.deepEqual(await page.locator('#options > button').allTextContents(),
   ['Unpatched','LFO 1','LFO 2','ENV 1','ENV 2','Note decay','Kick envelope']);
  assert.equal(await page.locator('#routeWave').count(),0);
  await page.getByRole('button',{name:'LFO 2',exact:true}).click();
  assert(await page.evaluate(()=>routeTo(P,3)?.src===9&&P.motion.lfo[1].shape===1));
  await click('close');
  await click('store');await page.locator('#slots button').nth(2).click();
  assert(await page.evaluate(()=>JSON.parse(localStorage.getItem('modularcore.forge.sounds.4'))[0].sound.rate===3&&
   JSON.parse(localStorage.getItem(memoryKey))[2].sound.motion.routes.find(r=>r.dest===3).src===9));
  // A v5 secondary waveform may use a free LFO. Do not steal a patched one.
  await page.evaluate(()=>{
   const a=JSON.parse(localStorage.getItem('modularcore.forge.sounds.4'))[0];
   a.sound.cv.fill(0);delete a.sound.rate;
   Object.assign(a.sound.cv,{0:8,2:13});
   const b=structuredClone(a);b.sound.cv[7]=9;
   const c=structuredClone(a);c.sound.motion.gesture=4;
   const d=structuredClone(a);
   for(const i of cvDestinations.slice(0,9))d.sound.cv[i]=8;
   localStorage.removeItem(memoryKey);
   localStorage.setItem('modularcore.forge.sounds.5',JSON.stringify([a,b,c,d]));
  });
  await page.reload();await ready();
  const recall=i=>page.locator('#slots button').nth(i).click();
  await recall(0);assert(await page.evaluate(()=>routeTo(P,2).src===9&&P.motion.lfo[1].shape===3&&P.motion.lfo[1].hz===2.75));
  await recall(1);assert.match(await page.textContent('#routeWarning'),/Needs Fall/);
  await recall(2);assert(await page.evaluate(()=>!('gesture' in P.motion)&&routeTo(P,10).depth===-56));
  await recall(3);assert.match(await page.textContent('#routeWarning'),/eight slots full/);
  assert(await page.isDisabled('#addRoute'));
  await click('modMatrix');
  for(let n=1;n<=8;n++){
   await page.selectOption('[aria-label="Slot '+n+' source"]',n===8?'6':'8');
   await page.selectOption('[aria-label="Slot '+n+' destination"]',n===8?'chord':'3');
   await page.fill('[aria-label="Slot '+n+' depth"]',String(n*-3));
  }
  await click('close');
  const matrix=await page.evaluate(()=>P.motion.routes);
  assert.equal(matrix.filter(r=>r.dest===3&&r.src===8).length,7);
  assert.equal(await page.locator('#routes button').count(),8);
  assert.equal(await page.locator('#routes button').evaluateAll(nodes=>new Set(nodes.map(n=>n.id)).size),8);
  await click('store');await recall(0);await page.reload();await ready();await recall(0);
  assert.deepEqual(await page.evaluate(()=>P.motion.routes),matrix);
  await click('modMatrix');await page.click('[aria-label="Clear slot 4"]');await click('close');
  assert(await page.isEnabled('#addRoute'));
  await page.check('#follow');await index('recipe',9);await index('external',2);await index('choke',3);await ready();
  for(const width of [320,375,390,425,600,768,856,950,1080,1130,1280,1650]){
   await page.setViewportSize({width,height:855});
   const overflow=await page.evaluate(()=>[document.body,...document.querySelectorAll('#face, #mixStrip, .channel, .cell, .controlName, #jacks, .socket, #face button, #operatorBar .bankButton, .xFoot, #bench button')]
    .filter(x=>x.scrollWidth-x.clientWidth>2).map(x=>[x.id||x.textContent.slice(0,20),x.scrollWidth-x.clientWidth]));
   assert.deepEqual(overflow,[],String(width)+' px '+JSON.stringify(overflow));
  }
  await page.setViewportSize({width:390,height:860});
  await page.tap('#knob29');await page.tap('#mobile');await checkPlay();
  await page.tap('#chokeNow');await page.waitForFunction(()=>info.chokeCount>0);await page.tap('#mobile');
  assert.deepEqual(errors,[]);
  console.log('22-, 38-, 41- and 44-control slot migration, 12 widths and mobile choke passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
