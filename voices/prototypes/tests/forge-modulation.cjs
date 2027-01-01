const {chromium,webkit}=require(process.env.PLAYWRIGHT||'playwright-core');
const {pathToFileURL}=require('node:url');
const {join}=require('node:path');
const assert=require('node:assert/strict');
const fs=require('node:fs');
for(const reel of ['media/forge-modulation.wav','media/forge-cross-modulation.wav'])
assert(fs.readFileSync(join(__dirname,'..',reel)).equals(fs.readFileSync(join(__dirname,'../../../rack/prototypes/voices',reel))));
(async()=>{
for(const [kind,browser] of [['chrome',chromium],['webkit',webkit]]){
 const b=await browser.launch(kind==='chrome'?{channel:'chrome',args:['--disable-audio-output','--mute-audio']}:{});
 try{
 const errors=[];
 const page=await b.newPage({viewport:{width:1160,height:840}});
 page.setDefaultTimeout(10000);
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('console',e=>{if(e.type()==='error')errors.push(e.text())});
 page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
 await page.goto(pathToFileURL(join(__dirname,'../forge-modulation.html')).href);
 assert.equal(await page.locator('#examples a').count(),36);
 await page.click('#routes button:nth-child(8)');
 const dl=page.waitForEvent('download');await page.click('#wav');
 const download=await dl;
 const bytes=require('node:fs').readFileSync(await download.path());
 const ref=require('node:fs').readFileSync(join(__dirname,'../media/forge-modulation.wav'));
 assert.equal(bytes.length,307244);assert(bytes.subarray(44).equals(ref.subarray(44+7*307200)));
 if(kind==='webkit'){
  const audio=await page.evaluate(async()=>{
    const check=[];
    for(let i=0;i<renders.length;i++){
     ctx=new OfflineAudioContext(1,153600,48000);
     master=ctx.createGain();master.connect(ctx.destination);
     voice=null;bank=Math.floor(i/16);level=Math.floor(i/8)%2;route=i%8;
     swap(true);
     const f=await ctx.startRendering();
     const q=f.getChannelData(0);
     check.push(q.every(Number.isFinite)&&q.some(v=>v>.01));
    }
    ctx=null;master=null;voice=null;bank=0;level=1;route=6;update();
    return check;
  });
  assert.equal(audio.length,48);assert(audio.every(Boolean));
  await page.click('#routes button:nth-child(3)');
  await page.setViewportSize({width:390,height:844});
  assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);
  console.log('WebKit offline audio checks',audio.length,'WAV verified');continue;
 }
 await page.click('#toggle');
 await page.waitForFunction(()=>playing&&ctx.currentTime>.08);
 await page.evaluate(()=>{
  const a=ctx.createAnalyser();
  master.connect(a);
  window.peak=()=>{const x=new Float32Array(a.fftSize);a.getFloatTimeDomainData(x);return x.reduce((s,n)=>Math.max(s,Math.abs(n)),0)};
 });
 await page.waitForFunction(()=>peak()>.01);
 const start=await page.evaluate(()=>origin);
 let n=0;
 for(let i=0;i<3;i++){
  await page.locator('#banks button').nth(i).click();
  for(let j=0;j<2;j++){
   await page.locator('#levels button').nth(j).click();
   for(let k=0;k<8;k++){
    await page.locator('#routes button').nth(k).click();
    const [same,idx,nonzero,err]=await page.evaluate(()=>[origin,voice.i,voice.s.buffer.getChannelData(0).some(x=>x>.01),by('error').textContent]);
    assert.equal(same,start);assert.equal(idx,i*16+j*8+k);assert(nonzero);assert.equal(err,'');n++;
   }
  }
 }
 await page.waitForFunction(()=>ctx.currentTime>origin+3.45&&peak()>.01);
 await page.keyboard.press('2');assert.equal(await page.evaluate(()=>route),1);
 await page.keyboard.press('Space');assert(await page.evaluate(()=>!playing&&!voice));
 await page.waitForFunction(()=>peak()<.0001);
 await page.click('#banks button:first-child');
 await page.click('#routes button:nth-child(3)');
 for(const width of [820,700,390,320]){
   await page.setViewportSize({width,height:844});
   const overflow=await page.evaluate(()=>Array.from(document.querySelectorAll('body, button, .pair, .panel, .head, .screen')).filter(b=>b.scrollWidth>b.clientWidth+1).map(b=>[b.tagName,b.className,b.scrollWidth,b.clientWidth]));
   assert.deepEqual(overflow,[],String(width));
 }
 await page.click('#toggle');await page.waitForFunction(()=>peak()>.01);
 await page.click('#next');
 await page.waitForFunction(()=>!playing&&!reel.paused&&current===1&&reel.currentTime>examples[1].at);
 assert((await page.locator('#openPatch').getAttribute('href')).endsWith('#back-pressure'));
 assert(await page.evaluate(()=>Math.abs(reel.duration-111.323)<.001));
 await page.click('#prev');
 await page.waitForFunction(()=>current===0&&reel.currentTime<2);
 await page.click('#prev');
 await page.waitForFunction(()=>current===35&&reel.currentTime>=examples[35].at);
 assert((await page.locator('#openPatch').getAttribute('href')).endsWith('#foundry-line'));
 await page.click('#toggle');
 await page.waitForFunction(()=>playing&&reel.paused);
 await page.click('#toggle');
 console.log(kind,n,'takes, analyser active, stopped, errors',errors);
 assert.deepEqual(errors,[]);
 }finally{await b.close()}
}
})().catch(e=>{console.error(e);process.exit(1)});
