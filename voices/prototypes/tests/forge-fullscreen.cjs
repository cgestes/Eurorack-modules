// Offline Chrome interaction checks, WebKit layout checks and optional deployed-player verification.
const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const {join}=require('node:path');
const {readFileSync}=require('node:fs');
const {pathToFileURL}=require('node:url');
const file=join(__dirname,'../forge.html');
const safari=process.argv.includes('--webkit'),live=process.argv.includes('--live');
function url(fullscreen,hash='pd'){
 const dest=live?new URL('https://cgestes.github.io/Eurorack-modules/prototypes/voices/forge.html'):pathToFileURL(file);
 if(live)dest.searchParams.set('v',process.env.FORGE_VERSION||Date.now());
 if(fullscreen!=null)dest.searchParams.set('fullscreen',fullscreen);
 dest.hash=hash;
 return dest.href;
}
async function fit(page){
 await page.waitForSelector('html.fullRack #metal');
 await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
 const errors=await page.evaluate(()=>{
  const errors=[],svg=$('metal'),view=svg.viewBox.baseVal;
  const rail=$('panRail').getBoundingClientRect();
  const {a,d}=svg.getScreenCTM();
  const phone=matchMedia('(orientation:landscape) and (max-height:540px)').matches;
  const height=phone?innerHeight:Math.min(rail.height,rail.width*.54);
  if(Math.abs(a*view.width-Math.min(rail.width,rail.height*2.5))>1||
     Math.abs(d*view.height-height)>1)errors.push('scale');
  if(phone){
   const panel=svg.getBoundingClientRect(),lcd=$('glass').getBoundingClientRect();
   if(Math.abs(panel.top)>1||Math.abs(panel.bottom-innerHeight)>1)errors.push('incomplete height');
   for(const key of $('stageKeys').children){
    if(key.hidden)continue;
    const box=key.getBoundingClientRect();
    if(innerHeight>=280&&(box.height<44||box.width<44))errors.push('small '+key.id);
    if(box.bottom>lcd.top)errors.push(key.id+' covers LCD');
    for(const child of key.children){
     const r=child.getBoundingClientRect();
     if(!key.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)))errors.push('blocked '+key.id);
    }
   }
   if(lcd.bottom>=$('enc0').getBoundingClientRect().top)errors.push('LCD overlaps encoders');
  }
  for(const el of svg.querySelectorAll('[data-part]:not([data-part=fader])')){
   const matrix=el.getScreenCTM();
   if(Math.abs(matrix.a-matrix.d)>.002)errors.push('oval '+el.id);
  }
  for(const el of document.querySelectorAll('#metal,#glass,#stageKeys button,#rackBar button,#rackBar select,#level,#follow')){
   const {x,y,right,bottom,width,height}=el.getBoundingClientRect();
   if(!width&&!height&&(el.hidden||el.id==='play'||el.closest('#rackBar')&&!document.documentElement.classList.contains('stageMenu')))continue;
   if(!width||!height||x<-.5||y<-.5||right>innerWidth+.5||bottom>innerHeight+.5)errors.push(el.id);
   if(el.closest('#stageKeys,#rackBar')&&!el.contains(document.elementFromPoint(x+width/2,y+height/2)))errors.push('covered '+el.id);
  }
  for(const el of [document.documentElement,$('rackBar'),$('panRail')]){
   // Portrait places Loop and More just under the panel, in the space below the rail.
   const keysBelow=el.id==='panRail'&&matchMedia('(orientation:portrait)').matches;
   if(el.scrollWidth>el.clientWidth+1||(!keysBelow&&el.scrollHeight>el.clientHeight+1))errors.push('overflow '+el.id);
  }
  return errors;
 });
 assert.deepEqual(errors,[],JSON.stringify(page.viewportSize())+' '+errors);
}
async function touchDrag(page){
 const touch=await page.context().newCDPSession(page);
 const drag=async(locator,dx,dy)=>{
  const {x,y,width,height}=await locator.boundingBox();
  const send=(type,a=0,b=0)=>touch.send('Input.dispatchTouchEvent',{type:'touch'+type,
   touchPoints:type==='End'?[]:[{x:x+width/2+a,y:y+height/2+b,id:1}]});
  await send('Start');await send('Move',dx,dy);await send('End');
 };
 return {drag,detach:()=>touch.detach()};
}
async function touchControls(page){
 const {drag,detach}=await touchDrag(page);
 const pot=page.locator('#pot3');
 await drag(pot,152,2);
 assert.equal(await page.evaluate(()=>P.knobs[3]),100);
 assert(await page.isVisible('#playingValue'));
 assert.match(await page.textContent('#playingValue'),/MOD 1/);
 await drag(pot,-152,0);
 assert.equal(await page.evaluate(()=>P.knobs[3]),0);
 await drag(pot,0,-70);
 assert(await page.evaluate(()=>P.knobs[3]>0));
 await drag(page.locator('#level4'),0,-85);
 assert.equal(await page.evaluate(()=>P.knobs[4]),100);
 await detach();
}
async function screenControls(page){
 const touch=safari?null:await touchDrag(page);
 const slide=async(locator,dx,dy)=>{
  if(touch)return touch.drag(locator,dx,dy);
  const {x,y,width,height}=await locator.boundingBox(),a=x+width/2,b=y+height/2;
  await page.mouse.move(a,b);await page.mouse.down();
  await page.mouse.move(a+dx,b+dy,{steps:5});await page.mouse.up();
 };
 const key=name=>page.tap('#scopeKeys [data-key='+name+']');
 const field=i=>page.locator('#scopePane [role=slider]').nth(i);
 const value=i=>page.evaluate(i=>P.knobs[i],i);
 if(!safari){
  await page.tap('#stagePlay');await page.waitForFunction(()=>running&&info.total>15000);
  await page.evaluate(()=>window.screenNode=playing.node);
 }
 await page.tap('#glass');
 await page.waitForSelector('#scopeDialog[open]');
 assert.deepEqual(await page.locator('#scopeDock button').allTextContents(),
  ['SHIFT','VIEW','ENV','CV','VOICE','WAVE','BODY','PATH','×']);
 await key('pageVOICE');
 await page.tap('#scopeShift');
 await field(0).press('Home');await field(0).press('ArrowUp');
 assert.equal(await page.evaluate(()=>P.harmony.chord),1);
 await field(0).tap();await page.waitForSelector('#chord');await page.tap('#close');
 await key('pagePATH');
 await field(2).press('Home');assert.equal(await value(10),0);
 await slide(field(2),65,0);assert(await value(10)>0);
 assert.equal(await field(2).getAttribute('aria-valuenow'),await page.getAttribute('#enc2','aria-valuenow'));
 const row=()=>Promise.all([0,1,2,3].map(i=>field(i).getAttribute('aria-label')));
 await page.tap('#scopeShift');
 assert.equal(await field(0).getAttribute('aria-label'),'B path');
 for(let i=1;i<4;i++)assert(await field(i).isHidden());
 const muted=await page.evaluate(()=>P.muted[0]);
 await field(0).tap();assert.equal(await page.evaluate(()=>P.muted[0]),!muted);
 await field(0).tap();
 for(const title of ['ENV','E1','E2']){
  await key('envKey');
  assert.equal(await page.getAttribute('#scopeKeys [data-key=envKey]','aria-pressed'),'true');
  assert.equal(await page.getAttribute('#scopeLarge','aria-label'),await page.getAttribute('#lcd','aria-label'));
  assert((await page.getAttribute('#scopeLarge','aria-label')).includes(title));
 }
 await key('envKey');
 const a=await value(38);
 await slide(page.locator('#scopePane .touchValue:visible').nth(4),0,a>50?62:-62);
 assert.notEqual(await value(38),a);
 await key('envKey');await field(1).press('End');
 assert.equal(await page.evaluate(()=>P.motion.env[0].decay),8000);
 await key('cvKey');await page.locator('#scopePane .touchValue:visible').nth(5).tap();await page.waitForSelector('#expression');
 await page.tap('#close');assert(await page.isVisible('#scopeDialog'));
 assert.deepEqual(await row(),[1,2,3,4].map(i=>'CV '+i+' depth'));
 const destinations=await page.evaluate(()=>P.motion.inputs.map(r=>r.dest));
 for(let i=0;i<4;i++){
  await field(i).press('Home');await slide(field(i),52,0);
  assert(await page.evaluate(i=>P.motion.inputs[i].depth>-100,i));
 }
 assert.deepEqual(await page.evaluate(()=>P.motion.inputs.map(r=>r.dest)),destinations);
 await page.tap('#scopeShift');
 assert.deepEqual(await row(),['CV 1','CV 2','CV 3','CV 4']);
 for(let i=0;i<4;i++){
  await field(i).press('Home');
  assert.equal(await page.evaluate(i=>P.motion.inputs[i].dest,i),'chord');
  await field(i).tap();
  assert.equal(await page.evaluate(i=>P.motion.inputs[i].dest,i),[45,46,47,20][i]);
 }
 // CV again switches from physical inputs to the eight shared sound slots.
 const inputs=await page.evaluate(()=>P.motion.inputs);
 await key('cvKey');
 assert.deepEqual(await row(),['Slot','Source','Destination','Depth']);
 await field(0).press('End');await field(1).press('Home');await field(1).press('ArrowUp');
 await field(2).press('End');await field(3).press('Home');
 assert.deepEqual(await page.evaluate(()=>P.motion.routes[7]),{src:8,dest:'interval',depth:-100});
 await field(0).tap();
 assert.equal(await page.locator('#matrixGrid select').count(),16);
 await page.selectOption('[aria-label="Slot 8 destination"]','0');
 await page.fill('[aria-label="Slot 8 depth"]','-19');
 await page.tap('#close');
 assert.match(await page.getAttribute('#scopeLarge','aria-label'),/8 LFO 1 → SHAPE A -19%/);
 await page.locator('#scopePane .touchValue:visible').nth(4).tap();
 assert.equal(await field(0).getAttribute('aria-valuenow'),'0');
 await page.locator('#scopePane .touchValue:visible').nth(11).tap();
 await page.tap('#scopeShift');await field(3).tap();
 assert(await page.evaluate(()=>vacant(P.motion.routes[7])));
 assert.deepEqual(await page.evaluate(()=>P.motion.inputs),inputs);
 await key('pageWAVE');
 assert.deepEqual(await row(),['BANK A','BANK B','BANK C','Shape C']);
 await page.tap('#wavePageLink');
 assert.deepEqual(await row(),['MOD 1 type','MOD 2 type','MOD WAVE','FOLD']);
 await page.tap('#wavePageLink');
 await field(2).tap();await page.waitForSelector('#bankPlot');
 await page.tap('#bankKeys button:nth-child(4)');await page.tap('#close');
 assert.equal(await page.evaluate(()=>P.operators.bank),3);
 await page.tap('#scopeShift');
 assert.equal(await field(1).getAttribute('aria-label'),'PD B');
 await slide(field(1),0,-62);assert(await value(46)>0);
 await key('view');
 await page.tap('#scopeLarge');assert.match(await page.textContent('#measure'),/Upper/);
 await field(2).press('ArrowUp');assert.match(await page.textContent('#measure'),/Upper/);
 await page.tap('#scopeLarge');assert.match(await page.textContent('#measure'),/Tap to release/);
 await key('pageBODY');
 await field(3).tap();await page.waitForSelector('#precise');
 await page.tap('#close');
 await key('envKey');await page.tap('#scopeShift');
 await field(0).press('End');assert.equal(await page.evaluate(()=>P.motion.lfo[0].shape),5);
 const panel=()=>page.evaluate(()=>[P.wiring,P.scene,P.knobs[38],P.knobs[3],P.knobs[0]]);
 const positions=await panel();
 await page.tap('#scopeClose');await fit(page);
 await page.tap('#stageMore');await page.tap('#initEncoders');
 assert.deepEqual(await panel(),positions);
 assert(await page.evaluate(()=>P.motion.lfo[0].shape===patch().motion.lfo[0].shape));
 if(!safari)assert(await page.evaluate(()=>running&&playing.node===window.screenNode));
 await page.tap('#stageMore');await fit(page);
 if(!safari){
  assert(await page.evaluate(()=>running&&playing.node===window.screenNode));
  await page.tap('#stagePlay');await touch.detach();
 }
 console.log('Touchscreen controls, page changes, nested editors, meter slides, bank selection and trace freeze passed');
}
async function rastouille(page){
 await page.setViewportSize({width:844,height:390});
 const link=new URL(url(null,'four-hands'));
 link.searchParams.set('rastouille','1');
 await page.goto(link.href);
 const child=page.frameLocator('#rastBox iframe');
 const panel=child.locator('html.forgePanel #panel');
 const toggle=async()=>{await page.tap('#stageMore');await page.tap('#stageRast')};
 await page.waitForFunction(()=>signalLive&&document.documentElement.classList.contains('duo'));
 await panel.waitFor();
 const sources=()=>page.evaluate(()=>P.motion.inputs.map(r=>r.src));
 assert.deepEqual(await sources(),[6,7,8,9]);
 const colors=()=>panel.evaluate(el=>[1,2,3,4].map(n=>el.style.getPropertyValue('--out'+n)));
 const visible=await page.locator('#metal .linked .plug:visible').evaluateAll(nodes=>nodes.map(el=>getComputedStyle(el).getPropertyValue('--cable')));
 assert.equal(new Set(visible).size,4);
 assert.deepEqual(await colors(),visible);
 if(!safari){
  await page.tap('#stagePlay');
  await page.waitForFunction(()=>running&&info.total>15000);
  await page.evaluate(()=>{window.duoNode=playing.node});
 }
 for(const [width,height] of [[568,255],[712,390],[932,285],[844,390]]){
  await page.setViewportSize({width,height});
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const left=await panel.boundingBox(),right=await page.locator('#metal').boundingBox();
  assert(left.x>=-1&&left.x+left.width<=right.x+1&&right.x+right.width<=width+1);
  for(const face of [left,right])assert(Math.abs(face.y)<1&&Math.abs(face.height-height)<1);
  assert(await page.evaluate(()=>Math.abs($('pot3').getScreenCTM().a-$('pot3').getScreenCTM().d)<.002));
 }
 // The first drag on the second panel should dismiss More and turn the knob.
 const knob=panel.locator('[data-i="0"][data-j="0"]');
 const rate=()=>knob.getAttribute('aria-valuenow');
 const start=Number(await rate());
 await page.tap('#stageMore');
 if(safari){
  const {x,y,width,height}=await knob.boundingBox();
  await page.mouse.move(x+width/2,y+height/2);
  await page.mouse.down();await page.mouse.move(x+width/2,y+height/2-50,{steps:5});await page.mouse.up();
 }else{
  const {drag,detach}=await touchDrag(page);
  await drag(knob,0,-50);await detach();
 }
 await page.waitForSelector('#rackBar',{state:'hidden'});
 const changed=await rate();
 assert(Number(changed)>start);
 await toggle();await fit(page);
 const before=await page.evaluate(()=>incoming);
 await page.waitForFunction(v=>signalLive&&v.some((x,i)=>Math.abs(incoming[i]-x)>.1),before);
 assert.deepEqual(await sources(),[6,7,8,9]);
 await toggle();await panel.waitFor();
 assert.equal(await rate(),changed);
 await child.getByRole('button',{name:'Open Rastouille editor'}).tap();
 await page.waitForSelector('#rastEdit:modal');
 await child.locator('#presets').selectOption('2');
 await page.tap('#rastClose');await panel.waitFor();
 await page.tap('#socket4');await page.selectOption('#cable0','7');
 await page.tap('#editRast');
 assert.equal(await child.locator('#presets').inputValue(),'2');
 await page.tap('#rastClose');await page.tap('#close');await panel.waitFor();
 const plugs=await colors();
 assert.equal(plugs[0],'');assert(plugs[1]);
 await page.setViewportSize({width:390,height:844});
 await page.waitForSelector('html:not(.fullRack) #showStage');
 await page.setViewportSize({width:844,height:390});await panel.waitFor();
 assert.deepEqual(await sources(),[7,7,8,9]);
 if(!safari){
  assert(await page.evaluate(()=>running&&playing.node===window.duoNode));
  await page.tap('#stagePlay');
 }
 // Showing an unpatched modulator is separate from changing the CV sources.
 await page.goto(url(1,'four-hands'));
 const internal=await sources();
 await toggle();await panel.waitFor();
 assert.deepEqual(await sources(),internal);
 await page.tap('#rastPatch');
 assert.deepEqual(await sources(),[6,7,8,9]);
 assert(await page.isHidden('#rastPatch'));
 console.log('Side-by-side Rastouille, jack colors, panel drag, live CV, editor and rotation passed');
}
(async()=>{
 const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({offline:!live,isMobile:true,hasTouch:true,viewport:{width:390,height:844},deviceScaleFactor:2});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(7500);
  const size=(width,height)=>page.setViewportSize({width,height});
  const rack=()=>page.waitForSelector('html:not(.fullRack) #showStage');
  const sound=()=>page.evaluate(()=>JSON.stringify(P));
  const open=async(...args)=>{
   const response=await page.goto(url(...args));
   if(live)assert((await response.body()).equals(readFileSync(file)),'Deployed page differs from source');
  };
  await open();
  await rack();
  const initial=await sound();
  if(!safari){
   await page.tap('#play');
   await page.waitForFunction(()=>running&&workletReady&&info.total>15000);
   await page.evaluate(()=>{window.firstNode=playing.node});
  }
  await size(844,390);
  await fit(page);
  assert.equal(await sound(),initial);
  assert.equal(await page.getAttribute('#stagePlay','aria-pressed'),String(!safari));
  assert(await page.isHidden('#rackBar'));
  const before=await page.locator('#metal').boundingBox();
  await page.tap('#stageMore');
  assert(await page.isVisible('#exitStage'));
  assert.deepEqual(await page.locator('#metal').boundingBox(),before);
  // The first touch outside the menu must still operate the panel.
  await page.tap('#enc3');
  assert(await page.isHidden('#rackBar'));
  assert.equal(await page.getAttribute('#enc3','aria-label'),'Shape C');
  assert.equal(await page.evaluate(()=>P.operators.slow),1);
  await page.tap('#enc3');assert.equal(await page.evaluate(()=>P.operators.slow),0);
  await page.tap('#shiftKey');
  assert.equal(await page.getAttribute('#shiftKey','aria-pressed'),'true');
  await page.tap('#shiftKey');
  if(!safari)await touchControls(page);
  await page.tap('#glass');
  await page.waitForSelector('#scopeDialog[open]');
  await page.keyboard.press('Escape');
  await page.waitForSelector('#scopeDialog',{state:'hidden'});
  await fit(page);
  await page.tap('#stageMore');
  await fit(page);
  await page.uncheck('#follow');
  const first=await page.inputValue('#recipe'),pattern=await page.inputValue('#scene');
  await page.tap('#nextPatch');
  assert.notEqual(await page.inputValue('#recipe'),first);
  assert.equal(await page.inputValue('#modPreset'),first);
  assert.equal(await page.inputValue('#scene'),pattern);
  await page.check('#follow');
  assert.equal(await page.inputValue('#recipe'),await page.inputValue('#modPreset'));
  await page.tap('#prevPatch');
  assert.equal(await page.inputValue('#recipe'),first);
  assert.equal(await page.inputValue('#modPreset'),first);
  await page.tap('#hold');
  assert(await page.evaluate(()=>P.hold));
  await page.tap('#stageMore');
  const settings=await sound();
  for(const [w,h] of [[568,255],[667,320],[812,295],[712,390],[932,430]]){
   await size(w,h);await fit(page);
   await page.tap('#stageMore');await fit(page);await page.tap('#stageMore');
  }
  // Simulate the cutout and home indicator, including the space exposed when Safari hides its bars.
  const css=page.locator('head style').first();
  const original=await css.textContent();
  await css.evaluate((el,text)=>el.textContent=text,original
   .replaceAll('env(safe-area-inset-bottom)','20px')
   .replace(/env\(safe-area-inset-(left|right)\)/g,'62px'));
  for(const h of [292,338,402]){
   await size(874,h);await fit(page);
   assert.equal((await page.locator('#metal').boundingBox()).width,Math.min(750,h*2.5));
   await page.tap('#stageMore span');await fit(page);
   assert(await page.evaluate(()=>$('rackBar').getBoundingClientRect().bottom<=innerHeight-20));
   await page.tap('#stageMore svg');
   await page.tap('#glass');
   assert(await page.evaluate(()=>$('scopeDock').getBoundingClientRect().bottom<=innerHeight-20));
   await page.tap('#scopeClose');
   await page.evaluate(()=>rackUI.select(3));
   assert(await page.isVisible('#playingValue'));
   assert(await page.evaluate(()=>$('playingValue').getBoundingClientRect().bottom<=innerHeight-20));
  }
  await css.evaluate((el,text)=>el.textContent=text,original);
  await size(390,844);
  await rack();
  assert.equal(await sound(),settings);
  assert(await page.evaluate(()=>$('panRail').scrollLeft+$('panRail').clientWidth>=$('panRail').scrollWidth-2));
  if(!safari){
   const t=await page.evaluate(()=>info.total);
   await page.waitForFunction(n=>info.total>n+12000,t);
   assert(await page.evaluate(()=>running&&playing.node===window.firstNode));
   await page.tap('#play');
  }
  await page.evaluate(()=>{
   Object.defineProperty(document,'fullscreenEnabled',{value:true});
   document.documentElement.requestFullscreen=()=>Promise.reject(new Error('Unavailable in embedded browser'));
  });
  await page.tap('#showStage');
  await page.waitForSelector('#fullscreenHelp[open]');
  await page.tap('#fullscreenHelp button');
  assert(await page.isVisible('#expandStage'));
  await fit(page);
  assert(await page.isVisible('#turnHint'));
  await page.tap('#stageMore');await fit(page);
  await size(844,390);await fit(page);
  await page.tap('#exitStage');await rack();
  assert.equal(await sound(),settings);
  await size(1180,820);await open(1);await fit(page);
  await size(844,390);await fit(page);
  assert.match(await page.textContent('#recipe option:checked'),/Phase bite/);
  if(!safari&&process.argv.includes('--write')){
   await page.waitForFunction(()=>info.outputs?.length===2048&&traceData);
   await page.screenshot({path:join(__dirname,'../media/forge-landscape.png')});
  }
  await page.tap('#stageMore');
  await page.keyboard.press('Escape');
  await fit(page);
  assert(await page.isHidden('#rackBar'));
  if(!safari){
   await page.tap('#stagePlay');
   await page.waitForFunction(()=>running&&info.total>15000);
   await page.tap('#stagePlay');
   await page.waitForFunction(()=>!running);
   await page.evaluate(()=>{ac.resume=()=>new Promise(()=>{})});
   await page.tap('#stagePlay');
   await page.waitForFunction(()=>!running&&$('playingValue').textContent.includes('Tap Loop to retry'));
   assert(await page.isVisible('#playingValue'));
   await page.evaluate(()=>delete ac.resume);
   await page.tap('#stagePlay');
   await page.waitForFunction(()=>running&&playing&&info.total>15000);
   assert(await page.isHidden('#playingValue'));
   await page.evaluate(()=>{window.retryNode=playing.node});
  }
  await page.keyboard.press('Escape');await rack();
  if(!safari){
   assert(await page.evaluate(()=>running&&playing.node===window.retryNode));
   await page.tap('#play');
  }
  await open(0);await rack();
  if(!safari){
   await page.tap('#showStage');
   await page.waitForFunction(()=>document.fullscreenElement===document.documentElement);
   await fit(page);
   await page.tap('#stageMore');
   await page.tap('#exitStage');
   await page.waitForFunction(()=>!document.fullscreenElement);
   await rack();
  }
  await size(852,393);
  await open(1);
  assert(await page.isVisible('#expandStage'));
  if(!safari){
   await page.tap('#expandStage');
   await page.waitForFunction(()=>document.fullscreenElement===document.documentElement&&$('expandStage').hidden);
   await fit(page);
   await page.tap('#stageMore');await page.tap('#exitStage');
   await page.waitForFunction(()=>!document.fullscreenElement);
   await rack();
  }
  await page.goto('about:blank');await open(1,'keyhole');
  await page.evaluate(()=>{
   Object.defineProperty(navigator,'userAgent',{value:'iPhone Safari'});
   Object.defineProperty(document,'fullscreenEnabled',{value:false});
  });
  await page.tap('#expandStage');
  await page.waitForSelector('#fullscreenHelp[open] #safariHelp:visible');
  await page.tap('#fullscreenHelp button');
  await fit(page);
  assert.deepEqual(await page.evaluate(()=>[activeRecipe+1,P.knobs[10],P.knobs[38]]),[121,35,0]);
  const oscCaps='#level38.blocked,#level4.blocked,#level27.blocked';
  const lcd=()=>page.getAttribute('#lcd','aria-label');
  if(!safari){
   await page.tap('#stagePlay');
   await page.waitForFunction(()=>running&&info.total>2048);
   const {drag,detach}=await touchDrag(page);
   await drag(page.locator('#level38'),0,-35);
   await page.waitForFunction(()=>info.meters[0]>.01);
   await detach();
  }
  await page.tap('#pagePATH');
  await page.press('#enc2','Home');await page.tap('#envKey');
  await page.press('#level38','ArrowUp');
  assert.equal(await page.locator(oscCaps).count(),3);
  assert.equal(await page.locator('#metal.busGuide').count(),1);
  assert.match(await lcd(),/^Levels .*Bus 0% · PATH → Enc 3/);
  assert.match(await page.textContent('#playingValue'),/Bus 0% · PATH → Enc 3/);
  await page.tap('#pagePATH');
  assert.match(await lcd(),/Osc Bus 0% · Turn enc 3/);
  await page.tap('#shiftKey');
  assert.match(await lcd(),/Bus 0% · Release Shift → Enc 3/);
  await page.tap('#shiftKey');
  assert.equal(await page.locator('#metal.busGuide').count(),0);
  if(safari)await page.press('#enc2','ArrowUp');
  else{
   const {drag,detach}=await touchDrag(page);
   await drag(page.locator('#enc2'),50,0);
   await detach();
   await page.waitForFunction(()=>P.knobs[10]>0&&info.meters[0]>.01);
   await page.tap('#stagePlay');
  }
  assert.equal(await page.locator(oscCaps).count(),0);
  assert.doesNotMatch(await lcd(),/Bus 0%/);
  console.log('Keyhole faders, Levels, fullscreen readout and PATH recovery passed');
  await page.goto('about:blank');await open(1,'keyhole');await fit(page);await screenControls(page);
  for(const hash of ['editor','graph']){
   // A fragment-only navigation reuses the editor and returns no HTTP response.
   await page.goto('about:blank');
   await open(null,hash);
   assert.equal(await page.getAttribute(hash==='graph'?'#toGraph':'#toEditor','aria-pressed'),'true');
   assert.equal(await page.isVisible('#showStage'),false);
   assert.equal(await page.locator('html.fullRack').count(),0);
  }
  await page.goto('about:blank');await open(null,'sounds');
  await page.waitForSelector('#soundResults');
  assert.equal(await page.locator('#soundResults button:visible').count(),228);
  await page.selectOption('#soundFamily',{label:'Reworked · 30'});
  assert.equal(await page.locator('#soundResults button:visible').count(),30);
  assert(await page.evaluate(()=>[...reworked].every(n=>{
   const slots=applyRecipe(patch(),n-1).motion.routes;
   return new Set(slots.filter(r=>r.src>=8).map(r=>r.src)).size===2;
  })));
  await page.selectOption('#soundFamily',{label:'Processors'});
  assert.equal(await page.locator('#soundResults button:visible').count(),25);
  await page.fill('#soundSearch','talkback');
  await page.tap('[data-program="114"]');
  assert(await page.evaluate(()=>activeRecipe===113&&P.external===3&&P.monitor===1&&$('follow').checked));
  await page.tap('#stageMore');
  await page.selectOption('#scene','15');
  for(const [w,h] of [[568,255],[667,320],[844,390],[932,430]]){
   await size(w,h);await fit(page);
   assert.equal(await page.locator('#rackBar #shotKeys button:visible').count(),13);
  }
  await page.selectOption('#recipe','76');
  assert(await page.evaluate(()=>inShot()&&P.external===3&&P.exciter===1));
  if(!safari){
   await page.tap('#shotKeys button:nth-child(4)');
   await page.waitForFunction(()=>running&&info.total>8000&&info.inputMidi===27);
   await page.tap('#shotKeys button:nth-child(6)');
   await page.waitForFunction(()=>running&&info.inputMidi===29&&info.trigger===trigger);
   await page.tap('#hold');await page.waitForFunction(()=>!running);
  }
  await size(390,844);await rack();
  assert.equal(await page.locator('#sequence #shotKeys button:visible').count(),13);
  console.log('Searchable bank, processor audition and docked one-shot keyboard passed');
  await rastouille(page);
  await size(390,844);
  await page.addInitScript(()=>Object.defineProperty(navigator,'standalone',{value:true}));
  await page.goto('about:blank');await open();
  await fit(page);
  assert(await page.isHidden('#expandStage'));
  assert.deepEqual(errors,[]);
  console.log((safari?'WebKit':'Chrome')+' fullscreen passed. Rotation, fit, recall, Follow, SHIFT, screen, fallback and exit.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
