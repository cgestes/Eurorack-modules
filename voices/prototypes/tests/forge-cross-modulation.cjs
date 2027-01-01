// Exercise the shipped Forge engine, the full 6 × 6 bank and the second WAVE page.
const assert=require('node:assert/strict');
const {join}=require('node:path');
const {readFileSync}=require('node:fs');
const {pathToFileURL}=require('node:url');
const {chromium}=require(process.env.PLAYWRIGHT||'playwright-core');
const path=join(__dirname,'../forge.html'),html=readFileSync(path,'utf8');
const core=html.split('<script id="core">')[1].split('</script>')[0];
const programs='const recipes=['+html.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {engine,backing,recipes,listeningPatch,operators,modTypes}=Function(core+programs+
 ';return {engine,backing,recipes,listeningPatch,operators,modTypes}')();
const pairs=new Set(),routes=new Set(),scores=new Map();
function render(p,n=36000){
 if(!scores.has(p.scene))scores.set(p.scene,backing(p.scene));
 const taps=Array.from({length:6},()=>new Float32Array(n));
 engine(p,scores.get(p.scene)).step(new Float32Array(n),taps);
 for(const a of taps)assert(a.every(Number.isFinite));
 return taps;
}
function mute(p,id){p.knobs[id]=0;for(const r of p.motion.routes)if(r.dest===id)r.src=0}
function delta(a,b){return Math.sqrt(a.reduce((s,x,i)=>s+(x-b[i])**2,0)/a.length)}
let minimum=Infinity;
assert.deepEqual(modTypes,['PM','SCAN','PD','TZFM','AM','FOLD']);
for(let i=0;i<180;i++)assert.deepEqual(listeningPatch(i).operators,operators());
for(let i=180;i<216;i++){
 const p=listeningPatch(i),name=recipes[i][0],{one,two}=p.operators;
 assert(name.startsWith(modTypes[one]+' / '+modTypes[two]));
 pairs.add(one+','+two);routes.add(p.wiring.mod);
 const original=render(p);
 for(const id of [3,26]){
  const other=structuredClone(p);
  mute(other,id);
  const reduced=render(other),change=delta(original[4],reduced[4]);
  assert(change>.001,name+' · knob '+id+' · RMS change '+change);
  minimum=Math.min(minimum,change);
  assert.deepEqual(original[5],reduced[5],name+' · Sub');
 }
 mute(p,3);mute(p,26);
 const dry=render(p,4096);
 p.operators=operators();
 assert.deepEqual(dry,render(p,4096),name+' · zero depth');
}
assert.equal(pairs.size,36);assert.equal(routes.size,3);
console.log('36 pairs, 72 independent sends · minimum Upper RMS change',minimum,'· unchanged Sub and zero-depth nulls');
for(const [mod,ext] of [[2,0],[0,1],[1,1]]){
 const p=listeningPatch(215);
 p.wiring.mod=mod;p.inlets.pm=ext;
 const idle=render(p);
 Object.assign(p.operators,{slow:1,bank:4,shape:87});
 assert.deepEqual(idle,render(p),'Idle C must stay silent');
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:940},hasTouch:true}),errors=[];
  page.setDefaultTimeout(7500);
  page.on('pageerror',err=>errors.push(String(err)));
  const click=id=>page.click('#'+id),state=()=>page.evaluate(()=>P.operators);
  await page.goto(pathToFileURL(path).href+'#foundry-line');
  assert.deepEqual(await state(),listeningPatch(215).operators);
  await click('play');
  await page.waitForFunction(()=>running&&info.total>2048);
  await page.evaluate(()=>window.firstNode=playing.node);
  assert.equal(await page.getAttribute('#enc0','aria-label'),'MOD 1 type');
  await click('enc0');await page.locator('#enc1').press('Home');await click('enc1');
  await click('pageWAVE');
  assert.deepEqual(await page.locator('[data-part=encoder]').evaluateAll(nodes=>nodes.map(el=>el.getAttribute('aria-label'))),['BANK A','BANK B','BANK C','Shape C']);
  await click('enc2');await page.click('#bankKeys button:nth-child(3)');
  await page.fill('#scanPosition','38');assert.equal(await page.locator('#pdPosition').count(),0);
  assert.equal((await state()).shape,38);assert.equal((await state()).bank,2);
  await click('close');
  await page.locator('#enc2').press('Home');await page.locator('#enc3').press('End');
  await click('enc3');
  assert.deepEqual(await state(),{one:0,two:1,bank:0,shape:100,slow:1});
  await click('shiftKey');await click('enc2');assert.equal((await state()).slow,0);
  await click('shiftKey');await click('toEditor');
  await page.selectOption('#op-one','3');await page.selectOption('#op-two','5');
  assert.deepEqual(await page.locator('#operatorBar .bankField button').evaluateAll(nodes=>nodes.map(b=>b.id)),['knob43','knob44','op-bank']);
  await click('op-bank');await page.click('#bankKeys button:nth-child(5)');await click('close');
  await page.selectOption('#op-slow','1');
  await page.fill('#op-shape','38');
  const saved={one:3,two:5,bank:4,shape:38,slow:1};
  assert.deepEqual(await state(),saved);
  assert(await page.evaluate(()=>running&&playing.node===firstNode));
  await click('play');
  await click('store');await page.locator('#slots button').first().click();
  await page.selectOption('#modPreset','0');
  assert.deepEqual(await state(),saved);
  await click('toRack');await click('initEncoders');
  assert.deepEqual(await state(),operators());
  await page.evaluate(()=>{
   const slots=JSON.parse(localStorage.getItem(memoryKey));
   slots[1]=structuredClone(slots[0]);delete slots[1].sound.operators;
   localStorage.setItem(memoryKey,JSON.stringify(slots));
  });
  await page.reload();await click('toEditor');
  await page.locator('#slots button').first().click();assert.deepEqual(await state(),saved);
  await page.locator('#slots button').nth(1).click();assert.deepEqual(await state(),operators());
  assert.deepEqual(errors,[]);
  console.log('XMOD encoders, Shift, live editor, independent modulation recall, Init, A–D and legacy slots passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
