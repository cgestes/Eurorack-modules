// Use Playwright with the installed Chrome, matching panels/check.cjs.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const start=pathToFileURL(join(__dirname,'index.html')).href;
const errors=[];
const observe=page=>{
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  page.setDefaultTimeout(7500);
};
async function download(page,channels,name){
  const done=page.waitForEvent('download');
  await page.click('#save');
  const file=await done;
  assert.equal(file.suggestedFilename(),name);
  const bytes=fs.readFileSync(await file.path());
  assert.equal(bytes.toString('ascii',0,4),'RIFF');
  assert.equal(bytes.readUInt16LE(22),channels);
  assert.equal(bytes.readUInt32LE(24),48000);
  assert.equal(bytes.length,44+2*channels*await page.evaluate(()=>pair[version].audio.length));
}
(async()=>{
  const browser=await chromium.launch({channel:'chrome',args:['--mute-audio']});
  try{
    const page=await browser.newPage({viewport:{width:1300,height:940}});
    observe(page);
    const ready=i=>page.waitForFunction(i=>which===i&&!!pair&&!stale,i);
    await page.goto(start);
    await ready(0);
    if(process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'preview.png'),fullPage:true});
    assert.equal(await page.locator('#list button').count(),14);
    await page.click('#loop');
    await page.waitForFunction(()=>player.current?.source.loop&&ac.state==='running');
    // Read a live, post-volume signal while playback is muted at the device.
    await page.evaluate(()=>{
      window.meter=ac.createAnalyser();
      master.connect(window.meter);
    });
    await page.waitForFunction(()=>{
      const buf=new Float32Array(meter.fftSize);meter.getFloatTimeDomainData(buf);
      return buf.some(x=>Math.abs(x)>.01);
    });
    const knob=await page.locator('#control0').boundingBox();
    const x=knob.x+knob.width/2,y=knob.y+knob.height/2;
    await page.mouse.move(x,y);await page.mouse.down();
    await page.mouse.move(x,y-48,{steps:10});await page.mouse.up();
    await ready(0);
    assert.deepEqual(await page.evaluate(()=>[edits[0][0],!!player.current]),[5,true]);
    await page.click('#control4');await ready(0);
    assert.equal(await page.textContent('#value4'),'Motion');
    await page.keyboard.press('a');
    assert(await page.evaluate(()=>version==='a'&&player.current.source.buffer.length===pair.a.audio.length));
    await page.keyboard.press('b');
    await page.click('#mono');
    assert(await page.evaluate(()=>{
      const buf=player.current.source.buffer,l=buf.getChannelData(0),r=buf.getChannelData(1);
      return mono&&l.every((v,i)=>v===r[i]&&v===pair.b.audio[i]);
    }));
    await download(page,1,'BAMBAM-triplet-wob-prototype-mono.wav');
    await page.click('#mono');
    await page.click('#spec');
    for(let i=1;i<14;i++){
      await page.click('#entry'+i);
      await ready(i);
      assert(await page.evaluate(()=>player.current?.source.loop&&spectrum&&pair.b.audio.length===player.current.source.buffer.length));
      await page.click('#a');
      assert(await page.evaluate(()=>player.current.source.buffer.length===pair.a.audio.length));
      await page.click('#b');
      assert.equal(await page.locator('.dial input').count(),5);
    }
    await page.click('#stop');
    assert(await page.evaluate(()=>!looping&&!player.current));
    await page.click('#next');await ready(0);
    assert.equal(await page.textContent('#value0'),'5×');
    await page.click('#reset');await ready(0);
    assert.equal(await page.textContent('#value0'),'3×');
    await page.click('#entry9');await ready(9);
    await page.click('#open');
    assert(await page.evaluate(()=>!!openPad));
    await page.click('#close');
    assert(await page.evaluate(()=>!openPad&&!!footPad));
    await page.click('#stop');
    await download(page,2,'BAMBAM-pedal-shut-prototype.wav');
    await page.click('#a');
    await download(page,2,'BAMBAM-pedal-shut-factory.wav');
    await page.click('#stop');
    const mobile=await browser.newPage({viewport:{width:375,height:812},isMobile:true,hasTouch:true,deviceScaleFactor:1});
    observe(mobile);
    await mobile.goto(start+'#talk-box');
    await mobile.waitForFunction(()=>!!pair&&which===1);
    await mobile.tap('#hit');await mobile.tap('#spec');
    assert(await mobile.evaluate(()=>!!player.current&&spectrum));
    await mobile.selectOption('#select','6');
    await mobile.waitForFunction(()=>!!pair&&which===6);
    await mobile.tap('#control3');
    await mobile.waitForFunction(()=>!stale&&edits[6][3]===1);
    for(const width of [320,375,430,610,821,1024]){
      await mobile.setViewportSize({width,height:820});
      assert(await mobile.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Overflow at '+width);
    }
    assert.equal(await page.locator('#error:visible').count(),0);
    assert.equal(await mobile.locator('#error:visible').count(),0);
    assert.deepEqual(errors,[]);
    console.log('Chrome passed desktop and mobile viewport checks, live signal, 14 A/B loops, edits, hat pads, mono and stereo WAV.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
