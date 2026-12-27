const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1380,height:840},acceptDownloads:true,hasTouch:true});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  await page.goto(pathToFileURL(join(__dirname,'../chimere.html')).href);
  await page.waitForFunction(()=>pad.width>500);
  if(process.argv.includes('--write'))await page.screenshot({path:join(__dirname,'../media/chimere.png'),fullPage:true});
  const group=(id,i)=>page.locator('#'+id+' button').nth(i).click();
  const bounds=id=>page.locator('#'+id).boundingBox();
  const drag=async(id,a,b)=>{
   const r=await bounds(id);
   const move=([x,y])=>page.mouse.move(r.x+r.width*x,r.y+r.height*y,{steps:5});
   await move(a);await page.mouse.down();await move(b);await page.mouse.up();
  };
  await page.click('#play');
  await page.waitForFunction(()=>workletReady&&info.total>2048&&ac.state==='running');
  await page.evaluate(()=>{
   window.firstNode=playing.node;
   const tap=ac.createAnalyser();
   master.connect(tap);
   window.peak=()=>{
    const x=new Float32Array(tap.fftSize);tap.getFloatTimeDomainData(x);
    return x.reduce((p,v)=>Math.max(p,Math.abs(v)),0);
   };
  });
  const audible=()=>page.waitForFunction(()=>window.peak()>.001);
  await audible();
  for(let i=0;i<4;i++){
   await page.click('#voice'+i);
   await page.waitForFunction(i=>info.gains[i]>.9999,i);
   await audible();
  }
  await page.keyboard.press('1');
  await page.waitForFunction(()=>info.gains[0]>.9999);
  await page.click('#voice3',{modifiers:['Shift']});
  await page.waitForFunction(()=>P.mode==='pair'&&Math.abs(info.gains[3]-.5)<.001);
  assert(await page.evaluate(()=>P.a===0&&P.b===3&&info.gains[1]<.0001&&info.gains[2]<.0001));
  await drag('xy',[.3,.3],[.9,.9]);
  await page.waitForFunction(()=>info.gains[3]>.9);
  for(let a=0;a<4;a++)for(let b=a+1;b<4;b++){
   await page.selectOption('#first',String(a));await page.selectOption('#second',String(b));
   await page.locator('#amount').fill('500');
   await page.waitForFunction(([a,b])=>Math.abs(info.gains[a]-.5)<.003&&Math.abs(info.gains[b]-.5)<.003,[a,b]);
  }
  await group('motion',0);
  await drag('xy',[.05,.07],[.5,.5]);
  await page.waitForFunction(()=>info.gains.every(v=>Math.abs(v-.25)<.01));
  await page.click('#hold');await group('motion',2);await page.selectOption('#period','4');
  const before=await page.evaluate(()=>info.gains.slice());
  await page.waitForFunction(w=>info.gains.some((v,i)=>Math.abs(w[i]-v)>.08),before);
  await drag('xy',[.2,.3],[.7,.4]);
  assert(await page.evaluate(()=>P.mode==='xy'&&P.x>.7&&P.y<.4&&playing.node===window.firstNode));
  await page.click('#jack3');await group('options',2);
  assert(await page.evaluate(()=>P.cv[3]===2));
  await page.click('#xy');assert(await page.evaluate(()=>P.cv[3]===0));
  for(let i=0;i<13;i++){
   const k=await page.evaluate(i=>P.knobs[i],i);
   await drag('knob'+i,[.5,.5],[.5,.2]);
   assert(await page.evaluate(([i,k])=>P.knobs[i]>k,[i,k]),'knob '+i);
  }
  await page.dblclick('#knob3');assert.equal(await page.evaluate(()=>P.knobs[3]),48);
  for(let i=0;i<9;i++){
   await page.click('#jack'+i);await group('options',1);
   assert.equal(await page.evaluate(i=>P.cv[i],i),1);
  }
  for(const [i,m] of [[9,2],[10,3],[11,1]]){
   await page.click('#jack'+i);assert.equal(await page.evaluate(()=>P.monitor),m);await audible();
  }
  await page.click('#reset');
  await page.keyboard.press('2');
  await page.click('#store');await group('slots',0);
  await page.keyboard.press('4');await group('slots',0);
  assert(await page.evaluate(()=>P.x===1&&P.y===0&&P.mode==='xy'));
  for(let i=0;i<7;i++){
   await page.selectOption('#scene',String(i));
   await page.waitForFunction(i=>playing.scene===i&&info.pos<.5,i);
   await audible();
  }
  await page.selectOption('#scene','1');await group('motion',2);
  await page.selectOption('#period','4');await page.click('#hold');await group('drums',0);await group('listen',1);
  const promise=page.waitForEvent('download');await page.click('#save');
  const saved=await promise,bytes=readFileSync(await saved.path());
  const ref=readFileSync(join(__dirname,'../media/chimere-orbit.wav'));
  assert.equal(bytes.length,ref.length);assert.equal(bytes.readUInt32LE(24),48000);
  let max=0;
  for(let i=44;i<bytes.length;i+=2)max=Math.max(max,Math.abs(bytes.readInt16LE(i)-ref.readInt16LE(i)));
  console.log('WAV max difference vs Node',max,'LSB');
  assert(max<=2);
  await page.click('#play');await page.waitForFunction(()=>!running&&playing===null&&window.peak()<.0001);
  await page.reload();await group('slots',0);assert(await page.evaluate(()=>P.x===1&&P.y===0));
  for(const width of [320,375,390,430,600,768,856,950,1080,1130,1280,1650]){
   await page.setViewportSize({width,height:855});
   const overflow=await page.evaluate(()=>[document.body,...document.querySelectorAll('#bench, #bench button, header, .actions')].filter(e=>e.scrollWidth-e.clientWidth>2).map(e=>[e.id||e.textContent.slice(0,22),e.scrollWidth-e.clientWidth]));
   assert.deepEqual(overflow,[],String(width)+' px '+JSON.stringify(overflow));
  }
  await page.setViewportSize({width:390,height:860});
  await page.tap('#mobile');await page.waitForFunction(()=>info.total>1024);
  await page.tap('#voice1');await page.waitForFunction(()=>info.gains[1]>.99);
  await page.tap('#xy');await page.waitForFunction(()=>info.gains.every(v=>Math.abs(v-.25)<.02));
  await page.tap('#zoom');assert(await page.evaluate(()=>document.querySelector('.viewport').scrollLeft>0));
  await page.tap('#mobile');
  assert.deepEqual(errors,[]);
  console.log('Chrome passed · worklet signal, uninterrupted morph, pairs, orbit, 13 knobs, 12 jacks, storage, WAV, 7 scenes, touch, 12 widths');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
