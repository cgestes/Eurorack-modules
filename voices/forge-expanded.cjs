// Forge + controls, storage migration, external routing, audio capture and choke.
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
  await page.goto(pathToFileURL(join(__dirname,'forge.html')).href);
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
   await page.locator('#expKnobs .read').nth(i-22).click();
   await page.fill('#precise',String(v));await page.locator('#precise').press('Enter');
   assert(!await page.locator('#modal').isVisible());
  };
  await ready();
  if(process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'forge-expanded.png')});
  await click('play');await checkPlay();
  for(let i=22;i<38;i++){
   const k=await page.evaluate(i=>P.knobs[i],i);
   if([29,31,35].includes(i))await click('knob'+i);
   else await page.locator('#knob'+i).press(k>0?'ArrowDown':'ArrowUp');
   assert(await page.evaluate(([i,k])=>P.knobs[i]!==k,[i,k]),'knob '+i);
  }
  await setExact(25,1.51);await setExact(26,3.8);await setExact(32,-47);
  assert(await page.evaluate(()=>P.knobs[25]===151&&P.knobs[26]===76&&P.knobs[32]===-47));
  await page.locator('#knob28').click({button:'right'});
  await page.locator('#options button').nth(4).click();
  await page.fill('#depthValue','-26');await click('close');
  await page.waitForSelector('#cvLane28');
  await click('store');await page.locator('#slots button').nth(1).click();
  await click('reset');await page.locator('#slots button').nth(1).click();
  assert(await page.evaluate(()=>P.knobs[25]===151&&P.cv[28]===4&&P.depth[28]===-26));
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
  console.log('16 expansion controls, precise settings, signed CV, store, manual and sequenced choke passed');

  // Run only external audio through the upper signal path.
  await click('reset');await page.locator('#knob10').press('Home');
  await page.locator('#drums button').first().click();await page.locator('#listen button').nth(2).click();
  await page.setInputFiles('#audioFile',join(__dirname,'forge-six-patches.wav'));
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
   Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>{
    testRequests++;
    const input=ac.createMediaStreamDestination(),sine=ac.createOscillator(),vca=ac.createGain();
    vca.gain.value=.18;sine.frequency.value=377;sine.connect(vca);vca.connect(input);sine.start();
    window.testStream=input.stream;window.testTone=sine;return input.stream;
   }}});
  });
  await index('external',5);await ready();
  assert.equal(await page.evaluate(()=>testRequests),0);
  await click('arm');await checkPlay();await page.waitForFunction(()=>info.peak>.02);
  const live=await save();
  assert.equal(live.length,file.length);assert(!live.equals(file));
  await click('play');
  assert(await page.evaluate(()=>!stream&&testRequests===1&&testStream.getAudioTracks()[0].readyState==='ended'));
  await page.evaluate(()=>testTone.stop());
  console.log('Local file, saw and kick inputs, synthetic MediaStream through worklet, live WAV and disconnect passed');

  await page.evaluate(()=>{
   const {knobs,cv,depth,trim,muted,rate,exciter}=applyRecipe(patch(),2);
   const sound={knobs:knobs.slice(0,22),cv:cv.slice(0,22),depth:depth.slice(0,22),trim,muted,rate,exciter};
   localStorage.setItem(memoryKey,JSON.stringify([{sound,index:2},null,null,null]));
  });
  await page.reload();await ready();await page.locator('#slots button').first().click();
  assert(await page.evaluate(()=>P.knobs.length===38&&P.knobs[22]===0&&P.knobs[30]===57&&P.depth[17]===-29));
  await page.check('#follow');await index('recipe',9);await index('external',2);await index('choke',3);await ready();
  for(const width of [320,375,390,425,600,768,856,950,1080,1130,1280,1650]){
   await page.setViewportSize({width,height:855});
   const overflow=await page.evaluate(()=>[document.body,...document.querySelectorAll('#expander, .xHead, .xUnit, .xLabel, .socket, #expander button, .xFoot, #bench button')]
    .filter(x=>x.scrollWidth-x.clientWidth>2).map(x=>[x.id||x.textContent.slice(0,20),x.scrollWidth-x.clientWidth]));
   assert.deepEqual(overflow,[],String(width)+' px '+JSON.stringify(overflow));
  }
  await page.setViewportSize({width:390,height:860});
  await page.tap('#knob29');await page.tap('#mobile');await checkPlay();
  await page.tap('#chokeNow');await page.waitForFunction(()=>info.chokeCount>0);await page.tap('#mobile');
  assert.deepEqual(errors,[]);
  console.log('Original slot migration, 12 widths and mobile choke passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
