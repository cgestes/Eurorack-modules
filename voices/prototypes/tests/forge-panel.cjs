// Run the standalone 54 HP view in Chrome. All lengths are front-view drawing dimensions.
const {chromium}=require('playwright');
const {join}=require('node:path');
const {pathToFileURL}=require('node:url');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');

async function fit(page){
 const {parts,screws,screen}=await page.evaluate(()=>{
  const svg=$('metal'),bounds=svg.getBoundingClientRect(),glass=$('glass').getBoundingClientRect();
  const mm=svg.viewBox.baseVal.width/bounds.width;
  const centre=e=>{const {e:x,f:y}=e.transform.baseVal.getItem(0).matrix;return {x,y}};
  // Hit-test both sides of each shared scale, just inside the lane boundary.
  for(const f of svg.querySelectorAll('[data-part=fader]')){
   for(const side of [-1,1]){
    const {x,y}=new DOMPoint(side*5.5,0).matrixTransform(f.getScreenCTM());
    const target=document.elementFromPoint(x,y)?.closest('[data-part]');
    if(target!==f)throw Error(f.id+' scale targets '+target?.id);
   }
  }
  return {
   parts:Array.from(svg.querySelectorAll('[data-part]'),el=>({...centre(el),type:el.dataset.part,
     w:+el.dataset.w,h:+el.dataset.h,id:el.id})),
   screws:Array.from(svg.querySelectorAll('use[href="#rackScrew"]'),el=>centre(el.parentElement.parentElement)),
   screen:{x:(glass.left-bounds.left)*mm,y:(glass.top-bounds.top)*mm,w:glass.width*mm,h:glass.height*mm}
  };
 });
 const close=(x,y)=>assert(Math.abs(x-y)<.02,`${x} != ${y}`);
 close(screen.w,95.04);close(screen.h,53.86);
 close(screen.x,171.05);close(screen.y,13.93);
 assert.equal(screws.length,4);
 for(const [x,y] of [[7.5,3],[7.5,125.5],[266.58,3],[266.58,125.5]])assert(screws.some(q=>Math.hypot(q.x-x,q.y-y)<.01));
 for(const [kind,count] of Object.entries({pot:14,encoder:4,jack:28,key:9,route:6,fader:9}))assert.equal(parts.filter(p=>p.type===kind).length,count);
 for(const [j,p] of parts.filter(p=>p.type==='encoder').entries())close(p.x,screen.x+screen.w/2+(j-1.5)*20.5);
 const bank=parts.filter(p=>p.type==='fader');
 for(const [j,p] of bank.entries()){
  close(p.w,7.4);close(p.h,34);
  close(p.x,bank[0].x+12*j);close(p.y,bank[0].y);
 }
 // Round caps and plugs, rectangular display and full swept envelope of each fader.
 const rect=p=>['fader','screen','route'].includes(p.type);
 const gap=(a,b)=>{
  const d=axis=>Math.max(0,Math.abs(a[axis]-b[axis])-[a,b].reduce((sum,p)=>sum+(rect(p)?p[axis==='x'?'w':'h']/2:0),0));
  return Math.hypot(d('x'),d('y'))-[a,b].reduce((sum,p)=>sum+(rect(p)?0:p.w/2),0);
 };
 const gaps={knob:Infinity,plug:Infinity,jacks:Infinity,slider:Infinity,capToCap:Infinity,route:Infinity,routeToKnob:Infinity,routeToFader:Infinity};
 parts.push({...screen,type:'screen',x:screen.x+screen.w/2,y:screen.y+screen.h/2});
 for(const [j,p] of parts.entries()){
  assert(p.x>=p.w/2&&p.x+p.w/2<274.02&&p.y>=p.h/2&&p.y+p.h/2<128.5);
  for(const q of parts.slice(j+1)){
   const g=gap(p,q),types=[p.type,q.type];
   assert(g>0,`${p.id} overlaps ${q.id}`);
   if(types.includes('route')){
    const kind=types.includes('fader')?'routeToFader':types.some(t=>t==='pot'||t==='encoder')?'routeToKnob':'route';
    gaps[kind]=Math.min(gaps[kind],g);
    continue;
   }
   if(types.includes('key')||types.includes('screen'))continue;
   const kind=types.includes('jack')?(types.every(t=>t==='jack')?'jacks':'plug'):
    types.every(t=>t==='fader')?'capToCap':types.includes('fader')?'slider':'knob';
   gaps[kind]=Math.min(gaps[kind],g);
  }
 }
 console.log('Minimum gaps, mm',Object.entries(gaps).map(([k,v])=>k+' '+v.toFixed(2)).join(' / '));
 assert(gaps.knob>=8&&gaps.slider>=5.3&&gaps.plug>7.5&&gaps.jacks>=2.97);
 close(gaps.capToCap,4.6);
 assert(gaps.route>7.8&&gaps.routeToKnob>=8&&gaps.routeToFader>=5.9);
 await page.emulateMedia({media:'print'});
 const print=await page.locator('#plate').boundingBox();
 close(print.width*25.4/96,274.02);close(print.height*25.4/96,128.5);
 await page.emulateMedia({media:'screen'});
}
async function signalFeedback(page){
 // Feed the panel known patch and worklet states, including endpoints with
 // a cable attached. Fader lamps indicate routing, never instantaneous peaks.
 const results=await page.evaluate(()=>{
  P=patch();P.monitor=1;
  const osc=[38,4,27],out={};
  function caps(name,ids=osc){
   rackUI.refresh();
   out[name]=ids.map(id=>$('level'+id).classList.contains('blocked')?$('level'+id).getAttribute('aria-description'):'');
  }
  P.knobs[10]=0;caps('closed');
  P.motion.routes=makeRoutes([[10,8,35]]);caps('cv');
  P.motion.routes[0].depth=0;caps('zero');
  const input=P.motion.inputs[0];
  Object.assign(input,{src:6,dest:10,depth:50});caps('jack');
  input.src=0;
  for(const mon of [2,8,9,11]){P.monitor=mon;caps(listenNames[mon])}
  P.monitor=1;P.knobs[10]=35;P.muted[0]=true;caps('mute');
  P.muted[0]=false;P.knobs[39]=1;P.knobs[27]=100;caps('fade');
  P.motion.routes=makeRoutes([[27,8,35]]);caps('modFade');
  P.knobs[15]=0;caps('dry',[40,34,37]);
  P.monitor=10;caps('tap',[40,34]);
  P.inlets.res=1;caps('patched');
  P.monitor=1;P.knobs[15]=100;caps('returnOnly');
  P.knobs[15]=80;caps('blend');
  P.inlets.res=0;P.wiring.tone=1;
  rackUI.select(16);rackUI.refresh();out.tone=$('lcd').getAttribute('aria-label');
  P.wiring.tone=2;rackUI.refresh();out.vcf=$('lcd').getAttribute('aria-label');
  P.motion.vca=[0,1,3,2];P.motion.env[0].trigger=1;
  running=true;info.gate=0;info.source=Array(sourceCount).fill(0);
  const read=id=>{rackUI.select(id);rackUI.refresh();return $('lcd').getAttribute('aria-label')};
  out.kick=read(4);out.open=read(27);out.gate=read(38);
  info.gate=1;caps('note');
  info.gate=0;caps('rest');
  out.after=$('lcd').getAttribute('aria-label');
  running=false;
  return out;
 });
 const on=['','',''];
 for(const name of ['cv','jack','Osc','modFade','note','rest'])assert.deepEqual(results[name],on,name);
 assert.deepEqual(results.zero,results.closed);
 assert(results.closed.every(t=>t.includes('Bus 0%')));
 for(const name of ['Raw A','Raw B','AB'])assert(results[name].every(t=>t.includes(name+' solo · pre-fader')));
 assert.equal(results.mute[0],'');assert(results.mute.slice(1).every(t=>t.includes('B muted')));
 assert.deepEqual(results.fade,['AB Fade · lower AB','AB Fade · lower AB','']);
 assert(results.dry.slice(0,2).every(t=>t.includes('raise Wet')));
 assert.equal(results.dry[2],'Connect EXT IN');
 assert.deepEqual(results.tap,['','']);assert(results.patched.every(t=>t.includes('RES IN patched')));
 assert(results.returnOnly.every(t=>t.includes('lower Wet')));assert.deepEqual(results.blend,on);
 assert.match(results.tone,/Tone off/);assert.doesNotMatch(results.vcf,/Tone off/);
 assert.match(results.kick,/Waiting for kick/);assert.match(results.gate,/Waiting for gate/);
 assert.doesNotMatch(results.open+results.after,/Waiting/);
 await page.evaluate(()=>{P.muted[0]=true;rackUI.refresh()});
 const tip=()=>page.getAttribute('#level4','aria-description');
 assert.match(await tip(),/PATH → Shift \+ Enc 1/);
 await page.click('#pagePATH');assert.equal(await tip(),'B muted · Shift + Enc 1');
 await page.click('#shiftKey');assert.equal(await tip(),'B muted · Enc 1');
 await page.click('#enc0');assert.doesNotMatch(await tip(),/muted/);
 const saved=await page.evaluate(()=>structuredClone(P));
 for(const id of ['enc1','enc2','enc3']){
  const encoder=page.locator('#'+id);
  assert.equal(await encoder.getAttribute('aria-disabled'),'true');
  const {x,y,width,height}=await encoder.boundingBox();
  await page.mouse.click(x+width/2,y+height/2);
  await encoder.press('Home');await encoder.press('Enter');
 }
 assert.deepEqual(await page.evaluate(()=>P),saved);
 await page.click('#shiftKey');
 assert.equal(await page.locator('[data-part=encoder][aria-disabled=true]').count(),0);
 assert.equal(await page.getAttribute('#enc2','aria-label'),'OSC BUS');
 console.log('Fader lamps and recovery hints for CV, monitor taps, mutes, Fade, wet, EXT, tone and envelopes passed');
}

