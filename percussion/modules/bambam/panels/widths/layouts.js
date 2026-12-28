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
let solo=0,focusPanel=48;
const stepX=(start,end,i,n)=>start+(end-start)*i/(n-1);
function layout(s){
 const {hp}=s,base=model(hp!==40);
 const controls=base.controls.filter(c=>c.plate===0);
 const plate=base.plates[0],w=wHP(hp);
 const result={...base,controls,plates:[plate],hp,width:w,config:s};
 if(!s.outer)return result;
 Object.assign(plate,{hp,w});
 const [bw,bh]=s.outer,[offsetX,offsetY,sw,sh]=s.glass;
 const housing=result.housing={x:w-s.inset-bw,y:s.top,w:bw,h:bh};
 const sx=housing.x+offsetX+sw/2,sy=s.top+offsetY+sh/2;
 const small=hp===36,wide=hp===48;
 const mainCap=small?10:11;
 const setAt=(c,x,y,d,legendY)=>Object.assign(c,{x,y,d,legendY});
 const pots=[['a2','a3','0scan.start','0drive','a4','s0'],
             ['b2','b3','1scan.start','1drive','b4','s1'],
             ['c0','c1','c3','2fold','2drive','c4']];
 const locate=key=>controls.find(c=>c.key===key);
 pots.forEach((row,i)=>row.forEach((key,j)=>{
   setAt(locate(key),s.x+s.pitch*j,s.rows[i],smallCaps.includes(key)?8:mainCap,small?8.05:9);
 }));
 for(const c of controls){
   if(c.type==='display')Object.assign(c,{x:sx,y:sy,d:sw,w:sw,h:sh});
   if(c.dial==='macro'){
     const i=c.slot-pageSize;
     if(wide)setAt(c,14+24*i,85.8,15);
     else if(small)setAt(c,26+19.5*i,77,12,10);
     else setAt(c,31.25+24*i,85.8,15);
   }
   if(c.type==='encoder')setAt(c,sx+(c.slot-2)*s.encoder[0],s.encoder[1],10);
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
 jacks.forEach((c,j)=>{
   if(!small)setAt(c,stepX(9,w-9,j,16),111.5,10);
   else{
     // CV above. Clock, trigger, pitch and all five audio outputs below.
     const upper=j>=3&&j<11,k=upper?j-3:j<3?j:j-8;
     setAt(c,stepX(9,w-9,2*k+(upper?0:1),16),upper?101.2:114,10,-5.95);
   }
 });
 result.study=true;
 return result;
}
function artwork(q){
 const {hp,config:s,width:w,controls}=q,small=hp===36,wide=hp===48;
 const screen=controls.find(c=>c.type==='display');
 const x0=screen.x-screen.w/2,y0=screen.y-screen.h/2;
 const edge=q.housing.x,bot=small?92.7:101.15;
 const pad=small?9.05:10.35;
 let out='';
 // Rails and the three layer strips
 s.rows.forEach((y,i)=>{
   const a=wide?4.7:small?13:17.2;
   out+=rect(a,y-pad,edge-a-.6,pad*2,tones[i]+'0c',1);
   if(wide)out+=rect(.95,y-7.8,1.15,15.6,tones[i],.42)+rect(.95,y-2.35,3.6,4.7,tones[i],.62)+txt(2.7,y+.88,letters[i],2.55,'#142322');
   else out+=rect(1,y-pad+.25,a-1.6,pad*2-.5,tones[i]+'1d',1.25)+rect(1,y-pad+.45,.86,pad*2-.9,tones[i],.35);
   if(i<2)out+=rect(s.x+s.pitch*4.5,y-pad,s.pitch,pad*2,cool+'23',1);
 });
 if(wide)out+=rect(112.6,10.55,edge-113,63.4,'#0e212480',1.5);
 const top=small?65.7:75.5;
 const left=wide?1.5:small?17.8:19,right=wide?98.5:small?94:115.5;
 out+=rect(left,top,right-left,bot-top-.6,'#102326',1.2)+line(left+1,top+.4,right-1,top+.4,cool,.45);
 const ms=controls.filter(c=>c.dial==='macro');
 for(let i=1;i<4;i++){
   const x=(ms[i].x+ms[i-1].x)/2;
   out+=line(x,top+2,x,bot-2,'#345052',.2);
 }
 const enc=controls.filter(c=>c.type==='encoder');
 out+=rect(x0-1.25,y0-1.3,screen.w+2.5,screen.h+2.6,'#0b1618',1.48,'stroke="#6f9c93" stroke-width=".28"');
 const gutter=wide?139:small?104:129.8;
 out+=rect(gutter,screen.y+screen.h/2+2.6,w-gutter-1,bot-(screen.y+screen.h/2+3.1),'#0c191d83',1.25);
 for(const c of enc){
   const start=x0+(c.slot+.5)*screen.w/5;
   out+=line(start,y0+screen.h+1.6,c.x,c.y-6.7,'#78b4b1',.33);
 }
 out+=rect(1.6,bot,w-3.2,120.4-bot,'#111715',1.1);
 const first=controls.find(c=>c.output);
 const x=first.x-(small?6.5:5.9);
 out+=rect(x,small?106.1:102,w-x-2.6,small?13.5:17.4,'#9be1cb',.85);
 return out;
}
function keyLegend(q,c){
 const {action,label}=c,ink='#ecf1e7';
 if(action==='hit')return '';
 if(action==='page'){
   if(q.hp===36)return txt(0,6.7,label.toUpperCase(),2.03,ink);
   return txt(4.05,.72,label.toUpperCase(),q.hp===48?2.16:1.95,ink,'','start');
 }
 if((action==='route'||action==='edit')&&q.hp!==48){
   return q.hp===36?'':txt(4.52,.72,label.toUpperCase(),1.89,ink,'','start');
 }
 return txt(0,q.hp===48?9.2:6.7,label.toUpperCase(),q.hp===48?2.18:1.97,ink);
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
 read('Try the panels',p.name,'Choose Loop and turn a pot. Each panel follows the same sound, page, switch settings and shaft positions.');
}
function drawFace(focusIndex){
 const partner=+$('#partner').value;
 const priorScroll=Array.from(document.querySelectorAll('#device .well'),el=>el.scrollLeft);
 const shown=coreStudies.filter(s=>solo?s.hp===solo:s.outer);
 const maxW=wHP(shown[0].hp);
 $('#device').innerHTML=shown.map(s=>{
   const q=layout(s),hp=s.hp,style='--scale:'+(100*q.width/maxW)+'%;--width:'+q.width;
   const plate=vector('panel'+hp,true,patched,0,q);
   if(solo){
     const full=wHP(hp+partner);
     return '<article class="paired" data-size="'+hp+'" style="--width:'+full+'"><div class="well">'+
       '<div class="pair" style="grid-template-columns:'+q.width+'fr .3fr '+wHP(partner)+'fr">'+plate+
       '<span></span>'+fracasFace(partner,p,m.controls)+'</div></div>'+
       '<div class="total"><b>'+hp+' HP Core + '+partner+' HP Fracas = '+(hp+partner)+' HP</b> · '+s.copy+'</div></article>';
   }
   return '<article data-size="'+hp+'" style="'+style+'"><div class="well">'+plate+'</div><div class="facts">'+facts(q)+'</div></article>';
 }).join('');
 document.querySelectorAll('#device .well').forEach((el,i)=>el.scrollLeft=priorScroll[i]||0);
 paintScreen();
 if(focusIndex!==undefined)$('#device [data-size="'+focusPanel+'"] [data-n="'+focusIndex+'"]')?.focus({preventScroll:true});
}
function replicas(c){return document.querySelectorAll('#device [data-n="'+m.controls.indexOf(c)+'"]')}
function drawPot(c){
 for(const el of replicas(c)){
   el.querySelector('.pointer').setAttribute('transform',rotation(c.key));
   el.setAttribute('aria-valuenow',get(c.key));
   el.setAttribute('aria-valuetext',format(c.key));
 }
}
function drawEncoders(c){
 lastDial=c;
 for(const dial of m.controls.filter(d=>sagKeys.includes(d.key)))drawPot(dial);
 for(const dial of m.controls.filter(d=>d.dial)){
   const k=assigned(dial),state=dialState(dial);
   for(const el of replicas(dial)){
     if(dial.dial==='macro')el.querySelector('.pointer').setAttribute('transform',potRotation(dial.slot));
     else if(dial.slot!==mapping?.slot){
       const arc=el.querySelector('.amount');
       arc.setAttribute('stroke-dasharray',position(k)*arc.r.baseVal.value*4.92+' 500');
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
 const partner=params.get('fx');
 if([...$('#partner').options].some(o=>o.value===partner))$('#partner').value=partner;
 $('#partner').onchange=()=>{
   if(solo){drawFace();return}
   for(const a of document.querySelectorAll('#device article')){
     const q=layout(coreStudies.find(s=>s.hp===+a.dataset.size));
     a.querySelector('.facts').innerHTML=facts(q);
   }
 };
 device.addEventListener('focusin',e=>{focusPanel=+e.target.closest('article').dataset.size});
 function pick(hp){
   solo=hp;
   focusPanel=hp||48;
   for(const b of document.querySelectorAll('#sizes button'))b.setAttribute('aria-pressed',+b.dataset.hp===hp);
   $('.scope').hidden=hp!==40;
   $('#scaleNote').textContent=hp?'Both panels are live. Change the Fracas size to try another pairing.':
    'Three live panels at one scale. Choose a width above to play it alongside Fracas.';
   if(p)drawFace();
 }
 for(const b of document.querySelectorAll('#sizes button'))b.onclick=()=>pick(+b.dataset.hp);
 const requested=Number(params.get('core'));
 pick(coreStudies.some(s=>s.hp===requested)?requested:0);
}
