// Run with --webkit for WebKit layout and --live for the deployed site.
const {chromium,webkit}=require('playwright-core');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const live=process.argv.includes('--live'),safari=process.argv.includes('--webkit');
const url=live?'https://cgestes.github.io/Eurorack-modules/prototypes/percussion/bambam-widths.html':
  pathToFileURL(path.resolve(__dirname,'../../../../prototypes/bambam-widths.html')).href;
async function check(page){
  await page.waitForSelector('html.stage .face');
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const issues=await page.evaluate(()=>{
    const errors=[];
    const box=el=>el.getBoundingClientRect();
    const panel=$('#device svg.face'),plate=panel.viewBox.baseVal;
    const rack=box($('.rack'));
    const {a,d}=panel.getScreenCTM();
    if(Math.abs(a*plate.width-Math.min(rack.width,rack.height*2.95))>1||
       Math.abs(d*plate.height-Math.min(rack.height,rack.width*.54))>1)errors.push('panel fit');
    const pot=$('#device [data-type=pot]').getScreenCTM();
    if(Math.abs(pot.a-pot.d)>.002)errors.push('oval knob');
    for(const key of document.querySelectorAll('.stagePair button')){
      const {x,y,width,height}=box(key);
      if(!key.contains(document.elementFromPoint(x+width/2,y+height/2)))errors.push('covered '+key.id);
    }
    for(const el of document.querySelectorAll('.toolbar button,#preset,#vol,#device .control,.stagePair button')){
      // Rotated pointers have oversized SVG bounds. Check the actual hit rectangle.
      const {x,y,right,bottom,width,height}=box(el.querySelector(':scope > rect[fill="transparent"]')||el);
      if(!width&&!height&&el.closest('.toolbar'))continue;
      if(getComputedStyle(el).visibility==='hidden')continue;
      if(x<-.5||y<-.5||right>innerWidth+.5||bottom>innerHeight+.5||!width||!height)errors.push(el.id||el.getAttribute('aria-label'));
    }
    if(document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight)errors.push('overflow');
    return errors;
  });
  assert.deepEqual(issues,[],JSON.stringify(page.viewportSize()));
}
(async()=>{
  const browser=safari?await webkit.launch():await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try{
    const page=await browser.newPage({offline:!live,isMobile:true,hasTouch:true,viewport:{width:390,height:844}});
    page.setDefaultTimeout(5000);
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    const size=(width,height)=>page.setViewportSize({width,height});
    const stage=()=>page.locator('html.stage').count();
    await page.goto(url);
    assert.equal(await stage(),0);
    if(!safari){
      await page.tap('#repeat');
      await page.waitForFunction(()=>running&&player.current);
      await page.evaluate(()=>{window.firstSource=player.current.source});
    }
    await size(844,390);
    await check(page);
    if(!safari)assert(await page.evaluate(()=>running&&player.current.source===window.firstSource));
    assert.equal(await page.getAttribute('#stagePlay','aria-pressed'),String(!safari));
    const face=page.locator('#device svg.face'),before=await face.boundingBox();
    assert(await page.isHidden('#transportBar'));
    await page.tap('#stageMore');
    assert(await page.isVisible('#vol'));
    assert(await page.isVisible('#exitStage'));
    assert(await page.isHidden('#mono'));
    assert(await page.isHidden('#device [aria-label="Mono check"]'));
    assert.deepEqual(await face.boundingBox(),before);
    await check(page);
    const first=await page.inputValue('#preset');
    await page.tap('#nextPatch');
    assert.notEqual(await page.inputValue('#preset'),first);
    await page.tap('#prevPatch');
    assert.equal(await page.inputValue('#preset'),first);
    await page.tap('#stageMore');
    assert(await page.isHidden('#transportBar'));
    if(!safari){
      await page.tap('#stagePlay');
      await page.waitForFunction(()=>!running);
      await page.tap('#stagePlay');
      await page.waitForFunction(()=>running&&player.current);
      const mix=page.locator('#device [aria-label="B Dry / Dist"]');
      const {x,y,width,height}=await mix.boundingBox();
      const touch=await page.context().newCDPSession(page);
      const slide=async(dx,dy)=>{
        const send=(type,a=0,b=0)=>touch.send('Input.dispatchTouchEvent',{type:'touch'+type,
          touchPoints:type==='End'?[]:[{x:x+width/2+a,y:y+height/2+b,id:1}]});
        await send('Start');
        await send('Move',dx,dy);
        await send('End');
      };
      await slide(165,0);
      assert.equal(await page.evaluate(()=>get('1mix')),100);
      assert(await page.locator('#playingValue').isVisible());
      await slide(-165,0);
      assert.equal(await page.evaluate(()=>get('1mix')),0);
      await slide(0,-95);
      assert(await page.evaluate(()=>get('1mix')>0));
      await touch.detach();
    }
    const settings=await page.evaluate(()=>JSON.stringify(p));
    for(const [w,h] of [[568,255],[667,320],[812,295],[932,430]]){
      await size(w,h);
      await check(page);
      await page.tap('#stageMore');
      await check(page);
      await page.tap('#stageMore');
    }
    await size(390,844);
    await page.waitForSelector('html:not(.stage) #showStage');
    assert(await page.isVisible('#mono'));
    assert(await page.isVisible('#device [aria-label="Mono check"]'));
    assert.equal(await page.evaluate(()=>JSON.stringify(p)),settings);
    if(!safari){
      assert(await page.evaluate(()=>running&&player.current));
      await page.tap('#repeat');
    }
    // A denied native request must still leave a working viewport-sized player.
    await page.evaluate(()=>{
      Object.defineProperty(document,'fullscreenEnabled',{value:true});
      document.documentElement.requestFullscreen=()=>Promise.reject(new Error('web view'));
    });
    await page.tap('#showStage');
    await check(page);
    await size(844,390);
    await check(page);
    await page.tap('#stageMore');
    await page.tap('#exitStage');
    await page.waitForSelector('html:not(.stage) #showStage');
    assert.equal(await page.evaluate(()=>JSON.stringify(p)),settings);
    await page.goto(url+'?fullscreen=1#jawbreaker');
    await check(page);
    assert.match(await page.textContent('#preset option:checked'),/Jawbreaker/);
    await page.tap('#stageMore');
    await page.keyboard.press('Escape');
    assert.equal(await stage(),1);
    assert(await page.isHidden('#transportBar'));
    await page.keyboard.press('Escape');
    assert.equal(await stage(),0);
    if(!safari){
      await page.goto(url+'?fullscreen=0');
      await page.tap('#showStage');
      await page.waitForFunction(()=>document.fullscreenElement===document.documentElement);
      await check(page);
      await page.tap('#stageMore');
      await page.tap('#exitStage');
      await page.waitForFunction(()=>!document.fullscreenElement);
      assert.equal(await stage(),0);
    }
    await page.goto(url+'?fullscreen=1&grip=grid');
    await page.tap('#stageMore');
    await check(page);
    // The first touch outside the drawer must also operate the panel.
    await page.goto(url+'?fullscreen=1#chromium');
    await page.tap('#stageMore');
    await page.tap('#device [aria-label="Shape"]');
    assert(await page.isHidden('#transportBar'));
    assert(await page.isVisible('#device [aria-label="Encoder 3 · B Spread"]'));
    await page.goto(url+'?core=42');
    assert.equal(await stage(),0);
    assert.equal(await page.locator('#showStage').isVisible(),false);
    assert.deepEqual(errors,[]);
    console.log((safari?'WebKit':'Chrome')+' landscape passed. Rotation, fit, patch changes, fullscreen fallback, exit and earlier panels.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
