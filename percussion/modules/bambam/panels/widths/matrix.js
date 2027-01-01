// One front, one set of four rack mounts and one set of patch points.
const fxOrigin=213.36;
const matrixPitch=20.5;
const matrixBase=at42({
 hp:64,flow:'matrix',title:'Matrix',
 inset:5.25,top:26.5,encoder:[matrixPitch,100.25],encoderCap:10,macroY:16.1
});
const matrixGrid={
 ...matrixBase,
 copy:'A, B and C repeat under Dry, Fold and Grind. Turn a send, then tap its letter to switch the path without losing its level.',
 test:'Hold M3 and change pages. Try Shift and encoder 4 together. Patch VEL, Clock and Trigger, then pull the middle plug.',
 cap:11,x:110.2,pitch:18.75,rows:[19.1,37.85,56.6],stagger:0,
 stereoPitch:75.35/3,sendY:75.75,keyY:88.5
};
// Keep the twelve staggered lanes on one pitch across the face.
const sendPitch=19;
const matrixStagger={
 ...matrixBase,
 copy:'Four pots above the waveform and four encoders below. Tap Shift to keep the alternate row active, or hold it for a temporary change.',
 test:'Hold Shift with your left thumb while turning encoder 4. Try the Side key with TRIG and the upper CV row patched.',
 cap:10,x:107.59,pitch:sendPitch,rows:[14.7,33.7,52.7],stagger:5,
 stereoPitch:25.73,sendY:76.7,keyY:89
};
let matrixStudy=matrixStagger;
function setGrip(id){
 if(!Object.hasOwn(routeStudies,id))id='stagger';
 const previous=matrixStudy;
 matrixStudy=id==='weave'||id==='blend'?weaveSelection(id):routeStudies[id];
 syncWeave();
 for(const b of document.querySelectorAll('[data-grip]'))b.setAttribute('aria-pressed',b.dataset.grip===id);
 // Only redraw the hardware. Keep the playing patch and all physical wipers.
 if(matrixActive()&&p){
   if(previous.pattern!==matrixStudy.pattern||previous.voice!==matrixStudy.voice){
     for(const drag of drags.values())clearTimeout(drag.timer);
     drags.clear();
     lastDial=null;
     m=model(large,true);

     buildMapping();
   }
   drawFace();
   defaultHint();
 }
}
const matrixActive=()=>flow==='matrix';
let shifted=false,shiftPress=null,releaseShift=false,keyShift=false;
const turningEncoder=()=>[...drags.values()].some(d=>d.c.dial==='slot');
const pageSlot=i=>shifted?shiftedPlay[i]:i;
const matrixAssignHelp='Press 1–4 for M1–M4 or Shift to cancel.';
function resetMatrixShift(){
 releaseShift=false;
 if(!matrixActive()){keyShift=false;shiftPress=null}
 if(shiftPress)shiftPress.used=true;
 shifted=!!(keyShift||shiftPress);
}
function setMatrixShift(on,index){
 if(!matrixActive())return;
 // Rebuilding the panel replaces the focused SVG encoder. Restore it
 // so Shift followed by arrows continues on that encoder.
 if(index===undefined&&device.contains(document.activeElement))
   index=document.activeElement.closest('.control')?.dataset.n;
 shifted=on;
 lastDial=null;
 drawFace(index);
 inspect(m.controls.find(c=>c.action==='shift'));
}
function toggleMatrixShift(index){
 if(mapping){
   selectBank(bank);
   drawFace(index);
   defaultHint();
 }else setMatrixShift(!shifted,index);
}
// Hold the row until a turn, assignment or numeric edit is complete.
function finishShift(){
 if(releaseShift&&!shiftPress&&!keyShift&&!turningEncoder()&&!mapping&&!$('#number').open){
   releaseShift=false;
   setMatrixShift(false);
 }
}
window.addEventListener('keydown',e=>{
 if(e.key!=='Shift'||e.repeat||e.ctrlKey||e.metaKey||!matrixActive()||shifted||mapping||turningEncoder()||
    e.target.closest?.('input,textarea,select,[contenteditable=true]')||
    document.querySelector('dialog[open]:not(#reader)'))return;
 keyShift=true;
 setMatrixShift(true);
});
window.addEventListener('keyup',e=>{
 if(e.key==='Shift'&&keyShift){
   keyShift=false;releaseShift=true;finishShift();
 }
});
window.addEventListener('blur',()=>{
 if(shiftPress||keyShift){
   shiftPress=null;keyShift=false;releaseShift=true;finishShift();
 }
});
function bindMatrixShift(host=device){
 host.addEventListener('pointerdown',e=>{
   const c=target(e);
   if(shiftPress&&c?.dial==='slot')shiftPress.used=true;
   // A second finger does not generate a click. Read the key while Shift
   // is still held, and capture on the host across the panel repaint.
   if(shiftPress&&e.pointerType==='touch'&&!e.isPrimary&&
      ['page','edit','view'].includes(c?.action)&&!turningEncoder()){
     e.preventDefault();
     host.setPointerCapture(e.pointerId);
     shiftPress.used=true;
     activate(c);
     return;
   }
   if(c?.action!=='shift'||e.button!==0)return;
   e.preventDefault();
   host.setPointerCapture(e.pointerId);
   if(shiftPress||turningEncoder()||keyShift)return;
   if(mapping){toggleMatrixShift();return}
   shiftPress={id:e.pointerId,start:e.timeStamp,used:shifted};
   if(!shifted)setMatrixShift(true);
 },true);
 // Redrawing the face replaces the original touch target. Keep the second
 // finger on the encoder and ignore the tap click synthesized after release.
 host.addEventListener('touchstart',e=>{
   if(shiftPress&&e.cancelable&&target(e)?.dial==='slot')e.preventDefault();
 },{passive:false});
 host.addEventListener('click',e=>{
   if(e.detail&&target(e)?.action==='shift')e.stopPropagation();
 },true);
 function release(e){
   if(shiftPress?.id===e.pointerId){
     releaseShift=e.type!=='pointerup'||shiftPress.used||e.timeStamp-shiftPress.start>=350;
     shiftPress=null;
   }
   finishShift();
 }
 for(const event of ['pointerup','pointercancel','lostpointercapture'])host.addEventListener(event,release);
 host.addEventListener('keydown',finishShift);
 $('#number').addEventListener('close',finishShift);
}
const matrixKeys=['0fold','1fold','0levels.0','1levels.0','2levels.0'];
// Save the physical position when another control takes over a fixed pot.
// The two versions of an effect have different ranges on the same shaft.
const panelWipers=new Map();
const sharedShafts=Object.fromEntries(fracasPots.flatMap(([,classic,,order],bank)=>
 order.map((j,i)=>['rh'[bank]+i,(classic==='fx'?'f':'g')+j])));
