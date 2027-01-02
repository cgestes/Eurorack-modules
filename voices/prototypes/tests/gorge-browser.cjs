// NODE_PATH=/path/to/node_modules node voices/prototypes/tests/gorge-browser.cjs [preview.png]
const { chromium } = require('playwright-core');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');

(async()=>{
  const browser = await chromium.launch({channel:'chrome', args:['--disable-audio-output']});
  try {
    const page = await browser.newPage({offline:true, acceptDownloads:true, hasTouch:true,
      viewport:{width:1200,height:750}});
    const errors=[];
    page.on('pageerror', e=>errors.push(e.message));
    page.on('requestfailed', r=>errors.push(r.url().slice(0,120)));
    page.setDefaultTimeout(5000);
    const ready = ()=>page.waitForFunction(()=>!document.getElementById('save').disabled);
    const check = async selector=>{await page.click(selector); await ready()};
    await page.goto(pathToFileURL(join(__dirname,'../gorge.html')).href);
    await ready();
    if(process.argv[2]) await page.screenshot({path:process.argv[2]});
    await page.click('#play');
    await page.waitForFunction(()=>mode==='patch' && ctx.state==='running');
    // Listen after the monitor gain and compare exported samples with the actual playback buffer.
    const level = await page.evaluate(async()=>{
      const meter=ctx.createAnalyser();
      master.connect(meter);
      const x=new Float32Array(meter.fftSize);
      await new Promise(resolve=>setTimeout(resolve,200));
      meter.getFloatTimeDomainData(x);
      master.disconnect(meter);
      return Math.max(...x);
    });
    assert(level>.01);
    await check('#sounds button:nth-child(2)');
    assert.equal(await page.evaluate(()=>location.hash),'#live-wire');
    await check('#bars button:last-child');
    await check('#order button:first-child');
    await check('#raw');
    assert(await page.isDisabled('#drive'));
    await check('#raw');
    for (const id of ['throat','metal','phaser','bass']) {
      await check('#'+id);
      assert.equal(await page.getAttribute('#'+id,'aria-pressed'),'false');
    }
    await check('#reset');
    await page.selectOption('#note','34');
    await page.focus('#comb');
    await page.keyboard.press('ArrowRight');
    await ready();
    assert.equal(await page.inputValue('#comb'),'388');
    assert(await page.evaluate(()=>voice.node.buffer.getChannelData(0).every((x,i)=>x===latest[i])));
    const download = page.waitForEvent('download');
    await page.click('#save');
    const file = await download;
    const bytes=readFileSync(await file.path());
    assert.match(file.suggestedFilename(),/live-wire.*174bpm.wav/);
    const playback=await page.evaluate(()=>Array.from(voice.node.buffer.getChannelData(0)));
    assert.equal(bytes.readUInt32LE(40),playback.length*3);
    for(let i=0;i<playback.length;i++)
      assert(Math.abs(bytes.readIntLE(44+3*i,3)/8388607-playback[i])<.00000007);
    await page.click('#loop');
    await page.waitForFunction(()=>mode==='');
    await page.click('#original');
    assert(await page.evaluate(()=>mode==='original'&&!voice.node.loop));
    await page.click('#original');
    await page.setInputFiles('#audioFile',{name:'example.wav',mimeType:'audio/wav',buffer:bytes});
    await page.waitForSelector('#back:visible');
    await ready();
    assert.equal(await page.inputValue('#blend'),'100');
    assert.equal(await page.inputValue('#start'),'0');
    await page.setInputFiles('#audioFile',{name:'bad.wav',mimeType:'audio/wav',buffer:Buffer.from('bad')});
    await page.waitForSelector('#error:visible');
    assert.equal(await page.innerText('#fileName'),'example.wav');
    await check('#back');
    assert(await page.evaluate(()=>source===builtIn));
    for(const width of [320,390,768,900,1024,1440]) {
      await page.setViewportSize({width,height:820});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout at '+width);
    }
    await page.setViewportSize({width:390,height:844});
    await page.tap('#sounds button:nth-child(5)');
    await ready();
    await page.tap('#play');
    assert(await page.evaluate(()=>mode==='patch' && chosen===4));
    await page.keyboard.press('Escape');
    await page.keyboard.press('6');
    await ready();
    assert(await page.evaluate(()=>chosen===5&&!mode));
    assert.deepEqual(errors,[]);
    console.log('Offline Chrome playback, stage switches, 24-bit export, imports, touch and phone layouts passed.');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
