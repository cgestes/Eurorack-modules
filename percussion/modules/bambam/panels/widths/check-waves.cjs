const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const player=pathToFileURL(join(__dirname,'../../../../prototypes/bambam-widths.html')).href;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({offline:true,viewport:{width:1370,height:875}});
  const errors=[];
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  await page.goto(player+'?waveA=Saw+Teeth&waveB=Riddim+Growl+II#brown-tail');
  await page.click('#waves');
  const menu=await page.locator('#waveA option').allTextContents();
  assert.deepEqual(menu.slice(9),['Brown Noise','Climbing Band','Chirp Fold','Body Band Sparse',
    'Riddim Growl','Square Phrase','Kick Steps Free','Tanh Body','Flange Chain Damped','Riddim Growl II','Saw Teeth']);
  assert.deepEqual(await page.evaluate(()=>[preset,p.channels[0].shape,p.channels[1].shape]),[12,19,18]);
  if(process.env.WAVE_PREVIEW)await page.screenshot({path:join(process.env.WAVE_PREVIEW,'bambam.png')});
  for(const width of [320,375,720,1280]){
   await page.setViewportSize({width,height:720});
   assert(await page.evaluate(()=>$('#wavePicker').scrollWidth<innerWidth));
  }
  await page.click('#waveLoop');
  await page.waitForFunction(()=>running);
  for(const [layer,selector] of ['#waveA','#waveB'].entries()){
   const signatures=[];
   for(let shape=10;shape<menu.length;shape++){
    await page.selectOption(selector,String(shape));
    const state=await page.evaluate(layer=>{
     const q=p.channels[layer],r=renderMix(p);
     return {shape:q.shape,time:q.scan.time,mode:q.scan.mode,level:r.audio.reduce((a,x)=>a+x*x,0),
      peak:r.audio.reduce((a,x)=>Math.max(a,Math.abs(x)),0),target:scanSample({shape:0,scan:{target:q.shape}},.1,.001,1)};
    },layer);
    assert.equal(state.shape,shape);
    assert.equal(state.time,layer?146:48);
    assert.equal(state.mode,'sweep');
    assert(Number.isFinite(state.target)&&state.peak<=1&&state.level>0,JSON.stringify(state));
    signatures.push(state.level);
   }
   assert.equal(new Set(signatures).size,10);
  }
  await page.click('#waveLoop');
  await page.waitForFunction(()=>!running);
  await page.uncheck('#waveSweep');
  await page.evaluate(()=>p.channels[0].scan.time=84);
  await page.selectOption('#waveA','11');
  assert.equal(await page.evaluate(()=>p.channels[0].scan.time),84);
  await page.click('#waveDone');
  await page.click('#openReader');
  await page.locator('#readerPages').getByRole('button',{name:'Scan'}).click();
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['0scan.mode','0pan','0scan.end','0scan.time']);
  await page.click('#readerPages [data-action=shift]');
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['0shape','0stack','0cents','0clip']);
  const e=page.locator('#readerSlots .control');
  await e.nth(0).press('Home');
  await page.click('#readerPages [data-action=shift]');
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['0scan.mode','0scan.target','0scan.end','0scan.time']);
  await e.nth(1).press('End');
  await page.click('#readerPages [data-action=shift]');
  await e.nth(0).press('End');
  await page.click('#readerPages [data-action=shift]');
  await e.nth(1).press('End');
  assert.deepEqual(await page.evaluate(()=>[get('0pan'),get('0scan.target')]),[100,19]);
  assert.equal(await page.evaluate(()=>shifted),false);
  await page.click('#shut');
  await page.click('#reset');
  assert.equal(await page.evaluate(()=>p.channels[1].shape),9);
  assert.deepEqual(errors,[]);
  console.log('Both layers · all ten banks · scan times · loop · morph target · reset · mobile fit');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
