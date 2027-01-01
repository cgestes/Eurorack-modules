// Run build.mjs first. --write also captures the inputs for fit.py.
const { chromium }=require('playwright-core');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const out=path.resolve(__dirname,'../../../../../tmp/pdfs/core-widths');
const url=pathToFileURL(path.resolve(__dirname,'../../../../prototypes/bambam-widths.html')).href;
const write=process.argv.includes('--write');
const axes=parts=>parts.filter(c=>c.type!=='display').map(c=>[c.type,c.key,c.action,c.slot,c.i,c.j,c.label]);

function geometry(q,ref,extra=[]){
 const {hp,width:w,controls,housing:display}=q;
 const matrix=q.config.flow==='matrix';
 if(!matrix)assert.deepEqual(axes(controls),axes(ref.controls),'Check control order on '+hp);
 const strips=q.config.voice==='mixer';
 const counts=matrix?{pot:strips?25:q.config.pattern==='blend'?24:27,encoder:strips?5:4,key:16,jack:17,display:1}:{pot:22,encoder:5,key:15,jack:16,display:1};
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
 for(const c of pots.filter(c=>matrix||!c.dial)){
   const slim=q.config?.voice==='short'&&!c.dial&&!c.key.startsWith('s');
   const expected=q.config?.pattern&&c.key?.endsWith('levels.0')?8:slim?(/^[2c]/.test(c.key)?8:9):mainCap;
   assert.equal(c.d,expected,hp+' HP '+c.label);
 }
 assert.equal(pots.find(c=>c.key==='b2').label,'Attack');
 assert(controls.some(c=>c.type==='jack'&&c.label==='B ATTACK'));
 if(q.config.flow==='columns')assert(+gaps.pot>=6.85,'Check C Pre-fold clearance to Decay and M1');
 console.log(hp,'HP',w.toFixed(2),'mm. Minimum edge gaps',gaps);
 if(!display)return gaps;
 const face=controls.filter(c=>c.type!=='display');
 // Front envelopes including 10 mm plug bodies, nuts and cap rims.
 for(const a of face){
  for(const b of face)if(a!==b)assert(Math.hypot(a.x-b.x,a.y-b.y)>(a.d+b.d)/2,hp+' '+a.label+' / '+b.label);
  for(const x of matrix?[7.45,w-7.45]:[7.5,7.5+(hp-3)*5.08])for(const y of [3,125.5])assert(Math.hypot(x-a.x,y-a.y)>3+a.d/2);
 }
 // Centred 110 mm window. Rotated Alpha singles, PJ301M12 bounds from
 // hardware/Panel.pretty. Reserve provisional 14 x 15 mm push encoders
 // and 7 x 7 mm switch bodies (9 x 9 for Hit). Include 0.2 mm around TFT.
 const bounds=face.map(c=>{
   let dims;
   if(c.type==='jack'){
     dims=hp===36||c.sideways?[6.25,4.75,7.8,4.75]:[4.75,7.8,4.75,6.25];
   }else if(c.type==='pot'){
     const pinsUp=c.dial==='macro'?!c.pinsDown:c.key.endsWith('levels.0')&&!c.pinsDown;
     dims=pinsUp?[7.15,8.65,7.15,5.1]:[7.15,5.1,7.15,8.65];
   }else if(c.type==='encoder')dims=[7,7.5,7,7.5];
   else dims=new Array(4).fill(c.action==='hit'||(q.config?.pattern&&c.action==='route')?4.5:3.5);
   const [l,t,r,b]=dims;
   return {name:(c.key||c.label)+' @ '+[c.x,c.y],l:c.x-l,t:c.y-t,r:c.x+r,b:c.y+b};
 });
 bounds.push({name:'display',l:display.x-.2,t:display.y-.2,r:display.x+display.w+.2,b:display.y+display.h+.2});
 checkBounds([...bounds,...extra],w,hp);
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
   const parts=[...document.querySelectorAll('#device .effects .control')].map(e=>{
     const {e:x,f:y}=e.closest('svg.face').getScreenCTM().inverse().multiply(e.getScreenCTM());
     const c=m.controls[+e.dataset.n];
     return {x,y,d:+e.dataset.d,name:e.getAttribute('aria-label'),type:c.type,field:c.key,id:c.i,
       send:c.key?.includes('levels.'),sag:sagKeys.includes(c.key),pinsUp:e.dataset.pins==='up'};
   });
   return {q,parts};
 });
 assert.equal(q.hp,64);
 assert.equal(q.width,324.82);
 assert.equal(await page.locator('#device .face').count(),1);
 assert.equal(await page.locator('#device .identity').count(),1);
 assert.equal(await page.locator('#device use[href$="bolt"]').count(),4);
 assert.equal(await page.locator('#link:visible, #partner:visible').count(),0);
 assert.equal(await page.locator('#device [data-type=jack]').count(),29);
 assert.equal(await page.locator('#device .control').count(),q.liveControls.length-1);
 const {pattern,voice,effects}=q.config,pads=pattern==='pads';
 const blend=pattern==='blend',mixer=voice==='mixer';
 const pairs=effects==='inline'||effects==='pairs';
 const moved=voice&&voice!=='columns';
 const compare=blend||moved||effects&&effects!=='columns';
 assert(!q.controls.some(c=>c.action==='hit'));
 assert.equal(await page.locator('#device [aria-label="Hit"],#strike:visible,#scopeHit:visible').count(),0);
 assert(q.controls.some(c=>c.type==='jack'&&c.label==='TRIG'));
 assert.equal(q.config.cap,stagger?10:11);
 const pots=q.controls.filter(c=>c.type==='pot'||c.type==='encoder');
 const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y)-(a.d+b.d)/2;
 const minimum=(a,b)=>Math.min(...a.flatMap(c=>b.filter(d=>c!==d).map(d=>distance(c,d))));
 // Measure the staggered strips again below with the effects and balances.
 const minRim=mixer?9.09:voice==='low'||voice==='short'?8.49:stagger?8.99:7.74;
 assert(minimum(pots,pots)>=minRim);

 const blendPot=p=>/^[012](mix|balance)$/.test(p.field);
 const bounds=parts.map(p=>{
   const {x,y,name,type}=p;
   assert.equal(p.d,type==='jack'?10:type==='key'?({arches:10,weave:9.5,pads:10.8,blend:mixer?9:10}[pattern]||7.5):type==='switch'?8.5:mixer?10:p.sag?13:blend&&blendPot(p)?9:pattern&&p.send?8:q.config.cap);
   const pinsUp=p.pinsUp||p.send&&!(pattern==='weave'&&(pairs||y<78));
   const [l,t,r,b]=type==='pot'?(pinsUp?[7.15,8.65,7.15,5.1]:[7.15,5.1,7.15,8.65]):
     type==='jack'?(pads?[4.75,7.8,4.75,6.25]:[6.25,4.75,7.8,4.75]):type==='switch'?[2.8,4.35,2.8,4.35]:[4.5,4.5,4.5,4.5];
   return {name:type+' '+name,l:x-l,t:y-t,r:x+r,b:y+b};
 });
 const gaps=geometry(q,null,bounds);
 assert(!await page.locator('#device').getByText(/FRACAS|CORE ALONE|LINK OPEN/).count());
 assert.deepEqual(await page.locator('#device svg.face').evaluate(svg=>[svg.viewBox.baseVal.width,svg.viewBox.baseVal.height].map(n=>n.toFixed(2))),['324.82','128.50']);
 assert(+gaps.pot>=minRim&&+gaps.jack>=(pads?3:4.43));
 const by=type=>parts.filter(p=>p.type===type);
 assert.deepEqual(['pot','key','switch','jack'].map(t=>by(t).length),[20,blend?3:6,mixer?4:3,12]);
 assert(minimum(parts,parts)>0);
 const jacks=by('jack'),keys=by('key');
 const dry=q.controls.filter(c=>c.key?.endsWith('levels.0'));
 const across=by('pot'),core=q.controls.filter(c=>c.type==='pot');
 const sends=[...dry,...across.filter(c=>c.send)].sort((a,b)=>a.x-b.x);
 const buttons=[...q.controls.filter(c=>c.action==='route'),...keys].sort((a,b)=>a.x-b.x);
 const near=(a,b)=>assert(Math.abs(a-b)<.001,a+' vs '+b);
 if(blend||pattern==='weave'){
   const [fold,grind,sag,stereo]=by('switch').sort((a,b)=>a.id-b.id);
   near(grind.x-fold.x,mixer?15.6:15);
   near(grind.y,fold.y);
   if(mixer){
     near(fold.x-sag.x,15.6);near(stereo.x-grind.x,15.6);
     near(stereo.y,grind.y);
   }else assert(fold.x-sag.x>20);
 }
 assert.equal(sends.length,blend?0:9);
 assert.equal(buttons.length,blend?6:9);
 if(pattern){
   const allJacks=[...q.controls.filter(c=>c.type==='jack'),...jacks];
   const hardware=[...core,...across,...allJacks,...buttons];
   // A fingertip centred on each individual switch and two small pads
   // either side of each gain knob must fit, including at the seam.
   for(const c of buttons)assert(minimum([{...c,d:16}],hardware.filter(k=>k!==c))>0);
   for(const c of sends)for(const sign of [-1,1]){
     assert(minimum([{x:c.x+sign*(5+c.d/2),y:c.y,d:10}],hardware.filter(k=>k!==c))>0);
   }
   if(blend){
     const pots=across.filter(blendPot);
     assert.equal(pots.length,6);
     for(const [i,key] of keys.entries()){
       const l=pots.find(p=>p.field===i+'mix'),r=pots.find(p=>p.field===i+'balance');
       if(mixer){
         const voiceKey=q.controls.find(c=>c.action==='route'&&c.i===i);
         const drive=core.find(c=>c.key===i+'drive'),level=core.find(c=>c.key==='abc'[i]+'4');
         near(l.x,drive.x);near(voiceKey.x-l.x,9.7);
         near(r.x,level.x);near(key.x-r.x,4.95);
         near(l.y-drive.y,19.1);near(r.y-level.y,19.1);
         near(r.x-l.x,19.25);near(l.y-r.y,4.5);
         if(i)near(key.x-keys[i-1].x,41);
         assert.equal(voiceKey.d,9);
         assert.equal(voiceKey.symbol,'ON');
         near(key.y,voiceKey.y);
         near(key.x-voiceKey.x,14.5);
         // With pins up, check both the ON switch and the Drive pot above.
         assert(l.pinsUp&&!r.pinsUp);
         near(voiceKey.y-l.y-5.1-4.5,1.25);
         near(l.y-drive.y-2*8.65,1.8);
       }else{
         near((l.x+r.x)/2,key.x);
         near(r.x-l.x,19.05);
         assert(key.y<l.y&&l.y===r.y);
       }
     }
     if(mixer){
       const knobs=[...core,...across];
       near(minimum(knobs,knobs),9.1);
       for(const pot of pots){
         const lane=knobs.filter(c=>Math.abs(c.x-pot.x)<.001).sort((a,b)=>a.y-b.y);
         assert.equal(lane.length,4);
         for(const [j,c] of lane.entries()){
           assert.equal(c.d,10);
           if(j)near(c.y-lane[j-1].y,19.1);
         }
       }
       const sub=core.find(c=>c.key==='1subLevel'),mono=q.controls.find(c=>c.action==='monitor');
       const caps=await page.locator('#device [data-type=pot],#device [data-type=encoder]').evaluateAll(nodes=>nodes.map(el=>Number(el.dataset.d)));
       assert.equal(caps.length,41+4+4+1);
       assert(caps.every(d=>d===10));
       const mode=q.controls.find(c=>c.dial==='mode');
       const output=[sub,core.find(c=>c.key==='s1'),core.find(c=>c.key==='s0'),mono,mode,q.controls.find(c=>c.action==='travel')];
       assert(minimum([sub],keys)>9.6,'Sub Level to C FX');
       assert(minimum(output,output)>8.53);
       for(const [i,c] of output.entries()){
         near(c.y,sub.y+(i===1?5.8:i%2?7.5:0));
         assert.equal(c.d,10);
         if(i)near(c.x-output[i-1].x,i<=2?18.4:16.95);
       }
       for(const key of output.slice(3)){
         assert(key.x+9.5<q.width);
         assert(minimum([{...key,d:19}],[...hardware,...output].filter(c=>c!==key))>0);
       }
       assert.equal(across.filter(c=>c.pinsUp).length,3);
       assert(minimum(buttons,allJacks)>=5);
       for(const c of buttons)assert(minimum([{...c,d:19}],hardware.filter(k=>k!==c))>=-.001);
     }
   }else if(pads){
     for(const axis of ['x','y']){
       const coords=[...new Set(buttons.map(b=>b[axis].toFixed(2)))].map(Number).sort((a,b)=>a-b);
       assert.equal(coords.length,3);
       near(coords[1]-coords[0],14.1);
       near(coords[2]-coords[1],14.1);
     }
   }else if(pattern==='arches'){
     assert(minimum(buttons,allJacks)>18);
   }else if(!compare){
     sends.forEach((s,i)=>assert.equal(s.y<buttons[i].y,i%2===1));
   }else{
     if(voice==='low'||voice==='high'||voice==='rows'){
       const lane=['c0','c1','c3','2fold','2drive','c4'].map(k=>core.find(c=>c.key===k));
       for(let i=1;i<6;i++)near(lane[i].x-lane[i-1].x,19);
       if(voice!=='rows')assert(dry.every(c=>c.x>180));
     }
     if(effects!=='columns'){
       const controls=by('pot').filter(p=>!p.sag&&!p.send);
       const processor=prefix=>controls.filter(c=>c.field.startsWith(prefix));
       assert.equal(processor('f').length,6);
       assert.equal(processor('g').length,6);
       assert(Math.max(...processor('f').map(c=>c.y))<Math.min(...processor('g').map(c=>c.y)));
       near(controls.find(c=>c.field==='f5').x,controls.find(c=>c.field==='g5').x);
     }
     if(pairs){
       for(const key of keys){
         const [letter,bank]=key.name.split(' '),p=by('pot').find(c=>c.name===bank+' '+letter);
         near(key.x-p.x,19);
         assert(Math.abs(key.y-p.y)<5);
       }
     }

   }
   for(const a of jacks.filter(c=>c.y<108)){
     assert(jacks.filter(c=>c.y>108).every(b=>Math.abs(a.x-b.x)>5+(pads?1.25:1.5)));
   }
 }else{
   sends.forEach((s,i)=>{
     near(s.y,stagger?76.7:75.75);
     near(buttons[i].x,s.x);
     near(buttons[i].y,stagger?89:88.5);
     if(stagger&&i)near(s.x-sends[i-1].x,19);
   });
   near(minimum(core,across),stagger?9:6.64);
   assert(minimum(keys,jacks)>=2.949);
   near(minimum(across,across),stagger?9:8);
 }
 const macros=core.filter(c=>c.dial==='macro').sort((a,b)=>a.slot-b.slot);
 const screen=q.controls.find(c=>c.type==='display'),h=q.housing;
 const encoders=q.controls.filter(c=>c.dial==='slot');
 assert.equal(encoders.length,4);
 const pages=q.controls.filter(c=>c.action==='page');
 const sockets=q.controls.filter(c=>c.type==='jack');
 assert.equal(pages.length,6);
 const shifts=q.controls.filter(c=>c.action==='shift');
 assert.equal(shifts.length,1);
 assert(pages.every(b=>b.x>shifts[0].x&&b.y===shifts[0].y));
 for(const [i,c] of macros.entries()){
   assert(c.pinsDown&&c.y+c.d/2<h.y);
   near(c.x,screen.x+(i-1.5)*20.5);
   near(c.y,macros[0].y);
 }
 near(minimum(macros,macros),stagger?10.5:9.5);
 near(minimum(encoders,encoders),10.5);
 for(const c of encoders){
   near(c.x,macros[c.slot].x);
   assert.equal(c.d,10);
   assert(c.y-c.d/2>h.y+h.h&&pages.every(b=>b.y-b.d/2>c.y+c.d/2));
 }
 // Keep even the plug bodies clear of the display housing and page keys.
 assert(sockets.every(c=>c.sideways!==pads&&c.x-c.d/2>h.x+h.w));
 const allSockets=pads?sockets:[...sockets,...jacks].sort((a,b)=>a.x-b.x);
 const upper=allSockets.filter(c=>c.y<108),lower=allSockets.filter(c=>c.y>=108);
 assert.deepEqual([upper.length,lower.length],pads?[8,9]:[15,14]);
 assert(lower.every(c=>c.x-c.d/2>Math.max(...pages.map(b=>b.x+b.d/2))));
 upper.forEach((c,i)=>{
   if(pads)near(c.x,(lower[i].x+lower[i+1].x)/2);
   else if(i)near(lower[i-1].x,(upper[i-1].x+c.x)/2);
   assert(lower.every(b=>Math.abs(c.x-b.x)>=b.d/2+1.5),'3 mm cable crosses lower plug');
 });
 assert(minimum(sockets,q.controls.filter(c=>c.type==='key'))>=(pads?2.45:2.94));
 const stereo=[...['s0','s1'].map(key=>core.find(c=>c.key===key)),...sends.slice(0,1)];
 for(const [i,pot] of stereo.entries()){
   if(i&&!pads&&!moved)near(pot.x-stereo[i-1].x,stagger?25.73:75.35/3);
 }
 // Two circular contact pads touch opposite sides of a knob. Include
 // switches, keys and plugs on the full panel, especially above Focus.
 const outputPot=c=>c.key==='1subLevel'||c.key?.startsWith('s');
 const bank=[...core.filter(c=>!c.dial&&!outputPot(c)&&!c.key.includes('levels.')),...across.filter(c=>!c.sag&&!c.send&&!blendPot(c))];
 const hardware=[...q.controls.filter(c=>c.type!=='display'),...across,...parts.filter(c=>c.type!=='pot')];
 assert.equal(bank.length,30);
 function pinch(d,angle,group=bank){
   return group.filter(c=>{
     const pads=[-1,1].map(side=>{
       const radius=side*(c.d+d)/2;
       return {x:c.x+radius*Math.cos(angle),y:c.y+radius*Math.sin(angle),d};
     });
     return minimum(pads,hardware.filter(k=>k!==c))>0;
   }).length;
 }
 const grips=[pinch(10,0),pinch(12,0),pinch(12,Math.PI/4),pinch(12,-Math.PI/4)];
 if(compare){
   const controls=[...bank,...core.filter(outputPot),...across.filter(blendPot)];
   if(mixer){
     const mode=q.controls.find(c=>c.dial==='mode');
     assert.equal(pinch(10,0,[mode]),1,'Mode horizontal grip');
     assert(Array.from({length:36},(_,j)=>j*Math.PI/36).some(a=>pinch(12,a,[mode])),'Mode angled grip');
     const full=[...controls,...across.filter(c=>c.sag)];
     assert.equal(pinch(10,0,full),41);
     const lane=full.filter(c=>c.x<215);
     assert.equal(lane.length,24);
     const upper=lane.filter(c=>!blendPot(c));
     assert.equal(upper.length,18);
     for(const sign of [-1,1])assert.equal(pinch(12,sign*Math.PI/4,upper),18);
     // Turn the grip away from the adjacent key on the lowest pair.
     assert.equal(pinch(12,-55*Math.PI/180,lane.filter(c=>c.field?.endsWith('mix'))),3);
     assert.equal(pinch(12,25*Math.PI/180,lane.filter(c=>c.field?.endsWith('balance'))),3);
   }
   assert.equal(pinch(10,0,controls),mixer?39:blend?38:32,'Horizontal grip on the full panel '+controls.filter(c=>!pinch(10,0,[c])).map(c=>c.name||c.key));
   for(const c of controls)assert(Array.from({length:36},(_,j)=>j*Math.PI/36).some(a=>pinch(12,a,[c])),c.name||c.key);
   console.log(pattern,voice,effects,controls.length,'grips horizontally and at a tested angle');
   return;
 }
 assert.deepEqual(grips,stagger?[30,0,30,30]:[0,0,28,28]);
 console.log('Clear out of 30 at 10 mm horizontal, 12 mm horizontal and both 12 mm diagonals',grips);
 console.log('Dry C to Fold A',distance(sends[2],sends[3]).toFixed(2),'mm');
 console.log('Matrix Fracas min gaps in mm. Caps, plug heads, key to plug',...[minimum(by('pot'),by('pot')),minimum(jacks,jacks),minimum(keys,jacks)].map(v=>v.toFixed(2)));
}
async function signalPaths(page){
  // Every physical pot owns one ADC input, including both circuit names
  // for a shared shaft. Check this against the live 64 HP control model.
  const csv=fs.readFileSync(path.resolve(__dirname,'../../hardware/Strips/Controls.csv'),'utf8');
  const rows=csv.trim().split(/\r?\n/).slice(1).map(s=>s.split(','));
  assert.equal(rows.length,6);
  const inputs=rows.flatMap(([n,...channels],i)=>{
    assert.equal(+n,i);
    assert.equal(channels.length,8);
    return channels;
  });
  assert.deepEqual(inputs.slice(45),['','','']);
  const panel=await page.evaluate(()=>m.controls.filter(c=>c.type==='pot').map(c=>{
    if(c.dial==='macro')return slotLabel(c.slot);
    const key=shaftID(c.key);
    const alt=Object.keys(sharedShafts).find(k=>sharedShafts[k]===key);
    return alt?key+'/'+alt:key;
  }));
  assert.deepEqual(inputs.slice(0,45).sort(),panel.sort());
  const report=await page.evaluate(()=>{
    const same=(a,b,start=0)=>a.length===b.length&&a.subarray(start).every((v,i)=>v===b[start+i]);
    const counts={};
    for(const c of m.controls)counts[c.type]=(counts[c.type]||0)+1;
    const manual=new Set([...m.controls.filter(c=>c.key).map(c=>c.key),...pages.flatMap(pg=>pg.rows.flat()),
      ...selectors.map(s=>'@'+s.field),...['0','1','2'].flatMap(i=>[i+'voiceOn',i+'fxOn'])].map(k=>k&&shaftID(k)));
    const needsAssignment=settings.filter(k=>!manual.has(shaftID(k)));
    const saved=p;
    try{
      p=reference(0);
      set('1anchor',0);set('1mix',100);
      const parked=[get('1subLevel'),get('1anchor')];
      set('1anchor',1);parked.push(get('1subLevel'));
      // Changing a muted lane must not steer the shared folder.
      p=reference(0);p.send.fill(true);p.on[1]=false;
      const a=render(p);
      p.send[1]=false;p.b[1]=0;
      const silentB=same(a.audio,render(p).audio);
      p.on[2]=false;
      const b=render(p);
      p.c[2]=180;p.c[3]=300;
      const silentC=same(b.audio,render(p).audio);
      p.on=[false,false,true];
      const c=render(p);
      p.a[3]=420;
      const silentA=same(c.audio,render(p).audio);
      // With the strike over, the B ramp must converge to the same trace
      // whether C was sent to Fonderie or left dry.
      p=reference(0);p.fonderie=true;p.send.fill(true);
      p.c=[1200,45,0,18,80];p.mods.tail=130;
      const sent=render(p);p.send[2]=false;
      const dry=render(p);
      const expired=same(sent.scope[1],dry.scope[1],rate*.05);
      // At either end of Noise the unused envelope must be inaudible,
      // including its contribution to the shared pitch tracker.
      p.send[2]=true;
      const isolated=[0,100].every(noise=>{
        p.c[1]=noise;
        const key=noise?'metal':'tail';
        p.mods=motionDefaults();
        const a=render(p);
        p.mods[key]=500;
        const b=render(p);
        const other=noise?'tail':'metal';
        p.mods[other]=125;
        const c=render(p);
        p.mods[key]=100;
        const d=render(p);
        return same(a.audio,b.audio)&&same(a.scope[1],b.scope[1])&&same(c.audio,d.audio)&&same(c.scope[1],d.scope[1]);
      });
      p=reference(0);p.on=[false,false,true];p.c=[1200,80,135,240,72];
      const timing=[100,99].map(metal=>{
        p.mods.metal=metal;
        return [render(p).period,render(p,null,false,true).period];
      });
      return {counts,needsAssignment,parked,silentA,silentB,silentC,expired,isolated,timing};
    }finally{p=saved}
  });
  assert.deepEqual(report,{
    counts:{pot:45,key:19,encoder:5,jack:29,switch:4,display:1},
    needsAssignment:[],parked:[100,0,100],
    silentA:true,silentB:true,silentC:true,expired:true,isolated:true,timing:[[.375,.6],[.375,.6]]
  });
  await page.evaluate(()=>choose(0));
  const part=name=>page.locator('#device .control[aria-label="'+name+'"]');
  await part('B Fold / Grind').press('End');
  await part('Bass · attack').press('End');
  await page.waitForFunction(()=>!queued);
  assert.match(await page.textContent('#device .plotArea'),/B ATTACK\s+145 ms/);
  await part('Bass · Voice').click();
  await page.waitForFunction(()=>!queued);
  assert.match(await page.textContent('#device .plotArea'),/B SILENT/);
  await page.evaluate(()=>choose(0));
}

