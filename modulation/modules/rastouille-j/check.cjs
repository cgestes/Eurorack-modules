// Run with Node, playwright-core and a local Chrome or CHROME_PATH.
const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const {join} = require('node:path');
const {pathToFileURL} = require('node:url');

async function run() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
  });
  try {
    const page = await browser.newPage({viewport: {width:1250,height:910}, offline:true});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.setDefaultTimeout(2500);
    await page.goto(pathToFileURL(join(__dirname,'Rastouille-J.html')).href);
    const click = id => page.click('#'+id);
    const status = () => page.textContent('#live');
    const levels = () => page.locator('#meters [id^=cv]').evaluateAll(els=>els.map(e=>parseInt(e.textContent,10)));
    const set = (id,v) => page.locator('#'+id).evaluate((el,v)=>{
      el.value=v;
      el.dispatchEvent(new Event('input'));
    },v);
    const point = async(id,x,y) => {
      const pt = await page.locator('#'+id).evaluate((el,[x,y])=>{
        const {x:a,y:b}=new DOMPoint(x,y).matrixTransform(el.getScreenCTM());
        return [a,b];
      },[x,y]);
      await page.mouse.move(...pt);
    };
    const drag = async(x,y) => {
      await point('plot',155,140);
      await page.mouse.down();
      await point('plot',155+119*x,140-119*y);
      await page.mouse.up();
    };
    const count = selector=>page.locator(selector).count();
    assert.equal(await page.getAttribute('#w12','aria-pressed'),'true');
    assert.match(await page.textContent('#size'),/60\.6/);
    assert.equal(await page.getAttribute('#passive','aria-pressed'),'true');
    assert.equal(await count('#jack5, #jack6'),2);
    assert.equal(await count('#pPad, #mapKey, #loopKey, #led'),0);
    assert.match(await page.textContent('#wiring'),/Hold button takes MOD4/);
    assert.match(await page.textContent('#rowNote'),/CV5 and CV6/);
    assert.equal(await page.isVisible('#pressure'),false);
    assert.deepEqual(await levels(),[25,25,25,25]);
    await point('plot',274,21);
    await page.mouse.down();
    assert.deepEqual(await levels(),[0,100,0,0]);
    await page.mouse.up();
    assert.deepEqual(await levels(),[25,25,25,25]);
    await click('cap');
    assert.equal(await status(),'Held');
    await drag(1,1);
    await set('twist',100);
    assert.deepEqual(await levels(),[0,0,0,100]);
    await click('direct');
    assert.deepEqual(await levels(),[71,71,100,100]);
    await click('four');
    assert.match(await page.textContent('#wiring'),/cap is disconnected/);
    await click('cap');
    assert.equal(await status(),'Live');
    assert.equal(await count('#pPad'),1);
    assert.equal(await count('#jack5, #jack6'),2);
    assert.match(await page.textContent('#rowNote'),/force pad/);
    await click('w16');
    assert.match(await page.textContent('#size'),/80\.9/);
    await point('hardware',40.45,54);
    await page.mouse.down();
    await point('hardware',29.95,43.5);
    assert.deepEqual(await levels(),[-50,50,0,0]);
    await page.mouse.up();
    await point('hardware',40.45,97);
    await page.mouse.down();
    assert.deepEqual(await levels(),[0,0,0,75]);
    await page.mouse.up();
    assert.deepEqual(await levels(),[0,0,0,0]);
    await click('w12');
    await page.keyboard.press('Space');
    assert.equal(await status(),'Held');
    for (const k of ['ArrowLeft','e','p']) await page.keyboard.down(k);
    await page.waitForTimeout(240);
    for (const k of ['ArrowLeft','e','p']) await page.keyboard.up(k);
    const held=await levels();
    assert(held[0]<0 && held[2]>0 && held[3]>0);
    await click('clear');
    await set('pressure',80);
    await click('vector');
    assert.deepEqual(await levels(),[23,23,23,23]);
    await click('clear');
    await click('direct');
    await click('loop');
    assert.equal(await status(),'Recording');
    await set('pressure',94);
    await page.waitForTimeout(180);
    await set('pressure',16);
    await page.waitForTimeout(180);
    await click('loop');
    assert.equal(await status(),'Looping');
    for(const n of [94,16])await page.waitForFunction(n=>parseInt(document.querySelector('#cv3').textContent)===n,n);
    await click('loop');
    assert.equal(await status(),'Live');
    await click('active');
    assert.equal(await count('#jack5, #jack6'),0);
    assert.equal(await count('#pPad, #mapKey, #loopKey, #led'),4);
    assert.match(await page.textContent('#rowNote'),/MAP and LOOP/);
    await click('cap');
    assert.equal(await status(),'Held');
    await click('loopKey');
    assert.equal(await status(),'Recording');
    await click('mapKey');
    assert.equal(await page.getAttribute('#vector','aria-pressed'),'true');
    await click('three');
    assert.equal(await status(),'Live');
    assert.equal(await count('#pPad'),0);
    await click('passive');
    await click('w12');
    await click('demo');
    await page.waitForTimeout(1000);
    assert.equal(await status(),'Looping');
    if(process.argv.includes('--preview')){
      await page.evaluate(()=>document.activeElement.blur());
      await page.screenshot({path:join(__dirname,'Rastouille-J.png'),fullPage:true});
    }
    // The moving cap cannot pass a stationary-target check during playback.
    const capBox = await page.locator('#cap').boundingBox();
    await page.mouse.click(capBox.x+capBox.width/2,capBox.y+capBox.height/2);
    assert.equal(await status(),'Held');
    const frozen=await levels();
    assert(frozen.some(n=>n>25));
    await page.waitForTimeout(70);
    assert.deepEqual(await levels(),frozen);
    for(const w of [1024,884,768,520,390,360,320]){
      await page.setViewportSize({width:w,height:810});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow at '+w);
    }
    await page.setViewportSize({width:688,height:1016});
    await page.emulateMedia({media:'print'});
    const drawings = await page.locator('#drawings svg').evaluateAll(nodes=>nodes.map(el=>{
      const r=el.getBoundingClientRect();
      return [r.width*25.4/96,r.height*25.4/96,r.left*25.4/96];
    }));
    assert.equal(drawings.length,2);
    drawings.forEach(([w,h],i)=>{
      assert(Math.abs(w-[60.6,80.9][i])<.03&&Math.abs(h-128.5)<.03);
    });
    assert(drawings[0][2]>8.2);
    assert.deepEqual(errors,[]);
    console.log("PASS offline Chrome • J6/J4 • mappings • gesture & cap • force • keys • record/play • viewport widths • print geometry");
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
