// Run with Node and playwright-core. Set CHROME to override the local executable.
const {mkdtempSync}=require('node:fs'), {tmpdir}=require('node:os');
const {join}=require('node:path'), {pathToFileURL}=require('node:url');
const out=process.env.PREVIEW_DIR||mkdtempSync(join(tmpdir(),'rastouille-'));
const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--disable-audio-output','--use-fake-device-for-media-stream']});
 try {
 const p=await browser.newPage({viewport:{width:1200,height:1090}}); const errors=[];
 p.on('pageerror',e=>{errors.push(String(e));if(errors.length<4)console.log(e.message,e.stack.slice(0,231))});
 p.setDefaultTimeout(4000);
 await p.goto(pathToFileURL(join(__dirname,'..','Rastouille.html')).href);
 const click=s=>p.locator(s).click(), select=(s,label)=>p.locator(s).selectOption({label}), val=s=>p.locator(s).inputValue(), key=k=>p.keyboard.press(k);
 const sample=async()=>p.evaluate(()=>[0,1,2,3].map(i=>[read(i,22),read(i,24),read(i,27),read(i,3)]));
 const cv=async v=>p.locator('#cv0').evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},v);
 const wait=t=>p.waitForTimeout(t);
 await wait(230);
 assert.equal(await val('#presets'),'7');
 const a=await sample(); assert.equal(a[3][0]-a[0][0],12);
 await click('#mirrorPush');
 await click('#menuTiles [aria-label="QUANTIZER"]');
 await click('#menuTiles [aria-label="QUANTIZER"]');
 assert.equal(await val('#qscale'),'Off');
 await click('#mirrorPush');await click('#mirrorHome');
 assert.equal(await val('#qscale'),'Minor');
 await p.screenshot({path:out+'/harmony.png',fullPage:true});
 await click('#listen');await wait(250);
 const level=async()=>p.evaluate(async()=>{
  let analyser=audio.createAnalyser();master.connect(analyser);await new Promise(r=>setTimeout(r,160));const a=new Float32Array(analyser.fftSize);analyser.getFloatTimeDomainData(a);master.disconnect(analyser);
  return Math.sqrt(a.reduce((s,n)=>s+n*n,0)/a.length)
 });
 const rms=await level();console.log('Audio RMS',rms);assert.ok(rms>.001&&rms<.4);
 await click('#pause');await wait(220);assert.ok(await level()<.0001);
 await click('#pause');await wait(160);assert.ok(await level()>.001);
 await click('#listen');await wait(220);assert.ok(await level()<.0001);
 await select('#presets','Pitch CV');await wait(100);
 assert.deepEqual((await sample()).map(x=>x[0]),[0,4,7,12]);
 await key('1');await key('1');assert.equal(await val('#mode'),'CV');
 await cv(-.084);await wait(90);assert.equal((await sample())[0][0],-1);
 await select('#sync0','Hold');await cv(1.05);await wait(110);assert.equal((await sample())[0][0],-1);
 await click('#hit0');await wait(110);assert.equal((await sample())[0][0],13);
 await select('#qscale','Major');await select('#qroot','D');await click('#qall');await wait(70);
 assert.deepEqual(await p.evaluate(()=>ids.map(i=>read(i,16))),[2,2,2,2]);
 await click('#qtone button:nth-child(2)');assert.equal(await val('#qscale'),'Custom');
 await key('q');await key('ArrowRight');assert.equal(await val('#qscale'),'Off');await key('ArrowRight');await key('Enter');await key('ArrowRight');assert.equal(await val('#qroot'),'D♯');
 await key('Enter');await key('ArrowRight');assert.equal(await val('#qoctave'),'1');
 await key('Enter');await key('ArrowRight');assert.equal(await val('#qdegree'),'1');
 await key('Enter');await key('ArrowRight');assert.equal(await val('#qhyst'),'5');
 await key('Enter');await key('ArrowRight');assert.equal(await val('#qdelay'),'2');
 await key('Escape');await key('2');assert.equal(await val('#qscale'),'Major');
 await select('#qinput','Out 1');assert.equal(await p.evaluate(()=>read(1,5)),4);
 await key('3');await key('4');assert.equal(await p.evaluate(()=>selected()),3);
 for(let m of ['LFO','AD','RND','PING','CV']){await select('#mode',m);await wait(65);assert.ok((await sample())[3][0]!==-128)}
 assert.deepEqual(await p.evaluate(()=>[read(0,36),read(0,2)]),[1,3]);
 // An external Rackapp assignment must leave the next key free to focus
 // the channel, so a turn adjusts the CV offset instead of browsing modes.
 await p.evaluate(()=>command(9,4,0));
 await key('1');await key('ArrowRight');
 assert.deepEqual(await p.evaluate(()=>[read(0,30),read(0,8)]),[0,1]);
 await select('#presets','Canon');await wait(800);
 assert.ok((await sample()).every(r=>r[1]>1));
 for(let k=0;k<7;k++){
   await p.locator('#presets').selectOption(String(k));await wait(65);
   assert.ok((await sample()).every(r=>r[0]===-128));
 }
 await key('2');await key('Enter');await key('Enter');await key('2');await key('ArrowRight');await key('Enter');
 assert.equal(await p.evaluate(()=>read(1,13)),3);
 await select('#presets','Harmony');await key('2');await key('q');await wait(60);
 await p.screenshot({path:out+'/pitch.png',fullPage:true});
 for(const w of [1090,930,826,812,410,390,360]){
   await p.setViewportSize({width:w,height:900});await wait(50);
   const width=await p.evaluate(()=>document.body.scrollWidth);
   console.log('width',w,width);
   if(w===390)await p.screenshot({path:out+'/mobile.png'});
   assert.equal(width,w);
 }
 for(const name of ['Rastouille-modes.html','Rastouille-shapes.html']){
  await p.goto(pathToFileURL(join(__dirname,'..',name)).href);
  await wait(125);
 }
 assert.deepEqual(errors,[]);
 console.log('Screenshots',out);
 console.log('PASS 10 presets, live audio, pause, mute, pitch hold, keyboard, mode, harmony, custom masks, encoder, responsive widths');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
