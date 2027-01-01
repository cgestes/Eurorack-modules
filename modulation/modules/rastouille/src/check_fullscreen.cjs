// Offline touch, sound and layout checks. Run with --webkit for WebKit.
const {chromium,webkit}=require('playwright-core');
const assert=require('node:assert/strict');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const safari=process.argv.includes('--webkit');
const file=(query='',x=false)=>pathToFileURL(join(__dirname,'../../../prototypes/Rastouille'+(x?'-X':'')+'.html')).href+query;

async function fit(page,width,height){
 await page.setViewportSize({width,height});
 await page.waitForSelector('html.stage #screenKey');
 await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
 const failed=await page.evaluate(()=>{
   const errors=[];
   const check='#stageKeys button,#soundBank>*,#shortcuts button,#tiles:not([hidden])>div:not([hidden]) button,#deck:not(.picking) #screenKey,#panel [role=slider],#panel [role=button]';
   for(const e of document.querySelectorAll(check)){
     const name=e.id||e.getAttribute('aria-label');
     const {x,y,right,bottom,width,height}=e.getBoundingClientRect();
     if(!width&&!height&&(e.hidden||e.closest('#soundBank')||$('#deck').classList.contains('zoom')&&e.closest('[data-part]')))continue;
     if(!width||!height||x<-1||right>innerWidth+1||y<-1||bottom>innerHeight+1)errors.push(name+' clipped');
     if(!e.contains(document.elementFromPoint(x+width/2,y+height/2)))errors.push(name+' covered');
     if(e.closest('#tiles')&&getComputedStyle(e).backgroundColor!=='rgba(0, 0, 0, 0)')errors.push(name+' hides LCD');
     if(e.matches('[role=slider],#encoder')){
       const {a,d}=e.getScreenCTM();
       if(Math.abs(a-d)>.01)errors.push(name+' distorted');
     }
   }
   for(const e of [document.documentElement,$('#surface')]){
     if(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)errors.push(e.tagName+' overflow');
   }
   return errors;
 });
 assert.deepEqual(failed,[],width+' × '+height+' '+failed.join(', '));
}

