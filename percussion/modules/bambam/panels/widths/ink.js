// The same A/B/C identities are used on the screen, panel, mixer and patch bay.
// Only artwork changes here. All coordinates and live values come from the player.
const panelFinishes={
 bands:['Bands','Group each voice and its mixer with a dark field of colour.'],
 signals:['Signals','Match the coloured scales and waveform marks to the mixer and jacks.'],
 etched:['Etched','Follow the waveform marks in gold and white on black.'],
 original:['Original','Show the original gold scales and simple lines.']
};
let finish='bands';
function initFinishes(params){
 const root=$('#finishes'),param=params.get('finish');
 if(Object.hasOwn(panelFinishes,param))finish=param;
 function select(id){
   finish=id;
   for(const button of root.querySelectorAll('button'))button.setAttribute('aria-pressed',button.dataset.finish===id);
 }
 for(const [id,[name,hint]] of Object.entries(panelFinishes)){
   const button=document.createElement('button');
   button.dataset.finish=id;
   button.textContent=name;
   button.title=hint;
   button.onclick=()=>{
     select(id);
     drawFace();
   };
   root.append(button);
 }
 select(finish);
}
const coloured=()=>finish==='signals'||finish==='bands';
const voiceInk=i=>coloured()&&tones[i]?tones[i]:MA.gold;
const voiceFields=['#4b231e','#43331b','#133a35'];
function inkScale(d,hatched,colour){
 const scale=MA.scale(d,hatched);
 return colour===MA.gold?scale:scale.replaceAll(MA.gold,colour);
}
function faceScale(c){
 if(c.dial)return MA.scale(c.d,true);
 const index=tones.indexOf(c.tone);
 const colour=index>=0?voiceInk(index):finish==='original'?MA.gold:MA.white;
 return inkScale(c.d,c.key.includes('levels.'),colour);
}
// Punch, bass and texture read as a transient, a sine and a burst of noise.
// The same shape repeats at two scales. No dependence on LED state or hue.
const voiceWaves=[
 'M-3 0H-1.6L-1 -1.6L-.35 1.32L.22 -.82L.85 .42L1.32 0H3',
 'M-3 0C-2 -1.95 -1 -1.95 0 0S2 1.95 3 0',
 'M-3 0H-2.25V-.7M-2.25 0V.7M-1.5 -1.45V1.45M-.75 -.32V.32M0 -1V1M.75 -1.55V1.55M1.5 -.55V.55M2.25 -.92V.92M2.25 0H3'
];
function voiceLink(i,x,y,angle,rail=false){
 const graphic=finish==='original'||rail?MA.node(0,0):'<g transform="scale(.82)">'+MA.path(voiceWaves[i],.43,voiceInk(i))+'</g>';
 return MA.wrap(x,y,'<g transform="rotate('+angle+')">'+graphic+'</g>');
}
function voiceTag(i,x,y,wide=true,oldColour=MA.white){
 const name=letters[i]+'   /   '+layers[i].toUpperCase();
 if(finish==='original')return MA.type(x,y,name,2.75,oldColour);
 const ink=voiceInk(i);
 if(!wide)return MA.type(x,y,name,2.85,ink);
 const tab='<path d="M-9.85 -2.05H8.2L9.85 2.05H-8.2Z" fill="'+ink+'"/>';
 return MA.wrap(x,y-1,tab+MA.type(0,1.05,name,2.86,MA.black));
}
// Etched leaves the small nodes beside the pots. The waveform sits in
// the wider gap between rows, flanked by three parallel traces.
function stripTrace(i,x,y,rising=false){
 const rails='M-16 -2.5H-10C-7 -2.5 -7 0 -4 0M4 1C6 1 6 2.5 9 2.5H16';
 const lines=[-.58,0,.58].map(t=>MA.wrap(0,t,MA.path(rails,.21,t?MA.gold:MA.white))).join('');
 return MA.wrap(x,y,(rising?'<g transform="scale(1,-1)">'+lines+'</g>':lines)+MA.path(voiceWaves[i],.35));
}
function jackMark(name){
 if(finish==='original'||!/^([ABC]) /.test(name))return '';
 const i=letters.indexOf(name[0]);
 // CV cords drop between the audio jacks. Keep the lower marks beside
 // their labels, clear of the cords and the double gold output rings.
 const audio=/ (IN|OUT)$/.test(name);
 let mark='';
 for(let j=0;j<=i;j++){
   const y=j-i/2;
   mark+=audio?MA.path('M-5.76 '+(-6.63+y*.84)+'h1.11',.46,voiceInk(i)):
     MA.path('M-7.45 '+(y*1.3)+'h1.25',.59,voiceInk(i));
 }
 return '<g class="jackMark">'+mark+'</g>';
}
// Ink fields are underprints, never hit surfaces. The stepped boundary
// on Rows follows the high and low controls along the whole voice.
function field(x,y,w,h,fill){
 return '<path d="M'+(x+2)+' '+y+'h'+(w-2)+'v'+(h-2)+'l-2 2h-'+(w-2)+'v-'+(h-2)+'Z" fill="'+fill+'"/>';
}
// Step both sides of each strip right below the lowest knobs. The gold
// dividers follow the same bend, including on the unfilled finishes.
const stripEdge=(s,i)=>s.x+(s.pitch-s.stripPitch)/2+i*s.stripPitch;
const stripBend={y:80,step:2.5};
function stripRule(s,i){
 const {y,step}=stripBend;
 return MA.path('M'+stripEdge(s,i)+' 10V'+y+'l'+step+' '+step+'V91',.23);
}
function stripField(s,i,fill){
 const {y,step}=stripBend;
 const x=stripEdge(s,i)+.9,w=s.stripPitch-1.8;
 const path='M'+x+' 7.2h'+(w-2)+'l2 2V'+y+'l'+step+' '+step+'V92.5h-'+(w-2)+
   'l-2 -2V'+(y+step)+'l-'+step+' -'+step+'Z';
 return '<path d="'+path+'" fill="'+fill+'"/>';
}
function bandArt(q){
 if(finish!=='bands')return '';
 const {voice,stagger,pitch,x}=q.config;
 let s='';
 for(let i=0;i<3;i++){
   const fill=voiceFields[i];
   if(voice==='mixer'){
     s+=stripField(q.config,i,fill);
   }else if(voice==='rows'){
     const top=7.65+19*i;
     const edge=dir=>Array.from({length:5},(_,j)=>{
       const dy=dir*(j%2?-5:5);
       return 'c'+[9*dir,0,10*dir,dy,19*dir,dy].join(' ');
     }).join('');
     s+='<path d="M99 '+top+'h8.59'+edge(1)+'h8v17.65h-8'+edge(-1)+'h-8.59Z" fill="'+fill+'"/>';
   }else if(voice==='short'){
     s+=field([99.9,133.7,170.8][i],7.65,[32.8,32.8,39.8][i],i===2?40.8:59,fill);
   }else if((voice==='low'||voice==='high')&&i===2){
     s+=field(99.05,voice==='low'?67.55:7.65,111.7,voice==='low'?24.2:20.1,fill);
   }else{
     const offset=voice==='high'?21:0;
     s+=field(x+(i*2-.5)*pitch+.9,7.65+offset,2*pitch-1.8,stagger?58.8:58.3,fill);
   }
 }
 return '<g pointer-events="none">'+s+'</g>';
}
// Fold has curved links. Grind has teeth. Both follow the physical banks
// when the twelve knobs are repacked as columns or as rows.
function processorArt(geom){
 if(finish==='original')return '';
 let s='';
 const shapes=['M-2.45 0Q-1.2 -2.6 0 .76Q1.2 -2.6 2.45 0','M-2.4 .8L-1.2 -.8V.8L0 -.8V.8L1.2 -.8V.8L2.4 -.8'];
 for(const bank of [0,1]){
   const row=geom.parts.filter(p=>p.type==='knob'&&p.id<12&&p.bank===bank);
   for(let j=0;j<5;j++){
     const a=row[j],b=row[j+1];
     if(b.x<=a.x)continue;
     const angle=Math.atan2(b.y-a.y,b.x-a.x)*180/Math.PI;
     s+=MA.wrap((a.x+b.x)/2,(a.y+b.y)/2,'<g transform="rotate('+angle+')">'+
       MA.path(shapes[bank],.3,bank?MA.white:MA.gold)+'</g>');
   }
 }
 return s;
}
