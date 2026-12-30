// Exercise the complete site copy offline or check the deployed HTTPS page.
const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const path=require('node:path');
const local=path.resolve(__dirname,'../../../../rack/prototypes/percussion/bambam-stereo.html');
const live=process.argv.includes('--live');
const href=live?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-stereo.html':pathToFileURL(local).href;
async function checkPhoneSession(browser){
 // Simulate the session API and record its state at the audio calls. This
 // checks routing and user activation, not the physical Ring/Silent switch.
 const page=await browser.newPage({offline:!live,viewport:{width:390,height:844},hasTouch:true,isMobile:true,
   userAgent:'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148'});
 page.setDefaultTimeout(7500);
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{
   window.trace=[];
   let type='auto';
   Object.defineProperty(navigator,'audioSession',{configurable:true,value:{
     get type(){return type},set type(v){type=v;trace.push(v)}
   }});
   const log=name=>trace.push([name,type,navigator.userActivation.isActive]);
   const play=HTMLMediaElement.prototype.play;
   HTMLMediaElement.prototype.play=function(){log('media');return play.call(this)};
   window.AudioContext=class extends AudioContext{
     constructor(...opts){log('context');super(...opts)}
     resume(){log('resume');return super.resume()}
   };
 });
 await page.goto(href);
 assert.equal(await page.textContent('#output'),'Phone audio');
 assert.deepEqual(await page.evaluate(()=>trace),[]);
 await page.tap('#play');
 await page.waitForFunction(()=>playing&&phone.currentTime>0);
 assert.deepEqual(await page.evaluate(()=>trace),['playback',['media','playback',true]]);
 await page.evaluate(()=>{window.dispatchEvent(new Event('pagehide'));trace.length=0});
 await page.tap('#play');
 await page.waitForFunction(()=>playing);
 assert.deepEqual(await page.evaluate(()=>trace),['ambient','playback',['media','playback',true]]);
 await page.evaluate(()=>{navigator.audioSession.type='auto';trace.length=0});
 await page.tap('#engine');
 await page.waitForFunction(()=>playing&&!usePhone);
 assert.deepEqual(await page.evaluate(()=>trace),['playback',['context','playback',true],['resume','playback',true]]);
 await page.tap('#play');
 // A read-only session must not block native playback.
 await page.evaluate(()=>{
   Object.defineProperty(navigator,'audioSession',{value:{get type(){return 'auto'},set type(v){throw new Error('read only')}}});
 });
 await page.tap('#engine');
 await page.waitForFunction(()=>playing&&usePhone);
 await page.tap('#play');
 await page.goto(new URL('bambam-widths.html',href).href+'#library');
 await page.tap('#s-loop');
 await page.waitForFunction(()=>document.querySelector('#s-loop').getAttribute('aria-pressed')==='true');
 assert.deepEqual(await page.evaluate(()=>trace.slice(0,2)),['playback',['context','playback',true]]);
 for(const button of ['#s-hit','#repeat']){
   if(button==='#repeat')await page.tap('#s-close');
   await page.evaluate(()=>{navigator.audioSession.type='auto';trace.length=0});
   await page.tap(button);
   assert.equal(await page.evaluate(()=>trace[0]),'playback');
 }
 await page.waitForFunction(()=>running&&player.current&&audioCtx.state==='running');
 await page.tap('#repeat');
 assert.deepEqual(errors,[]);
 await page.close();
}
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
   const tested=await page.evaluate(async()=>{
     let n=0;
     const level=+$('#vol').value/100;
     for(let p=0;p<6;p++)for(let w=0;w<2;w++){
       patch=p;wet=w;update(true);
       if(!pcm[0].every((x,i)=>i%2===1||x===pcm[1][i]))throw new Error('Mono mismatch');
       for(let j=0;j<3;j++)for(let t=0;t<3;t++){
         mode=j;mon=t;update();
         const a=bus.src.buffer.getChannelData(0),b=bus.src.buffer.getChannelData(1);
         const wav=new DataView(await phoneLoop().arrayBuffer());
         if(wav.byteLength!==44+8*4*a.length||wav.getUint32(24,true)!==48000)throw new Error('Bad phone loop');
         if(!a.every((v,i)=>{
           const m=pcm[j][2*i]/32768,s=pcm[j][2*i+1]/32768;
           return wav.getInt16(44+4*i,true)===Math.round(v*32768*level)&&
             wav.getInt16(46+4*i,true)===Math.round(b[i]*32768*level)&&
             Math.abs(v)<1&&Math.abs(b[i])<1&&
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
   // A successful resume() is insufficient when WebKit's clock freezes.
   await page.evaluate(()=>{Object.defineProperty(ac,'currentTime',{value:ac.currentTime})});
   await page.tap('#play');
   await page.waitForFunction(()=>!ac&&!playing&&!starting&&$('#warning').textContent.includes('phone audio'),null,{timeout:5500});
   const phoneReady=()=>page.waitForFunction(()=>playing&&usePhone&&!ac&&phone.currentTime>0&&!phone.paused,null,{timeout:5000});
   await page.tap('#engine');
   await phoneReady();
   assert.equal(await page.textContent('#warning'),'');
   await page.selectOption('#patch','0');
   await page.tap('#monitor button:first-child');
   await page.tap('#versions button:first-child');
   await phoneReady();
   const original=await page.evaluate(()=>mediaURL);
   await page.locator('#vol').press('ArrowRight');
   await phoneReady();
   assert.notEqual(await page.evaluate(()=>mediaURL),original);
   assert(await page.evaluate(async()=>{
     const wav=await (await fetch(mediaURL)).arrayBuffer();
     const data=await new OfflineAudioContext(2,1,48000).decodeAudioData(wav);
     return data.numberOfChannels===2&&data.length===pcm[mode].length*4&&
       [0,1].every(c=>data.getChannelData(c).some(v=>Math.abs(v)>.001));
   }));
   await page.evaluate(()=>window.dispatchEvent(new Event('pagehide')));
   assert(await page.evaluate(()=>!playing&&!starting&&!mediaURL&&phone.paused));
   await page.tap('#play');
   await phoneReady();
   await page.tap('#engine');
   await page.waitForFunction(()=>playing&&ac.state==='running'&&!mediaURL&&phone.paused);
   await page.evaluate(()=>window.dispatchEvent(new Event('pagehide')));
   assert(await page.evaluate(()=>!ac&&!bus&&!playing&&!starting));
   await page.tap('#play');
   await page.waitForFunction(()=>playing&&ac.currentTime>0);
   await page.tap('#play');
   // The direct phone link must work without creating any Web Audio context.
   await page.addInitScript(()=>{window.AudioContext=window.webkitAudioContext=undefined});
   await page.goto(href+'?audio=phone&patch=93&route=twin&balance=factory');
   assert.deepEqual(await page.evaluate(()=>[get().id,mode,wet,playing,starting]),[93,2,0,false,false]);
   await page.goto(href+'?audio=phone&patch=26&route=hold&balance=wet');
   assert.deepEqual(await page.evaluate(()=>[get().id,mode,wet,playing,starting]),[26,1,1,false,false]);
   await page.goto(href+'?audio=phone');
   await page.tap('#play');
   await phoneReady();
   assert.equal(await page.textContent('#output'),'Phone audio');
   await page.keyboard.press('2');
   await phoneReady();
   assert.equal(await page.evaluate(()=>mode),1);
   await page.tap('#play');
   for(const width of [320,375,390,430,1150]){
     await page.setViewportSize({width,height:844});
     assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Page overflow at '+width);
   }
   assert.deepEqual(errors,[]);
   await checkPhoneSession(browser);
   console.log((live?'Public':'Offline')+' comparison passed. 108 combinations, frozen clock recovery, iPhone routing, 64 HP transport and library sessions.');
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
