const {chromium,webkit}=require(process.env.PLAYWRIGHT||'playwright-core');
const {pathToFileURL}=require('node:url');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const url=process.env.FORGE_LAB_URL||pathToFileURL(join(__dirname,'../forge-resonators.html')).href;

async function check(kind){
 const browser=kind==='chrome'?await chromium.launch({channel:'chrome',args:['--disable-audio-output']}):await webkit.launch();
 try{
  const page=await browser.newPage({viewport:{width:393,height:852},isMobile:true,hasTouch:true,offline:url.startsWith('file:')});
  const errors=[];
  page.on('pageerror',err=>errors.push(err.message));
  page.setDefaultTimeout(15000);
  const loaded=()=>page.waitForFunction(()=>clips.size===5);
  const tap=selector=>page.tap(selector);
  await page.goto(url+'#body');
  await loaded();
  assert.equal(await page.textContent('h1'),'Body lab');
  assert.equal(await page.locator('#controls input').count(),4);
  assert.deepEqual(await page.locator('.model b').allTextContents(),['Twin comb','Pressure','Throat','Skin','Crush']);
  await tap('#play');
  await page.waitForFunction(()=>playing&&ctx.state==='running');
  if(kind==='chrome')await page.waitForFunction(()=>ctx.currentTime-origin>.1);
  const start=await page.evaluate(()=>origin);
  for(const key of ['1','2','3','4','5']){
   await page.keyboard.press(key);
   assert.equal(await page.evaluate(()=>current()),Number(key)-1);
   assert(await page.evaluate(()=>voice.clip===clips.get(current()).mix));
  }
  await page.keyboard.down('d');
  assert(await page.evaluate(()=>voice.clip===clips.get(4).dry));
  await page.keyboard.up('d');
  const box=await page.locator('#combHold').boundingBox();
  await page.mouse.move(box.x+10,box.y+10);await page.mouse.down();
  assert(await page.evaluate(()=>voice.clip===clips.get(0).mix));
  await page.mouse.move(10,10);await page.mouse.up();
  assert(await page.evaluate(()=>voice.clip===clips.get(4).mix));
  await tap('#dryHold');
  assert(await page.evaluate(()=>!held));
  await tap('[data-id=dry]');await tap('.model[data-id="2"]');
  assert(await page.evaluate(()=>voice.clip===clips.get(2).mix));
  await tap('#wetLabel');
  assert(await page.isDisabled('#param3'));
  await tap('[data-id=mix]');
  await page.fill('#param1','76');
  await tap('[data-id=osc]');await loaded();
  assert(await page.evaluate(()=>soloA&&values[1]===76&&voice.clip===clips.get(2).mix));
  await tap('[data-id=time]');
  await tap('[data-id=resonators]');
  await page.waitForFunction(()=>!body&&clips.size===5);
  assert.equal(await page.locator('#controls input').count(),8);
  await page.fill('#param4','404');
  await tap('[data-id=body]');
  await page.waitForFunction(()=>body&&clips.size===5);
  assert(await page.evaluate(()=>soloA&&values[1]===76&&current()===2&&axis==='time'));
  assert.equal(await page.evaluate(()=>origin),start);
  // A real offline audio render also works on hosts with no physical audio device.
  assert(await page.evaluate(async()=>{
   const clip=voice.clip,ctx=new OfflineAudioContext(1,clip.audio.length,48000);
   const sound=ctx.createBufferSource();
   sound.buffer=clip.buffer;sound.connect(ctx.destination);sound.start();
   const rendered=await ctx.startRendering();
   return rendered.getChannelData(0).every((x,i)=>Math.abs(x-clip.audio[i])<1e-5);
  }));
  await page.selectOption('#source','0');await loaded();
  assert(await page.isHidden('#input'));
  await tap('#reset');await tap('#shot');
  await page.waitForFunction(()=>shot&&voice&&!voice.sound.loop&&clips.size===5);
  const download=page.waitForEvent('download');await tap('#save');
  const bytes=readFileSync(await (await download).path());
  assert.equal(bytes.length,192044);assert.equal(bytes.toString('ascii',0,4),'RIFF');
  assert.equal(bytes.readUInt32LE(24),48000);
  await page.keyboard.press('Escape');
  for(const [width,height] of [[320,680],[393,852],[667,375],[852,393],[1024,768],[1400,920]]){
   await page.setViewportSize({width,height});
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),width+' width overflow');
   assert(await page.evaluate(()=>$('param3').getBoundingClientRect().bottom<=innerHeight),width+' Mix off screen');
  }
  assert.deepEqual(errors,[]);
  console.log(kind+' Body controls, comparison, tab switching, offline render, mobile layouts and WAV passed');
 }finally{await browser.close()}
}
(async()=>{for(const kind of ['chrome','webkit'])await check(kind)})().catch(err=>{console.error(err);process.exitCode=1});