// Exercise the audio path for every assignment, including the alternate
// circuits. A long Close At is indistinguishable from Off on a short hat.
// Check actual L/R samples, including the side signal in stereo distortion.
async function singleVoices(page){
  const result=await page.evaluate(()=>{
    const saved=p;
    try{
      return [0,1,2].map(i=>{
        p=reference(0);
        p.on=p.on.map((_,j)=>i===j);
        p['abc'[i]][4]=85;
        if(i===2)p.c[1]=0;
        p.stereoFX=true;
        p.stereo[0]=100;
        const q=p.channels[i];
        const same=(a,b)=>['left','right'].every(ch=>a[ch].every((v,j)=>v===b[ch][j]));
        const render=()=>renderMix(p);
        const initial=render();
        set(i+'stack',90);set(i+'cents',45);set(i+'pan',100);
        const single=render(),parked=slotText(i+'stack');
        const counts=defs[i+'count'].options.map((_,n)=>{
          set(i+'count',n);
          return q.count;
        });
        set(i+'count',1);
        const three=render(),active=slotText(i+'stack');
        set(i+'count',0);
        return [counts,same(initial,single),same(single,three),same(initial,render()),parked,active,q.cents,q.pan];
      });
    }finally{p=saved}
  });
  for(const row of result)assert.deepEqual(row,[[1,3,5,7,9],true,false,true,'(90%)','90%',45,100]);
}
async function audibleTargets(page){
  const failed=await page.evaluate(()=>{
    const saved=p,bad=[];
    try{
      for(const k of settings){
        p=reference(0);p.bpm=178;p.c=[1300,33,5,120,72];p.a[4]=68;p.b[4]=76;
        p.fonderie=k.startsWith('r');p.splitGrind=k.startsWith('h');
        p.grind[5]=p.fx[5]=48;p.sag=100;p.sagUs=4300;
        for(const [j,c] of p.channels.entries()){
          p.send[j]=true;
          Object.assign(c,{levels:[71,50,50],grind:true,clip:1,shape:1,count:5,stack:45,drive:32,widen:40,sideDrive:25});
          if(j!==2)c.scan={mode:'sweep',start:.2,end:.8,time:65,target:4};
        }
        if(k.endsWith('fxSide')||k==='@sagLink')p.stereoFX=true;
        if(textureGroups.some(g=>g[3].includes(k.slice(1)))&&k[0]==='2'){
          Object.assign(p.channels[2],{comb:75,combDamp:35,bend:18,burst:48,crush:40,filterType:2,envAmt:62});
        }
        linkFracasPots(p);
        if(k.startsWith('1+'))Object.assign(p.mods,{formant:55,slide:1,glide:75,interval:7});
        if(k.startsWith('2+'))Object.assign(p.mods,{attack:24,curve:2,closeat:65,tail:90,metal:75});
        const mix=v=>{set(k,v);return renderMix(p)};
        const a=mix(defs[k].min),b=mix(k==='2+closeat'?32:defs[k].max);
        let diff=0;
        for(const ch of ['left','right']){
          for(let i=0;i<Math.max(a[ch].length,b[ch].length);i++)
            diff=Math.max(diff,Math.abs((a[ch][i]??0)-(b[ch][i]??0)));
        }
        if(!Number.isFinite(diff)||diff<1e-6)bad.push(k);
      }
    }finally{p=saved}
    return bad;
  });
  assert.deepEqual(failed,[]);
  console.log('All 136 settings changed stereo samples on an active route, including the four switches');
}
async function externalDelay(page,part){
  // Double Side opens the shared stereo sends, then returns to the selected voice.
  assert.deepEqual(await page.evaluate(()=>m.controls.filter(c=>c.type==='jack'&&c.output).map(c=>c.label)),
    ['A OUT','B OUT','C OUT','L/M','R','F OUT','G OUT']);
  assert.deepEqual(await page.evaluate(()=>Object.keys(motionDemos)),['2','4','10','11','13']);
  assert.equal(await page.locator('#voiceTools [data-tab]').count(),4);
  await page.click('#voiceTools .vmore');
  for(const [i,letter] of ['A','B','C'].entries()){
    await part('Voice').click();
    await part('Edit '+letter).click();
    assert.deepEqual(await page.evaluate(()=>pageKeys()),[i+'count',i+'stack',i+'cents',i+'pan']);
    assert.deepEqual(await page.evaluate(()=>['shape','pan'].map(k=>controlLocation(edit+k))),[letter+' Tune E3',letter+' Voice E4']);
    for(let n=0;n<3;n++){
      await part('Side').click();
      assert.deepEqual(await page.evaluate(()=>pageKeys()),n===1?['0fxSide','1fxSide','2fxSide','@sagLink']:[i+'widen',i+'sideDrive',null,i===2?'2noiseSide':null]);
    }
  }
  for(const [button,tab] of [['Scan',3],['Scan',0],['Tune',1],['Travel',null]]){
    if(tab===0){
      await part('Edit B').click();
      assert.equal(await page.evaluate(()=>bank),6);
      assert.equal(await page.getAttribute('#voiceTools [data-tab][aria-pressed=true]','data-tab'),'0');
    }
    await part(button).click();
    await part(button).click();
    if(tab===null)assert.deepEqual(await page.evaluate(()=>pageKeys()),['@bpm',null,'r5','1anchor']);
    else assert.equal(await page.getAttribute('#voiceTools [data-tab][aria-pressed=true]','data-tab'),String(tab));
  }
  await page.click('#voiceTools .vmore');
  for(const letter of 'ABC'){
    await part('Edit '+letter).click();
    await part('Voice').click();
    if(letter==='C'){
      await part('Shape').click();
      await part('Shape').click();
      assert.deepEqual(await page.evaluate(()=>pageKeys()),['2filterType','2cutoff','2qRes','2envAmt']);
    }
    for(let i=0;i<2;i++)await part('Travel').click();
    assert.deepEqual(await page.evaluate(()=>pageKeys()),['@bpm',null,'r5','1anchor']);
    assert.match(await page.textContent('#device .screen'),/SETUP/);
  }
  const enc=page.locator('#device [data-type="encoder"]');
  await enc.nth(0).press('End');
  assert.equal(await page.textContent('#tempo'),'260 BPM');
  assert.equal(await enc.nth(1).getAttribute('aria-disabled'),'true');
  await enc.nth(2).press('Home');
  assert.deepEqual(await page.evaluate(()=>['profile' in p,p.ramp[5]]),[false,-18]);
  await part('Shift').click();
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['@bpm',null,'r5','1anchor']);
  // Echo could previously occupy any of the nine slots. Keep every other
  // favourite intact, including those imported from older player versions.
  assert(await page.evaluate(()=>{
    const retired=['0+sendA','1+sendB','2+sendC','0+division','0+feedback','0+highpass','0+lowpass','0+echo'];
    if(targets.length!==75||retired.some(k=>k in defs||targets.includes(k)||k.slice(2) in p.mods))return false;
    if([...levers].some(k=>targets.includes(k)))return false;
    const saved=['b0','a1','c2','1+glide','2+tail','0clip','1shape','2vary','2widen'];
    for(const key of [storeKey,'bambam.strips.v1','bambam.play.v2','bambam.play.v1']){
      for(const [n,retiredKey] of [...retired,...settings.filter(k=>!targets.includes(k))].entries()){
        const i=n%saved.length;
        const map=saved.slice();
        map[i]=retiredKey;
        if(key==='bambam.play.v1')map.splice(5,0,'a0');
        localStorage.setItem(key,JSON.stringify(map));
        const restored=loadSlots();
        localStorage.removeItem(key);
        if(restored.length!==12||restored.some((v,j)=>v!==(i===j||j>=9?home[j]:saved[j])))return false;
      }
    }
    return true;
  }));
  await page.goto(url+'#demo-6');
  await page.waitForFunction(()=>p.name==='Dub tail');
  assert.match(await page.textContent('#soundStrip'),/B OUT to an external delay/);
  await page.goto(url+'#jawbreaker');
  await page.waitForFunction(()=>p.name==='Jawbreaker');
  assert.deepEqual(await page.evaluate(()=>[p.mods.formant,p.fonderie,p.splitGrind,p.channels[1].subLevel]),[94,true,true,92]);
  await page.click('#soundStrip .browse');
  for(const family of ['Frenchcore','Gabber','Brostep']){
    await page.click('#sounds [data-family="'+family+'"]');
    assert.equal(await page.locator('#sounds [data-sound]').evaluateAll(ls=>ls.filter(b=>+b.dataset.sound>=80).length),16);
  }
  await page.click('#sounds [data-sound="127"]');
  await page.click('#s-load');
  assert.deepEqual(await page.evaluate(()=>[p.name,p.mods.formant,"profile" in p,p.sagRoute]),['Afterimage',78,false,2]);
  assert.deepEqual(await page.evaluate(()=>{
    const bad=[];
    for(let i=80;i<soundNames.length;i++){
      p=reference(i);
      for(const k of settings){
        const value=get(k),{min,max}=defs[k];
        if(!Number.isFinite(value)||value<min||value>max)bad.push([i,k,value]);
      }
    }
    return bad;
  }),[]);
  await page.goto(url);
}
async function subAndAssignments(page){
  // Isolate B at the fully wet end. Changing its fundamental must not
  // feed either processor, enter the widening path or bypass the voice mute.
  const analysis=await page.evaluate(()=>{
    choose(0);
    p.solo=1;
    set('1widen',100);set('s0',100);set('s1',20);
    set('1balance',50);set('1mix',100);
    const sub=get('1subLevel'),sends=p.channels[1].levels.slice();
    const wet=renderMix(p);
    set('1subLevel',0);
    const off=renderMix(p);
    set('1subLevel',50);
    const half=renderMix(p);
    set('1voiceOn',0);
    const muted=renderMix(p);
    const peak=a=>a.reduce((v,s)=>Math.max(v,Math.abs(s)),0);
    const same=(a,b)=>a.every((v,i)=>v===b[i]);
    return {sub,sends,signal:peak(wet.audio.map((v,i)=>v-off.audio[i])),
      linear:peak(half.audio.map((v,i)=>v-(wet.audio[i]+off.audio[i])/2)),
      returns:same(wet.send,off.send),side:same(wet.wide,off.wide),
      silent:peak(muted.audio),level:get('1subLevel')};
  });
  assert.deepEqual(analysis.sends,[0,100,100]);
  assert.equal(analysis.sub,100);
  assert(analysis.signal>.1&&analysis.linear<1e-6);
  assert(analysis.returns&&analysis.side);
  assert.equal(analysis.silent,0);
  assert.equal(analysis.level,50);
  await page.evaluate(()=>choose(0));
  await page.click('#parameters');
  await page.waitForSelector('#parameterRows tr');
  assert.equal(await page.textContent('#mapCount'),'136 / 136');
  assert.deepEqual(await page.evaluate(()=>{
    const bad=[],rows=mapRows();
    if(new Set(rows.map(r=>r[2])).size!==settings.length)bad.push('ambiguous name');
    if(document.querySelectorAll('#parameterRows button').length!==targets.length)bad.push('lever assignment');
    const panel=m.controls.filter(c=>c.key).map(c=>c.key);
    for(const k of panel)if(targets.includes(k)||shortcuts.has(k))bad.push(k);
    for(const k of targets)if(!shortcuts.has(k))bad.push(k);
    for(const k of shortcuts.keys())if(!targets.includes(k))bad.push(k);
    for(const el of document.querySelectorAll('#assign select')){
      if([...el.options].some((o,i)=>o.value!==targets[i])||el.length!==targets.length)bad.push(el.id);
    }
    for(const k of settings.filter(k=>!levers.has(k))){
      const {min,max}=defs[k],old=get(k);
      for(const value of [min,max,old]){
        set(k,value);
        if(Math.abs(get(k)-value)>.001||!Number.isFinite(position(k))||/undefined|NaN/.test(format(k)))bad.push(k);
      }
    }
    choose(0);
    return bad;
  }),[]);
  // Cross-check the no-screen list against the actual 64 HP controls, including
  // the alternate functions on the ten shared processor shafts.
  await page.selectOption('#parameterAccess','panel');
  assert.equal(await page.textContent('#mapCount'),'61 / 136');
  assert(await page.isHidden('#destination'));
  const keys=await page.locator('#parameterRows tr:visible').evaluateAll(rows=>rows.map(tr=>tr.dataset.key));
  assert.deepEqual([...keys].sort(),await page.evaluate(()=>{
    const physical=new Set();
    for(const c of m.controls){
      if(c.key)physical.add(c.key);
      if(c.action==='route')physical.add(c.i+(c.j?'fxOn':'voiceOn'));
      if(c.type==='switch')physical.add('@'+selectors[c.i].field);
    }
    for(const [alt,base] of Object.entries(sharedShafts))if(physical.has(base))physical.add(alt);
    return [...physical].sort();
  }));
  const [file]=await Promise.all([page.waitForEvent('download'),page.click('#exportMap')]);
  const csv=fs.readFileSync(await file.path(),'utf8');
  assert.deepEqual(csv.split('\r\n').slice(1).map(line=>line.split('"')[1]),keys);
  await page.selectOption('#parameterSection','SAG');
  assert.equal(await page.textContent('#mapCount'),'3 / 136');
  await page.selectOption('#parameterSection','');
  await page.fill('#findParameter','sub level');
  assert.equal(await page.textContent('#mapCount'),'1 / 136');
  const row=page.locator('#parameterRows [data-key="1subLevel"]');
  assert.equal(await row.locator('button').count(),0);
  assert.match(await row.textContent(),/Panel only/);
  await page.selectOption('#parameterAccess','screen');
  assert(await row.isHidden());
  await page.fill('#findParameter','no matching parameter');
  assert(await page.isDisabled('#exportMap'));
  await page.fill('#findParameter','');
  assert.equal(await page.textContent('#mapCount'),'75 / 136');
  await page.selectOption('#parameterAccess','');
  await page.fill('#findParameter','widen');
  const digital=page.locator('#parameterRows [data-key="1widen"] button');
  await digital.click();
  assert.equal(await page.inputValue('#macros select[data-slot="5"]'),'1widen');
  const knob=page.locator('#device [aria-label="Bass · sub level"]');
  const pointer=()=>knob.locator('.pointer').getAttribute('transform');
  const shaft=await pointer();
  const macro=page.locator('#device [aria-label^="M1 ·"]');
  await macro.press('End');
  await macro.press('Home');
  assert.equal(await page.evaluate(()=>get('1widen')),0);
  assert.equal(await pointer(),shaft);
  await knob.press('Home');
  await knob.press('PageUp');
  await page.waitForFunction(()=>!queued);
  assert.equal(await row.locator('td').nth(3).textContent(),'10%');
  assert.deepEqual(await page.locator('#destination option').allTextContents(),['M1','M2','M3','M4']);
  await page.selectOption('#destination','8');
  await digital.click();
  await page.reload();
  await page.waitForSelector('#device .trace');
  assert.deepEqual(await page.evaluate(()=>[slots[5],slots[8]]),['1widen','1widen']);
  assert.equal(await page.locator('#patches select, #device [aria-label="Play"]').count(),0);
  assert.equal(await page.locator('#device [aria-label="Travel"]').count(),1);
  await page.evaluate(()=>{slots=home.slice();saveSlots()});
}
async function matrixShift(page,board,part){
  // Every editable setting has one page, apart from assignable favourites.
  const shift=part('Shift'),four=board.locator('[data-type=encoder]').nth(3);
  assert.equal(await board.locator('.encoderRow [data-value]').count(),await page.evaluate(()=>pageKeys().filter(Boolean).length));
  assert.deepEqual(await page.evaluate(()=>{
    const enc=m.controls.filter(c=>c.dial==='slot'),bad=[],homes=new Set();
    for(edit=0;edit<3;edit++){
      // Both source types share the same static map. A morph makes Target active.
      const source=get(edit+'shape');
      if(edit<2)set(edit+'shape',0);
      for(const [index,row] of pages[edit].rows.entries()){
        const n=index+1;
        if(!row||edit&&globalPages.includes(n))continue;
        selectBank(n);
        const plain=enc.map(assigned);
        shifted=true;
        const alt=enc.map(assigned);
        if(plain.length!==4||alt.length!==4||alt.slice(0,3).some((k,j)=>k!==plain[j]))bad.push([edit,n,plain,alt]);
        for(const k of [...plain,alt[3]!==plain[3]?alt[3]:null]){
          if(!k)continue;
          if(homes.has(k)||!targets.includes(k)||!Number.isFinite(get(k))||
             !globalPages.includes(n)&&owner(k)!==edit)bad.push([edit,n,k]);
          homes.add(k);
        }
      }
      set(edit+'shape',source);
    }
    for(const k of targets)if(!homes.has(k))bad.push(k);
    edit=1;selectBank(0);drawFace();
    return bad;
  }),[]);
  // A physical keyboard still switches all four Play controls while held.
  for(const [i,[base,alt]] of [['0stack','0widen'],['1stack','1widen'],['2stack','2widen'],['0cents','1cents']].entries()){
    const enc=board.locator('[data-type=encoder]').nth(i);
    const [normal,start,min,max]=await page.evaluate(([a,b])=>[get(a),get(b),defs[b].min,defs[b].max],[base,alt]);
    const up=start===min;
    await enc.press(up?'Shift+End':'Shift+Home');
    assert.deepEqual(await page.evaluate(([a,b])=>[shifted,get(a),get(b)],[base,alt]),[false,normal,up?max:min]);
    await page.evaluate(k=>set(k,defs[k].min),alt);
  }
  await part('Tune').click();
  const gap=await page.evaluate(()=>get('b1'));
  await shift.click();
  assert.equal(await shift.getAttribute('aria-pressed'),'true');
  assert.deepEqual(await page.evaluate(()=>m.controls.filter(c=>c.dial==='slot').map(assigned)),['b0','b1','1shape',null]);
  await part('Edit C').click();
  assert.deepEqual(await page.evaluate(()=>pageKeys()),['2vary','c2','2shape',null]);
  await shift.click();
  assert.match(await board.locator('.encoderRow').textContent(),/C DELAY/);
  const delay=board.locator('[data-type=encoder]').nth(1);
  await delay.click();
  await page.fill('#hz','37');
  await page.press('#hz','Enter');
  assert.deepEqual(await page.evaluate(()=>[get('b1'),get('c2')]),[gap,37]);
  await delay.click({delay:620});
  assert.equal(await page.evaluate(()=>mapping.key),'c2');
  await four.press('Enter');
  assert.equal(await page.evaluate(()=>slots[8]),'c2');
  await part('Edit B').click();
  assert.match(await board.locator('.encoderRow').textContent(),/B GAP/);
  const box=await shift.boundingBox();
  await page.mouse.move(box.x+box.width/2,box.y+box.height/2);
  await page.mouse.down();
  assert(await page.evaluate(()=>shifted));
  await page.waitForTimeout(380);
  await page.mouse.up();
  assert(await page.evaluate(()=>!shifted));
  await part('Voice').click();
  await four.press('Shift+Enter');
  await shift.click();
  assert(await page.evaluate(()=>!mapping&&!shifted&&slots[8]==='c2'));
  await shift.press('Enter');
  await part('Play').click();
  assert(await page.evaluate(()=>library.open&&!shifted&&bank===0));
  await part('Play').click();
  assert(await page.evaluate(()=>!library.open&&!shifted&&bank===0));
  await shift.click();
  await four.press('Enter');
  await four.press('ArrowUp');
  await four.press('Enter');
  assert(await page.evaluate(()=>slots[3]===home[3]&&slots[4]!==home[4]));
  await page.evaluate(()=>{slots=home.slice();saveSlots();selectBank(0);buildMapping();drawFace()});

  // Lift Shift first and keep turning. The drag keeps its original target.
  const cdp=await page.context().newCDPSession(page);
  const touch=(type,...touchPoints)=>cdp.send('Input.dispatchTouchEvent',{type:'touch'+type,touchPoints});
  const center=({x,y,width,height},id)=>({x:x+width/2,y:y+height/2,id});
  const thumb=center(box,1);
  for(const [index,base,alt] of [[3,'0cents','1cents'],[1,'1stack','1widen'],[2,'2stack','2widen']]){
    const finger=center(await board.locator('[data-type=encoder]').nth(index).boundingBox(),2);
    const [normal,start]=await page.evaluate(([base,alt])=>[get(base),get(alt)],[base,alt]);
    await touch('Start',thumb);
    await touch('Start',thumb,finger);
    finger.y-=24;
    await touch('Move',thumb,finger);
    const mid=await page.evaluate(k=>get(k),alt);
    assert(mid>start);
    await touch('End',thumb);
    finger.y-=24;
    await touch('Move',finger);
    assert(await page.evaluate(([k,mid])=>shifted&&get(k)>mid,[alt,mid]));
    await touch('End');
    assert.deepEqual(await page.evaluate(k=>[shifted,get(k)],base),[false,normal]);
  }
  await touch('Start',thumb);
  await touch('End');
  assert(await page.evaluate(()=>shifted),'One tap must toggle Shift exactly once');
  await part('Voice').click();
  assert(await page.evaluate(()=>!shifted));
  await cdp.detach();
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
  assert.deepEqual(await page.evaluate(()=>[flow,matrixStudy.pattern,matrixStudy.voice,matrixStudy.effects]),['matrix','blend','mixer','rows']);
  assert.equal(await page.getAttribute('#finishes [aria-pressed=true]','data-finish'),'bands');
  await matrixGeometry(page);
  // Compare final SVG positions, including nested effects transforms, to the faceplate openings.
  const bands=fs.readFileSync(path.resolve(__dirname,'../../hardware/Bambam-Face/Bands.csv'),'utf8');
  const lcd=await page.evaluate(()=>{
    const study=layout(matrixStudy), glass=study.controls.find(c=>c.type==='display');
    return [study.housing,[glass.x,glass.y,glass.w,glass.h].map(v=>+v.toFixed(3))];
  });
  assert.deepEqual(lcd,[{x:3,y:26.5,w:76.9,h:63.9},[41.45,55.9,70.08,52.56]]);
  const placed=await page.evaluate(()=>[...document.querySelectorAll('#device .control')].map(e=>{
    const {e:x,f:y}=e.closest('svg.face').getScreenCTM().inverse().multiply(e.getScreenCTM());
    const i=+e.dataset.n,c=m.controls[i];
    return [i,c.type,+x.toFixed(3),+y.toFixed(3),+e.dataset.d,c.key||(c.type==='pot'?c.label:'')];
  }).sort((a,b)=>a[0]-b[0]));
  const drilled=bands.trim().split('\n').slice(1).map(row=>{
    const [,i,type,x,y,d,key]=row.split(',');
    return [+i,type,+x,+y,+d,key];
  }).sort((a,b)=>a[0]-b[0]);
  // The P1.2 mechanical reference predates both Stereo FX and Travel.
  // Only those two rows may differ from the original drawing.
  const leverCenters=[[263.9,15.05],[279.5,15.05],[248.3,14.1],[295.1,15.05]];
  const outputCenters={24:[227.4,76.9],23:[245.8,82.7],22:[264.2,76.9],43:[281.15,84.4]};
  const planned=drilled.map(([i,type,x,y,d,key])=>[i,type,...(type==='switch'?leverCenters[i-85]:outputCenters[i]??[x,y]),d,key]);
  planned.push([100,'switch',...leverCenters[3],8.5,'']);
  planned.push([101,'key',315.05,84.4,10,''],[102,'encoder',298.1,76.9,10,'']);
  assert.deepEqual(placed,planned,'Check the two updated rows against the P1.2 reference');

  assert.match(await page.textContent('#reachInfo'),/9\.1 mm vertically and 9\.77 mm within each pair/);
  // The letter beside the screen edits a voice. The two switches at the
  // bottom of the same colour strip play it without changing the editor.
  const keyOnPanel=name=>page.locator('#device .control[aria-label="'+name+'"]');
  await page.click('#plugs');
  await page.click('#repeat');
  await page.waitForFunction(()=>running&&player.current);
  for(const [i,letter] of ['A','B','C'].entries()){
    const voice=keyOnPanel(['Punch','Bass','Texture'][i]+' · Voice');
    const fx=keyOnPanel(letter+' FX');
    const state=()=>page.evaluate(i=>[p.on[i],blendState(p,i).fx,get(i+'mix'),get(i+'balance')],i);
    const [on,wet,mix,balance]=await state();
    await keyOnPanel('Edit '+letter).click();
    assert.deepEqual(await state(),[on,wet,mix,balance]);
    assert.equal(await voice.textContent(),'ON');
    // Both rings stay in their own band. Keep 2 mm to the right of FX.
    for(const button of [voice,fx])assert(await button.evaluate((key,i)=>{
      const band=document.querySelector('#device path[fill="'+voiceFields[i]+'"]');
      const ring=key.querySelector('circle[stroke="'+voiceInk(i)+'"]');
      const r=ring.r.baseVal.value+Number(ring.getAttribute('stroke-width'))/2;
      const intoBand=band.getCTM().inverse().multiply(key.getCTM());
      const inside=(x,y)=>band.isPointInFill(new DOMPoint(x,y).matrixTransform(intoBand));
      for(let deg=0;deg<360;deg+=10){
        const a=deg*Math.PI/180;
        if(!inside((r+.25)*Math.cos(a),(r+.25)*Math.sin(a)))return false;
      }
      return inside(r+2,0);
    },i),letter+' ON and FX must stay inside their colour band');
    await voice.click();
    assert.deepEqual(await state(),[!on,wet,mix,balance]);
    await voice.click();
    await fx.click();
    assert.deepEqual(await state(),[on,!wet,mix,balance]);
    await fx.click();
    assert.deepEqual(await state(),[on,wet,mix,balance]);
    assert.equal(await page.evaluate(()=>edit),i);
  }
  const readOutput=()=>page.evaluate(()=>[get('1subLevel'),mono,get('s0'),get('s1')]);
  const [,sum,width,detune]=await readOutput();
  const sub=keyOnPanel('Bass · sub level');
  await sub.press('Home');
  await keyOnPanel('Mono check').click();
  assert.deepEqual(await readOutput(),[0,!sum,width,detune]);
  await sub.press('End');
  await keyOnPanel('Mono check').click();
  assert.deepEqual(await readOutput(),[100,sum,width,detune]);
  assert(await page.evaluate(()=>running&&patched));
  await page.click('#repeat');
  assert.deepEqual(await page.locator('#device svg.face').evaluate(svg=>[...svg.querySelectorAll('use[href$="bolt"]')].map(e=>{
    const t=svg.getScreenCTM().inverse().multiply(e.getScreenCTM());
    return [t.e,t.f].map(v=>+v.toFixed(2));
  })),[[7.45,3],[7.45,125.5],[317.37,3],[317.37,125.5]]);
  await signalPaths(page);
  await singleVoices(page);
  if(process.argv.includes('--sound'))await audibleTargets(page);
  // Init is independent of demo sound, switches, mixer positions and macro shafts.
  for(const n of [0,80,127]){
    const before=await page.evaluate(n=>{
      choose(n);
      set('1subLevel',37);set('2voiceOn',0);set('0fxOn',0);set('0mix',73);
      set('1balance',23);set('b3',170);set('0+sag',150);
      for(const k of targets)set(k,encoderDefaults()[k]===defs[k].max?defs[k].min:defs[k].max);
      return [settings.filter(k=>!targets.includes(k)).map(k=>get(k)),slots,shafts,preset];
    },n);
    await page.click('#initEncoders');
    assert.deepEqual(await page.evaluate(()=>[settings.filter(k=>!targets.includes(k)).map(k=>get(k)),slots,shafts,preset]),before);
    assert.deepEqual(await page.evaluate(()=>targets.filter(k=>get(k)!==encoderDefaults()[k])),[]);
  }
  await page.evaluate(()=>choose(0));
  await externalDelay(page,keyOnPanel);
  await subAndAssignments(page);
  await page.goto(url+'?core=0');
  await page.waitForSelector('#device .trace');
  assert.equal(await page.isVisible('#finishes'),false);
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
  assert.equal(await byType(36,'encoder').nth(4).getAttribute('aria-disabled'),'true');
  await ctl(36,'Voice').click();
  await byType(36,'encoder').nth(0).press('Shift+Enter');
  await byType(42,'encoder').nth(3).press('Enter');
  assert.equal(await page.evaluate(()=>slots[8]),'0count');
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
  const orient=async flow=>{
    if(await page.locator('#orientations').isHidden())await select(0);
    await page.click('#orientations [data-layout="'+flow+'"]');
  };
  const face=flow=>page.locator('article[data-orientation="'+flow+'"]');
  const snapshot=()=>page.evaluate(()=>JSON.stringify([p,slots,shafts,view,bank,edit]));
  const original=await snapshot();
  for(const mode of ['columns','rows','blocks','matrix','compare']){
    await orient(mode);
    assert.equal(await snapshot(),original);
    assert(await page.evaluate(()=>running));
    assert.equal(await page.locator('#device .fracas,.effects').count(),mode==='compare'?3:1);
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
  const board=matrix.locator('svg.face');
  const fracas=matrix.locator('.effects');
  const fxPointers=()=>fracas.locator('.pointer').evaluateAll(ns=>ns.map(n=>n.getAttribute('transform')));
  const fxShafts=()=>fracas.locator('[data-type=pot]').evaluateAll(ns=>ns
    .filter(n=>!/levels|mix|balance/.test(m.controls[+n.dataset.n].key))
    .map(n=>n.querySelector('.pointer').getAttribute('transform')));
  const positions=await fxPointers(),shafts=await fxShafts();
  assert.equal(shafts.length,14);
  assert.equal(positions.length,20);
  const grip=mode=>page.click('#grip [data-grip="'+mode+'"]');
  await page.click('#repeat');
  await page.waitForFunction(()=>running&&player.current);
  await grip('grid');
  await matrixGeometry(page,false);
  assert.deepEqual(await textClashes(),[]);
  await grip('stagger');
  await page.click('#reach');
  assert.match(await page.textContent('#reachInfo'),/^0\/9/);
  const routeState=await snapshot();
  for(const id of ['arches','weave','pads']){
    await grip(id);
    assert.equal(await snapshot(),routeState);
    assert.deepEqual(await fxPointers(),positions);
    assert(await page.evaluate(()=>running&&player.current&&patched));
    await matrixGeometry(page);
    assert.deepEqual(await textClashes(),[]);
    assert.equal(await matrix.locator('.reach').count(),9);
    assert.match(await page.textContent('#reachInfo'),/^9\/9/);
    await page.selectOption('#padSize','18');
    assert.match(await page.textContent('#reachInfo'),id==='pads'?/^0\/9/:/^9\/9/);
    await page.selectOption('#padSize','20');
    if(id==='arches')assert.match(await page.textContent('#reachInfo'),/^9\/9/);
    await page.selectOption('#padSize','16');
    for(const name of ['Bass → Direct','B Fold','B Grind']){
      const k=part(name),state=await k.getAttribute('aria-pressed');
      await k.click();
      assert.notEqual(await k.getAttribute('aria-pressed'),state);
      await k.click();
      assert.equal(await snapshot(),routeState);
    }
    await page.evaluate(()=>printSheets());
    assert.equal(await page.locator('#sheet .face').count(),1);
    assert.equal(await page.locator('#sheet .reach').count(),0);
  }
  await grip('weave');
  await page.selectOption('#padSize','18');
  for(const voice of ['columns','low','high','short','rows']){
    await page.click('[data-voice="'+voice+'"]');
    for(const effects of ['columns','rows','pairs','inline']){
      await page.click('[data-effects="'+effects+'"]');
      assert.deepEqual(await page.evaluate(()=>[matrixStudy.voice,matrixStudy.effects]),[voice,effects]);
      assert.equal(await snapshot(),routeState);
      assert.deepEqual(await fxPointers(),positions);
      assert(await page.evaluate(()=>running&&patched));
      assert.match(await page.textContent('#reachInfo'),/^9\/9/);
      await matrixGeometry(page);
      assert.deepEqual(await textClashes(),[]);
    }
  }
  await grip('blend');
  await page.click('[data-voice=mixer]');
  await page.click('[data-effects=rows]');
  // Changing the print should leave the live instrument exactly where it was.
  const controlMap=()=>page.locator('#device .control').evaluateAll(nodes=>nodes.map(el=>
    [el.dataset.n,el.getAttribute('transform'),el.querySelector('.pointer')?.getAttribute('transform')]));
  const beforeFinish=await controlMap();
  for(const id of ['signals','etched','original','bands']){
    await page.click('[data-finish="'+id+'"]');
    assert.equal(await page.getAttribute('#finishes [aria-pressed=true]','data-finish'),id);
    assert.equal(await snapshot(),routeState);
    assert.deepEqual(await controlMap(),beforeFinish);
    assert(await page.evaluate(()=>running&&patched));
    assert.deepEqual(await textClashes(),[]);
    await page.evaluate(()=>printSheets());
    for(const root of ['#sheet','#device']){
      const ink=await page.locator(root+' .face').evaluate(svg=>({
        marks:svg.querySelectorAll('.jackMark path').length,
        coloured:tones.every(c=>svg.querySelector('.graduations path[stroke="'+c+'"]')),
        bands:voiceFields.every(c=>svg.querySelector('path[fill="'+c+'"]')),
        motif:voiceWaves.every(d=>svg.querySelector('path[d="'+d+'"]')),
      }));
      assert.deepEqual(ink,{marks:id==='original'?0:24,coloured:['bands','signals'].includes(id),bands:id==='bands',motif:id!=='original'});
    }
  }
  for(const voice of ['mixer','columns','low','high','rows']){
    await page.click('[data-voice="'+voice+'"]');
    for(const effects of ['columns','rows']){
      await page.click('[data-effects="'+effects+'"]');
      assert.deepEqual(await page.evaluate(()=>[matrixStudy.voice,matrixStudy.effects]),[voice,effects]);
      assert.equal(await snapshot(),routeState);
      assert.deepEqual(await fxShafts(),shafts);
      assert(await page.evaluate(()=>running&&patched));
      assert.match(await page.textContent('#reachInfo'),/^6\/6/);
      await matrixGeometry(page);
      assert.deepEqual(await textClashes(),[]);
    }
  }
  assert.equal(await page.evaluate(()=>{
    let count=0;
    for(let n=0;n<soundNames.length;n++){
      const patch=reference(n);
      for(const [i,c] of patch.channels.entries()){
        const active=[c.direct,patch.send[i],c.grind];
        const converted=blendGains(blendState(patch,i));
        if(c.levels.some((v,j)=>converted[j]!== (active[j]?v:0)))throw Error(patch.name+' '+i);
        count++;
      }
    }
    return count;
  }),204*3);
  await page.evaluate(()=>printSheets());
  assert.equal(await page.locator('#sheet .face').count(),1);
  assert.equal(await page.locator('#sheet .reach').count(),0);
  await page.click('#reach');
  await page.click('#plugs');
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
    await grip('blend');
    await page.click('[data-voice=mixer]');
    await page.click('[data-effects=rows]');
    await page.mouse.move(0,0);
    await page.waitForFunction(()=>!queued);
    await matrix.locator('.face').screenshot({path:path.join(out,'matrix.png')});
    await page.emulateMedia({media:'print'});
    await page.pdf({path:path.join(out,'matrix.pdf'),preferCSSPageSize:true,printBackground:true});
    await page.emulateMedia({media:'screen'});
    await page.click('#plugs');
    await page.mouse.move(0,0);
    await matrix.locator('.face').screenshot({path:path.join(out,'matrix-plugs.png')});
    await grip('stagger');
  }else await page.click('#plugs');
  for(const name of ['VEL jack','C DEC jack','SAG','TIME']){
    await matrix.locator('[data-type=jack][aria-label="'+name+'"]').click();
    assert.match(await page.textContent('#detail'),/Proposed/);
  }
  await page.click('#plugs');
  const assignments=await page.evaluate(()=>macroSlots.map(i=>slotName(slots[i]).toUpperCase()));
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
  const beforeEdit=await page.evaluate(()=>bank);
  await part('Edit B').click();
  assert.deepEqual(await page.evaluate(()=>[edit,bank]),[1,beforeEdit]);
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
  assert.equal(await page.evaluate(()=>get('0fold')),1,'The encoder has a separate target and cannot displace the pre-fold pot');
  const waiting=await shaft();
  for(const mode of ['grid','stagger']){
    await grip(mode);
    assert.equal(await shaft(),waiting,'Grip comparison must preserve the pot angle');
    assert.equal(await page.evaluate(()=>get('0fold')),1);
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
  await page.mouse.move(rect.x+rect.width/4,rect.y+rect.height/3);
  await page.mouse.down();
  await page.mouse.move(rect.x+rect.width/2,rect.y+rect.height/3);
  await page.mouse.up();
  assert(await page.evaluate(()=>!$('#reader').open&&Math.abs(cursor/duration()-.5)<.01));
  for(const band of [top,rect,bottom]){
    await page.mouse.click(band.x+band.width/4,band.y+band.height/2);
    assert(await page.evaluate(()=>$('#reader').open&&Math.abs(cursor/duration()-.5)<.01));
    await page.click('#shut');
  }
  await matrixShift(page,board,part);
  await grip('blend');
  await page.evaluate(()=>choose(0));
  const mix=part('B Dry / Dist'),balance=part('B Fold / Grind');
  const gains=()=>page.evaluate(()=>p.channels[1].levels);
  await mix.press('Home');
  assert.deepEqual(await gains(),[100,0,0]);
  await balance.press('End');
  await mix.press('End');
  assert.deepEqual(await gains(),[0,0,100]);
  await part('B FX').click();
  assert.deepEqual(await gains(),[100,0,0]);
  await balance.press('Home');
  await part('B FX').click();
  assert.deepEqual(await gains(),[0,100,0]);
  for(let n=0;n<5;n++){
    await mix.press('PageDown');
    await balance.press('PageUp');
  }
  assert.deepEqual(await gains(),[100,100,100]);
  await page.waitForFunction(()=>!queued);
  assert.match(await board.locator('.screen').textContent(),/DRY 100  F 100  G 100/);
  const blendPositions=await fxPointers();
  for(let i=0;i<2;i++)await sw.nth(i).click();
  assert.deepEqual(await fxPointers(),blendPositions);
  await part('Bass · Voice').click();
  assert.equal(await page.evaluate(()=>p.on[1]),false);
  await grip('weave');
  await page.click('#unmute');
  assert.equal(await page.evaluate(()=>p.on[1]),true);
  await grip('blend');
  await drag(mix,-130);
  assert.deepEqual(await gains(),[0,100,100]);
  assert.equal(await page.locator('#link').isVisible(),false);
  await page.click('[data-voice=mixer]');
  assert.deepEqual(await gains(),[0,100,100]);
  await page.emulateMedia({media:'print'});
  await page.evaluate(()=>printSheets());
  const printed=await page.locator('#sheet .face').evaluateAll(ns=>ns.map(n=>[n.getBoundingClientRect().width,n.getBoundingClientRect().height].map(a=>Math.round(a*25.4/96*10)/10)));
  assert.deepEqual(printed,[[324.8,128.5]]);
  assert.deepEqual(errors,[]);
  console.log('Offline Chrome passed. 4 finishes, 5 widths, 20 Weave and 10 Blend combinations, Matrix pickup and routing, 4 Fracas pairings, audio, knobs, assignment, numeric entry, mobile and print.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
