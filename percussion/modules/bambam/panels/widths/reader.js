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
 voices.replaceChildren();
 for(const group of ['#readerGlobal','#readerLocal','#readerExtra'])$(group).replaceChildren();
 pages.querySelector('[data-action=shift]')?.remove();
 for(const button of transport.querySelectorAll('.control'))button.remove();
 key(transport,'monitor','Mono');
 key(transport,'travel','Travel');
 const shift=key(pages,'shift','Shift');
 // The preview strip is another hit area for the same Shift key.
 const other=$('#readerOther');
 if(shift){
   other.dataset.n=shift.dataset.n;
   other.onclick=shift.onclick;
 }
 // Unlike the six physical keys, every available page has its own button.
 for(const n of [...globalPages,...voicePages]){
   const el=document.createElement('button');
   el.textContent=n===14?'Mod':pageTitle(n,edit);
   if(n===14)el.setAttribute('aria-label',names[n]);
   el.dataset.page=n;
   el.onclick=()=>{
     if(drags.size)return;
     previousPage=-1;
     openEncoderPage(n);
     drawFace();
     inspect(readerKey('page',physicalPage(n)));
   };
   $(globalPages.includes(n)?'#readerGlobal':n<=4?'#readerLocal':'#readerExtra').append(el);
 }

 if(travel.available()){
   const moves=document.createElement('button');
   moves.id='readerMoves';moves.textContent='Moves';
   moves.onclick=()=>{if(!drags.size)travel.toggle()};
   $('#readerGlobal').append(moves);
 }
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
 $('#readerPatch').textContent=$('#preset').selectedOptions[0]?.textContent||'';
 for(const key of $('#readerDock').querySelectorAll('button.control')){
   const c=m.controls[key.dataset.n];
   key.setAttribute('aria-pressed',!!lit(c));
   if(c.action==='travel')key.textContent=$('#stageTravel span').textContent;
   if(c.action==='shift'){
     key.textContent=mapping?'Cancel':'Shift';
     key.setAttribute('aria-label',key.textContent);
   }
 }
 $('#readerMoves')?.setAttribute('aria-pressed',travel.open);
 $('#readerMode').hidden=!travel.open;
 const layer=letters[edit]+' · '+layers[edit];
 $('#readerLayerName').textContent=layer;
 $('#readerPages').style.setProperty('--led',tones[edit]);
 for(const el of reader.querySelectorAll('[data-page]')){
   const n=+el.dataset.page;
   el.hidden=!availablePage(edit,n);
   el.setAttribute('aria-pressed',!travel.open&&bank===n);
   if(n===3)el.textContent=pageTitle(n,edit);
 }
 const other=$('#readerOther');
 other.hidden=!matrixActive()||!!mapping;
 if(!other.hidden){
   other.classList.toggle('base',shifted);
   other.setAttribute('aria-pressed',shifted);
   const labels=travel.open?[0,1,2,3].map(i=>travel.control(i,!shifted).title):
     encoderRowKeys(edit,bank,!shifted).map(slotName);
   const caption=(shifted?'Main':'Shift')+' · '+labels.join(' · ');
   if(other.getAttribute('aria-label')!==caption){
     other.setAttribute('aria-label',caption);
     other.replaceChildren(...labels.map((label,i)=>{
       const item=document.createElement('span');
       item.textContent=(shifted?'E':'⇧')+(i+1)+' '+label;
       return item;
     }));
   }
 }
 for(const el of values.querySelectorAll('.control')){
   const c=m.controls[el.dataset.n],k=assigned(c);
   const d=dialState(c);
   const name=c.dial==='mode'?'Travel mode':c.dial==='macro'?slotLabel(c.slot)+' · '+slotName(k):displaySlot(c.slot)[0];
   el.setAttribute('aria-label',name);
   el.setAttribute('aria-valuemin',d.min);el.setAttribute('aria-valuemax',d.max);
   el.setAttribute('aria-valuenow',c.dial==='macro'?get(k):d.v);
   el.setAttribute('aria-valuetext',c.dial==='mode'?travel.selection():c.dial==='macro'?slotText(k):displaySlot(c.slot)[1]);
 }
 readerHint();
}
function readerHint(){
 $('#readerHelp').textContent=travel.open?'Slide the mode name or tap to step · Shift for fades, FX and flip':learning()?'Tap M1–M4 on the bottom row to assign':
   mapping?'Slide to choose the assignment · Tap again to save':
   cursor!==null?'Drag to measure · Tap cursor to release':
   !matrixActive()?'Slide a value to edit · Hold a bottom value to assign':
   'Slide a value to edit · Tap strip to swap';
}
function openReader(){
 if(reader.open)return;
 hoverTime=null;rebuild();bindReader();showReader();reader.showModal();updateCursor();
}
$('#openReader').onclick=openReader;
$('#readerInit').onclick=$('#initEncoders').onclick=initEncoders;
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
