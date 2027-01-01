// Nominal dimensions in mm. Glass coordinates are offsets from the housing,
// from the front views on page 4 of the three Newhaven drawings.
const coreStudies=[
 {hp:48,title:'Full scope',size:'4.3″',outer:[105.5,67.2],glass:[5.23,4.18,95.04,53.86],
  top:9.75,inset:2.7,x:11.2,pitch:18.5,rows:[19,41,63],encoder:[19.008,85.25],
  copy:'Keep the big waveform. Width and FX Detune move to the ends of A and B. B Sub, View and Hit sit beside the performance pots.',
  test:'Press Tune with the jacks patched. Try changing pages while turning the fifth encoder.'},
 {hp:42,title:'Wide grip',size:'3.5″',outer:[76.9,63.9],glass:[3.41,3.12,70.08,52.56],
  top:9.85,inset:3,x:25.3,pitch:20,rows:[19.5,41.5,63.5],encoder:[16.75,82.5],
  copy:'Stack Edit and Dry on the left. Main pots sit 20 mm apart and M1–M4 keep their 15 mm caps. The waveform is narrower.',
  test:'Tap B Edit and B Dry separately. Turn M4 while reaching for View, then read the five Tune values.'},
 {hp:36,title:'Double patch row',size:'2.8″',outer:[69.2,50],glass:[3.05,3.4,57.6,43.2],
  top:10.8,inset:2.8,x:20.1,pitch:16.4,rows:[17.95,36.55,55.15],encoder:[15.9,72.1],
  copy:'Stagger the jacks to leave room for plugs. The letter keys edit each layer and D toggles Dry. Try reading five values on the small screen.',
  test:'Reach the page keys over a full set of plugs. Check the five labels and the two buttons at the start of each row.'},
 {hp:54,title:'Scope',size:'4.3″',copy:'The current reference has wide performance spacing and a full waveform. The proposed display housing projects 1.23 mm past the right edge.',
  test:'Compare the M row and upper screen with 48 HP. This drawing retains the original housing overhang.'},
 {hp:40,title:'Compact',size:'Status only',copy:'The original Compact lists five values vertically. Its waveform is in the browser below the panel.',
  test:'Compare the vertical readout with the waveform and horizontal encoder values on 42 HP.'}
];
// The same panel, display, encoder row and jacks for all three listening tests.
const arrangements=[
 {flow:'rows',title:'Rows',copy:'The original 42 HP study. Follow each voice from left to right. Width and FX Detune sit at the ends of A and B.',
  test:'Move from A to B while turning both Decay knobs. Try changing pages with a hand on M4.'},
 {flow:'columns',title:'Columns',copy:'Follow a single voice downward to its Level and Dry key. The four performance pots form a square beside the screen.',
  test:'Turn all three Levels in sequence. Hold M1 while reaching for M3. Check access to C Pre-fold.'},
 {flow:'blocks',title:'Voice blocks',copy:'Edit and Dry sit above each voice. Drive and Level form the bottom pair in every block. Width and FX Detune have their own column.',
  test:'Turn Drive and Level together, then hit Dry. Try M4 beside Hit with all the jacks patched.'}
];
const at42=a=>({...coreStudies.find(s=>s.hp===42),...a});
// Leave 17.85 mm between C Decay and Pre-fold, and room for M1 to the right.
const columnX=i=>9.7+28.8*i;
function arrange(q,find,place){
 const {flow}=q.config;
 const c=q.controls,control=(action,i)=>c.find(d=>d.action===action&&(i===undefined||d.i===i));
 const macros=c.filter(d=>d.dial==='macro');
 const knob=(k,x,y)=>{const pot=find(k);place(pot,x,y,pot.d,8.65)};
 if(flow==='matrix'){
   arrangeMatrix(q,find,place,control);
 }else if(flow==='columns'){
   const voice=[['a2','a3','0scan.start','0drive','a4'],['b2','b3','1scan.start','1drive','b4'],['c0','c1','c3','2drive','c4']];
   voice.forEach((v,i)=>{
     const x=columnX(i);
     v.forEach((k,r)=>knob(k,x,17.9+18.2*r));
     place(control('edit',i),x+14.4,17.9,8);
     place(control('route',i),x+14.4,90.7,8);
   });
   knob('2fold',columnX(2)+17.85,54.3);
   place(control('sub'),columnX(1)+14.4,54.3,8);
   knob('s0',102.4,17.9);knob('s1',122.25,17.9);
   place(control('hit'),102.4,39,11);place(control('view'),122.25,39,8);
   macros.forEach((d,i)=>place(d,102.4+19.85*(i%2),62+24*Math.floor(i/2),13,10.45));
 }else if(flow==='blocks'){
   for(let i=0;i<3;i++){
     const x=10.4+38*i;
     place(control('edit',i),x,14.4,7.4);
     place(control('route',i),x+19,14.4,7.4);
     knob(['a2','b2','c0'][i],x,30.25);
     knob(['a3','b3','c1'][i],x+19,30.25);
     knob(['0scan.start','1scan.start','c3'][i],x+(i===0?9.5:0),49.25);
     knob(i+'drive',x,68.25);
     knob(['a4','b4','c4'][i],x+19,68.25);
   }
   knob('2fold',105.4,49.25);
   place(control('sub'),67.4,49.25,8);
   knob('s0',124.4,18.75);knob('s1',124.4,40.5);
   place(control('view'),124.4,62.25,8);
   place(control('hit'),124.4,89.2,11);
   macros.forEach((d,i)=>place(d,14.4+28.6*i,89.2,15,11.07));
 }
}
function voiceArt(q){
 const {flow}=q.config;
 if(flow==='matrix')return matrixArt(q.config,q.controls.find(c=>c.type==='display'));
 let out='';
 if(flow==='columns'){
   for(let i=0;i<3;i++){
     const x=columnX(i)+14.4;
     out+=MA.type(x,35,letters[i],5.4)+MA.type(x,39.3,layers[i].toUpperCase(),2.26);
     out+=MA.wave(x,65,16,.56,4,90);
     if(!i)out+=MA.wave(x,44,16,.56,4,90);
     out+=MA.path('M'+(i===2?92.6:x+6.6)+' 10V99',.25);
   }
   out+=MA.wave(94.6,50.7,35.4,.75,4)+MA.node(112.325,62)+MA.node(112.325,86);
 }else if(flow==='blocks'){
   for(let i=0;i<3;i++){
     const x=19.9+i*38;
     out+=MA.type(x,16.3,letters[i],5.05)+MA.type(x,21,layers[i].toUpperCase(),2.26);
     out+=MA.path('M'+(x+19)+' 10V77',.23);
     out+=MA.node(x,68.25);
   }
   out+=MA.wave(2.4,78.42,110,.48,3);
   for(const x of [28.7,57.3,85.9])out+=MA.node(x,89.2);
 }else{
   const {hp,config:s}=q,small=hp===36,wide=hp===48;
   for(const [i,y] of s.rows.entries()){
     if(wide)out+=MA.type(3,y+1.6,letters[i],4.8);
     else out+=MA.path('M'+(small?12.4:16.5)+' '+(y-8.6)+'v17.2',.25);
     if(!small&&i<2)out+=MA.wave(2,y+10.85,wide?90:111,.5,3);
   }
   const x=s.x+4.5*s.pitch;
   out+=MA.path('M'+x+' 10V'+(s.rows[1]+9.35),.25);
   if(wide)out+=MA.path('M112.2 10V73',.24);
   const ms=q.controls.filter(c=>c.dial==='macro');
   for(let i=1;i<4;i++)out+=MA.node((ms[i-1].x+ms[i].x)/2,ms[i].y);
   out+=MA.wave(2,small?65.45:75.12,small?90:wide?130:112,.46,3);
 }
 return out;
}
let solo=0,focusPanel=1,flow="rows";
const stepX=(start,end,i,n)=>start+(end-start)*i/(n-1);
function layout(s){
 const {hp}=s,matrix=s.flow==='matrix',base=model(hp!==40,matrix);
 const controls=base.controls.filter(c=>c.plate===0);
 const plate=base.plates[0],w=wHP(hp);
 const result={...base,controls,plates:[plate],hp,width:w,config:s};
 if(matrix)result.liveControls=base.controls;
 if(!s.outer)return result;
 Object.assign(plate,{hp,w});
 const [bw,bh]=s.outer,[offsetX,offsetY,sw,sh]=s.glass;
 const housing=result.housing={x:matrix?s.inset:w-s.inset-bw,y:s.top,w:bw,h:bh};
 const sx=housing.x+offsetX+sw/2,sy=s.top+offsetY+sh/2;
 const small=hp===36,wide=hp===48;
 const mainCap=small?10:11;
 const setAt=(c,x,y,d,legendY)=>Object.assign(c,{x,y,d,legendY});
 const pots=[['a2','a3','0scan.start','0drive','a4','s0'],
             ['b2','b3','1scan.start','1drive','b4','s1'],
             ['c0','c1','c3','2fold','2drive','c4']];
 const locate=key=>controls.find(c=>c.key===key);
 pots.forEach((row,i)=>row.forEach((key,j)=>{
   setAt(locate(key),s.x+s.pitch*j,s.rows[i],mainCap,small?8.05:9);
 }));
 for(const c of controls){
   if(c.type==='display')Object.assign(c,{x:sx,y:sy,d:sw,w:sw,h:sh});
   if(c.dial==='macro'){
     const i=c.slot-pageSize;
     if(wide)setAt(c,14+24*i,85.8,15);
     else if(small)setAt(c,26+19.5*i,77,12,10);
     else setAt(c,31.25+24*i,85.8,15);
   }
   if(c.dial==='slot')setAt(c,sx+(c.slot-2)*s.encoder[0],s.encoder[1],10);
   if(c.action==='route'||c.action==='edit'){
     const editKey=c.action==='edit';
     if(wide)setAt(c,editKey?130:118.6,s.rows[c.i],7.4);
     else setAt(c,small?7.05:7,s.rows[c.i]+(editKey?-1:1)*(small?5.05:5.5),small?6.6:7);
   }
   if(c.action==='page'){
     const j=[0,5,1,2,3,4].indexOf(c.i);
     if(wide)setAt(c,142+17.45*j,97.35,6.6);
     else if(small)setAt(c,109+13.2*j,84.6,6.8);
     else setAt(c,134+13.8*j,95.55,6.8);
   }
   if(['sub','view','hit'].includes(c.action)){
     const pos=wide?{sub:[106,85.8,8],view:[120,85.8,8],hit:[134,85.8,10]}:
              small?{sub:[98.5,70,6.8],view:[98.5,83.7,6.8],hit:[9.5,77,10]}:
                    {sub:[122,80,7.5],view:[122,93.2,7.5],hit:[11.5,85.8,11]};
     setAt(c,...pos[c.action]);
   }
 }
 const jacks=controls.filter(c=>c.type==='jack');
 const margin=matrix?8.5:9;
 jacks.forEach((c,j)=>{
   if(!small)setAt(c,stepX(margin,w-margin,j,jacks.length),111.5,10);
   else{
     // CV above. Clock, trigger, pitch and all five audio outputs below.
     const upper=j>=3&&j<11,k=upper?j-3:j<3?j:j-8;
     setAt(c,stepX(9,w-9,2*k+(upper?0:1),16),upper?101.2:112.8,10);
   }
 });
 if(s.flow)arrange(result,locate,setAt);
 result.study=true;
 return result;
}
function artwork(q){
 const {hp,controls}=q;
 const screen=controls.find(c=>c.type==='display');
 const x0=screen.x-screen.w/2,y0=screen.y-screen.h/2;
 let out=(q.config.flow==='matrix'?bandArt(q):'')+voiceArt(q);
 out+=rect(x0-1.25,y0-1.3,screen.w+2.5,screen.h+2.6,'#0b1618',1.48,'stroke="'+MA.gold+'" stroke-width=".28"');
 const encoders=controls.filter(c=>c.dial==='slot');
 for(const c of encoders){
   const start=x0+(c.slot+.5)*screen.w/encoders.length;
   out+=line(start,y0+screen.h+1.6,c.x,c.y-6.7,MA.gold,.24);
 }
 return out;
}
function keyLegend(q,c){
 const {action,label}=c,ink=MA.white;
 if(action==='hit')return '';
 if(q.config.flow==='matrix')return matrixLegend(c);
 if(action==='page'){
   if(q.hp===36)return txt(0,6.7,label.toUpperCase(),2.28,ink);
   return txt(4.05,.72,label.toUpperCase(),q.hp===48?2.45:2.16,ink,'','start');
 }
 if(action==='route'||action==='edit'){
   if(q.config.flow==='columns')return txt(0,7.8,label.toUpperCase(),2.5,ink);
   if(q.config.flow==='blocks')return txt(0,6.6,label.toUpperCase(),2.29,ink);
   if(q.hp!==48)return q.hp===36?'':txt(4.52,.72,label.toUpperCase(),2,ink,'','start');
 }
 return txt(0,q.hp===48?9.2:6.7,label.toUpperCase(),2.26,ink);
}
function closestGap(q,type){
 const parts=q.controls.filter(c=>c.type===type);
 const gaps=[];
 parts.forEach((a,i)=>parts.slice(i+1).forEach(b=>gaps.push(Math.hypot(a.x-b.x,a.y-b.y)-(a.d+b.d)/2)));
 return +Math.min(...gaps).toFixed(2);
}
function facts(q){
 const {hp,config:s}=q,partner=+$('#partner').value;
 const tag=q.study?'Save '+(54-hp)+' HP vs Scope':'Current reference';
 const line=(name,value)=>'<dt>'+name+'</dt><dd>'+value+'</dd>';
 return '<div class="tag '+(hp===42?'pick':'')+'">'+tag+(hp===42?' · First pick':'')+'</div>'+
  '<h2>'+hp+' HP<span>'+s.title+'</span></h2><p>'+s.copy+'</p><dl>'+
  line('Panel width',q.width.toFixed(2)+' mm')+line('Display',s.size)+
  line('Pot gap',closestGap(q,'pot')+' mm')+line('Encoder gap',closestGap(q,'encoder')+' mm')+
  line('Plug gap',closestGap(q,'jack')+' mm')+line('With '+partner+' HP Fracas',(hp+partner)+' HP')+'</dl>';
}
function defaultHint(){
 if(blendActive()){
   read('Blend · 64 HP','2 balances per voice','Start with Bass Dry / Dist at noon. Sweep Fold / Grind and tap the Bass FX key to compare with the dry sound. Tap again to restore the mix.');
   return;
 }
 if(matrixActive()){
   read('Matrix · 64 HP','BAMBAM','M1–M4 follow the four screen labels. Arrows show pickup direction. Edit A, B or C changes voices on the current page. Try Mono to check the bass.');
   return;
 }
 read('Try the panels',p.name,'Choose Loop and turn a pot. Each panel follows the same sound, page, switch settings and shaft positions.');
}
function drawFace(focusIndex){
 const partner=+$('#partner').value;
 const priorScroll=Array.from(document.querySelectorAll('#device .well'),el=>el.scrollLeft);
 const shown=matrixActive()?[matrixStudy]:flow==='compare'?arrangements.map(at42):solo===42?[at42(arrangements.find(a=>a.flow===flow))]:
   coreStudies.filter(s=>solo?s.hp===solo:s.outer);
 const maxW=wHP(shown[0].hp);
 $('#device').innerHTML=shown.map(s=>{
   const q=layout(s),hp=s.hp,style='--scale:'+(100*q.width/maxW)+'%;--width:'+q.width;
   const key=s.flow||hp,plate=vector('panel'+key,true,patched,0,q);
   if(s.flow==='matrix'){
     return '<article class="paired" data-orientation="matrix" data-size="64" style="--width:'+q.width+'"><div class="well"><div class="pair">'+plate+'</div></div>'+
       '<div class="total"><b>'+matrixTitle()+' · 64 HP</b> · '+s.copy+'<span id="reachInfo"></span></div></article>';
   }
   if(solo){
     const full=wHP(hp+partner);
     return '<article class="paired" data-orientation="'+(s.flow||"rows")+'" data-size="'+hp+'" style="--width:'+full+'"><div class="well">'+
       '<div class="pair" style="grid-template-columns:'+q.width+'fr .3fr '+wHP(partner)+'fr">'+plate+
       '<span></span>'+fracasFace(partner,p,m.controls,['blocks','columns'].includes(s.flow),key)+'</div></div>'+
       '<div class="total"><b>'+s.title+' · '+hp+' HP Core + '+partner+' HP Fracas = '+(hp+partner)+' HP</b> · '+s.copy+'</div></article>';
   }
   return '<article data-size="'+hp+'" style="'+style+'"><div class="well">'+plate+'</div><div class="facts">'+facts(q)+'</div></article>';
 }).join('');
 document.querySelectorAll('#device .well').forEach((el,i)=>el.scrollLeft=priorScroll[i]||0);
 if(matrixActive()){
   routeClearance();
   if(document.documentElement.classList.contains('stage'))fitStage();
 }
 const muted=Array.from(letters).filter((l,i)=>!p.on[i]);
 $('#unmute').hidden=blendActive()||!muted.length;
 $('#unmute').textContent='Unmute '+muted.join(' + ');
 paintScreen();
 if(focusIndex!==undefined)$('#device article:nth-child('+focusPanel+') [data-n="'+focusIndex+'"]')?.focus({preventScroll:true});
}
function replicas(c){return document.querySelectorAll('#device [data-n="'+m.controls.indexOf(c)+'"]')}
function drawPot(c){
 for(const el of replicas(c)){
   el.querySelector('.pointer').setAttribute('transform',rotation(c.key));
   const state=dialState(c);
   el.setAttribute('aria-valuenow',state.v);
   el.setAttribute('aria-valuetext',state.text);
 }
}
function drawEncoders(c){
 lastDial=c;
 const changed=c&&!travel.dial(c)&&shaftID(assigned(c));
 // Source changes the unit of Position. Clean sub changes the level
 // readout without moving the knob. Refresh both sides of each pairing.
 const related={'0shape':'0scan.start','1shape':'1scan.start','1anchor':'1subLevel'}[changed];
 if(!travel.dial(c)){
   for(const d of m.controls)if(d.type==='pot'&&d.key&&(!changed||shaftID(d.key)===changed||d.key===related))drawPot(d);
 }
 for(const dial of m.controls.filter(d=>d.dial)){
   const k=assigned(dial),state=dialState(dial);
   for(const el of replicas(dial)){
     if(dial.dial==='macro')el.querySelector('.pointer').setAttribute('transform',potRotation(dial.slot));
     else if(dial.slot!==mapping?.slot){
       const arc=el.querySelector('.amount');
       arc.setAttribute('stroke-dasharray',(travel.dial(dial)?travel.position(dial):position(k))*arc.r.baseVal.value*4.92+' 500');
     }
     if(dial.dial==='slot'&&(travel.open||bank===3&&
        (changed==='0shape'||changed==='1shape'))){
       syncSlotAccess(el,dial);
       el.setAttribute('aria-label',description(dial).name);
       el.setAttribute('aria-valuemin',state.min);
       el.setAttribute('aria-valuemax',state.max);
     }
     el.setAttribute('aria-valuenow',state.v);
     el.setAttribute('aria-valuetext',state.text);
   }
 }
 const compact=$('#device .compactScreen');
 if(compact)compact.innerHTML=compactDisplay();
}
function initStudy(){
 const params=new URLSearchParams(location.search);
 const lesson=$('#lesson p').textContent,assign=$('#assign p').textContent;
 $('#unmute').onclick=()=>{p.on.fill(true);drawFace();refresh()};
 bindMatrixShift();
 initFinishes(params);
 weaveSelection=initWeave(params);
 const startHere=!params.has('layout')&&!params.has('core')&&!params.has('fx');
 setGrip(params.get('grip')||(startHere?'blend':null));
 for(const b of document.querySelectorAll('[data-grip]'))b.onclick=()=>setGrip(b.dataset.grip);
 $('#reach').onclick=()=>{
   const show=$('#padSize').hidden;
   $('#reach').setAttribute('aria-pressed',show);
   $('#padSize').hidden=!show;
   if(show&&!patched)$('#plugs').click();
   else drawFace();
 };
 $('#padSize').onchange=()=>drawFace();
 const partner=params.get('fx');
 if([...$('#partner').options].some(o=>o.value===partner))$('#partner').value=partner;
 $('#partner').onchange=()=>{
   if(solo){drawFace();return}
   for(const a of document.querySelectorAll('#device article')){
     const q=layout(coreStudies.find(s=>s.hp===+a.dataset.size));
     a.querySelector('.facts').innerHTML=facts(q);
   }
 };
 device.addEventListener('focusin',e=>{focusPanel=1+[...device.children].indexOf(e.target.closest('article'))});
 function pick(hp,mode='rows'){
   for(const drag of drags.values())clearTimeout(drag.timer);
   drags.clear();
   selectBank(bank);
   const wasLinked=linked;
   solo=hp;
   flow=mode;
   if(matrixActive()){
     linked=true;
     $('#link').textContent='Fracas linked';
     $('#link').setAttribute('aria-pressed','true');
     if(p)recallWipers();
   }
   $('#sizes [data-hp="0"]').textContent=matrixActive()?'Earlier studies':'Compare widths';
   $('#link').hidden=matrixActive();
   document.body.classList.toggle('singlePanel',matrixActive());
   $('header h1 span').textContent=matrixActive()?'64 HP':'Earlier studies';
   $('#partner').disabled=matrixActive();
   $('#partner').parentElement.hidden=matrixActive();
   $('#grip').hidden=!matrixActive();
   $('#finishes').hidden=!matrixActive();
   $('#scaleNote').hidden=matrixActive();
   syncWeave();
   $('#strike').hidden=matrixActive();
   $('#lesson p').textContent=matrixActive()?'Hold an encoder, release it, then press 1–4 to assign M1–M4. Shift cancels. Follow the arrow on the screen to pick up the value.':lesson;
   $('#assign p').textContent=matrixActive()?'Play has two rows of four favourites. Shift swaps rows while M1–M4 stay available. This browser saves all twelve assignments across patches.':assign;
   if(p)buildMapping();
   m=model(large,matrixActive());
   focusPanel=1;
   for(const b of document.querySelectorAll('#orientations button'))b.setAttribute('aria-pressed',hp===42&&b.dataset.layout===flow);
   for(const b of document.querySelectorAll('#sizes button'))b.setAttribute('aria-pressed',+b.dataset.hp===hp);
   $('.scope').hidden=hp!==40;
   $('#scaleNote').textContent=flow==='compare'?'Three 42 HP layouts share one patch. Try Drive and Level, then compare the sends.':hp?'Both panels are live. Change the Fracas size to try another pairing.':
    'Three live panels at one scale. Choose a width above to play it alongside Fracas.';
   if(p){drawFace();defaultHint();if(wasLinked!==linked)refresh()}
 }
 for(const b of document.querySelectorAll('#sizes button'))b.onclick=()=>pick(+b.dataset.hp);
 for(const b of document.querySelectorAll('#orientations button'))b.onclick=()=>pick(42,b.dataset.layout);
 const requested=Number(params.get('core')),choice=params.get('layout')||(startHere?'matrix':null);
 if(choice==='matrix'||choice==='compare'||arrangements.some(a=>a.flow===choice))pick(42,choice);
 else pick(coreStudies.some(s=>s.hp===requested)?requested:0);
}
