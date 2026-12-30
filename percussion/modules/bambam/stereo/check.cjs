// Exercise the complete site copy offline or check the deployed HTTPS page.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const path=require('node:path');
const local=path.resolve(__dirname,'../../../../rack/prototypes/percussion/bambam-stereo.html');
const live=process.argv.includes('--live');
const href=live?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-stereo.html':pathToFileURL(local).href;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
 try{
   const page=await browser.newPage({offline:!live,viewport:{width:390,height:844},hasTouch:true,isMobile:true});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   const response=await page.goto(href);
   if(live){
     assert.equal(response.status(),200);
     assert((await response.body()).equals(fs.readFileSync(local)),'Check the deployed player');
   }
   assert.deepEqual(errors,[]);
   assert.equal(await page.locator('#patch option').count(),6);
   const audio=await page.locator('#reel').getAttribute('href');
   const file=fileURLToPath(new URL(audio,pathToFileURL(local)));
   assert(fs.statSync(file).size>0);
   if(live){
     const reel=await page.request.get(new URL(audio,href).href);
     assert.equal(reel.status(),200);
     assert.match(reel.headers()['content-type'],/^audio\//);
     assert((await reel.body()).equals(fs.readFileSync(file)),'Check the deployed audio');
   }
   await page.tap('#play');
   await page.waitForFunction(()=>playing&&ac.state==='running');
   await page.evaluate(()=>{window.meter=ac.createAnalyser();main.connect(meter)});
   await page.waitForFunction(()=>{
     const samples=new Float32Array(meter.fftSize);
     meter.getFloatTimeDomainData(samples);
     return samples.some(v=>Math.abs(v)>.001);
   });
   await page.tap('#versions button:nth-child(2)');
   assert.equal(await page.textContent('#delta'),'Identical');
   await page.tap('#versions button:nth-child(3)');
   assert.match(await page.textContent('#delta'),/dB/);
   await page.selectOption('#patch','2');
   assert.equal(await page.textContent('#wet button:last-child'),'C full Dist');
   await page.tap('#wet button:first-child');
   await page.tap('#monitor button:nth-child(2)');
   assert.deepEqual(await page.evaluate(()=>[patch,wet,mode,mon,playing]),[2,0,2,1,true]);
   const tested=await page.evaluate(()=>{
     let n=0;
     for(let p=0;p<6;p++)for(let w=0;w<2;w++){
       patch=p;wet=w;update(true);
       if(!pcm[0].every((x,i)=>i%2===1||x===pcm[1][i]))throw new Error('Mono mismatch');
       for(let j=0;j<3;j++)for(let t=0;t<3;t++){
         mode=j;mon=t;update();
         const a=bus.src.buffer.getChannelData(0),b=bus.src.buffer.getChannelData(1);
         if(!a.every((v,i)=>{
           const m=pcm[j][2*i]/32768,s=pcm[j][2*i+1]/32768;
           return Math.abs(v)<1&&Math.abs(b[i])<1&&
             (t===0?v===m+s&&b[i]===m-s:v===b[i]&&v===(t===1?m:s));
         }))throw new Error('Bad render');
         n++;
       }
     }
     return n;
   });
   assert.equal(tested,108);
   await page.tap('#play');
   assert.equal(await page.evaluate(()=>playing),false);
   for(const width of [320,375,390,430,1150]){
     await page.setViewportSize({width,height:844});
     assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Page overflow at '+width);
   }
   assert.deepEqual(errors,[]);
   console.log((live?'Public':'Offline')+' comparison passed. Six patches, 108 playback combinations, mobile taps and active audio.');
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
