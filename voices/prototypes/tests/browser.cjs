// Playwright + Chrome. --write also updates preview.png.
const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1280,height:875},acceptDownloads:true});
  page.setDefaultTimeout(7000);
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  await page.goto(pathToFileURL(join(__dirname,'../index.html')).href);
  const ready=()=>page.waitForFunction(()=>!document.querySelector('#save').disabled&&!!result);
  const select=async(id,i)=>{
   const b=page.locator('#'+id+' button').nth(i);
   await b.click();await ready();
   assert.equal(await b.getAttribute('aria-pressed'),'true');
  };
  await ready();
  if(process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'../media/preview.png'),fullPage:true});
  await page.click('#play');
  await page.waitForFunction(()=>running&&current&&ctx.currentTime>.09);
  await page.evaluate(()=>{
   const tap=ctx.createAnalyser();
   master.connect(tap);
   window.peak=()=>{
    const x=new Float32Array(tap.fftSize);tap.getFloatTimeDomainData(x);
    return x.reduce((p,v)=>Math.max(p,Math.abs(v)),0);
   };
  });
  const audible=()=>page.waitForFunction(()=>window.peak()>.001);
  await audible();
  for(let i=0;i<7;i++){
   await select('scenes',i);
   const origin=await page.evaluate(()=>current.origin);
   for(let j=0;j<4;j++){
    await page.keyboard.press(String(j+1));await ready();
    assert(await page.evaluate(([i,j,origin])=>{
     const x=result.out;
     return result.settings.voice===j&&result.settings.scene===i&&current.origin===origin&&x.every(Number.isFinite)&&x.some(v=>v>.005);
    },[i,j,origin]));
   }
  }
  for(const id of ['monitor','low','sequence']){
   for(let i=await page.locator('#'+id+' button').count()-1;i>=0;i--){
    await select(id,i);await audible();
   }
  }
  await select('scenes',4);
  await select('voices',1);
  const slider=page.getByRole('slider',{name:'Mouth'});
  await slider.focus();await page.keyboard.press('End');await ready();
  assert.equal(await page.evaluate(()=>result.settings.params[1]),100);
  await select('voices',0);await select('voices',1);
  assert.equal(await slider.inputValue(),'100');
  await page.click('#reset');await ready();
  assert.equal(await slider.inputValue(),'48');
  const pending=page.waitForEvent('download');await page.click('#save');
  const file=await pending,bytes=readFileSync(await file.path());
  assert.equal(bytes.toString('ascii',0,4),'RIFF');
  assert.equal(bytes.readUInt32LE(24),48000);
  assert.equal(bytes.length,44+2*48000*2.4);
  assert.equal(bytes.readInt16LE(1044),await page.evaluate(()=>Math.round(result.out[500]*32767)));
  await page.keyboard.press('Space');await page.waitForFunction(()=>!running&&current===null);
  for(const width of [320,375,390,430,631,768,856,950,1080,1280]){
   await page.setViewportSize({width,height:855});
   const overflow=await page.evaluate(()=>[document.body,...document.querySelectorAll('button,.panel,.params')].filter(e=>e.scrollWidth-e.clientWidth>2).map(e=>[e.id||e.textContent.slice(0,22),e.scrollWidth-e.clientWidth]));
   assert.deepEqual(overflow,[],String(width)+' px '+JSON.stringify(overflow));
  }
  assert.deepEqual(errors,[]);
  console.log('Chrome passed 28 changes in sync, monitor audio, bass routing, hold, edit recall, WAV, transport and 10 widths.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
