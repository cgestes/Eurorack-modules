// Retain the hit areas and pointer captures across SVG repaints. All action
// bindings use the panel model, including its four- and five-slot variants.
const reader=$('#reader'),values=$('#readerValues');
function bindReader(){
 const pages=$('#readerPages'),voices=$('#readerVoices');
 pages.replaceChildren();voices.replaceChildren();
 // Use the physical control indices and order. The same activate() handles
 // consecutive presses, layer changes and Travel on both surfaces.
 function addKey(c,parent,label,icon){
   const el=document.createElement('button');
   el.textContent=label;el.setAttribute('aria-label',label);
   el.className='control';el.dataset.action=c.action;
   el.dataset.n=m.controls.indexOf(c);el.dataset.icon=icon;
   el.onclick=device.onclick;
   parent.append(el);
   return el;
 }
 const keys=action=>m.controls.filter(c=>c.action===action);
 for(const c of keys('shift'))addKey(c,pages,c.label,'⇧');
 for(const c of keys('page'))addKey(c,pages,c.label,[c.label==='Travel'?'↝':'▶︎','V','S','↗︎','↔︎','T'][c.i]);
 for(const c of keys('edit')){
   const key=addKey(c,voices,'Edit '+letters[c.i],letters[c.i]);
   key.style.setProperty('--led',tones[c.i]);
 }
 for(const c of keys('view'))addKey(c,voices,c.label,'↻');
 for(const [dial,row] of [['slot',$('#readerSlots')],['macro',$('#readerMacros')],['mode',$('#readerMode')]]){
   row.replaceChildren();
   if(dial==='macro'&&!matrixActive())continue;
   for(const c of m.controls.filter(d=>d.dial===dial)){
     const el=document.createElement('div');
     el.className='control';el.tabIndex=0;el.setAttribute('role','slider');
     el.dataset.n=m.controls.indexOf(c);
     row.append(el);
   }
 }
}
function showReader(){
 const trace=$('#device .trace')||$('.scope .trace');
 if(!trace)return;
 $('#reader svg').replaceChildren(trace.cloneNode(true));
 for(const key of reader.querySelectorAll('button.control')){
   const c=m.controls[key.dataset.n];
   if(c.action!=='view')key.setAttribute('aria-pressed',lit(c));
 }
 $('#readerMode').hidden=!travel.open;
 for(const el of values.querySelectorAll('.control')){
   const c=m.controls[el.dataset.n],k=assigned(c);
   if(c.dial==='slot')syncSlotAccess(el,c);
   const d=dialState(c);
   const name=c.dial==='mode'?'Travel mode':c.dial==='macro'?slotLabel(c.slot)+' · '+slotName(k):displaySlot(c.slot)[0];
   el.setAttribute('aria-label',name||c.label+' · Inactive');
   el.setAttribute('aria-valuemin',d.min);el.setAttribute('aria-valuemax',d.max);
   el.setAttribute('aria-valuenow',c.dial==='macro'?get(k):d.v);
   el.setAttribute('aria-valuetext',c.dial==='mode'?travel.selection():c.dial==='macro'?slotText(k):displaySlot(c.slot)[1]);
 }
 readerHint();
}
function readerHint(){
 const family=encoderCycle(physicalPage(bank));
 const trail=family.map(n=>n===bank?'['+pageTitle(n,edit)+']':pageTitle(n,edit)).join('  ·  ');
 $('#readerHelp').textContent=library.open?'Slide to browse · Press 2 to load · Hold 2 to audition · '+pageName(0)+' exits':travel.open?'Slide or tap the mode name · Travel again for Setup':
   learning()?'Tap M1–M4 on the bottom row to assign':
   mapping?'Slide to assign · Tap to save · Shift cancels':
   cursor!==null?'Drag to measure · Tap cursor to release':
   trail+(travel.available()&&bank===setupPage?'   /   Shift + Travel → Recall':
     matrixActive()&&shiftTarget()?'   /   ⇧4 '+slotName(shiftTarget()):'');
}
function openReader(){
 if(reader.open)return;
 hoverTime=null;rebuild();bindReader();showReader();reader.showModal();updateCursor();
}
$('#openReader').onclick=openReader;
$('#initEncoders').onclick=initEncoders;
$('#shut').onclick=()=>reader.close();
reader.onclose=()=>{
 hoverTime=null;updateCursor();
 if(mapping){selectBank(bank);drawFace()}
};
bindMatrixShift(reader);
for(const event of ['pointerdown','pointermove','pointerup','pointercancel','lostpointercapture','keydown']){
 values.addEventListener(event,device['on'+event]);
}
values.oncontextmenu=e=>e.preventDefault();
values.addEventListener('wheel',e=>{
 const c=target(e);
 if(!c||drags.size||e.ctrlKey||!e.deltaY)return;
 e.preventDefault();
 const d=dialState(c);
 modify(c,d.v-Math.sign(e.deltaY)*(d.unit||1));
 if(c.dial==='slot'&&!learning())delayedReturn();
},{passive:false});

