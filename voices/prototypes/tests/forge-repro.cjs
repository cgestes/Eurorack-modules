// Exercise Forge through Chrome. Rebuild sounds through panel gestures or individual setting buttons.
const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1380,height:980},hasTouch:true,acceptDownloads:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.setDefaultTimeout(7500);
  await page.goto(pathToFileURL(join(__dirname,'../forge.html')).href+'#editor');
  await page.waitForFunction(()=>info.scope?.length===768);
  const choose=(id,i)=>page.selectOption('#'+id,String(i));
  const group=(id,i)=>page.locator('#'+id+' button').nth(i).click();
  const state=()=>page.evaluate(()=>({p:P,index:activeRecipe}));
  const print=async()=>{
   const done=page.waitForEvent('download');
   await page.click('#save');
   const file=await done;
   const bytes=readFileSync(await file.path());
   await file.delete();
   assert(bytes.length>100000&&bytes.toString('ascii',0,4)==='RIFF');
   return bytes;
  };
  const copyDifferences=()=>page.evaluate(()=>{
   let steps=0;
   while(true){
    const button=document.querySelector('#differences button:enabled');
    if(!button)break;
    if(++steps>control.length+cvDestinations.length+78)throw Error('Failed to converge');
    button.click();
   }
   if(!steps||$('matchMessage').hidden)throw Error('No match');
   return steps;
  });

  // No two mechanical detents or knob steps may share a label.
  assert.deepEqual(await page.evaluate(()=>control.flatMap(([name,min,max],i)=>{
   const labels=Array.from({length:max-min+1},(_,n)=>display(i,min+n));
   return new Set(labels).size===labels.length?[]:[name];
  })),[]);
  await page.check('#follow');
  await group('listen',1); // DnB, Voice. Capture direct loads through the real WAV button.
  const refs=[];
  const total=await page.locator('#recipe option').count();
  for(let i=0;i<total;i++){
   await choose('recipe',i);
   const p=(await state()).p;
   assert.equal(await page.locator('#routes button').count(),p.motion.routes.filter(r=>r.src&&r.dest!==-1).length+p.motion.inputs.filter(r=>r.src).length);
   refs.push({p,wav:await print()});
  }

  // Rebuild Growl starting at Reese without invoking Compare or loading Growl again.
  await choose('recipe',1);
  const goal=refs[2];
  const manualSteps=await page.evaluate(values=>{
   let steps=0;
   values.forEach((v,i)=>{
    const el=document.getElementById('knob'+i);
    if(el.classList.contains('flip')){
     for(let n=0;n<3&&!el.querySelectorAll('i')[v].classList.contains('on');n++)el.click();
    }else{
     const delta=v-Number(el.getAttribute('aria-valuenow'));
     for(let n=0;n<Math.abs(delta);n++){
      el.dispatchEvent(new KeyboardEvent('keydown',{key:delta<0?'ArrowDown':'ArrowUp'}));steps++;
     }
    }
   });
   return steps;
  },goal.p.knobs);
  assert(manualSteps>100);
  await page.locator('#trim').fill('-8');
  assert(!(await print()).equals(goal.wav),'panel alone should leave active CV differences');
  await page.click('#route16');await page.fill('#depthValue','18');await page.click('#close');
  await page.click('#route17');await group('options',1);await page.fill('#depthValue','-29');await page.click('#close');
  await page.click('#addRoute');await page.locator('#options').getByText('MOD 1',{exact:true}).click();
  await page.locator('#options').getByText('Note decay',{exact:true}).click();await page.fill('#depthValue','22');await page.click('#close');
  // Growl leaves the second oscillator at its defaults, ready for another route.
  await page.click('#editLfos');await choose('lfo1reset',0);await page.selectOption('#lfo1beats',{label:'4'});await page.click('#close');
  assert.deepEqual(await state(),{p:goal.p,index:1});
  assert((await print()).equals(goal.wav));
  console.log('Reese to Growl via panel, trim and modulation matched the directly loaded WAV byte for byte');

  await choose('recipe',1);
  await page.click('#compare');await choose('reference',2);
  await page.waitForTimeout(170);
  if(process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'../media/forge-compare.png')});
  for(const width of [320,375,390,430,595,768,1111,1280,1650]){
   await page.setViewportSize({width,height:855});
   const overflow=await page.evaluate(()=>[document.body,...document.querySelectorAll('#bench, #bench button, #differences, .setting span, #routes span')]
    .filter(x=>x.scrollWidth-x.clientWidth>2).map(x=>[x.id||x.textContent.slice(0,20),x.scrollWidth-x.clientWidth]));
   assert.deepEqual(overflow,[],String(width)+' px '+JSON.stringify(overflow));
  }
  await page.setViewportSize({width:1380,height:980});
  let pairs=0,steps=0;
  for(let from=0;from<total;from++)for(let to=0;to<total;to++){
   // --tour visits every sound as both source and target across banks.
   // The default still exercises every pair through the UI and WAV export.
   if(from===to||process.argv.includes('--tour')&&to!==(from+53)%total)continue;
   await choose('recipe',from);await page.click('#revert');
   const before=await state();
   await choose('reference',to);
   assert.deepEqual(await state(),before,'selecting a target changed the current sound');
   steps+=await copyDifferences();
   assert.deepEqual(await state(),{p:refs[to].p,index:from});
   assert((await print()).equals(refs[to].wav),'WAV mismatch '+from+' to '+to);
   pairs++;
  }
  console.log(pairs+' ordered patch pairs matched complete settings and WAV bytes in '+steps+' individual copies');

  // Capture a non-factory sound. Changing playback context must leave it reproducible.
  await page.click('#compare');
  await page.selectOption('#strike',{index:1});await page.click('#editLfos');await page.selectOption('#lfo0beats',{label:'0.5'});await page.click('#close');
  for(let i=0;i<6;i++)await page.click('#bypass'+i);
  await page.click('#knob21',{button:'right'});await page.locator('#options').getByText('Kick envelope',{exact:true}).click();
  await page.fill('#depthValue','-100');await page.click('#close');
  await page.click('#store');await group('slots',0);
  const custom=(await state()).p;
  await choose('recipe',0);
  await choose('scene',3);await group('drums',2);await group('listen',2);
  await page.tap('#pitchInput');await group('options',1);
  await page.tap('#gateInput');await group('options',2);
  await page.click('#hold');await page.click('#play');
  await page.waitForFunction(()=>workletReady&&info.total>2048&&ac.state==='running');
  await page.evaluate(()=>window.initialNode=playing.node);
  await page.tap('#compare');await choose('reference','slot0');await page.check('#showAll');
  await copyDifferences();
  const expected={...custom,scene:3,root:true,gateMode:2,drums:2,monitor:6,hold:true};
  assert.deepEqual(await state(),{p:expected,index:0});
  assert(await page.evaluate(()=>playing.node===window.initialNode&&running));
  await page.focus('#knob0');await page.keyboard.press('ArrowDown');
  assert.equal(await page.textContent('#remaining'),'1 difference');
  await page.tap('#differences button:enabled');
  assert.deepEqual(await state(),{p:expected,index:0});
  await page.click('#play');
  assert.deepEqual(errors,[]);
  console.log('Saved sound, shared audition, live edits and comparison at 9 widths passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
