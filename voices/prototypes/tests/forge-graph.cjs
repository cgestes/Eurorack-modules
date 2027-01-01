// Exercise the diagram against the same patches, monitor and player as the panel.
const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1024},offline:true,hasTouch:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(7500);
  const url=pathToFileURL(join(__dirname,'../forge.html')).href+'#graph';
  const views=page.locator('#flowModes button');
  const edge=async(name,on)=>assert.equal(await page.locator('[data-edge="'+name+'"]').evaluate(g=>!g.classList.contains('off')),on,name);
  const snapshot=()=>page.evaluate(()=>JSON.stringify(P));
  await page.goto(url);
  await page.waitForFunction(()=>info.outputs?.length===2048);
  assert(await page.isVisible('#flowSvg'));
  assert.equal(await page.getAttribute('#toGraph','aria-pressed'),'true');
  if(process.argv.includes('--write')){
   const box=await page.locator('#rackStudy').boundingBox();
   await page.screenshot({path:join(__dirname,'../media/forge-graph.png'),clip:{x:0,y:0,width:1440,height:Math.ceil(box.y+box.height)+12}});
  }
  const initial=await snapshot(),blocks=page.locator('.blockNode');
  assert.equal(await blocks.count(),21);
  for(const el of await blocks.all()){
   await el.click();
   assert.equal(await el.getAttribute('aria-pressed'),'true');
   assert.equal(await el.getAttribute('id'),'flow-'+await page.inputValue('#flowJump'));
   for(const id of ['flowFunction','flowDescription','flowFormula','flowValues'])assert((await page.textContent('#'+id)).length,id);
  }
  await page.locator('#flow-b').press('Space');
  assert.equal(await page.inputValue('#flowJump'),'b');
  assert.match(await page.textContent('#flowFunction'),/waveB/);
  assert(await page.evaluate(()=>!running));
  await views.nth(1).click();
  await page.locator('.flowNeighbor').filter({hasText:'Pre-fader B'}).click();
  assert.equal(await page.inputValue('#flowJump'),'product');
  await views.nth(2).click();
  await page.locator('.flowRoute button').filter({hasText:'MOD 1'}).click();
  assert.equal(await page.inputValue('#flowJump'),'pm');
  await views.first().click();
  assert.equal(await snapshot(),initial);

  await page.check('#follow');
  await edge('notes-a',true);await edge('notes-sub',true);
  assert.match(await page.textContent('[data-edge="r1-r1"] text'),/[-−]\d+%/);
  assert.match(await page.textContent('[data-edge="r2-r2"] text'),/\+\d+%/);
  await page.selectOption('#recipe','15'); // Hollow
  await edge('b-osc',false);await edge('b-pm',true);await edge('product-osc',false);
  await page.click('#flow-b');
  assert.match(await page.textContent('#flowValues'),/LFO 1/);
  await page.click('#bypass0');await edge('b-pm',false);
  await page.click('#bypass0');await edge('b-pm',true);
  await page.selectOption('#recipe','16'); // Teeth
  await edge('a-osc',false);await edge('b-osc',false);
  await edge('b-product',true);await edge('a-product',true);await edge('product-osc',true);
  await page.click('#bypass2');
  await edge('r1-wet',false);await edge('r2-wet',false);await edge('excite-wet',true);
  await edge('excite-r1',true);await edge('excite-r2',true);
  await page.selectOption('#recipe','12');
  await page.locator('#drums button').nth(2).click();
  await edge('kick-out',true);await edge('sub-out',false);
  await page.selectOption('#flowMonitor','1');
  await edge('kick-out',false);await edge('sub-out',true);
  await page.locator('#drums button').first().click();
  await page.selectOption('#external',{index:1});
  await edge('kick-out',false);await edge('kick-sub',false);await edge('kick-ext',true);await edge('kick-strike',true);
  await page.selectOption('#external',{index:0});
  await page.locator('#drums button').nth(1).click();
  await page.selectOption('#flowJump','out');await views.nth(1).click();
  for(const [i,name] of ['Osc','Excite','Ring','Bands'].entries()){
   await page.selectOption('#flowMonitor',String(i+2));
   assert((await page.textContent('#flowFocus')).includes(name+' tap'));
  }
  await views.first().click();
  for(const [i,tap] of ['osc','excite','wet','eq','upper','sub'].entries()){
   await page.selectOption('#flowMonitor',String(i+2));
   await edge(tap+'-out',true);
   assert.equal(await page.locator('.blockNode.solo').getAttribute('id'),'flow-'+tap);
  }
  await page.selectOption('#flowMonitor','0');
  await page.selectOption('#flowJump','pm');
  await page.click('#play');
  await page.waitForFunction(()=>running&&workletReady&&info.total>15000);
  await page.waitForFunction(()=>$('flowState').textContent.includes('Live'));
  const time=await page.evaluate(()=>{window.originalPlayer=playing;return info.total});
  const patch=await snapshot();
  const reading=await page.textContent('#flowValues');
  await page.waitForFunction(s=>$('flowValues').textContent!==s,reading);
  await page.click('#flowTap');await edge('osc-out',true);
  assert.equal(await page.getAttribute('#solo0','aria-pressed'),'true');
  await page.click('#toRack');assert(await page.isVisible('#metal'));
  await page.click('#toEditor');assert(await page.isHidden('#flow'));
  await page.click('#toGraph');await page.click('#flowTap');
  assert.equal(await snapshot(),patch);
  assert(await page.evaluate(t=>running&&playing===originalPlayer&&info.total>t,time));
  await page.click('#play');

  await page.evaluate(()=>{P.knobs[28]=-30;P.knobs[5]=1;changed()});
  await edge('filters-a',true);await edge('a-b',true);
  await page.evaluate(()=>{P.knobs[28]=0;P.knobs[5]=0;changed()});
  await edge('filters-a',false);await edge('a-b',false);

  // Inspect every legal destination, including parameters absent from the demo patches.
  const count=await page.evaluate(()=>cvDestinations.length);
  await views.nth(2).click();
  for(let offset=0;offset<count;offset+=8){
   await page.evaluate(start=>{
    P.motion.routes=makeRoutes(cvDestinations.slice(start,start+8).map(id=>[id,8,35]));changed();
   },offset);
   assert.equal(await page.locator('#flowMod output').count(),Math.min(count-offset,8));
   assert(await page.locator('#flowMod output').evaluateAll(all=>all.every(e=>e.textContent&&!e.textContent.includes('NaN'))));
   await page.evaluate(start=>{
    for(const [j,i] of cvDestinations.slice(start,start+8).entries()){
     const target=$('flowMod').querySelectorAll('output')[j].parentElement;
     target.click();
     const label=i===18&&P.knobs[35]?'LOW GAIN':control[i][0];
     if($('flowFocus').hidden||!$('flowValues').textContent.includes(label))throw Error('Missing '+label);
     $('flowModes').lastElementChild.click();
    }
   },offset);
  }
  await page.setViewportSize({width:390,height:844});await page.reload();
  assert(await page.isVisible('#flowFocus'));
  await page.locator('.flowNeighbor').filter({hasText:'Product level'}).tap();
  assert.equal(await page.inputValue('#flowJump'),'product');
  for(const width of [320,375,390,680,768,900,1024,1280,1440,1920]){
   await page.setViewportSize({width,height:844});
   for(const i of [1,2,0]){
    await views.nth(i).tap();
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&$('flow').scrollWidth<=$('flow').clientWidth),width+'px view '+i);
   }
  }
  assert.deepEqual(errors,[]);
  console.log('21 blocks, '+count+' CV destinations, pre-fader paths, bypass, monitor taps, uninterrupted playback and 10 viewport sizes passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