async function checkPatchBook(page){
 const html=readFileSync(join(__dirname,'../patch-book.html'),'utf8');
 const book=JSON.parse(html.split('<script id="data" type="application/json">')[1].split('</script>')[0]).F;
 const {rows,library}=await page.evaluate(()=>({
  rows:rackUI.parameterMap().slice(4).flatMap(g=>g.rows),
  library:Object.fromEntries(Object.entries(rackUI.library.bank).map(([k,bank])=>[k,bank.map(r=>r.name)]))
 }));
 const extra=['op.one','op.two','op.bank','op.shape','op.slow','H.voicing','H.inversion','H.stretch'];
 for(const {id,name,where} of rows){
  const key=id>=160?extra[id-160]:String(id);
  assert.deepEqual(book.labels[key],[name,where],key);
 }
 for(const [scope,names] of Object.entries(library))assert.deepEqual(book.bank[scope].map(r=>r.name),names,scope);
 for(const id of ['50','51','54']){
  assert(!(id in book.labels||id in book.init||book.blocks.Routing.includes(id)||book.locked.includes(id)));
  assert(book.recipes.every(r=>!(id in r.settings||id in r.readout||id in r.start)));
 }
}

async function pathRecall(page){
 const key='modularcore.forge.library.';
 const initial=await page.evaluate(()=>structuredClone(P));
 await page.click('#toEditor');
 for(const i of [1,2,5])await page.click('#bypass'+i);
 assert.deepEqual(await page.evaluate(()=>P.muted),[false,true,true,false,false,true]);
 assert.deepEqual(await page.evaluate(()=>capture(P).sound.muted),initial.muted);
 await page.click('#toRack');
 assert.deepEqual(await page.evaluate(()=>P),initial);
 // Old Routing and All slots stored [B, Strike, Res, Drive, Sub].
 await page.evaluate(key=>{
  const lib=rackUI.library;lib.toggle();lib.hold(3);lib.press(3);lib.close();
  const old=JSON.parse(localStorage.getItem(key+'2'));
  old.All[0].paths=[false,true,true,true,true];
  old.Routing[0]={10:77,trim:0,39:1,paths:[true,true,true,false,true]};
  localStorage.setItem(key+'1',JSON.stringify(old));localStorage.removeItem(key+'2');
  const a=capture(P);a.sound.muted=[true,true,true,false,false,true];
  localStorage.setItem(memoryKey,JSON.stringify([a,null,null,null]));
 },key);
 await page.reload();await page.waitForSelector('#enc0');
 assert.deepEqual(await page.evaluate(()=>slots[0].sound.muted),[true,false,false,false,false,false]);
 const results=await page.evaluate(()=>{
  const lib=rackUI.library;lib.toggle();
  lib.turn(2,3);lib.press(2); // Unlock Paths.
  lib.turn(1,lib.bank.All.length);lib.press(1);
  const all=P.muted.slice();
  lib.turn(0,lib.scopes.indexOf('Routing'));
  const names=lib.bank.Routing.map(x=>x.name);
  lib.turn(1,names.length);lib.press(1);
  lib.hold(3);lib.press(3);lib.close();
  return {all,routing:P.muted,names,ab:P.knobs[39]};
 });
 assert.deepEqual(results,{all:[false,false,false,false,true,false],routing:[true,false,false,false,false,false],
  names:['Parallel','Crossfade','Carrier'],ab:1});
 const versions=await page.evaluate(key=>[1,2].map(n=>JSON.parse(localStorage.getItem(key+n)).Routing[0].paths),key);
 assert.deepEqual(versions,[[true,true,true,false,true],[true,false]]);
 console.log('Temporary editor mutes and legacy All, Routing and A–D settings passed');
}

