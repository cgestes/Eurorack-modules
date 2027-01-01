// Exercise the real panel and enlarged touch surfaces in the offline players.
const {chromium,webkit}=require('playwright');
const {mkdirSync}=require('node:fs');
const {resolve}=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const safari=process.argv.includes('--webkit');
if(process.argv.includes('--write'))mkdirSync(resolve(__dirname,'../../tmp/recall'),{recursive:true});
async function check(browser,forge){
 const page=await browser.newPage({viewport:{width:1460,height:950},hasTouch:true});
 const errors=[];
 page.setDefaultTimeout(7500);
 page.on('pageerror',e=>{errors.push(e.message);console.error(e.stack.slice(0,480))});
 const file=forge?'voices/prototypes/forge.html':'percussion/prototypes/bambam-widths.html';
 await page.goto(pathToFileURL(resolve(__dirname,'../..',file)).href);
 const init=async()=>{
  await page.waitForSelector(forge?'#enc0':'#device .trace');
  await page.evaluate(f=>{
   window.lib=f?rackUI.library:library;
   window.readSound=()=>f?P.knobs[7]:get('0shape');
  },forge);
 };
 await init();
 const index=await page.evaluate(f=>f?[]:['shift','page',0,1,2,3].map(key=>m.controls.findIndex(c=>typeof key==='string'?c.action===key&&(key!=='page'||c.i===0):c.dial==='slot'&&c.slot===key)),forge);
 const face=i=>page.locator(forge?['#shiftKey','#pageVOICE','#enc0','#enc1','#enc2','#enc3'][i]:'#device .control[data-n="'+index[i]+'"]');
 const tap=i=>face(i).tap();
 const key=(i,k)=>face(i+2).press(k);
 const screen=i=>page.locator(forge?'#scopePane .touchValue':'#readerSlots .control').nth(i);
 const read=()=>page.evaluate(()=>readSound());
 const state=()=>page.evaluate(()=>lib.screen().state);
 const open=async()=>{await tap(0);await tap(1);assert(await page.evaluate(()=>lib.open))};
 const hold=async(el,inspect)=>{
  const b=await el.boundingBox();
  await page.mouse.move(b.x+b.width/2,b.y+b.height/2);await page.mouse.down();
  await page.waitForTimeout(600);await inspect();await page.mouse.up();
 };
 const expected=forge?41:16;
 await open();
 await page.evaluate(f=>{
  if(f){P.knobs[7]=19;P.motion.inputs[0]={src:6,dest:17,depth:-37,volts:0};P.trim=-9;P.knobs[10]=87;P.knobs[8]=5}
  else {set('0shape',2);set('a0',65);set('b1',25)}
  window.untouched=()=>JSON.stringify(f?
   [P.scene,P.wiring,P.inlets,P.motion.inputs,P.trim,[8,10,0,41,1,3,25,26,28,12,13,15,16,17,18,20,...channelIds].map(i=>P.knobs[i])]:
   [p.on,p.bpm,p.fonderie,p.splitGrind,p.stereoFX,slots,shafts,[...panelWipers],p.a[0],p.b[1],p.c[2],p.a[1],p.b[0],...[0,1,2].map(j=>p.channels[j].levels)]);
  window.before=untouched();
 },forge);
 const original=await read();
 await tap(2);
 await key(1,'ArrowUp');
 assert.equal(await read(),original);
 assert.equal(await page.evaluate(()=>lib.control(1).text),forge?'Reese':'Hammer');
 await hold(face(3),async()=>{assert.equal(await state(),'AUDITION');assert.equal(await read(),expected)});
 assert.equal(await read(),original);
 await tap(3);assert.equal(await read(),expected);
 await tap(5);assert.equal(await read(),original);
 await tap(5);assert.equal(await read(),expected);
 await hold(face(5),async()=>assert.equal(await state(),'CONFIRM'));
 await tap(5);
 assert.match(await page.evaluate(()=>lib.screen().action),/^Saved/);
 await key(1,'Home');await tap(3);
 await key(2,'ArrowUp');await tap(4);
 assert.match(await page.evaluate(()=>lib.control(2).text),/off$/);
 await tap(4);
 assert.match(await page.evaluate(()=>lib.control(2).text),/on$/);
 await tap(1);assert(!await page.evaluate(()=>lib.open));
 await page.tap(forge?'#glass':'#device .trace');
 await page.tap(forge?'#scopeShift':'#reader [data-action=shift]');
 await page.tap(forge?'#scopeDock [data-key=pageVOICE]':'#readerPages [aria-label="Travel"]');
 assert(await page.evaluate(()=>lib.open));
 await screen(1).press('ArrowUp');
 await hold(screen(1),async()=>assert.equal(await state(),'AUDITION'));
 assert.equal(await read(),0);
 await screen(1).tap();assert.equal(await read(),expected);
 const rect=await screen(0).boundingBox();
 await page.mouse.move(rect.x+rect.width/2,rect.y+rect.height/2);await page.mouse.down();
 await page.mouse.move(rect.x+rect.width/2,rect.y+rect.height/2-26,{steps:5});await page.mouse.up();
 assert.equal(await page.evaluate(()=>lib.scope),forge?'Body':'Bass');
 if(process.argv.includes('--write')){
  await page.evaluate(f=>{lib.turn(0,f?2:3);lib.turn(1,f?2:1);lib.turn(2,0)},forge);
  await page.locator(forge?'#scopeDialog':'#reader').screenshot({path:resolve(__dirname,'../../tmp/recall/'+(forge?'forge':'bambam')+'.png')});
 }
 const report=await page.evaluate(f=>{
  const trouble=[];
  let n=0;
  for(const [i,s] of lib.scopes.entries()){
   lib.turn(0,i);
   for(const [j,row] of lib.bank[s].entries()){
    n++;lib.turn(1,j);lib.press(1);
    if(untouched()!==before)trouble.push(row.name+' changed protected controls');
    if(f){
     if(!validRoutes(P.motion.routes)||'gesture' in P.motion)trouble.push(row.name+' invalid matrix');
     if(P.knobs.some((v,i)=>!Number.isFinite(v)||v<control[i][1]||v>control[i][2]))trouble.push(row.name+' range');
     const e=engine(P,getBank(P.scene)),o=new Float32Array(4096);
     e.step(o);if(!o.every(Number.isFinite))trouble.push(row.name+' invalid audio');
    }else{
     if(targets.some(k=>!Number.isFinite(get(k))||get(k)<defs[k].min||get(k)>defs[k].max))trouble.push(row.name+' range');
     rebuild(false);if(!sound.audio.every(Number.isFinite))trouble.push(row.name+' invalid audio');
    }
   }
  }
  lib.turn(0,f?2:3);lib.turn(1,1);
  if(f)P.knobs[15]=0;else p.on[2]=false;
  return {n,trouble,hint:lib.screen().guidance};
 },forge);
 assert.deepEqual(report.trouble,[]);
 assert.match(report.hint,forge?/Wet/:/Enable C/);
 await page.reload();await init();await open();
 await tap(2);
 await page.evaluate(()=>lib.turn(1,lib.bank[lib.scope].length));
 await tap(3);assert.equal(await read(),expected);
 // Keep a pending load reversible up to the next trigger.
 if(!safari){
  await page.click(forge?'#play':'#repeat');
  await page.waitForFunction(f=>f?running&&info.total>0:running&&player.current,forge);
  const queued=await page.evaluate(()=>{
   lib.turn(1,0);lib.press(1);
   const armed=!!lib.pending;lib.press(3);
   const cancelled=!lib.pending&&lib.screen().action==='Cue cancelled';
   lib.press(1);return {armed,cancelled};
  });
  assert.deepEqual(queued,{armed:true,cancelled:true});
  await page.waitForFunction(()=>!lib.pending);
  assert.equal(await read(),0);
  await page.evaluate(()=>stop());
 }
 // A slot saves locked values, but applies them only when explicitly unlocked.
 const tune=await page.evaluate(f=>{
  const pitch=()=>f?P.knobs[8]:get('a0');
  const setPitch=x=>{if(f)P.knobs[8]=x;else set('a0',x)};
  lib.turn(0,0);setPitch(f?7:62);
  lib.turn(3,3);lib.hold(3);lib.press(3);
  setPitch(f?-5:45);lib.press(1);
  const locked=pitch();
  lib.turn(2,1);lib.press(2);lib.press(1);
  const recalled=pitch();
  lib.press(2);lib.press(3);
  return [locked,recalled,pitch()];
 },forge);
 assert.deepEqual(tune,forge?[-5,7,7]:[45,62,62]);
 if(!forge){
  // v1 used indexes 0–3 for 3–9 voices and an extra profile in Space.
  const legacy=await page.evaluate(()=>{
   const key='modularcore.bambam.library.',saved=JSON.parse(localStorage.getItem(key+'2'));
   Object.assign(saved.All[3],{'0count':0,'1count':1,'2count':3,'@profile':6});
   localStorage.setItem(key+'1',JSON.stringify(saved));
   localStorage.removeItem(key+'2');
   return JSON.stringify(saved);
  });
  await page.reload();await init();await open();
  const load=()=>page.evaluate(()=>{
   lib.turn(1,lib.bank.All.length+3);lib.press(1);
   return p.channels.map(q=>q.count);
  });
  assert.deepEqual(await load(),[3,5,9]);
  await page.evaluate(()=>{
   set('1count',0);lib.turn(3,3);lib.hold(3);lib.press(3);
  });
  await page.reload();await init();await open();
  assert.deepEqual(await load(),[3,1,9]);
  assert.equal(await page.evaluate(()=>localStorage.getItem('modularcore.bambam.library.1')),legacy);
 }
 if(forge){
  // The Fall template generates all four signed movements with empty CV ports.
  const moves=await page.evaluate(()=>{
   lib.turn(0,lib.scopes.indexOf('Motion'));
   lib.turn(1,lib.bank.Motion.findIndex(row=>row.name==='Fall'));lib.press(1);
   const x=digitalInit();
   x.motion=structuredClone(P.motion);x.motion.inputs=jackDefaults();
   if(x.motion.routes.filter(connected).length!==4)throw Error('Missing Fall slots');
   x.knobs[21]=50;
   const e=engine(x,getBank(0));e.step(new Float32Array(4096));
   const {k,ports}=e.info();
   return [k[8]>5,k[10]>85,k[21]<40,k[45]>30,ports.every(v=>v===0)];
  });
  assert(moves.every(Boolean),JSON.stringify(moves));
  // The shared library serializes both numeric controls and harmony targets.
  // Simulate one legacy Motion memory alongside a new eight-slot memory.
  const matrix=await page.evaluate(()=>{
   P.motion.routes=makeRoutes([['chord',9,-37],[3,8,7],[3,6,-13],['interval',7,54]]);
   lib.turn(3,0);lib.hold(3);lib.press(3);
   const key='modularcore.forge.library.',store=JSON.parse(localStorage.getItem(key+'2'));
   store.Motion[1]={...store.Motion[0],gesture:2};delete store.Motion[1].routes;
   localStorage.setItem(key+'1',JSON.stringify(store));localStorage.removeItem(key+'2');
   return P.motion.routes;
  });
  await page.reload();await init();await open();
  const after=await page.evaluate(()=>{
   lib.turn(0,lib.scopes.indexOf('Motion'));
   const select=i=>{lib.turn(1,lib.bank.Motion.length+i);lib.press(1);return structuredClone(P.motion.routes)};
   const restored=select(0),wobble=select(1);
   return {restored,wobble:wobble.filter(connected)};
  });
  assert.deepEqual(after.restored,matrix);
  assert.deepEqual(after.wobble,[{src:8,dest:16,depth:29},{src:8,dest:3,depth:22}]);
 }
 assert.deepEqual(errors,[]);
 console.log(file,report.n,'starters · live panel · touch · preview · protected controls · save/reload · blockers',safari?'':'· next trigger');
 await page.close();
}
(async()=>{
 const browser=await (safari?webkit:chromium).launch(safari?{}:{channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{for(const f of [false,true])await check(browser,f)}
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