const shaftID=k=>sharedShafts[k]||k;
const physicalPosition=k=>matrixActive()?(panelWipers.get(shaftID(k))??position(k)):position(k);
function recallWipers(){
 panelWipers.clear();
 for(const k of matrixKeys)panelWipers.set(k,position(k));
}
function holdWiper(k){
 if(!matrixActive()||panelWipers.has(shaftID(k)))return;
 const fixed=m.controls.find(c=>c.type==='pot'&&c.key&&shaftID(c.key)===shaftID(k));
 if(fixed)panelWipers.set(shaftID(k),position(fixed.key));
}
function wiper(c){
 return matrixActive()&&panelWipers.has(shaftID(c.key));
}
const wiperValue=k=>shaftValue(k,physicalPosition(k));
function turnWiper(k,value){
 const old=wiperValue(k),target=quantize(get(k),resolution(k));
 const next=clamp(quantize(value,resolution(k)),defs[k].min,defs[k].max);
 if((target-old)*(target-next)<=0){
   set(k,next);
   panelWipers.delete(shaftID(k));
 }else panelWipers.set(shaftID(k),shaftPosition(k,next));
}
function wiperText(k){
 const delta=quantize(get(k),resolution(k))-wiperValue(k);
 return (delta>0?'→ ':delta<0?'← ':'')+format(k);
}
Object.assign(jackInfo,{
 CLOCK:'Quarter-note clock for Gap and glide. Without a clock, use the internal tempo. At 200 BPM, a 65% Gap lasts 195 ms.',
 'A OUT':'Mono punch after envelope and local drive, before Dry / Dist or either processor.',
 'B OUT':'Mono processed bass before Dry / Dist and clean sine correction. Sub Level does not change this output.',
 'C OUT':'Mono texture after envelope and local drive, before Dry / Dist or either processor.',
 VEL:'Proposed velocity CV. Sample at Trig and scale the three voice envelopes together before Dry, Fold and Grind. No CV is simulated.',
 'C DEC':'Proposed C Decay CV for open and closed hats or short and ringing tails. It scales both the metal and noise decays. No CV is simulated.',
 SAG:'Proposed amount CV for both SAG followers. The route switch still selects the Fold insertion point. No CV is simulated.',
 TIME:'Proposed time CV for both SAG followers. Short for a bite, long to follow the tail. No CV is simulated.'
});
const cvRow=['GAP','A SWP','A POS','B ATTACK','B POS','C RING','C DEC','WIDTH'];
const patchRow=['TRIG','VEL','CLOCK','V/OCT','A OUT','B OUT','C OUT','L/M','R'];
function matrixParts(pot,button,sockets){
 for(const k of matrixKeys){
   const i=+k[0];
   if(blendActive()&&k.endsWith('levels.0'))continue;
   pot(0,0,k,tones[i],k.endsWith('fold')?'Pre-fold':'Dry '+letters[i]);
 }
 button(0,0,7,'Mono','monitor',cool);
 button(0,0,8.4,'Shift','shift',amber);
 sockets(89,204.5,[...cvRow,...patchRow]);
}
// All fifteen CVs are on the top row. Put insert inputs together, then
// the stems, effect taps and the stereo pair in order across the bottom.
const jackPitch=15.6;
const cvX=i=>97.59+jackPitch*i;
const audioX=i=>cvX(i+.5);
function matrixJacks(q){
 if(q.config.pattern==='pads')return;
 for(const jack of q.controls.filter(c=>c.type==='jack')){
   const cv=cvRow.indexOf(jack.label);
   const id=patchRow.indexOf(jack.label);
   jack.x=cv<0?audioX(id<4?id:id<7?id+3:id+5):cvX(cv);
 }
}
// In Strips the extra space between pairs is for the next voice's ON key.
const matrixX=(j,s)=>s.x+(s.stripPitch?Math.floor(j/2)*s.stripPitch+(j%2)*s.pitch:j*s.pitch);
const matrixY=(r,j,s)=>s.rows[r]+(j%2)*s.stagger;
const matrixDialX=(i,screen)=>screen.x+(i-1.5)*matrixPitch;
const keyX=88.2;
function arrangeMatrix(q,find,place,control){
 const rows=[
  ['a2','a3','b2','b3','c0','c1'],
  ['0scan.start','0fold','1scan.start','1fold','c3','2fold'],
  ['0drive','a4','1drive','b4','2drive','c4']
 ];
 const s=q.config,screen=q.controls.find(d=>d.type==='display');
 rows.forEach((row,r)=>row.forEach((k,j)=>{
   place(find(k),matrixX(j,s),matrixY(r,j,s),s.cap,s.stagger||s.voice==='mixer'?7.8:8.48);
 }));
 // Leave the larger grid caps below the diagonal grip on A/B Drive.
 const stereoY=s.stagger?s.sendY:77;
 for(let i=0;i<2;i++)place(find('s'+i),matrixX(3,s)-(2-i)*s.stereoPitch,stereoY,s.cap,7.8);
 if(!blendActive())for(let i=0;i<3;i++)place(find(i+'levels.0'),matrixX(3+i,s),s.sendY,s.cap,s.stagger?7.8:8.05);
 for(const d of q.controls){
   if(d.dial==='macro'){
     d.pinsDown=true;
     place(d,matrixDialX(d.slot-pageSize,screen),s.macroY,s.cap,s.stagger?7.8:8.48);
   }
   if(d.type==='jack'){
     // Sideways PJ301M12s. Upper cables fall between lower plug bodies.
     const cv=cvRow.indexOf(d.label),col=cv<0?patchRow.indexOf(d.label):cv+.5;
     place(d,stepX(89,204.5,col,patchRow.length),cv<0?113.5:100.7,10);
     d.sideways=true;
   }
   if(d.dial==='slot')place(d,matrixDialX(d.slot,screen),d.y,s.encoderCap);
   if(d.action==='page')place(d,screen.x+11.3*([0,5,1,2,3,4].indexOf(d.i)-2),113.5,6.8);
   if(d.action==='edit')place(d,s.editX??keyX,32.8+11*d.i,8.2);
   if(d.action==='route')place(d,matrixX(3+d.i,s),s.keyY,7.5);
 }
 place(control('shift'),screen.x-3*11.3,113.5,8.4);
 place(control('view'),s.editX??keyX,65.7,7.6);
 if(s.voice!=='mixer')place(control('sub'),keyX,77,7.6);
 place(control('monitor'),keyX,88.3,7.6);
 if(s.pattern)routeCore(q,find,control);
 if(s.voice==='mixer')mixerControls(s,find,control,q.controls.find(c=>c.dial==='mode'));
 else if(s.voice&&s.voice!=='columns')weaveCore(q,find,control,rows);
 matrixJacks(q);
}
function matrixArt(study,screen){
 const {pitch,stagger,rows}=study;
 const mixer=study.voice==='mixer';
 let s='';
 if(study.voice&&!['columns','mixer'].includes(study.voice))s+=weaveCoreArt(study);
 else{
   for(let i=0;i<3;i++){
     const x=matrixX(i*2,study)+pitch/2;
     const rail=stagger&&finish==='etched';
     const offset=Math.sign(stagger)*(finish==='original'?3:mixer?7.5:6.05);
     s+=voiceTag(i,x+offset,mixer?10.86:stagger||finish==='original'?11.3:10.45);
     const tilt=Math.atan2(stagger,pitch)*180/Math.PI;
     for(const y of rows)s+=voiceLink(i,x,y+stagger/2,tilt,rail);
     if(rail)for(const y of rows.slice(0,-1))s+=stripTrace(i,x,y+12.5+Math.min(0,stagger),stagger<0);
     if(!mixer&&i<2)s+=MA.path('M'+(x+pitch)+' 10V65',.23);
   }
   if(study.pattern){
     s+=mixer?mixerArt(study):MA.path('M'+(study.x-pitch/2)+' 10V65',.23)+routeArt(study.pattern,true);
   }else{
     s+=MA.path(stagger?'M98.09 10V65 M155.09 70V91':'M100.6 10V65 M157 69V91',.22);
     s+=stagger?MA.wave(100,67.55,111,.42,3):MA.wave(102,66.6,109,.42,3);
     s+=MA.node(matrixX(3,study)-1.5*study.stereoPitch,stagger?study.sendY:77);
   }
 }
 const railX=study.editX??keyX;
 s+=MA.wrap(railX,0,MA.path('M-5 20.8h10 M-5 '+(mixer?75.45:60.6)+'h10',.22));
 s+=MA.type(railX,25.9,'EDIT',2.45);
 for(let i=0;i<4;i++){
   const x=screen.x+(i-1.5)*screen.w/4;
   s+=line(matrixDialX(i,screen),25.5,x,screen.y-screen.h/2-1.55,MA.gold,.24);
 }
 return s;
}
function matrixLegend(c){
 if(matrixStudy.voice==='mixer'&&['monitor','travel'].includes(c.action)){
   return MA.ring(c.d/2+.24,MA.white,.27)+txt(0,c.legendY,c.label.toUpperCase(),2.62,MA.white);
 }
 if(c.action==='route'&&matrixStudy.pattern)return MA.ring(c.d/2+.24,voiceInk(c.i),.23);
 if(c.action==='edit'&&coloured())return MA.ring(c.d/2+.24,voiceInk(c.i),.26);
 if(c.action==='route'||c.action==='edit')return '';
 if(c.action==='shift')return MA.ring(4.65)+txt(0,6.97,'SHIFT',2.4,MA.gold);
 if(c.action==='page')return txt(0,6.97,c.label.toUpperCase(),2.36,MA.white);
 return txt(0,c.legendY??6.45,c.label.toUpperCase(),2.21,MA.white);
}
// The scope uses a 760 × 432 viewBox. Leave the existing 86-unit
// encoder row at the bottom, and give the rest of the width to the plot.
const macroHeight=78;
function macroRail(){
 let s=rect(0,0,760,macroHeight,'#102727',5)+line(0,macroHeight,760,macroHeight,'#436563',2);
 for(let i=0;i<4;i++){
   const slot=i+pageSize,k=slots[slot],x=190*i;
   const name=slotName(k).toUpperCase(),dir=pickup(slot),color=slotColor(k);
   if(i)s+=line(x,7,x,macroHeight-7,'#355251',2);
   s+=labelAt(x+10,29,'M'+(i+1),amber,21);
   s+=labelAt(x+47,29,name,color,Math.min(21,133/(.61*name.length)));
   const value=slotText(k);
   s+=labelAt(x+15,63,dir?dir>0?'→':'←':'•',dir?amber:mint,25);
   s+=labelAt(x+47,63,value,cream,Math.min(26,133/(.61*value.length)));
 }
 return '<g class="macroRail" pointer-events="none">'+s+'</g>';
}
function matrixScope(plot){
 return '<g class="plotArea" transform="translate(0 '+macroHeight+') scale(1 '+(346-macroHeight)/346+')">'+plot+'</g>'+macroRail();
}
function matrixEncoderRow(){
 let s=rect(0,346,760,86,'#0e2426',6)+line(0,346,760,346,'#436563',2);
 for(let i=0;i<4;i++){
   const [title,value,color]=displaySlot(i),x=190*i;
   const alt=shifted&&!learning();
   if(i)s+=line(x,355,x,424,'#355251',2);
   if(alt){
     s+=rect(x+3,349,184,80,'#43341c',5)+line(x+4,348,x+186,348,amber,4);
     s+=labelAt(x+10,378,'⇧',amber,24);
   }
   s+=txt(x+(alt?106:95),377,title,Math.min(22,(alt?142:172)/(.61*title.length)),alt?amber:color);
   s+=txt(x+95,416,value,Math.min(30,172/(.61*value.length)),cream,'','middle','data-value="'+i+'"');
 }
 return '<g class="encoderRow">'+s+'</g>';
}
function inspectWiper(c,info){
 if(wiper(c)&&wiperValue(c.key)!==quantize(get(c.key),resolution(c.key))){
   const dir=wiperValue(c.key)<get(c.key)?'clockwise':'counterclockwise';
   info.value=wiperText(c.key);
   info.help='Turn '+dir+' to pick up the current value. The sound holds until the pointer catches up.';
 }
}
function panelReadout(dial){
 const k=dial.key;
 if(blendActive()&&blendField(k)&&!wiper(dial))return blendReadout(+k[0]);
 const name=k.includes('levels.')?letters[+k[0]]+' '+routeNames[+k.at(-1)]:slotName(k);
 return name.toUpperCase()+'  '+(wiper(dial)?wiperText(k):format(k));
}
function matrixHelp(c){
 if(c.type==='jack'&&c.label==='MOTION'&&p.fonderie)return {name:'Motion',value:'Input',help:'Modulate Fonderie’s threshold movement from 0 to 100%. The Motion control shares a knob with Classic Focus.'};
 if(c.type==='jack'&&c.label==='FOLD'&&p.fonderie)return {name:'Fold',value:'Input',help:'Modulate the depth of the Fonderie ramp before Bite and Heat.'};
 if(edit===2&&c.action==='page'){
   const tips={1:'Press Voice twice for Material, Damping, Inharm and Vary.',
     2:'Press Shape twice for Filter, Cutoff, Resonance and Env. Shift + 4 sets sweep time.',
     4:'Shift + 4 sets Air side. Press Side twice for FX Side and SAG Link.',
     5:'Vary, Delay, Stack and Detune. Ring sets pitch. Press Tune twice for modulation.'};
   if(tips[c.i])return {name:names[c.i],value:physicalPage(bank)===c.i?names[bank]:'Texture',help:tips[c.i]};
 }
 if(blendActive()){const info=blendHelp(c);if(info)return info}
 if(c.action==='shift')return {name:'Shift',value:mapping?'Cancel':shifted?'On':'Off',
   help:mapping?'Cancel the assignment.':'Shift · '+encoderRowKeys(edit,bank,true).map(slotName).join(' · ')+'. Hold or tap to latch. Changing pages releases Shift.'};
 if(c.dial==='slot'&&learning())return {name:'Assign to M'+(c.slot+1),value:slotName(mapping.key),help:matrixAssignHelp};
 if(c.action==='page'&&c.i===5)return {name:'Tune',value:bank===7?'Glide':layers[edit],help:edit===1?
   'Pitch, Gap, Stack and Detune. Shift for Pitch mode, Interval, Glide and Voices. Press Tune again for Glide.':
   'Pitch, Sweep, Stack and Detune. Shift for Source, Clip, Spread and Voices.'};
 if(c.action==='page'&&c.i===4)return {name:'Side',value:bank===stereoPage?'Stereo FX':layers[edit],help:'One press edits Widen, Side Drive and Spread. Press Side twice for A, B and C FX Side and SAG Link. Shift + 4 adjusts Air Side.'};
 if(c.action==='page'&&c.i===1)return {name:'Voice',value:layers[edit],help:'Source, voice count, stack and detune. Use Shift + 1 for Spread.'};
 if(c.action==='page'&&c.i===0)return {name:'Play',value:physicalPage(bank)===0?pageTitle(bank,edit):'Favorites',
   help:bank===setupPage?'Tempo, Profile and Bite Cut. Shift for A, B and C clip and SAG Link.':
     bank===mixPage?'Shift for A, B and C FX Side and SAG Link. Press Play again for Setup.':
     'Shift for four more favourites. Press Play twice for Mix and three times for Setup.'};
 if(c.action==='page'&&c.i===3&&edit<2)return {name:'Scan',value:bank===6?'Vowels':layers[edit],
   help:'Mode, '+(p.channels[edit].shape>=brownShape?'Spread':'Target')+', End and Time. Shift for Source, Stack, Detune and Clip.'+(edit===1?' Press Scan twice for Vowels.':'')};
 if(c.action==='travel')return {name:'Travel',value:travel.name(),help:'Tap to launch, cancel or release. Press Mode to edit Travel.'};
 if(c.dial==='mode')return {name:'Travel mode',value:travel.selection(),help:'Turn to choose the next move. Press to open or close Travel. Only Travel launches the move.'};
 if(travel.dial(c)){
   const d=travel.control(c.slot);
   return {name:d.title,value:d.text,help:d.help};
 }
 if(c.action==='monitor')return {name:'Mono check',value:mono?'Mono':'Stereo',help:'Listen to the center sum. The stereo settings stay in place.'};
 if(c.action==='edit'&&!mapping)return {name:'Edit '+letters[c.i],value:layers[c.i],help:'Switch voices on the current page and Shift row. Global controls stay in place.'};
 if(matrixKeys.includes(c.key)){
   const k=c.key,dry=k.endsWith('levels.0');
   return {name:dry?letters[+k[0]]+' · Dry':layers[+k[0]]+' · pre-fold',value:format(k),
     help:fieldInfo(k)+(dry?' Tap the matching letter to switch this path.':'')};
 }
}
function matrixTitle(){
 return [matrixStudy.title,matrixStudy.voiceTitle,matrixStudy.fxTitle,panelFinishes[finish][0]].filter(Boolean).join(' · ');
}
function printMatrix(){
 const caps=matrixStudy.voice==='mixer'?stripGaps(matrixStudy)+'.<br>All pots and encoders use 10 mm caps. ON and FX use 9 mm caps.':
   matrixStudy.voice==='short'?'Use 9 mm on A and B, 8 mm on C and the sends.':
   blendActive()?'Use 9 mm caps on both balances per voice.':'Check the selected knobs and switches with real plugs.';
 $('#sheet').innerHTML=`<div class="proof matrixSheet">
   <div class="row micro"><b>MODUL.ARCORE &nbsp; / &nbsp; BAMBAM &nbsp; / &nbsp; 64 HP</b><span>3U &nbsp; / &nbsp; ${wHP(64).toFixed(2)} × 128.50 mm</span></div>
   <div class="row heading"><h3>${matrixTitle()}</h3><span>One faceplate &nbsp; / &nbsp; A3 landscape</span></div>
   <div style="width:${wHP(64)}mm">${vector('proof64',false,false,0,layout(matrixStudy))}</div>
   <div class="row footnote"><p><b>${matrixStudy.test}</b><br>${caps}<br>Print at 100% and check the scale before trying real knobs and cables.</p>
   <div class="scale"><span class="micro">Scale check</span><div class="line"></div><small>50 mm between end marks</small></div></div></div>`;
 const t=$('#sheet .trace');if(t)refreshCursor(t,cursor);
}