// A tap on the panel opens the reader. A drag on either trace still
// measures time, even if a live edit has replaced the original SVG.
for(const host of [device,$('.scope svg'),$('#reader svg')]){
 const panel=!reader.contains(host);
 function timeAt(e,trace){
   const point=new DOMPoint(e.clientX,e.clientY).matrixTransform((trace.querySelector('.plotArea')||trace).getScreenCTM().inverse());
   return duration()*clamp((point.x-leftEdge)/span);
 }
 host.addEventListener('pointerdown',e=>{
   const trace=e.target.closest('.trace');
   if(!trace||e.button!==0||scrub)return;
   if(trace.classList.contains('travelTrace')){if(panel)openReader();return}
   host.setPointerCapture(e.pointerId);
   const t=timeAt(e,trace);
   scrub={host,panel:trace.closest('article')||host,id:e.pointerId,x:e.clientX,y:e.clientY,
     tap:panel,release:cursor!==null&&Math.abs(cursor-t)<duration()*.02,start:t};
   hoverTime=null;
   if(!panel){cursor=t;updateCursor();readerHint()}
 });
 host.addEventListener('pointermove',e=>{
   if(scrub?.host===host&&scrub.id===e.pointerId){
     if(scrub.tap&&Math.hypot(e.clientX-scrub.x,e.clientY-scrub.y)<5)return;
     scrub.tap=false;
     const trace=scrub.panel.querySelector('.trace');if(trace)cursor=timeAt(e,trace);
     if(Math.abs(cursor-scrub.start)>duration()*.01)scrub.release=false;
   }else if(e.pointerType==='mouse'&&cursor===null&&!drags.size){
     const trace=e.target.closest('.trace');
     if(!trace&&hoverTime===null)return;
     hoverTime=trace&&(!matrixActive()||e.target.closest('.plotArea'))?timeAt(e,trace):null;
   }else return;
   updateCursor();
 });
 host.addEventListener('pointerup',e=>{
   if(scrub?.id!==e.pointerId)return;
   if(scrub.tap)openReader();
   else if(scrub.release){cursor=hoverTime=null;updateCursor();if(!panel)readerHint()}
 });
 host.addEventListener('pointerleave',()=>{hoverTime=null;updateCursor()});
 host.addEventListener('lostpointercapture',e=>{if(scrub?.id===e.pointerId)scrub=null});
 host.addEventListener('keydown',e=>{
   if(!e.target.closest('.trace'))return;
   if(e.target.closest('.travelTrace')){
     if(panel&&e.key==='Enter')openReader();
     return;
   }
   const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:1,ArrowDown:-1}[e.key];
   if(panel&&e.key==='Enter'){e.preventDefault();openReader();return}
   if(delta)cursor=clamp((cursorTime()??0)+delta*(e.shiftKey ? .01 : .001),0,duration());
   else if(e.key==='Home')cursor=0;
   else if(e.key==='End')cursor=duration();
   else if(e.key==='Enter'||e.key===' ')cursor=null;
   else return;
   e.preventDefault();hoverTime=null;updateCursor();if(!panel)readerHint();
 });
}
device.addEventListener('click',e=>{if(e.target.closest('.compactScreen'))openReader()});
