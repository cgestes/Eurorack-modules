// Run build.mjs first. --write also captures the inputs for fit.py.
const { chromium }=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const out=path.resolve(__dirname,'../../../../../tmp/pdfs/core-widths');
const url=pathToFileURL(path.resolve(__dirname,'../../../../prototypes/bambam-widths.html')).href;
const write=process.argv.includes('--write');
const axes=parts=>parts.filter(c=>c.type!=='display').map(c=>[c.type,c.key,c.action,c.slot,c.i,c.j,c.label]);

function geometry(q,ref){
 const {hp,width:w,controls,housing:display}=q;
 assert.deepEqual(axes(controls),axes(ref.controls),'Check control order on '+hp);
 for(const [type,n] of Object.entries({pot:22,encoder:5,key:15,jack:16,display:1})){
  assert.equal(controls.filter(c=>c.type===type).length,n);
 }
 const pots=controls.filter(c=>c.type==='pot');
 const capGaps=(type)=>{
   const a=controls.filter(c=>c.type===type);
   return Math.min(...a.flatMap((c,i)=>a.slice(i+1).map(d=>Math.hypot(c.x-d.x,c.y-d.y)-(c.d+d.d)/2))).toFixed(2);
 };
 const gaps={pot:capGaps('pot'),encoder:capGaps('encoder'),jack:capGaps('jack')};
 assert.equal(pots.filter(c=>c.dial==='macro').length,4);
 const mainCap={36:10,40:12,42:11,48:11,54:12}[hp];
 for(const c of pots.filter(c=>!c.dial))assert.equal(c.d,mainCap,hp+' HP '+c.label);
 if(q.config.flow==='columns')assert(+gaps.pot>=6.85,'Check C Pre-fold clearance to Decay and M1');
 console.log(hp,'HP',w.toFixed(2),'mm. Minimum edge gaps',gaps);
 if(!display)return gaps;
 const face=controls.filter(c=>c.type!=='display');
 // Front envelopes including 10 mm plug bodies, nuts and cap rims.
 for(const a of face){
  for(const b of face)if(a!==b)assert(Math.hypot(a.x-b.x,a.y-b.y)>(a.d+b.d)/2,hp+' '+a.label+' / '+b.label);
  for(const x of [7.5,7.5+(hp-3)*5.08])for(const y of [3,125.5])assert(Math.hypot(x-a.x,y-a.y)>3+a.d/2);
 }
 // Centred 110 mm window. Rotated Alpha singles, PJ301M12 bounds from
 // hardware/Panel.pretty. Reserve provisional 14 x 15 mm push encoders
 // and 7 x 7 mm switch bodies (9 x 9 for Hit). Include 0.2 mm around TFT.
 const bounds=face.map(c=>{
   let dims;
   if(c.type==='jack'){
     dims=hp===36?[6.25,4.75,7.8,4.75]:[4.75,7.8,4.75,6.25];
   }else if(c.type==='pot'){
     dims=c.dial==='macro'?[7.15,8.65,7.15,5.1]:[7.15,5.1,7.15,8.65];
   }else if(c.type==='encoder')dims=[7,7.5,7,7.5];
   else dims=new Array(4).fill(c.action==='hit'?4.5:3.5);
   const [l,t,r,b]=dims;
   return {name:(c.key||c.label)+' @ '+[c.x,c.y],l:c.x-l,t:c.y-t,r:c.x+r,b:c.y+b};
 });
 bounds.push({name:'display',l:display.x-.2,t:display.y-.2,r:display.x+display.w+.2,b:display.y+display.h+.2});
 for(const a of bounds){
   if(a.l<=0||a.t<9.25||a.r>=w||a.b>119.25)assert.fail('outside '+hp+' HP '+a.name);
   for(const b of bounds)if(a.name<b.name&&a.l<b.r&&a.r>b.l&&a.t<b.b&&a.b>b.t)assert.fail('overlap '+hp+' HP '+a.name+' and '+b.name);
 }
 return gaps;
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
 const errors=[];
 try{
  const page=await browser.newPage({offline:true,viewport:{width:1420,height:950}});
  page.setDefaultTimeout(5000);
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
  await page.goto(url);
  await page.waitForSelector('#device .trace');
  const models=await page.evaluate(()=>coreStudies.map(layout));
  const measure=q=>({hp:q.hp,w:q.width,...q.config,gaps:geometry(q,models[3]),
    macro:q.controls.find(c=>c.dial==='macro').d});
  const stats=models.map(measure);
  const variants=(await page.evaluate(()=>arrangements.map(a=>layout(at42(a))))).map(measure);
  assert.deepEqual(variants.map(v=>v.macro),[15,13,15]);
  const plate=n=>page.locator('article[data-size="'+n+'"]');
  const ctl=(hp,name)=>plate(hp).locator('.control[aria-label="'+name+'"]');
  const byType=(hp,type)=>plate(hp).locator('svg:not(.fracas) [data-type="'+type+'"]');
  const select=hp=>page.click('#sizes [data-hp="'+hp+'"]');
  const drag=async(el,amount)=>{
    await el.scrollIntoViewIfNeeded();
    const box=await el.boundingBox(),x=box.x+box.width/2,y=box.y+box.height/2;
    await page.mouse.move(x,y);await page.mouse.down();
    await page.mouse.move(x,y+amount,{steps:4});
    await page.mouse.up();
  };
  const heights=await page.locator('#device .face').evaluateAll(ns=>ns.map(n=>n.getBoundingClientRect().height));
  assert.equal(heights.length,3);
  assert(Math.max(...heights)-Math.min(...heights)<.1);
  const textClashes=()=>page.evaluate(()=>{
    const overlap=[];
    for(const panel of document.querySelectorAll('#device article')){
      const words=[...panel.querySelectorAll('svg text')].filter(e=>!e.closest('.screen'));
      for(const [i,t] of words.entries())for(const other of words.slice(i+1)){
        const a=t.getBoundingClientRect(),b=other.getBoundingClientRect();
        if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>.4&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>.4)
          overlap.push([panel.dataset.size,t.textContent,other.textContent]);
      }
    }
    return overlap;
  });
  assert.deepEqual(await textClashes(),[]);
  for(const hp of [48,42,36]){
    assert.equal(await byType(hp,'pot').count(),22);
    assert.equal(await byType(hp,'jack').count(),16);
    assert.equal(await plate(hp).locator('.encoderRow [data-value]').count(),5);
  }
  await page.click('#repeat');
  await page.waitForFunction(()=>running&&player.current&&audioCtx.state==='running');
  await ctl(36,'Edit A').click();
  assert.equal(await page.evaluate(()=>edit),0);
  for(const hp of [42,36,48,42])await ctl(hp,'View').click();
  assert.equal(await page.evaluate(()=>view),0);
  const punchDecay=()=>page.evaluate(()=>get('a3'));
  const prev=await punchDecay();
  await drag(byType(42,'pot').nth(1),-26);
  assert.notEqual(await punchDecay(),prev);
  const pointers=await page.locator('#device article .control[aria-label="Punch · decay"] .pointer').evaluateAll(ns=>ns.map(n=>n.getAttribute('transform')));
  assert.equal(pointers.length,3);
  assert.equal(new Set(pointers).size,1);
  await byType(48,'encoder').first().click();
  await page.fill('#hz','64.2');
  await page.click('#numeric button[type="submit"]');
  assert.equal(await page.evaluate(()=>get('a0')),64.2);
  await byType(36,'encoder').nth(4).press('Shift+Enter');
  await byType(42,'encoder').nth(3).press('Enter');
  assert.equal(await page.evaluate(()=>slots[8]),'c2');
  const before=await page.evaluate(()=>shafts[3]);
  await drag(byType(36,'pot').last(),before>.5?22:-22);
  assert.notEqual(await page.evaluate(()=>shafts[3]),before);
  await page.click('#plugs');
  await page.click('#zoom');
  assert(await page.evaluate(()=>document.querySelector('.well').scrollWidth>document.querySelector('.well').clientWidth));
  await page.click('#zoom');
  const current=await page.evaluate(()=>JSON.stringify([p,slots,shafts]));
  for(const hp of [48,42,36,40,54]){
    await select(hp);
    for(const fx of [18,22,24,28]){
      await page.selectOption('#partner',String(fx));
      assert.equal(await plate(hp).locator('.fracas .control').count(),39);
      assert((await plate(hp).locator('.total').textContent()).includes('= '+(hp+fx)+' HP'));
      assert.equal(await page.evaluate(()=>JSON.stringify([p,slots,shafts])),current);
      assert(await page.evaluate(()=>running));
    }
  }
  await page.click('#plugs');
  await select(42);await page.selectOption('#partner','22');
  const pair=plate(42).locator('.fracas');
  const angles=()=>pair.locator('.pointer').evaluateAll(ns=>ns.map(n=>n.getAttribute('transform')));
  const start=await angles();
  assert.equal(start.length,20);
  for(let i=0;i<3;i++)await pair.locator('[data-type="switch"]').nth(i).click();
  assert.deepEqual(await angles(),start);
  assert(await page.evaluate(()=>p.fonderie&&p.splitGrind));
  const sag=await page.evaluate(()=>get(sagKeys[0]));
  await pair.locator('[aria-label="SAG"]').press('ArrowUp');
  assert.notEqual(await page.evaluate(()=>get(sagKeys[0])),sag);
  const send=await page.evaluate(()=>routes(0)[1]);
  await pair.locator('[data-type="key"]').first().click();
  assert.notEqual(await page.evaluate(()=>routes(0)[1]),send);
  await page.click('#link');assert(!await page.evaluate(()=>linked));
  await page.click('#link');
  const orient=flow=>page.click('#orientations [data-layout="'+flow+'"]');
  const face=flow=>page.locator('article[data-orientation="'+flow+'"]');
  const snapshot=()=>page.evaluate(()=>JSON.stringify([p,slots,shafts,view,bank,edit]));
  const original=await snapshot();
  for(const mode of ['columns','rows','blocks','compare']){
    await orient(mode);
    assert.equal(await snapshot(),original);
    assert(await page.evaluate(()=>running));
    assert.equal(await page.locator('#device .fracas').count(),mode==='compare'?3:1);
  }
  for(const fx of [18,24,28,22]){
    await page.selectOption('#partner',String(fx));
    assert.equal(await page.locator('#device .fracas .control').count(),3*39);
    assert.deepEqual(await textClashes(),[]);
    assert.equal(await snapshot(),original);
  }
  const bGrind='[aria-label="Grind · B Send"]';
  await face('columns').locator(bGrind).press('ArrowDown');
  assert.notEqual(await snapshot(),original);
  const values=await page.locator('#device '+bGrind).evaluateAll(ns=>ns.map(n=>n.getAttribute('aria-valuenow')));
  assert.equal(values.length,3);
  assert.equal(new Set(values).size,1);
  const route=await page.evaluate(()=>routes(1)[2]);
  await face('blocks').locator('[aria-label="B Grind"]').click();
  assert.notEqual(await page.evaluate(()=>routes(1)[2]),route);
  const old=await punchDecay();
  await drag(face('blocks').locator('[aria-label="Punch · decay"]'),-20);
  assert.notEqual(await punchDecay(),old);
  await page.click('#repeat');
  assert(!await page.evaluate(()=>running));
  await page.setViewportSize({width:390,height:844});
  for(const hp of [0,36,42,48,40,54]){
    await select(hp);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'mobile '+hp);
  }
  for(const mode of ['rows','columns','blocks','compare']){
    await orient(mode);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'mobile '+mode);
  }
  await page.reload();
  await page.waitForSelector('#device .trace');
  async function checkPrint(drawings){
    await page.emulateMedia({media:'print'});
    await page.evaluate(()=>printSheets());
    const sheets=await page.locator('#sheet .face').evaluateAll(ns=>ns.map(n=>{
      const b=n.getBoundingClientRect();return [b.width,b.height].map(v=>v*25.4/96)
    }));
    assert.equal(sheets.length,drawings.length);
    sheets.forEach(([w,h],i)=>assert(Math.abs(w-drawings[i].w)<.02&&Math.abs(h-128.5)<.02));
    await page.emulateMedia({media:'screen'});
    if(!write)return;
    await page.setViewportSize({width:3000,height:1690});
    const style=await page.addStyleTag({content:'main{display:none!important}#sheet{display:block}.proof{margin:0}.proof>div{width:auto!important}.proof svg.face{height:1285px;width:auto;overflow:hidden}'});
    for(const [i,m] of drawings.entries()){
      if(m.flow==='rows')continue; // Already covered by the 42 HP width sheet.
      await page.locator('#sheet svg.face').nth(i).screenshot({path:path.join(out,(m.flow||m.hp)+'.png')});
    }
    await style.evaluate(e=>e.remove());
  }
  if(write){
    fs.mkdirSync(out,{recursive:true});
    await page.setViewportSize({width:1520,height:1090});
    await page.mouse.move(0,0);
    await page.locator('#device').screenshot({path:path.join(out,'compare.png')});
  }
  await checkPrint(stats);
  if(write){
    await page.setViewportSize({width:1520,height:1090});
    await select(42);
    await plate(42).screenshot({path:path.join(out,'pair.png')});
  }
  await page.goto(url+'?layout=compare&fx=22');
  await page.waitForSelector('#device .trace');
  const switches=face('rows').locator('[data-type="switch"]');
  for(let i=0;i<2;i++)await switches.nth(i).click();
  assert(await page.evaluate(()=>p.fonderie&&p.splitGrind));
  assert.equal(await page.locator('#device .fracas .outputTag').count(),6);
  assert.equal(await page.locator('#device .identity').count(),6);
  if(write){
    await page.mouse.move(0,0);
    await page.locator('#device').screenshot({path:path.join(out,'layouts.png')});
    await face('blocks').screenshot({path:path.join(out,'pair-blocks.png')});
  }
  await checkPrint(variants);
  if(write)fs.writeFileSync(path.join(out,'measurements.json'),JSON.stringify([...stats,...variants.slice(1)]));
  assert.deepEqual(errors,[]);
  console.log('Offline Chrome passed. 5 widths, 3 voice layouts, 4 Fracas pairings, audio, knobs, assignment, numeric entry, mobile and print.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