(async()=>{
 const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
   const p=await browser.newPage({offline:true,viewport:{width:390,height:844},hasTouch:true,isMobile:true});
   const errors=[];
   p.on('pageerror',e=>errors.push(String(e)));
   p.setDefaultTimeout(7000);
   const tap=s=>p.tap(s);
   const snapshot=()=>p.evaluate(()=>JSON.stringify([channels,current,selected(),ids.map(i=>read(i,3))]));
   const sizes=[[320,568],[390,844],[768,1024],[568,255],[844,390],[932,285],[1024,768],[1280,760],[1920,1080]];
   await p.goto(file());
   await p.waitForSelector('#showStage');
   const start=await snapshot();
   await fit(p,844,390);
   await p.setViewportSize({width:390,height:844});
   await p.waitForSelector('html:not(.stage) #showStage');
   assert.equal(await snapshot(),start);
   assert.equal(await p.locator('.rack').evaluate(el=>el.style.cssText),'');
   await p.goto(file('?fullscreen=1&patch=0&channel=1'));
   await p.waitForSelector('html.stage #screenKey');
   await p.waitForTimeout(1700);
   assert.deepEqual(await p.evaluate(()=>[current,read(0,36),read(0,2),read(0,3)]),[0,1,0,0]);
   await p.keyboard.press('Escape');
   assert.deepEqual(await p.evaluate(()=>[stage.active(),read(0,36),read(0,2)]),[true,0,-1]);
   const tile=name=>tap('#menuTiles [aria-label="'+name+'"]');
   const menu=()=>p.evaluate(()=>[read(0,37),read(0,38)]);
   await tap('#menuKey');
   assert.deepEqual(await menu(),[1,0]);
   assert.equal(await p.evaluate(()=>$('#deck').classList.contains('zoom')),false);
   for(const [w,h] of sizes)await fit(p,w,h);
   await fit(p,844,390);
   assert.equal(await p.evaluate(()=>$('#deck').classList.contains('zoom')),false);
   await tile('PHASE');await tap('#plusKey');await tap('#plusKey');await tap('#minusKey');
   assert.equal(await p.evaluate(()=>read(0,8)),5);
   await tap('#applyPick');
   assert.deepEqual(await menu(),[1,2]);
   await tile('QUANTIZER');
   assert.deepEqual(await menu(),[2,0]);
   await tap('[data-mode="1"]');
   assert.deepEqual(await menu(),[2,0]);
   assert.equal(await p.evaluate(()=>selected()),1);
   await tap('[data-mode="0"]');
   await tile('QUANTIZER');
   assert.equal(await p.evaluate(()=>read(0,15)),1);
   await tile('ROOT');await tap('#plusKey');await tap('#applyPick');
   assert.equal(await p.evaluate(()=>read(0,16)),1);
   await tap('#cancelPick');
   assert.deepEqual(await menu(),[1,1]);
   await tap('#cancelPick');
   await tap('#pitchKey');await tap('#qtitle');
   assert.equal(await p.evaluate(()=>read(0,15)),0);
   await tap('#qtitle');
   assert.equal(await p.evaluate(()=>read(0,15)),1);
   await tap('#closeMenu');
   await p.goto(file('?fullscreen=1'));
   for(const [w,h] of sizes)await fit(p,w,h);
   assert.equal(await snapshot(),start);
   await fit(p,844,390);
   await tap('#screenKey');
   await fit(p,390,844);
   await fit(p,844,390);
   await tap('[data-mode="2"]');
   assert.equal(await p.evaluate(()=>selected()),2);
   await tap('#encoder');
   assert.deepEqual(await menu(),[1,0]);
   const key=name=>p.locator('#encoder').press(name);
   await key('ArrowRight');await key('Enter');
   assert.deepEqual(await menu(),[2,0]);
   assert.deepEqual(await p.evaluate(()=>ids.map(i=>read(i,15))),[3,3,3,3]);
   await key('Enter');
   await key('ArrowRight');await key('Enter');await key('ArrowLeft');
   assert.deepEqual(await p.evaluate(()=>[read(2,15),read(2,49),read(2,25)]),[0,2,0]);
   for(const [w,h] of sizes)await fit(p,w,h);
   await fit(p,844,390);
   await key('Enter');
   assert.deepEqual(await menu(),[2,1]);
   await key('ArrowLeft');await key('Enter');
   assert.deepEqual(await p.evaluate(()=>ids.map(i=>read(i,15))),[3,3,2,3]);
   await key('ArrowLeft');await key('Enter');
   assert.deepEqual(await menu(),[1,1]);
   await key('Escape');
   assert.deepEqual(await menu(),[0,-1]);
   await tap('#screenKey');
   const pot=p.locator('[data-i="0"][data-j="0"]');
   if(!safari){
     const session=await p.context().newCDPSession(p);
     async function point(loc,id){
       const {x,y,width,height}=await loc.boundingBox();
       return {id,x:x+width/2,y:y+height/2};
     }
     const send=(type,...touchPoints)=>session.send('Input.dispatchTouchEvent',{type:'touch'+type,touchPoints});
     const thumb=await point(p.locator('[data-mode="0"]'),1),finger=await point(pot,2);
     await send('Start',thumb);await send('Start',thumb,finger);
     await send('Move',thumb,{...finger,x:finger.x+86});await send('End',thumb);await send('End');
     await p.waitForFunction(()=>keys===0&&channels[0].p[0]>.95);
     assert(await p.isVisible('#playingValue'));
     const knob=await point(p.locator('#encoder'),3);
     await send('Start',thumb);await send('Start',thumb,knob);
     await send('End',thumb);await send('End');
     await p.waitForFunction(()=>keys===0&&read(0,33)===1);
     await send('Start',thumb);await send('Start',thumb,knob);
     await send('End',knob);await send('End');
     await p.waitForFunction(()=>keys===0&&read(0,33)===0);
     await session.detach();
   }
   await pot.press('Home');assert.equal(await p.evaluate(()=>channels[0].p[0]),0);
   await tap('#nextPatch');
   assert.equal(await p.inputValue('#presets'),'8');
   await tap('[data-jack-key="cv0"]');
   await p.waitForSelector('#stageMenu[open] #cv0');
   await p.selectOption('#sync0',{label:'Hold'});
   await p.locator('#cv0').evaluate(e=>{e.value=1;e.dispatchEvent(new Event('input'))});
   await tap('#closeMenu');
   await tap('[data-jack-key="hit0"]');
   await p.waitForFunction(()=>read(0,22)===12);
   await tap('#pitchKey');
   await p.selectOption('#qscale',{label:'Minor'});
   await tap('#qall');
   await tap('#pitchPage');
   assert.deepEqual(await p.evaluate(()=>[read(3,15),read(0,25),$('#stageMenu').open]),[3,0,false]);
   await tap('#modeKey');
   assert.equal(await p.evaluate(()=>$('#deck').classList.contains('zoom')),false);
   await tap('#modeTiles [aria-label="PING"]');
   assert.deepEqual(await p.evaluate(()=>[read(0,3),read(0,30),read(0,31)]),[3,1,3]);
   await tap('#shapeTiles [aria-label="Bounce"]');
   assert.deepEqual(await p.evaluate(()=>[read(0,3),read(0,13),read(0,30),read(0,31),read(0,32)]),[3,4,2,3,4]);
   for(const [w,h] of sizes)await fit(p,w,h);
   await fit(p,844,390);
   await tap('#applyPick');
   assert.deepEqual(await p.evaluate(()=>[read(0,3),read(0,13),read(0,30),read(0,36)]),[3,4,0,1]);
   const ch='#panel [data-mode="0"]';
   await tap(ch);
   assert.deepEqual(await p.evaluate(()=>[read(0,30),read(0,32)]),[1,4]);
   await tap('#applyPick');
   assert.equal(await p.evaluate(()=>read(0,30)),2);
   await p.locator('#encoder').press('ArrowLeft');
   assert.deepEqual(await p.evaluate(()=>[read(0,30),read(0,32),read(0,13)]),[2,3,3]);
   await tap('#cancelPick');
   assert.deepEqual(await p.evaluate(()=>[read(0,30),read(0,13),read(0,36)]),[0,3,0]);
   await p.keyboard.down('1');await tap('#encoder');await p.keyboard.up('1');
   await p.waitForFunction(()=>read(0,27)===0);
   assert.deepEqual(await p.evaluate(()=>[read(0,33),read(0,26),field(),$('#qn0 b').textContent]),[1,0,-1,'MUTE']);
   await p.keyboard.down('1');await p.keyboard.press('Enter');await p.keyboard.up('1');
   assert.equal(await p.evaluate(()=>read(0,33)),0);
   await p.keyboard.down('1');await p.waitForTimeout(600);await p.keyboard.up('1');
   assert.equal(await p.evaluate(()=>read(0,35)),1);
   await p.keyboard.press('ArrowLeft');
   assert.equal(await p.evaluate(()=>read(0,15)),0);
   await p.keyboard.press('ArrowRight');await p.keyboard.press('Enter');
   assert.deepEqual(await p.evaluate(()=>[read(0,15),read(0,25)]),[3,0]);
   await tap('#prevPatch');
   if(!safari){
     const rms=()=>p.evaluate(async()=>{
       const a=audio.createAnalyser();
       master.connect(a);
       await new Promise(resolve=>setTimeout(resolve,220));
       const samples=new Float32Array(a.fftSize);
       a.getFloatTimeDomainData(samples);master.disconnect(a);
       return Math.sqrt(samples.reduce((s,n)=>s+n*n,0)/samples.length);
     });
     await tap('#stagePlay');
     await p.waitForFunction(()=>listening);
     assert(await rms()>.001);
     await tap('#pause');assert(await rms()<.0001);
     await tap('#pause');await tap('#prevPatch');
     assert(await p.evaluate(()=>previewCV&&!ids.some(i=>read(i,15))));
     assert(await rms()>.001);
     await tap('#stagePlay');assert(await rms()<.0001);
   }
   await p.selectOption('#presets','10');
   for(const [w,h] of sizes)await fit(p,w,h);
   await tap('#xjack1');
   assert.deepEqual(await p.evaluate(()=>ids.map(i=>read(i,28))),[1,1,2,2]);
   const before=await snapshot();
   await p.evaluate(()=>window.dispatchEvent(new Event('beforeprint')));
   await p.emulateMedia({media:'print'});
   const plate=await p.locator('#panel').boundingBox();
   assert(Math.abs(plate.width*25.4/96-101.3)<.03&&Math.abs(plate.height*25.4/96-128.5)<.03);
   await p.emulateMedia({media:'screen'});
   await p.evaluate(()=>window.dispatchEvent(new Event('afterprint')));
   await fit(p,844,390);
   await tap('#stageMore');await tap('#exitStage');
   assert.equal(await snapshot(),before);
   assert.equal(await p.locator('#panel [data-i]').count(),16);
   await p.goto(file('?fullscreen=0',true));
   await p.setViewportSize({width:844,height:390});
   await p.waitForSelector('html:not(.stage) #showStage');
   if(!safari){
     await tap('#showStage');
     await p.waitForFunction(()=>document.fullscreenElement&&$('#expandStage').hidden);
     await tap('#stageMore');await tap('#exitStage');
     await p.waitForFunction(()=>!document.fullscreenElement&&$('#stage').hidden);
   }
   await p.evaluate(()=>Object.defineProperty(document,'fullscreenEnabled',{value:false}));
   await tap('#showStage');await tap('#fullscreenHelp button');
   await fit(p,844,390);
   await tap('#stageMore');await tap('#toggleX');await tap('#closeMenu');
   assert.equal(await p.locator('#panel [data-i]').count(),12);
   assert.deepEqual(errors,[]);
   console.log((safari?'WebKit':'Chrome')+' fullscreen passed. Rotation, sizing, LCD, picker, mute, quantizer, patch, CV, X, exit and fallback.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
