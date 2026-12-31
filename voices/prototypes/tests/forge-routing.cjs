// Exercise the six switches in the shipped engine and the offline browser.
const assert=require('node:assert/strict');
const {join}=require('node:path');
const {readFileSync}=require('node:fs');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
const path=join(__dirname,'../forge.html'),html=readFileSync(path,'utf8');
const core=html.split('<script id="core">')[1].split('</script>')[0];
const recipes='const recipes=['+html.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {engine,applyRecipe,patch,backing,scenes,wav,printLoop}=Function(core+recipes+
 ';return {engine,applyRecipe,patch,backing,scenes,wav,printLoop}')();
const defaults=patch().wiring;
const hit=new Float32Array(32000);hit[0]=1;
const bank=backing(0,scenes[0],hit);
const configs=Array.from({length:729},(_,i)=>({mod:i%3,ring:Math.floor(i/3)%3,drive:Math.floor(i/9)%3,noise:Math.floor(i/27)%3,ab:Math.floor(i/81)%3,tone:Math.floor(i/243)}));
function render(wiring={},values={},options={}){
 const p=applyRecipe(patch(),12);
 p.hold=true;p.cv.fill(0);Object.assign(p,options);
 Object.assign(p.knobs,values);Object.assign(p.wiring,wiring);
 const taps=Array.from({length:6},()=>new Float32Array(12000));
 const out=new Float32Array(12000);
 engine(p,bank).step(out,taps);
 for(const a of [out,...taps])assert(a.every(Number.isFinite));
 return taps;
}
const equal=(a,b)=>a.every((v,i)=>v===b[i]);
const silent=x=>x.every(v=>v===0);
function checkSends(){
 const p=applyRecipe(patch(),12),e=engine(p,bank);
 const change=changes=>{
  Object.assign(p.wiring,changes);e.update(p);
  e.step(new Float32Array(120));
  return e.info().routing;
 };
 // At 48 kHz, the halfway point of one switch is the start of the next.
 const half=change({mod:1});
 assert(half.moving&&Math.abs(half.sends[0]-.5)<1e-10);
 const overlap=change({ring:2});
 assert(overlap.sends[0]===1&&Math.abs(overlap.sends[3]-.5)<1e-10);
 const back=change({mod:2});
 assert(back.sends[3]===1&&Math.abs(back.sends[1]-.5)<1e-10);
 const reverse=change({mod:1});
 assert(Math.abs(reverse.sends[1]-.25)<1e-10);
 const end=change({});
 assert(!end.moving);
 assert.deepEqual([...end.sends],[1,0,0,1,0,0,0,0,0,0,0,0]);
 assert(Math.abs(half.sends[0]-.5)<1e-10); // Previous snapshots remain unchanged.

 for(const i of [17,18]){
  const sound=applyRecipe(patch(),i),metered=engine(sound,bank);
  const x=new Float32Array(16000),y=new Float32Array(x.length);
  metered.step(x.subarray(0,8000));
  const {routing,meters}=metered.info();
  assert(!routing.moving&&routing.peaks.every((v,n)=>Number.isFinite(v)&&(n===4&&i===18?v===0:v>0)));
  assert.equal(routing.peaks[3],meters[3]);
  assert(silent(metered.info().routing.peaks));
  metered.step(x.subarray(8000));engine(sound,bank).step(y);
  assert(equal(x,y),'metering changed the sound');
  sound.cv.fill(0);sound.knobs[22]=sound.knobs[26]=sound.knobs[27]=0;
  sound.muted[2]=sound.muted[3]=sound.muted[4]=true;
  const bypass=engine(sound,bank);bypass.step(y);
  assert(silent(bypass.info().routing.peaks)&&!silent(y));
 }
 console.log('Independent 5 ms ramps, reversals, route measurements, bypasses and unchanged audio passed');
}
function dsp(){
 const variants=[],sub=render()[5];
 for(const [i,w] of configs.entries()){
  const t=render(w);
  assert(equal(t[5],sub),'sub changed');
  assert(!silent(t[4]));
  // Mid and Post coincide only when the tone stage is bypassed.
  if(w.tone===1&&w.drive===2)assert(equal(t[4],variants[i-9]));
  else assert(!variants.some(u=>equal(u,t[4])),'repeated Upper '+i);
  variants.push(t[4]);
 }
 // Solo the oscillator paths. Independent C → A survives Mute B.
 const plain=render({},{26:0}),b={4:100,38:0,27:0},a={4:0,38:100,27:0,3:0};
 for(const mod of [0,1,2])assert(equal(plain[0],render({mod},{26:0})[0]));
 assert(equal(render({mod:1},b)[0],render({mod:1},{...b,26:0})[0]));
 assert(!equal(render({mod:2},b)[0],render({mod:1},b)[0]));
 assert(equal(render({mod:2},b)[0],render({mod:2},{...b,25:700})[0]));
 const muted={muted:[true,false,false,false,false,false]};
 assert(!equal(render({mod:1},a,muted)[0],render({mod:0},a,muted)[0]));

 // Isolate each delay return. Series adds the two flight times even at R1 level zero.
 const feed={10:0,11:0,12:0,13:0,15:100,22:0,32:1200,33:0,34:100,37:100,40:0};
 const echo=(ring,k)=>render({ring},{...feed,...k},{external:4})[2];
 const onset=v=>v.findIndex(x=>Math.abs(x)>1e-8),first={40:100,34:0};
 const t1=onset(echo(0,first)),t2=onset(echo(0)),both=onset(echo(1));
 assert(t1>t2&&t2>0&&Math.abs(both-t1-t2)<=1);
 assert(equal(echo(0,first),echo(1,first)));
 assert(equal(echo(0),echo(2)));
 // Changing R2 tuning changes an isolated R1 only with cross feedback.
 for(const ring of [0,1,2]){
  const regen={...first,13:88};
  assert.equal(equal(echo(ring,regen),echo(ring,{...regen,32:-500})),ring!==2);
 }
 const wet=render({noise:2},{...feed,22:90}),mix=render({noise:0},{...feed,22:90});
 assert(silent(wet[1])&&!silent(wet[2])&&!silent(mix[1]));
 assert(silent(render({noise:2},{...feed,15:0,22:90})[2]));
 assert(silent(render({noise:1},{...feed,22:90})[1]));
 assert(!equal(render({noise:1})[0],render({noise:0})[0]));
 const [pre,mid,post]=[0,1,2].map(drive=>render({drive}));
 assert(equal(pre[1],post[1])&&!equal(pre[2],post[2]));
 assert(equal(mid[2],post[2])&&!equal(mid[3],post[3]));
 for(const drive of [0,1])assert(equal(render({drive},{20:0})[4],render({drive:2},{20:0})[4]));

 // Repatch rapidly under full feedback without restarting the player.
 const p=applyRecipe(patch(),12),block=new Float32Array(128);
 Object.assign(p.knobs,{13:100,15:100,22:100,26:100,28:100,33:-100,34:100,40:100});
 const live=engine(p,bank);
 for(const wiring of configs){
  live.update({...p,wiring});live.step(block);
  assert(block.every(x=>Number.isFinite(x)&&Math.abs(x)<.876));
 }
 assert.equal(live.info().total,configs.length*128);
 console.log('729 routings including 648 distinct Upper signals, invariant Sub, phase routes, delay impulses, noise isolation, Drive placement and rapid switching passed');
}
function sockets(){
 function listen(m,knobs={},inlets={},options={}){
  const p=patch();p.monitor=m;p.hold=true;
  Object.assign(p.knobs,knobs);Object.assign(p.inlets,inlets);Object.assign(p,options);
  const x=new Float32Array(15000);engine(p,bank).step(x);
  assert(x.every(Number.isFinite));return x;
 }
 for(const m of [8,9,11]){
  const tap=listen(m);
  assert(!silent(tap)&&equal(tap,listen(m,{4:0,38:0,27:0,10:0})));
 }
 assert(!equal(listen(8),listen(8,{},{sync:3})));
 assert(!equal(listen(9),listen(9,{},{pitch:7})));
 assert(equal(listen(8),listen(8,{},{pitch:7})));
 assert(!equal(listen(9,{26:50}),listen(9,{26:50},{pm:3})));
 assert(equal(listen(9,{26:50},{pm:3}),listen(9,{26:50,25:600},{pm:3})));
 const send=listen(10,{10:0,15:0},{res:1},{external:4});
 assert(!silent(send)&&equal(send,listen(10,{15:100},{res:1},{external:4})));
 assert(silent(listen(10,{10:0,15:0})));
 assert(equal(listen(6,{15:0}),listen(6,{15:0},{res:3})));
 assert(equal(listen(11,{47:100}),listen(11,{47:0})));
 const w={wiring:{...defaults,ab:2}};
 assert(!equal(listen(11,{47:100},{},w),listen(11,{47:0},{},w)));
 const tone={wiring:{...defaults,tone:2}};
 assert(!equal(listen(6,{18:24},{},tone),listen(6,{18:-24},{},tone)));
 for(const [j,id] of [38,4,27,21].entries()){
  const p=patch(),levels={38:0,4:0,27:0,21:0,[id]:90};
  p.motion.vca=[0,0,0,0];p.motion.vca[j]=2;
  const split=listen(id===21?7:2,levels,{},{motion:p.motion});
  assert(!silent(split)&&!equal(split,listen(id===21?7:2,levels)));
  assert(equal(listen(8,levels),listen(8,levels,{},{motion:p.motion})));
 }
 console.log('Independent VCA assignments, operator, filter, pitch, sync, external PM, raw and return sockets passed');
}
checkSends();sockets();dsp();
async function screenTest(page,url){
 const visit=async hash=>{
  await page.goto(url+hash);
  await page.waitForFunction(()=>info.routing?.peaks.slice(0,4).every(v=>v>0)&&traceData);
  assert.equal(await page.getAttribute('#view','aria-label'),'View · Routes');
  assert.equal(await page.getAttribute('#pagePATH','aria-pressed'),'true');
  assert(await page.isChecked('#follow'));
 };
 await visit('#panel');
 assert.match(await page.getAttribute('#lcd','aria-label'),/^Routes · PATH · 018 Industrial · Arc weld.*Cross feedback/);
 if(process.argv.includes('--write')){
  await page.screenshot({path:join(__dirname,'../media/forge-panel-routes.png'),clip:{x:0,y:0,width:1440,height:888}});
 }
 await page.tap('#glass');
 const dialog=page.locator('#scopeDialog');
 assert.equal(await dialog.locator('#routeBar button').count(),18);
 await page.click('#scopePlay');
 await page.waitForFunction(()=>running&&workletReady&&info.total>15000&&info.routing.peaks[0]>0);
 await page.evaluate(()=>window.screenPlayer=playing.node);
 for(const [width,height] of [[1280,720],[844,390],[320,844],[375,844]]){
  await page.setViewportSize({width,height});
  assert(await dialog.evaluate(el=>el.scrollWidth===el.clientWidth&&el.scrollHeight===el.clientHeight),width+'px');
 }
 for(const key of Object.keys(defaults))await page.locator('#route-'+key+' button').nth(1).tap();
 await page.waitForFunction(()=>!info.routing.moving&&String(info.routing.sends)==='1,0,1,0,0,1,1,0,1,0,1,0');
 assert.match(await page.getAttribute('#scopeLarge','aria-label'),/ring Series.*drive Before Tone.*noise A phase/);
 const pathKey=dialog.locator('[data-key=pagePATH]'),before=await pathKey.boundingBox();
 await page.tap('#scopeView');
 assert.equal(await dialog.locator('#routeBar button:visible').count(),18);
 assert.deepEqual(await pathKey.boundingBox(),before,'Keep the page keys fixed when the view changes');
 await page.tap('#scopeClose');
 await dialog.locator('#routeBar').waitFor({state:'detached'});
 await page.tap('#toGraph');
 assert.equal(await page.locator('#routeBar button:visible').count(),18);
 assert(await page.evaluate(()=>playing.node===screenPlayer));
 await page.tap('#play');await page.tap('#toRack');
 await page.selectOption('#recipe','12');
 assert.deepEqual(await page.evaluate(()=>P.wiring),defaults);
 await page.selectOption('#recipe','18');
 assert(await page.evaluate(()=>['mod','ring','noise','drive'].every(id=>P.wiring[id]===1)&&!P.wiring.ab&&!P.wiring.tone&&P.scene===3));
 await page.goto('about:blank');await visit('#cascade');
 assert(await page.evaluate(()=>activeRecipe===18&&P.scene===0&&['mod','ring','noise','drive'].every(id=>P.wiring[id]===1)&&!P.wiring.ab&&!P.wiring.tone));
 await page.tap('#scopeZoom');await page.tap('#scopeClose');
 await page.waitForFunction(()=>$('module').contains($('routeBar'))&&$('routeBar').hidden);
 await page.goto('about:blank');
 await page.setViewportSize({width:1440,height:1010});
 console.log('Panel links, factory wiring, worklet sends, enlarged controls and four screen sizes passed');
}
async function browserTest(){
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({offline:true,viewport:{width:1440,height:1010},hasTouch:true,acceptDownloads:true});
  page.setDefaultTimeout(7500);
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const click=id=>page.click('#'+id),state=()=>page.evaluate(()=>P.wiring);
  const url=pathToFileURL(path).href;
  await screenTest(page,url);
  await page.goto(url+'#routing');
  await page.waitForFunction(()=>info.outputs?.length===2048);
  const demo={...defaults,mod:2,ring:2,drive:0,noise:2};
  assert.deepEqual(await state(),demo);
  await click('flow-r2');
  if(process.argv.includes('--write')){
   await page.mouse.move(0,0);
   const box=await page.locator('#rackStudy').boundingBox();
   await page.screenshot({path:join(__dirname,'../media/forge-routing.png'),clip:{x:0,y:0,width:1440,height:Math.ceil(box.y+box.height)+12}});
  }
  await click('revert');assert.deepEqual(await state(),defaults);
  await click('toRack');
  assert(await page.isDisabled('#align'));
  await click('play');await page.waitForFunction(()=>running&&workletReady&&info.total>15000);
  const start=await page.evaluate(()=>{window.firstPlayer=playing.node;return info.total});
  for(const id of Object.keys(defaults)){
   const key=page.locator('#switch-'+id);
   await key.locator('[data-stop="1"]').tap();
   assert.equal((await state())[id],1);
   await key.press(defaults[id]===0?'ArrowUp':'ArrowDown');
   assert.equal((await state())[id],defaults[id]);
   const {x,y,h}=await key.evaluate(el=>{
    const m=el.getScreenCTM();return {x:m.e,y:m.f,h:3.78*m.d};
   });
   await page.mouse.move(x,y+(defaults[id]-1)*h);await page.mouse.down();
   await page.mouse.move(x,y+h,{steps:4});await page.mouse.up();
   assert.equal((await state())[id],2);
   await key.press('End');
   assert.equal((await state())[id],0);
   assert.match(await page.getAttribute('#lcd','aria-label'),new RegExp(id+' ','i'));
  }
  await click('toGraph');
  const results=await page.evaluate(all=>{
   const pane=$('flowSvg'),edge=(name,type)=>!!pane.querySelector('[data-edge="'+name+'"]'+(type?'.'+type:''));
   const check=(v,name)=>{if(!v)throw Error(name+' '+JSON.stringify(P.wiring))};
   for(const c of all){
    for(const [id,n] of Object.entries(c)){
     const buttons=$('route-'+id).children;
     if(P.wiring[id]!==n)buttons[n].click();
     check(P.wiring[id]===n&&buttons[n].getAttribute('aria-pressed')==='true','selector '+id);
     check(+$('switch-'+id).dataset.stopIndex===n,'switch '+id);
     check(Math.abs($('switch-'+id).querySelector('.tip').transform.baseVal.getItem(0).matrix.f-(n-1)*3.78)<.001,'lever '+id);
    }
    const split=c.drive===0?'drive':'excite';
    check(edge(['c-b','c-a','a-b-pm'][c.mod])&&edge('pm-a'),'phase');
    check(edge(split+'-r1')&&edge(split+'-wet')&&edge(split+'-r2')===(c.ring!==1),'delay sends');
    check(edge('r1-r1')===(c.ring!==2)&&edge('r2-r2')===(c.ring!==2),'local regen');
    check(edge('r1-r2','audio')===(c.ring===1),'series');
    check(edge('r1-r2','feedback')===(c.ring===2)&&edge('r2-r1')===(c.ring===2),'cross');
    check(edge(['excite-drive','wet-drive','eq-drive'][c.drive])&&edge('filters-upper'),'Drive');
    check(edge(['noise-excite','noise-a','noise-r1'][c.noise])&&edge('noise-r2')===(c.noise===2&&c.ring!==1),'noise');
    check(!/NaN|undefined/.test(pane.textContent),'readout');
   }
   return all.length;
  },configs);
  assert.equal(results,729);
  assert(await page.evaluate(t=>running&&playing.node===firstPlayer&&info.total>t,start));
  await click('play');
  await click('toEditor');
  await page.locator('#route-drive button').first().click();
  demo.ab=demo.tone=2;
  assert.deepEqual(await state(),demo);
  assert.equal(await page.textContent('#label26'),'A → B');
  await click('store');await page.locator('#slots button').first().click();
  await click('revert');assert.deepEqual(await state(),defaults);
  await click('compare');await page.selectOption('#reference','slot0');
  const differences=page.locator('#differences button:enabled');
  assert.equal(await differences.count(),6);
  for(let i=0;i<6;i++)await differences.first().click();
  assert.deepEqual(await state(),demo);
  await click('compare');await page.selectOption('#modPreset','0');
  assert.deepEqual(await state(),demo);
  // A 45-control sound saved before the switches existed.
  await page.evaluate(()=>{
   const slots=JSON.parse(localStorage.getItem(memoryKey));
   slots[1]=structuredClone(slots[0]);delete slots[1].sound.wiring;
   for(const key of ['knobs','cv','depth'])slots[1].sound[key].length=45;
   localStorage.setItem(memoryKey,JSON.stringify(slots));
  });
  await page.reload();await click('toEditor');
  await page.locator('#slots button').nth(1).click();assert.deepEqual(await state(),defaults);
  await page.locator('#slots button').first().click();assert.deepEqual(await state(),demo);
  const settings=await page.evaluate(()=>P);
  const download=page.waitForEvent('download');await click('save');
  const file=await download;
  assert(readFileSync(await file.path()).equals(Buffer.from(wav(printLoop(settings,backing(settings.scene))))));
  await file.delete();
  await page.setViewportSize({width:375,height:844});await page.tap('#toRack');
  await page.tap('#goScreen');await page.tap('#switch-mod [data-stop="0"]');
  assert.equal((await state()).mod,0);
  await page.tap('#toGraph');await page.locator('#route-noise button').nth(1).tap();
  assert.equal((await state()).noise,1);
  assert.deepEqual(errors,[]);
  console.log('729 graph layouts, live player, panel keys, editor, Compare, independent recall, migration, WAV and touch passed');
 }finally{await browser.close()}
}
browserTest().catch(err=>{console.error(err);process.exitCode=1});
