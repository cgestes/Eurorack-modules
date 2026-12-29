// Changing the position of a section on the 64 HP face only
// moves the controls, never the DSP assignments or their current positions.
const weaveVoices={
 mixer:['Strips','One continuous strip per voice.'],
 columns:['Columns','Texture sits to the right of Bass.'],
 low:['C below','Punch and Bass stay put. Texture runs across the bottom.'],
 high:['C above','Texture runs above Punch and Bass. The three Dry pairs sit at the right.'],
 short:['C in two rows','A and B use 9 mm knobs. Texture uses 8 mm knobs in two rows. Each Dry pair sits under its voice.'],
 rows:['All rows','The three voices run left to right with each Drive and Level in the same column.']
};
const weaveEffects={
 columns:['Columns','Fold and Grind sit side by side.'],
 rows:['Rows','Fold runs above Grind. Both levels sit at the right.'],
 pairs:['Paired sends','The two processor rows share a bank of six horizontal knob and key pairs.'],
 inline:['Inline','Each processor has its own row of A, B and C sends immediately below it.']
};
function initWeave(params){
 const selections={};
 const root=$('#weaveOptions');
 for(const [id,title,choices] of [['voice','Voices',weaveVoices],['effects','Effects',weaveEffects]]){
   const group=document.createElement('div');
   group.setAttribute('role','group');
   group.setAttribute('aria-label',title+' layout');
   group.innerHTML='<strong>'+title+'</strong>';
   const request=params.get(id);
   const mixer=params.get('grip')==='blend'||(!params.has('layout')&&!params.has('core'));
   selections[id]=Object.hasOwn(choices,request)?request:mixer?(id==='voice'?'mixer':'rows'):'columns';
   for(const [name,[label]] of Object.entries(choices)){
     const button=document.createElement('button');
     button.dataset[id]=name;
     button.textContent=label;
     button.onclick=()=>{
       selections[id]=name;
       setGrip(matrixStudy.pattern);
     };
     group.append(button);
   }
   root.append(group);
 }
 return pattern=>{
   const blend=pattern==='blend';
   const voice=blend&&selections.voice==='short'?'low':!blend&&selections.voice==='mixer'?'columns':selections.voice;
   const effects=blend&&['pairs','inline'].includes(selections.effects)?'rows':selections.effects;
   for(const button of root.querySelectorAll('button')){
     const id=button.dataset.voice?'voice':'effects';
     button.hidden=blend?['short','pairs','inline'].includes(button.dataset[id]):button.dataset.voice==='mixer';
     button.setAttribute('aria-pressed',button.dataset[id]===(id==='voice'?voice:effects));
   }
   const [core,description]=weaveVoices[voice], [fx,detail]=weaveEffects[effects];
   if(blend)return {...routeStudies.blend,voice,effects,voiceTitle:core,fxTitle:fx,
     ...(voice==='mixer'?mixerLayout:{
       copy:'The large letters switch entire voices. Each FX key bypasses both effects for one voice. At noon both paths are full.',
       test:'Reach B and its FX key while turning both balances with all CV cables patched.'
     })};
   return {...routeStudies.weave,voice,effects,copy:description+' '+detail,
     voiceTitle:core,fxTitle:fx,test:'Switch B Dry and turn its gain while holding B Level. Check Texture with every CV input patched.'};
 };
}
let weaveSelection;
function syncWeave(){
 $('#weaveOptions').hidden=!matrixActive()||!['weave','blend'].includes(matrixStudy.pattern);
}
const textureKeys=['c0','c1','c3','2fold','2drive','c4'];
// On the long rows C reads Ring, Noise, Decay, Pre-fold, Drive, Level.
// The compact version alone uses 9 mm caps for A/B and 8 mm for C.
function weaveCore(q,find,control,rows){
 const s=q.config;
 const knob=(key,x,y)=>Object.assign(find(key),{x,y});
 const at=(key,j,y)=>knob(key,matrixX(j,s),y+j%2*5);
 const dry=(i,x,y,bx,by,legendX=0)=>{
   Object.assign(find(i+'levels.0'),{x,y,pinsDown:true,legendX,legendY:legendX ? .9 : 6.95});
   Object.assign(control('route',i),{x:bx,y:by});
 };
 if(s.voice==='rows'){
   const order=[0,2,4].map(i=>rows.flatMap(row=>row.slice(i,i+2)));
   order.forEach((lane,i)=>lane.forEach((k,j)=>at(k,j,14.7+19*i)));
   return;
 }
 if(s.voice==='short'){
   // Seven staggered positions across, three of them under the short C.
   for(let r=0;r<3;r++)for(let j=0;j<4;j++){
     Object.assign(find(rows[r][j]),{d:9,legendY:7.35});
     knob(rows[r][j],107.35+j*16.75,14.7+19*r+j%2*6.25);
   }
   textureKeys.forEach((key,i)=>{
     Object.assign(find(key),{d:8,legendY:6.9});
     knob(key,173.7+14.42*(i%3),[14.45,22.5,14.45][i%3]+19*Math.floor(i/3));
   });
   knob('s0',178.55,56.2);
   knob('s1',199.35,60);
   for(const [i,x] of [107.45,141.95,176.6].entries())dry(i,x,76.4,x+(i===2?22.5:17.25),84.4);
   return;
 }
 const above=s.voice==='high';
 for(let r=0;r<3;r++)for(let j=0;j<4;j++)at(rows[r][j],j,(above?35.7:14.7)+r*19);
 textureKeys.forEach((key,i)=>at(key,i,above?14.7:78.15));
 at('s0',4,above?35.7:14.7);
 at('s1',5,above?35.7:14.7);
 if(s.pattern==='blend'){
   for(let i=0;i<3;i++)Object.assign(control('route',i),{x:191.85,y:(above?55.5:34.85)+14.9*i});
   return;
 }
 for(let i=0;i<3;i++){
   const left=above?56+15*i:32.65+14*i;
   const right=above?left:35+14.3*i;
   const x=above?182.95:183.28,half=(201.82-x)/2;
   dry(i,i===1?201.82:x,i===1?right:left,i===1?x:201.82,i===1?left:right,i===1?-half:half);
   find(i+'levels.0').legendY+=(i===1?-1:1)*(right-left)/2;
 }
}
function weaveCoreArt(s){
 const short=s.voice==='short',above=s.voice==='high';
 const pitch=short?16.75:19,first=short?107.35:s.x,stagger=short?6.25:5;
 const top=above?35.7:14.7;
 const bottom=above?87:65;
 const slope=(x,y,rise,run)=>MA.wrap(x,y,'<g transform="rotate('+(Math.atan2(rise,run)*180/Math.PI)+')">'+MA.node(0,0)+'</g>');
 let out=MA.path('M98.09 10V'+(s.voice==='rows'?65:89),.23);
 if(s.voice==='rows'){
   for(let i=0;i<3;i++){
     out+=voiceTag(i,119.4,11.3+19*i,false,MA.gold);
     for(const x of [155.09,193.09])out+=voiceLink(i,x,17.2+i*19,Math.atan2(5,19)*180/Math.PI);
     if(i<2)out+=weaveRule(24.85+i*19,s.x,1);
   }
   return out+routeArt(s.pattern,true);
 }
 for(let i=0;i<2;i++){
   const x=first+(2*i+.5)*pitch;
   out+=voiceTag(i,x+3,top-3.4,false);
   for(let j=0;j<3;j++)out+=voiceLink(i,x,top+19*j+stagger/2,Math.atan2(stagger,pitch)*180/Math.PI);
   out+=MA.path('M'+(x+pitch)+' '+(top-5)+'V'+(short?89:bottom),.23);
 }
 if(short){
   out+=voiceTag(2,188.12,11.3,false);
   out+=MA.path('M169.8 49.2h40.8',.23)+slope(188.95,58.1,3.8,20.8);
   out+=MA.wave(100,69.55,110,.34,2);
   for(const [i,x] of [116.075,150.575,187.85].entries())out+=slope(x,80.4,8,i===2?22.5:17.25);
 }else{
   const timing=above?14.7:78.15;
   const band=above?11.3:69.45;
   out+=voiceTag(2,above?158:136,band,false,MA.gold);
   out+=MA.type(195.6,top-3.4,'STEREO',2.75);
   out+=slope(193.09,top+2.5,5,19);
   for(let i=0;i<3;i++)out+=voiceLink(2,first+(2*i+.5)*pitch,timing+2.5,Math.atan2(5,19)*180/Math.PI);
   if(s.pattern==='blend'){
     for(let i=0;i<3;i++){
       const y=(above?55.5:34.85)+14.9*i;
       out+=MA.type(204.85,y+.92,layers[i].toUpperCase(),2.75,voiceInk(i))+MA.path('M180.8 '+y+'h3.9',.24);
     }
   }
   if(above){
     out+=MA.wave(100,28.6,110,.3,2)+MA.path('M174 48.8h36',.23);
   }else{
     out+=MA.wave(100,68.6,25,.32,2)+MA.wave(147,68.6,25,.32,2)+MA.path('M174 27.8h36',.23);
   }
 }
 return out+MA.wave(93,93.15,229,.34,2);
}
// Keep the six physical shafts in circuit order as the algorithm switches.
// Fold and Grind have identical positions for their output levels.
const effectX=i=>8.23+19*i;
function weaveFX(geom,mode){
 const inline=mode==='inline';
 geom.effectRows=true;
 for(const p of geom.parts){
   if(p.type==='knob'&&p.id<12){
     const col=p.id%6;
     p.x=effectX(col);
     p.y=inline?33.7+33.4*p.bank+col%2*5:matrixY(1+p.bank,col,matrixStudy);
     if(col===5)p.legend=p.bank?'GRIND LEVEL':'FOLD LEVEL';
   }
   if(mode==='rows')continue;
   const key=p.type==='key';
   if(!key&&!(p.type==='knob'&&p.id>=14))continue;
   const voice=(key?p.id:p.id-14)%3;
   p.x=effectX(2*voice+Number(key));
   p.y=inline?(key?54.7+32.95*p.bank:50.25+33.7*p.bank):73.5+14.05*p.bank;
   p.legend='';
   p.pinsDown=true;
 }
}
function weaveRule(y,x,start=0,rise=5,pitch=19){
 let out='';
 for(let i=start;i<5;i++){
   const dy=i%2?-rise:rise;
   out+=MA.path('M'+(x+pitch*i)+' '+(y+rise*(i%2))+'c9 0 '+(pitch-9)+' '+dy+' '+pitch+' '+dy,.23);
 }
 return out;
}
function weaveFXArt(mode){
 const inline=mode==='inline';
 let out='';
 // Follow the stagger so the separator stays clear of both legends and scales.
 out+=weaveRule(inline?58:43.9,8.23);
 if(mode==='rows')return out+MA.path('M55.73 68V92',.27);
 for(let j=0;j<2;j++){
   const y=inline?50.25+33.7*j:73.5+14.05*j;
   for(let i=0;i<3;i++){
     const x=effectX(i*2)+9.5;
     out+=MA.type(x+.25,y+(inline?2.95:.85),j?'GRIND':'FOLD',2.45);
     if(i<2)out+=MA.path('M'+(x+19)+' '+(y-5.3)+'v12',.22);
   }
 }
 return out;
}