async function layers(page){
 const names=()=>page.locator('[data-part=encoder]').evaluateAll(nodes=>nodes.map(el=>el.getAttribute('aria-label')));
 const shifted=()=>page.getAttribute('#shiftKey','aria-pressed');
 const before=await page.evaluate(()=>structuredClone(P));
 assert.deepEqual(await page.locator('[data-part=key] text').allTextContents(),
   ['SHIFT','CHOKE','VIEW','ENV','CV','VOICE','WAVE','BODY','PATH']);
 const wave=await names();
 assert.deepEqual(wave,['BANK A','BANK B','BANK C','Shape C']);
 const shiftedWave=['PD A','PD B','C range','PHASE'];
 await page.click('#shiftKey',{delay:420});
 assert.equal(await shifted(),'false');
 await page.tap('#shiftKey');
 assert.deepEqual(await names(),shiftedWave);
 if(process.argv.includes('--write')){
  await page.mouse.move(0,0);
  await page.locator('#plate').screenshot({path:join(__dirname,'../media/forge-shift.png')});
 }
 await page.click('#view');
 assert.deepEqual(await names(),shiftedWave);
 await page.locator('#shiftKey').press('Enter');
 assert.deepEqual(await names(),wave);
 const {x,y}=await page.locator('#shiftKey').evaluate(el=>({x:el.getScreenCTM().e,y:el.getScreenCTM().f}));
 await page.mouse.move(x,y);await page.mouse.down();
 assert.deepEqual(await names(),shiftedWave);
 await page.mouse.up();
 await page.tap('#shiftKey');
 await page.tap('#pageBODY');
 assert.deepEqual(await names(),['BODY','R2 TUNE','R2 REGEN','DAMP']);
 const priorType=await page.evaluate(()=>P.knobs[31]);
 await page.locator('#enc0').press('Home');
 for(const model of ['Comb −','Pressure','Throat','Skin','Crush','Comb +']){
  await page.tap('#enc0');
  assert.equal(await page.getAttribute('#enc0','aria-valuetext'),model);
  assert.deepEqual((await names()).slice(2),model.startsWith('Comb')?['R2 REGEN','DAMP']:['R2 PRESS','SHAPE']);
 }
 if(priorType)await page.tap('#enc0');
 await page.tap('#shiftKey');
 assert.deepEqual(await names(),['Q','EQ LINK','HIGH GAIN','Drive path']);
 await page.tap('#envKey');
 assert.deepEqual(await names(),['A VCA','B VCA','AB VCA','Sub VCA']);
 await page.tap('#shiftKey');
 assert.deepEqual(await names(),['LFO 1 wave','LFO 1 rate','LFO 2 wave','LFO 2 rate']);
 await page.tap('#envKey');
 assert.deepEqual(await names(),['Attack','Decay','Sustain','Release']);
 await page.tap('#shiftKey');
 assert.deepEqual(await names(),['Trigger','Contour',before.motion.vca?'Noise env':'All env','Curve']);
 await page.tap('#cvKey');
 assert.deepEqual(await names(),[1,2,3,4].map(i=>'CV '+i+' depth'));
 await page.tap('#shiftKey');assert.deepEqual(await names(),['CV 1','CV 2','CV 3','CV 4']);
 await page.click('#guide');
 assert.equal(await page.locator('[data-setting]').count(),66);
 await page.fill('#findSetting','upper trim');
 assert.equal(await page.locator('[data-setting]:visible').count(),1);
 assert.match(await page.textContent('[data-setting="48"]'),/PATH 4/);
 await page.fill('#findSetting','phase distortion');
 assert.equal(await page.locator('[data-setting]:visible').count(),2);
 await page.fill('#findSetting','MOD 1');
 assert(await page.locator('[data-setting="3"]').isVisible());
 await page.click('#close');
 assert.deepEqual(await page.evaluate(()=>P),before);
 // Release SHIFT before finishing a turn. Only the original parameter should move.
 await page.click('#pageWAVE');
 await page.focus('#shiftKey');await page.keyboard.down('Space');
 const enc=await page.locator('#enc1').boundingBox();
 const [u,v]=[enc.x+enc.width/2,enc.y+enc.height/2];
 await page.mouse.move(u,v);await page.mouse.down();
 await page.keyboard.up('Space');await page.mouse.move(u,v-60,{steps:5});await page.mouse.up();
 const after=await page.evaluate(()=>P);
 assert.notEqual(after.knobs[46],before.knobs[46]);
 after.knobs[46]=before.knobs[46];assert.deepEqual(after,before);
 assert.equal(await shifted(),'false');
 await page.click('#pageVOICE');
 assert.deepEqual(await names(),['UNISON','SPREAD','TUNE','B FINE']);
 await page.tap('#shiftKey');
 assert.deepEqual(await names(),['Chord','Voicing','Inversion','Stretch']);
 console.log('Nine keys, held and latched SHIFT, independent displays, guide lookup, captured encoder and VOICE settings passed');
}
async function pickup(page){
 const current=()=>page.evaluate(()=>({
  knobs:[...P.knobs],wiring:{...P.wiring},positions:[...$('metal').querySelectorAll('[data-part=pot],[data-part=fader],[data-part=route]')].map(e=>e.getAttribute('aria-valuenow')),
  legends:[...$('metal').querySelectorAll('text')].map(e=>e.textContent),
 }));
 await page.check('#pickup');
 const start=await current();
 assert.equal(start.positions.length,29);
 for(const [id,title] of [['socket2','MOD 1'],['socket3','A SHP'],['socketcpm','MOD 2'],['pot26','MOD 2']]){
  assert.equal(await page.textContent('#'+id+' text'),title);
 }
 await page.selectOption('#recipe','17');
 const after=await current();
 assert.notDeepEqual(after.knobs,start.knobs);
 assert.deepEqual(after.positions,start.positions);
 assert.deepEqual(after.legends,start.legends);
 assert(await page.isEnabled('#align'));
 for(const [id,i] of [['pot0',0],['level22',22]]){
  const control=page.locator('#'+id),old=start.knobs[i],want=after.knobs[i];
  assert(Math.abs(old-want)>1);
  const dir=old<want?1:-1;
  await control.press(dir===1?'ArrowUp':'ArrowDown');
  assert.equal(+(await control.getAttribute('aria-valuenow')),old+dir);
  assert.equal((await current()).knobs[i],want);
  assert.match(await control.getAttribute('aria-valuetext'),/pick up/);
  await control.press(dir===1?'End':'Home');
  assert.equal((await current()).knobs[i],dir===1?100:0);
 }
 await page.click('#pagePATH');
 const mod=page.locator('#switch-mod');
 assert.match(await mod.getAttribute('aria-valuetext'),/Up.*recalled/);
 await mod.press('ArrowDown');assert.equal((await current()).wiring.mod,1);
 const target=await current();
 await page.click('#align');
 assert.deepEqual((await current()).knobs,target.knobs);
 assert.deepEqual((await current()).wiring,target.wiring);
 assert(await page.isDisabled('#align'));
 await page.click('#barePanel');
 assert.equal(await page.locator('#metal .fitted:visible').count(),0);
 assert(await page.isHidden('#glass'));
 assert.deepEqual((await current()).legends,start.legends);
 await page.click('#barePanel');
 await page.click('#pageWAVE');
 // The displayed parameter map and Init must agree about ownership.
 const ids=await page.evaluate(()=>rackUI.parameterMap().slice(4).flatMap(g=>g.rows.map(r=>r.id)));
 const fixed=await page.evaluate(()=>[...$('metal').querySelectorAll('[data-part=pot],[data-part=fader]')].map(e=>+e.id.match(/\d+/)[0]));
 assert.equal(new Set(ids).size,37);
 assert.deepEqual(ids.sort((a,b)=>a-b),[...Array.from({length:56},(_,i)=>i).filter(i=>![50,51,52,54].includes(i)&&!fixed.includes(i)),160,161,162,163,164,165,166,167]);
 await page.evaluate(()=>{
  P.motion.inputs[2]={src:6,volts:3.75,depth:-77,dest:7};
  P.motion.routes=makeRoutes([[0,6,-60]]);P.trim=-9;P.muted.fill(true);
  P.motion.lfo[0].shape=3;P.motion.env[1].attack=17;P.harmony.chord=3;
 });
 const snapshot=await current();
 const expected=await page.evaluate(ids=>{
  const expected=structuredClone(P),base=digitalInit();
  ids.filter(i=>i<48).forEach(i=>expected.knobs[i]=base.knobs[i]);
  for(const key of ['motion','trim','muted','harmony'])expected[key]=base[key];
  for(const i of [1,2,3,5])expected.muted[i]=P.muted[i];
  expected.motion.inputs=structuredClone(P.motion.inputs);
  return expected;
 },ids);
 await page.click('#initEncoders');
 assert.deepEqual(await page.evaluate(()=>P),expected);
 assert.deepEqual((await current()).positions,snapshot.positions);
 await page.click('#envKey');await page.click('#shiftKey');
 await page.locator('#enc1').press('Home');
 assert.equal(await page.evaluate(()=>P.motion.lfo[0].beats),.125);
 await page.evaluate(()=>{P.motion.lfo[1].sync=0;rackUI.refresh()});
 await page.locator('#enc3').press('End');
 assert.equal(await page.evaluate(()=>P.motion.lfo[1].hz),40);
 await page.click('#initEncoders');
 assert.deepEqual(await page.evaluate(()=>P),expected);
 console.log('Fixed legends, recall without motorisation, pot and fader pickup, encoder edits, lever takeover, alignment and bare view passed');
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output','--mute-audio']});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:950},hasTouch:true,acceptDownloads:true});
  page.setDefaultTimeout(7500);
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  const ready=()=>page.waitForFunction(()=>info.outputs?.length===2048&&traceData);
  const click=id=>page.click('#'+id);
  const option=j=>page.locator('#options button').nth(j).click();
  const state=()=>page.evaluate(()=>P);
  const wave=async()=>{
   const got=page.waitForEvent('download');await click('save');
   const file=await got,b=readFileSync(await file.path());await file.delete();
   assert(b.subarray(44).some(Boolean));return b;
  };
  await page.goto(pathToFileURL(join(__dirname,'../forge.html')).href);
  await ready();await fit(page);
  if(process.argv.includes('--write')){
   await page.waitForTimeout(140);
   await page.screenshot({path:join(__dirname,'../media/forge-panel.png'),clip:{x:0,y:0,width:1440,height:888}});
  }
  await checkPatchBook(page);
  await pathRecall(page);
  await page.reload();await ready();
  await signalFeedback(page);
  await page.reload();await ready();
  await layers(page);
  await page.reload();await ready();
  await pickup(page);
  await page.reload();await ready();
  const initial=await state(),wav=await wave();
  assert.match(await page.getAttribute('#lcd','aria-label'),/^Waves · WAVE/);
  assert.match(await page.getAttribute('#wavePlot','aria-label'),/A · TRI, B · PULSE 33\.5%, C · SIN/);
  await click('play');await page.waitForFunction(()=>running&&workletReady&&info.total>15000);
  await page.evaluate(()=>window.initialNode=playing.node);
  await click('view');
  await click('glass');await click('scopeLarge');
  const frozen=await page.textContent('#measure');
  assert.match(frozen,/Upper/);
  const time=await page.evaluate(()=>info.total);
  await page.waitForFunction(t=>info.total>t+12000,time);
  assert.equal(await page.textContent('#measure'),frozen);
  await page.locator('#scopeLarge').press('ArrowRight');
  assert.notEqual(await page.textContent('#measure'),frozen);
  await click('scopeClose');
  for(const label of ['Stages','Levels','EQ','CV','Routes','Waves','Voice']){
   await click('view');
   assert((await page.getAttribute('#lcd','aria-label')).startsWith(label));
  }
  await click('plugTest');assert.equal(await page.locator('#metal .plug:visible').count(),28);
  await click('plugTest');
  await click('toEditor');await click('toRack');
  assert.deepEqual(await state(),initial);
  assert(await page.evaluate(()=>playing.node===window.initialNode));
  assert((await wave()).equals(wav));
  const choke=await page.evaluate(()=>info.chokeCount);
  await click('chokeKey');await page.waitForFunction(n=>info.chokeCount>n,choke);
  console.log('Seven screen views, cursor, continuous worklet, identical WAV and physical choke passed');
  await click('pagePATH');
  assert.equal(await page.getAttribute('#view','aria-label'),'View · Routes');
  assert.match(await page.getAttribute('#lcd','aria-label'),/^Routes · PATH .*mod C → B → A.*ring Parallel.*drive After Tone.*noise Audio/);
  await click('pageWAVE');
  assert.equal(await page.getAttribute('#view','aria-label'),'View · Waves');
  await click('pot41');await page.locator('.waveKeys button').getByText('Pulse').click();
  await click('pageWAVE');await page.locator('#enc2').press('Home');
  await page.waitForFunction(()=>$('wavePlot').getAttribute('aria-label').includes('PULSE 12.5%, C · SIN'));
  await click('pageWAVE');
  assert(await page.evaluate(()=>P.knobs[0]===25&&P.knobs[41]===100&&P.knobs[42]===0));
  await click('socket12');await option(1);await click('close');
  await click('socket13');await option(2);await click('close');
  assert(await page.evaluate(()=>routeTo(P,41)?.src===8&&routeTo(P,42)?.src===9&&!routeTo(P,0)));
  await click('enc0');await page.locator('#bankKeys button').getByText('Vowel').click();
  assert.equal(await page.locator('#scanPosition,#waveSteps button,#precise').count(),0);
  await click('close');await click('pot0');
  await page.fill('#scanPosition','38');await click('close');
  await click('enc1');await page.locator('#bankKeys button').getByText('Hollow').click();await click('close');
  await page.waitForFunction(()=>$('wavePlot').getAttribute('aria-label').includes('B · HOLLOW'));
  assert(await page.evaluate(()=>P.knobs[43]===2&&P.knobs[44]===3&&P.knobs[0]===38&&routeTo(P,41)?.src===8&&playing.node===window.initialNode));
  const drag=async id=>{
   const {x,y}=await page.evaluate(id=>{const {e:x,f:y}=$(id).getScreenCTM();return {x,y}},id);
   await page.mouse.move(x,y);await page.mouse.down();
   await page.mouse.move(x,y-33,{steps:5});await page.mouse.up();
  };
  await click('pageWAVE');
  for(const [id,i] of [['pot0',0],['level4',4],['enc2',42]]){
   const before=(await state()).knobs[i];
   await drag(id);assert((await state()).knobs[i]>before,id);
  }
  await click('pot25');await page.fill('#precise','1.75');await page.locator('#precise').press('Enter');
  assert.equal((await state()).knobs[25],175);
  await click('socketcpm');await option(2);await page.fill('#depthValue','-28');await click('close');
  await click('socketwet');await option(3);await click('close');
  await click('socketext');await option(3);
  await click('socketchoke');await option(1);
  assert(await page.evaluate(()=>routeTo(P,26)?.src===9&&routeTo(P,26)?.depth===-28&&routeTo(P,15)?.src===6&&P.external===3&&P.choke===1));
  for(const [id,m] of [[14,6],[15,7],[16,1]]){
   await click('socket'+id);assert.equal((await state()).monitor,m);
  }
  await click('pageWAVE');await click('shiftKey');
  await page.locator('#enc3').press('Home');assert.equal((await state()).knobs[29],0);
  await click('pagePATH');await click('enc3');await page.fill('#rackTrim','4.5');await click('close');
  assert.equal((await state()).trim,4.5);
  await click('toEditor');
  assert.equal(await page.getAttribute('#knob25','aria-valuenow'),'175');
  assert.equal(await page.inputValue('#trim'),'4.5');
  await page.locator('#knob4').press('Home');await click('toRack');
  assert.equal(await page.getAttribute('#level4','aria-valuenow'),'0');
  await click('play');
  // Exercise the fixed surface independently of any favourite assignments.
  const edited=await page.evaluate(()=>{
   const seen=new Set();
   function endpoints(node,id){
    for(const [key,limit] of [['Home','aria-valuemin'],['End','aria-valuemax']]){
     node.dispatchEvent(new KeyboardEvent('keydown',{key}));
     const value=id>=165?P.harmony[['voicing','inversion','stretch'][id-165]]:
      id>=160?P.operators[['one','two','bank','shape','slow'][id-160]]:
      id<48?P.knobs[id]:id===48?P.trim:id===55?P.harmony.chord:+!P.muted[id-49];
     if(value!==+node.getAttribute(limit))throw Error(node.id+' failed '+key+' for '+id);
    }
    seen.add(id);
   }
   for(const node of $('metal').querySelectorAll('[data-part=pot],[data-part=fader]'))endpoints(node,+node.id.match(/\d+/)[0]);
   const press=id=>$(id).dispatchEvent(new MouseEvent('click'));
   for(const [name,row] of [
    ['VOICE',[6,7,8,2,55,165,166,167]],
    ['WAVE',[43,44,162,163,45,46,164,29]],
    ['WAVE',[160,161,42,47,9,30,5,39]],
    ['BODY',[31,32,33,14,19,35,36,53]],
    ['PATH',[23,24,10,48,49]]]){
    press('page'+name);
    row.slice(0,4).forEach((id,n)=>endpoints($('enc'+n),id));
    press('shiftKey');row.slice(4).forEach((id,n)=>endpoints($('enc'+n),id));press('shiftKey');
   }
   return seen.size;
  });
  assert.equal(edited,60);console.log('120 endpoints including trim and bypasses, real drags, precision entry, routing and editor sync passed');
  // A retired PLAY map must never move the fixed VOICE settings or erase stored data.
  await page.evaluate(()=>localStorage.setItem('modularcore.forge.play.6','[7,6,6,6,7,6,6,6]'));
  await page.reload();await ready();await click('pageVOICE');
  assert.equal(await page.locator('#pagePLAY,#playMap').count(),0);
  assert.deepEqual(await page.locator('[data-part=encoder]').evaluateAll(nodes=>nodes.map(el=>el.getAttribute('aria-label'))),
   ['UNISON','SPREAD','TUNE','B FINE']);
  assert.equal(await page.evaluate(()=>localStorage.getItem('modularcore.forge.play.6')),'[7,6,6,6,7,6,6,6]');
  await click('recallKey');assert(await page.evaluate(()=>rackUI.library.open));
  await click('pageVOICE');assert(!await page.evaluate(()=>rackUI.library.open));
  await click('rackZoom');assert(await page.evaluate(()=>$('panRail').scrollWidth>$('panRail').clientWidth));
  await click('rackZoom');
  for(const width of [320,375,390,425,600,768,856,950,1080,1130,1280,1650]){
   await page.setViewportSize({width,height:855});
   const overflow=await page.evaluate(()=>[document.body,...document.querySelectorAll('#rackBar,#rackTools,#bench,#rackIO,.socket,header')]
    .filter(x=>x.scrollWidth-x.clientWidth>2).map(x=>[x.id||x.className,x.scrollWidth-x.clientWidth]));
   assert.deepEqual(overflow,[],String(width)+' px '+JSON.stringify(overflow));
  }
  await page.setViewportSize({width:390,height:844});
  await page.tap('#goScreen');await page.tap('#pageVOICE');await page.tap('#pageWAVE');await page.tap('#shiftKey');await page.locator('#enc0').press('End');
  assert.equal((await state()).knobs[45],100);
  await page.tap('#goMix');await page.tap('#pot0');await page.fill('#precise','44');await page.tap('#options button');
  assert.equal((await state()).knobs[0],44);
  await page.goto('about:blank');
  await page.setViewportSize({width:1440,height:950});
  await page.goto(pathToFileURL(join(__dirname,'../forge.html')).href+'#pd');
  await ready();
  if(process.argv.includes('--write')){
   await page.mouse.move(0,0);
   await page.screenshot({path:join(__dirname,'../media/forge-pd.png'),clip:{x:0,y:0,width:1440,height:888}});
  }
  await page.setViewportSize({width:390,height:844});await page.tap('#goScreen');
  const bite=await state();
  assert.equal(bite.monitor,1);
  assert.deepEqual([45,46].map(i=>bite.motion.routes.find(r=>r.dest===i).src),[4,8]);
  assert.match(await page.getAttribute('#wavePlot','aria-label'),/A PD .*B PD /);
  await page.tap('#shiftKey');
  assert.equal(await page.getAttribute('#enc1','aria-label'),'PD B');
  assert.deepEqual(await state(),bite);
  await click('play');await page.waitForFunction(()=>running&&workletReady&&info.total>15000);
  await page.evaluate(()=>window.initialNode=playing.node);
  await page.locator('#enc1').press('Home');
  await page.locator('#enc0').press('End');
  assert.deepEqual((await state()).knobs.slice(45,47),[100,-100]);
  await page.tap('#goMix');await page.tap('#pot41');
  await page.locator('#pdPosition').press('ArrowRight');
  assert.deepEqual((await state()).knobs.slice(45,47),[100,-99]);
  assert.equal((await state()).knobs[41],0);
  assert(await page.evaluate(()=>playing.node===window.initialNode));
  await click('close');await click('play');
  await page.setViewportSize({width:1280,height:844});
  await page.reload();await ready();await click('shiftKey');
  assert.equal(await page.getAttribute('#enc0','aria-label'),'PD A');
  assert.equal(await page.getAttribute('#enc1','aria-label'),'PD B');
  await page.tap('#enc1');await page.fill('#precise','-77');await option(0);
  assert.deepEqual((await state()).knobs.slice(45,47),[18,-77]);
  await page.goto('about:blank');
  await page.goto(pathToFileURL(join(__dirname,'../forge.html')).href+'#guide');
  for(const width of [320,390,680,720,1280]){
   await page.setViewportSize({width,height:820});
   assert(await page.evaluate(()=>$('modal').open&&$('modal').scrollWidth<=$('modal').clientWidth+1&&$('guideGroups').querySelectorAll('[data-setting]').length===66));
  }
  await page.fill('#findSetting','upper trim');
  assert.equal(await page.locator('[data-setting]:visible').count(),1);
  assert(await page.locator('[data-setting="48"]').isVisible());
  await page.fill('#findSetting','Rastouille');
  await page.click('[data-expression="1"] a');
  assert.equal(await page.getAttribute('#exprTab1','aria-pressed'),'true');
  assert.deepEqual(errors,[]);
  console.log('Fixed encoder map, 12 widths, mobile pages, touch entry and local-only resources passed');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
