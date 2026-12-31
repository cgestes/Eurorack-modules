// Retain the hit areas and pointer captures across SVG repaints. All action
// bindings use the panel model, including its four- and five-slot variants.
const reader=$('#reader'),values=$('#readerValues');
const readerKey=(action,i=-1,j=-1)=>m.controls.find(c=>c.action===action&&c.i===i&&c.j===j);
function bindReader(){
 const key=(parent,action,label,i,j)=>{
   const c=readerKey(action,i,j);
   if(!c)return;
   const el=document.createElement('button');
   el.textContent=label;el.dataset.action=action;
   el.className='control';el.dataset.n=m.controls.indexOf(c);
   el.onclick=()=>{if(!drags.size)activate(readerKey(action,i,j))};
   parent.append(el);
   return el;
 };
 const voices=$('#readerVoices'),pages=$('#readerPages'),transport=$('#readerTransport');
 voices.replaceChildren();pages.replaceChildren();
 for(const button of transport.querySelectorAll('.control'))button.remove();
 key(transport,'monitor','Mono');
 key(pages,'shift','Shift');
 for(const i of [0,5,4,1,2,3])key(pages,'page',names[i],i);
 for(let i=0;i<3;i++){
   const col=document.createElement('div'),sends=document.createElement('div');
   col.style.setProperty('--led',tones[i]);
   key(col,'edit','Edit '+letters[i],i);
   sends.className='sends';
   const labels=blendActive()?['ON','FX']:['D','F','G'];
   labels.forEach((s,j)=>{
     const button=key(sends,'route',s,i,j);
     if(button)button.title=letters[i]+' · '+(blendActive()?s:routeNames[j]);
   });
   col.append(sends);voices.append(col);
 }
 key(voices,'sub','B sub');
 for(const [dial,row] of [['slot',$('#readerSlots')],['macro',$('#readerMacros')]]){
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
 $('#readerPatch').textContent=$('#preset').selectedOptions[0]?.textContent||'';
 for(const key of reader.querySelectorAll('button.control')){
   const c=m.controls[key.dataset.n];
   key.setAttribute('aria-pressed',!!lit(c));
   if(c.action==='shift'){
     key.textContent=mapping?'Cancel':'Shift';
     key.setAttribute('aria-label',key.textContent);
   }
 }
 for(const el of values.querySelectorAll('.control')){
   const c=m.controls[el.dataset.n],k=assigned(c);
   const d=dialState(c);
   const name=c.dial==='macro'?slotLabel(c.slot)+' · '+slotName(k):displaySlot(c.slot)[0];
   el.setAttribute('aria-label',name);
   el.setAttribute('aria-valuemin',d.min);el.setAttribute('aria-valuemax',d.max);
   el.setAttribute('aria-valuenow',c.dial==='macro'?get(k):d.v);
   el.setAttribute('aria-valuetext',c.dial==='macro'?slotText(k):displaySlot(c.slot)[1]);
 }
 readerHint();
}
function readerHint(){
 $('#readerHelp').textContent=learning()?'Tap M1–M4 on the bottom row to assign':
   mapping?'Slide to choose the assignment · Tap again to save':
   cursor!==null?'Drag the trace to measure · Tap the cursor to release':
   'Slide a value to edit · Hold a bottom value to assign';
}
function openReader(){
 if(reader.open)return;
 hoverTime=null;rebuild();bindReader();showReader();reader.showModal();updateCursor();
}
$('#openReader').onclick=openReader;
$('#readerPrev').onclick=()=>$('#prevPatch').click();
$('#readerNext').onclick=()=>$('#nextPatch').click();
$('#nextView').onclick=()=>nextView();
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
