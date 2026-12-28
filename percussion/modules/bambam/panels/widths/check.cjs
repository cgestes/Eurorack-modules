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
 const matrix=q.config.flow==='matrix';
 if(!matrix)assert.deepEqual(axes(controls),axes(ref.controls),'Check control order on '+hp);
 const counts=matrix?{pot:27,encoder:5,key:15,jack:17,display:1}:{pot:22,encoder:5,key:15,jack:16,display:1};
 for(const [type,n] of Object.entries(counts)){
  assert.equal(controls.filter(c=>c.type===type).length,n);
 }
 const pots=controls.filter(c=>c.type==='pot');
 const capGaps=(type)=>{
   const a=controls.filter(c=>c.type===type);
   return Math.min(...a.flatMap((c,i)=>a.slice(i+1).map(d=>Math.hypot(c.x-d.x,c.y-d.y)-(c.d+d.d)/2))).toFixed(2);
 };
 const gaps={pot:capGaps('pot'),encoder:capGaps('encoder'),jack:capGaps('jack')};
 assert.equal(pots.filter(c=>c.dial==='macro').length,4);
 const mainCap=matrix?q.config.cap:{36:10,40:12,42:11,48:11,54:12}[hp];
 for(const c of pots.filter(c=>matrix||!c.dial))assert.equal(c.d,mainCap,hp+' HP '+c.label);
 assert.equal(pots.find(c=>c.key==='b2').label,'Attack');
 assert(controls.some(c=>c.type==='jack'&&c.label==='B ATTACK'));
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
     dims=hp===36||c.sideways?[6.25,4.75,7.8,4.75]:[4.75,7.8,4.75,6.25];
   }else if(c.type==='pot'){
     const pinsUp=c.dial==='macro'?!c.pinsDown:c.key.endsWith('levels.0');
     dims=pinsUp?[7.15,8.65,7.15,5.1]:[7.15,5.1,7.15,8.65];
   }else if(c.type==='encoder')dims=[7,7.5,7,7.5];
   else dims=new Array(4).fill(c.action==='hit'?4.5:3.5);
   const [l,t,r,b]=dims;
   return {name:(c.key||c.label)+' @ '+[c.x,c.y],l:c.x-l,t:c.y-t,r:c.x+r,b:c.y+b};
 });
 bounds.push({name:'display',l:display.x-.2,t:display.y-.2,r:display.x+display.w+.2,b:display.y+display.h+.2});
 checkBounds(bounds,w,hp);
 return gaps;
}
function checkBounds(bounds,w,hp){
 for(const a of bounds){
   if(a.l<=0||a.t<9.25||a.r>=w||a.b>119.25)assert.fail('outside '+hp+' HP '+a.name);
   for(const b of bounds)if(a.name<b.name&&a.l<b.r&&a.r>b.l&&a.t<b.b&&a.b>b.t)assert.fail('overlap '+hp+' HP '+a.name+' and '+b.name);
 }
}
// Inspect the rendered Fracas, including both new CV jacks. Use the same
// provisional rectangular body limits as the Fracas width comparison.
async function matrixGeometry(page,stagger=true){
 const {q,parts}=await page.evaluate(()=>{
   const q=layout(matrixStudy);
   const parts=[...document.querySelectorAll('#device .fracas .control')].map(e=>{
     const {e:x,f:y}=e.transform.baseVal.getItem(0).matrix;
     const c=m.controls[+e.dataset.n];
     return {x,y,d:+e.dataset.d,name:e.getAttribute('aria-label'),type:c.type,send:c.key?.includes('levels.'),sag:sagKeys.includes(c.key)};
   });
   return {q,parts};
 });
 const gaps=geometry(q);
 assert(!q.controls.some(c=>c.action==='hit'));
 assert.equal(await page.locator('#device [aria-label="Hit"],#strike:visible,#scopeHit:visible').count(),0);
 assert(q.controls.some(c=>c.type==='jack'&&c.label==='TRIG'));
 assert.equal(q.config.cap,stagger?10:11);
 const pots=q.controls.filter(c=>c.type==='pot'||c.type==='encoder');
 const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y)-(a.d+b.d)/2;
 const minimum=(a,b)=>Math.min(...a.flatMap(c=>b.filter(d=>c!==d).map(d=>distance(c,d))));
 assert(minimum(pots,pots)>=(stagger?8.99:7.74));
 assert(+gaps.pot>=(stagger?9:7.75)&&+gaps.jack>=4.43);
 const w=111.46;
 const bounds=parts.map(p=>{
   const {x,y,name,type}=p;
   assert.equal(p.d,type==='jack'?10:type==='key'?7.5:type==='switch'?8.5:p.sag?13:q.config.cap);
   const [l,t,r,b]=type==='pot'?(p.send?[7.15,8.65,7.15,5.1]:[7.15,5.1,7.15,8.65]):
     type==='jack'?[6.25,4.75,7.8,4.75]:type==='switch'?[2.8,4.35,2.8,4.35]:[4.5,4.5,4.5,4.5];
   return {name:type+' '+name,l:x-l,t:y-t,r:x+r,b:y+b};
 });
 checkBounds(bounds,w,22);
 const by=type=>parts.filter(p=>p.type===type);
 assert.deepEqual(['pot','key','switch','jack'].map(t=>by(t).length),[20,6,3,12]);
 assert(minimum(parts,parts)>0);
 const jacks=by('jack'),keys=by('key');
 const dry=q.controls.filter(c=>c.key?.endsWith('levels.0'));
 const onCore=p=>({...p,x:p.x+q.width+.3});
 const across=by('pot').map(onCore),core=q.controls.filter(c=>c.type==='pot');
 const sends=[...dry,...across.filter(c=>c.send)].sort((a,b)=>a.x-b.x);
 const buttons=[...q.controls.filter(c=>c.action==='route'),...keys.map(onCore)].sort((a,b)=>a.x-b.x);
 const near=(a,b)=>assert(Math.abs(a-b)<.001,a+' vs '+b);
 assert.equal(sends.length,9);
 sends.forEach((s,i)=>{
   near(s.y,stagger?76.7:75.75);
   near(buttons[i].x,s.x);
   near(buttons[i].y,stagger?89:88.5);
   if(stagger&&i)near(s.x-sends[i-1].x,19);
 });
 near(minimum(core,across),stagger?9:6.64);
 assert(minimum(keys,jacks)>=2.949);
 near(minimum(across,across),stagger?9:8);
 const macros=core.filter(c=>c.dial==='macro').sort((a,b)=>a.slot-b.slot);
 const screen=q.controls.find(c=>c.type==='display'),h=q.housing;
 const encoders=q.controls.filter(c=>c.type==='encoder');
 const pages=q.controls.filter(c=>c.action==='page');
 const sockets=q.controls.filter(c=>c.type==='jack');
 assert.equal(pages.length,6);
 for(const [i,c] of macros.entries()){
   assert(c.pinsDown&&c.y+c.d/2<h.y);
   near(c.x,screen.x+(i-1.5)*20.5);
   near(c.y,macros[0].y);
 }
 near(minimum(macros,macros),stagger?10.5:9.5);
 for(const c of encoders){
   near(c.x,screen.x+(c.slot-2)*18);
   assert(c.y-c.d/2>h.y+h.h&&pages.every(b=>b.y-b.d/2>c.y+c.d/2));
 }
 // Keep even the plug bodies clear of the display housing and page keys.
 assert(sockets.every(c=>c.sideways&&c.x-c.d/2>h.x+h.w));
 const upper=sockets.filter(c=>c.y<108),lower=sockets.filter(c=>c.y>=108);
 assert.deepEqual([upper.length,lower.length],[8,9]);
 assert(lower.every(c=>c.x-c.d/2>Math.max(...pages.map(b=>b.x+b.d/2))));
 upper.forEach((c,i)=>{
   near(c.x,(lower[i].x+lower[i+1].x)/2);
   assert(lower.every(b=>Math.abs(c.x-b.x)>b.d/2+1.5),'3 mm cable crosses lower plug');
 });
 assert(minimum(sockets,q.controls.filter(c=>c.type==='key'))>=2.94);
 const stereo=[...['s0','s1'].map(key=>core.find(c=>c.key===key)),sends[0]];
 for(const [i,pot] of stereo.entries()){
   if(i)near(pot.x-stereo[i-1].x,stagger?25.73:75.35/3);
 }
 // Two circular contact pads touch opposite sides of a knob. Include
 // switches, keys and plugs on both panels, especially above Focus.
 const bank=[...core.filter(c=>!c.dial&&c.y<60),...across.filter(c=>!c.sag&&!c.send)];
 const hardware=[...q.controls.filter(c=>c.type!=='display'),...across,...parts.filter(c=>c.type!=='pot').map(onCore)];
 assert.equal(bank.length,30);
 function pinch(d,angle){
   return bank.filter(c=>{
     const pads=[-1,1].map(side=>{
       const radius=side*(c.d+d)/2;
       return {x:c.x+radius*Math.cos(angle),y:c.y+radius*Math.sin(angle),d};
     });
     return minimum(pads,hardware.filter(k=>k!==c))>0;
   }).length;
 }
 const grips=[pinch(10,0),pinch(12,0),pinch(12,Math.PI/4),pinch(12,-Math.PI/4)];
 assert.deepEqual(grips,stagger?[30,0,30,30]:[0,0,28,28]);
 console.log('Clear out of 30 at 10 mm horizontal, 12 mm horizontal and both 12 mm diagonals',grips);
 console.log('Dry C to Fold A',distance(sends[2],sends[3]).toFixed(2),'mm');
 console.log('Matrix Fracas min gaps in mm. Caps, plug heads, key to plug',...[minimum(by('pot'),by('pot')),minimum(jacks,jacks),minimum(keys,jacks)].map(v=>v.toFixed(2)));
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
  for(const mode of ['columns','rows','blocks','matrix','compare']){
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
  for(const mode of ['rows','columns','blocks','compare','matrix']){
    await orient(mode);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'mobile '+mode);
  }
  // Keep the M4 assignment from the interaction test out of the panel proofs.
  await page.evaluate(()=>localStorage.removeItem(storeKey));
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
  await page.goto(url+'?layout=matrix');
  await page.waitForSelector('#device .trace');
  await page.setViewportSize({width:1540,height:1090});
  await matrixGeometry(page);
  assert.deepEqual(await textClashes(),[]);
  const matrix=face('matrix');
  const part=name=>matrix.locator('.control[aria-label="'+name+'"]');
  const board=matrix.locator('svg:not(.fracas)');
  const fracas=matrix.locator('.fracas');
  const fxPointers=()=>fracas.locator('.pointer').evaluateAll(ns=>ns.map(n=>n.getAttribute('transform')));
  const positions=await fxPointers();
  assert.equal(positions.length,20);
  const grip=mode=>page.click('#grip [data-grip="'+mode+'"]');
  await page.click('#repeat');
  await page.waitForFunction(()=>running&&player.current);
  await grip('grid');
  await matrixGeometry(page,false);
  assert.deepEqual(await textClashes(),[]);
  await grip('stagger');
  assert.deepEqual(await fxPointers(),positions);
  assert(await page.evaluate(()=>running&&player.current&&audioCtx.state==='running'));
  await page.click('#repeat');
  await page.waitForFunction(()=>!running);
  const sw=matrix.locator('[data-type=switch]');
  for(let i=0;i<2;i++)await sw.nth(i).click();
  assert.deepEqual(await fxPointers(),positions);
  assert.doesNotMatch(await matrix.textContent(),/undefined|NaN/);
  assert.match(await fracas.textContent(),/BIAS \/ BITE/);
  assert.match(await fracas.textContent(),/BAND/);
  await page.mouse.move(0,0);
  await page.waitForFunction(()=>!queued);
  assert.deepEqual(await textClashes(),[]);
  const matrixProof=write||process.argv.includes('--matrix');
  if(matrixProof){
    fs.mkdirSync(out,{recursive:true});
    await matrix.screenshot({path:path.join(out,'matrix.png')});
    await page.emulateMedia({media:'print'});
    await page.evaluate(()=>printSheets());
    await page.pdf({path:path.join(out,'matrix.pdf'),preferCSSPageSize:true,printBackground:true});
    await page.emulateMedia({media:'screen'});
  }
  await page.click('#plugs');
  if(matrixProof)await matrix.screenshot({path:path.join(out,'matrix-plugs.png')});
  for(const name of ['VEL jack','C DEC jack','SAG','TIME']){
    await matrix.locator('[data-type=jack][aria-label="'+name+'"]').click();
    assert.match(await page.textContent('#detail'),/Proposed/);
  }
  await page.click('#plugs');
  const assignments=await page.evaluate(()=>slots.slice(pageSize).map(k=>slotName(k).toUpperCase()));
  assert(await page.evaluate(()=>slots.every((k,i)=>k===home[i])));
  for(const s of assignments)assert((await matrix.locator('.macroRail').textContent()).includes(s));
  // Every assignment and pickup indicator must fit in its own quarter
  // above the full-width plot, including labels on the longest pages.
  assert.deepEqual(await page.evaluate(()=>{
    const saved=slots.slice(),screen=document.querySelector('#device .screen'),bad=[];
    try{
      for(let n=0;n<targets.length;n+=4){
        for(let i=0;i<4;i++)slots[pageSize+i]=targets[(n+i)%targets.length];
        screen.innerHTML=scopeMarkup(true);
        const words=[...screen.querySelectorAll('.macroRail text')];
        words.forEach((word,j)=>{
          const b=word.getBBox(),left=Math.floor(j/4)*190;
          if(b.x<left||b.x+b.width>left+190||b.y<0||b.y+b.height>macroHeight)bad.push(word.textContent);
        });
      }
    }finally{slots=saved;paintScreen()}
    return bad;
  }),[]);
  const manual=await page.evaluate(()=>shafts[0]);
  await drag(board.locator('[aria-label^="M1 ·"]'),-12);
  assert.notEqual(await page.evaluate(()=>shafts[0]),manual);
  await part('Edit B').click();
  assert(await page.evaluate(()=>edit===1&&bank===1));
  await part('Shape').click();
  await part('Edit A').click();
  assert(await page.evaluate(()=>edit===0&&bank===2));
  const a=part('Punch · pre-fold');
  await a.press('Home');
  const shaft=()=>a.locator('.pointer').getAttribute('transform');
  const angle=await shaft();
  await board.locator('[data-type=encoder]').nth(1).press('End');
  assert.equal(await shaft(),angle);
  await a.press('ArrowUp');
  assert.equal(await page.evaluate(()=>get('0fold')),100,'Ignore the wiper until it reaches the page value');
  const waiting=await shaft();
  for(const mode of ['grid','stagger']){
    await grip(mode);
    assert.equal(await shaft(),waiting,'Grip comparison must preserve pickup');
    assert.equal(await page.evaluate(()=>get('0fold')),100);
  }
  await a.press('End');
  await a.press('ArrowDown');
  assert.equal(await page.evaluate(()=>get('0fold')),99);
  for(let i=0;i<3;i++)for(let j=0;j<3;j++){
    const ch='ABC'[i],voice=['Punch','Bass','Texture'][i],path=['Direct','Fold','Grind'][j];
    const knob=part(j?path+' '+ch:ch+' · Dry'),key=part(j?ch+' '+path:voice+' → Direct');
    const before=await page.evaluate(()=>p.channels.map(q=>q.levels.slice()));
    await knob.press(before[i][j]<50?'End':'Home');
    const after=await page.evaluate(()=>p.channels.map(q=>q.levels.slice()));
    assert.notEqual(before[i][j],after[i][j]);
    before[i][j]=after[i][j];
    assert.deepEqual(after,before);
    const prior=await page.evaluate(()=>[0,1,2].map(routes));
    await key.click();
    prior[i][j]=!prior[i][j];
    assert.deepEqual(await page.evaluate(()=>[0,1,2].map(routes)),prior);
    assert.deepEqual(await page.evaluate(()=>p.channels.map(q=>q.levels)),after);
  }
  await part('Mono check').click();
  assert.equal(await page.getAttribute('#mono','aria-pressed'),'true');
  await page.click('#mono');
  assert.equal(await part('Mono check').getAttribute('aria-pressed'),'false');
  await page.click('#reset');
  await page.waitForFunction(()=>!queued);
  const rect=await matrix.locator('.plotArea .glass').boundingBox();
  const top=await matrix.locator('.macroRail').boundingBox();
  const bottom=await matrix.locator('.encoderRow').boundingBox();
  assert(Math.abs(top.width-rect.width)<1&&Math.abs(bottom.width-rect.width)<1);
  assert(top.y+top.height<=rect.y+1&&rect.y+rect.height<=bottom.y+1);
  await page.mouse.click(rect.x+rect.width/2,rect.y+rect.height/3);
  assert(await page.evaluate(()=>Math.abs(cursor/duration()-.5)<.01));
  for(const band of [top,bottom]){
    await page.mouse.click(band.x+band.width/4,band.y+band.height/2);
    assert(await page.evaluate(()=>Math.abs(cursor/duration()-.5)<.01));
  }
  await page.emulateMedia({media:'print'});
  await page.evaluate(()=>printSheets());
  const printed=await page.locator('#sheet .face').evaluateAll(ns=>ns.map(n=>[n.getBoundingClientRect().width,n.getBoundingClientRect().height].map(a=>Math.round(a*25.4/96*10)/10)));
  assert.deepEqual(printed,[[213.1,128.5],[111.5,128.5]]);
  assert.deepEqual(errors,[]);
  console.log('Offline Chrome passed. 5 widths, 4 voice layouts, Matrix pickup and routing, 4 Fracas pairings, audio, knobs, assignment, numeric entry, mobile and print.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
