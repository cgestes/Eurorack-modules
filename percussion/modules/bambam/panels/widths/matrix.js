// The 42 + 22 HP proposal shares the original player and the same patch.
// Keep each module independently usable. Dry stays on Core, even when unplugged.
const matrixBase=at42({
 flow:'matrix',title:'Matrix',
 inset:5.25,top:26.5,encoder:[18,100.25],macroPitch:20.5,macroY:16.1
});
const matrixGrid={
 ...matrixBase,
 copy:'A, B and C repeat under Dry, Fold and Grind. Turn a send, then tap its letter to switch the path without losing its level.',
 test:'Hold M3 and change pages. Check the five encoders. Patch VEL, Clock and Trigger, then pull the middle plug.',
 cap:11,x:110.2,pitch:18.75,rows:[19.1,37.85,56.6],stagger:0,
 encoderCap:10,stereoPitch:75.35/3,sendY:75.75,keyY:88.5
};
// Work back from Fracas' centred six-column bank. The 42 HP pitch
// includes the gap between panels, so Dry C to Fold A is also 19 mm.
const sendPitch=19;
const matrixStagger={
 ...matrixBase,
 copy:'Four performance pots above the waveform. Five encoders below it. The two patch rows keep cables clear of the screen and page keys.',
 test:'Turn M4 while reading its assignment. Change pages under encoder 5 with TRIG, Clock and the upper CV row patched.',
 cap:10,x:42*5.08+wHP(22)/2-8.5*sendPitch,pitch:sendPitch,rows:[14.7,33.7,52.7],stagger:5,
 encoderCap:9,stereoPitch:25.73,sendY:76.7,keyY:89
};
let matrixStudy=matrixStagger;
function setGrip(grid){
 matrixStudy=grid?matrixGrid:matrixStagger;
 for(const b of document.querySelectorAll('#grip button'))b.setAttribute('aria-pressed',(b.dataset.grip==='grid')===grid);
 // Only redraw the hardware. Keep the playing patch and all physical wipers.
 if(matrixActive()&&p)drawFace();
}
const matrixActive=()=>flow==='matrix';
const matrixKeys=['0fold','1fold','0levels.0','1levels.0','2levels.0'];
// The five new pots are also available on encoder pages. Keep the
// physical wiper where the player left it, even after a page edit.
const panelWipers=new Map();
function recallWipers(){
 for(const k of matrixKeys)panelWipers.set(k,get(k));
}
function wiper(c){
 return matrixActive()&&panelWipers.has(c.key);
}
function turnWiper(k,value){
 const old=panelWipers.get(k),target=get(k),next=clamp(Math.round(value),0,100);
 panelWipers.set(k,next);
 if((target-old)*(target-next)<=0)set(k,next);
}
function wiperText(k){
 const delta=get(k)-panelWipers.get(k);
 return (delta>0?'→ ':delta<0?'← ':'')+format(k);
}
Object.assign(jackInfo,{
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
   pot(0,0,k,tones[i],k.endsWith('fold')?'Pre-fold':'Dry '+letters[i]);
 }
 button(0,0,7,'Mono','monitor',cool);
 sockets(89,204.5,[...cvRow,...patchRow]);
}
const matrixX=(j,s)=>s.x+s.pitch*j;
const matrixY=(r,j,s)=>s.rows[r]+(j%2)*s.stagger;
const macroX=(i,s,screen)=>screen.x+(i-1.5)*s.macroPitch;
const keyX=88.2;
function arrangeMatrix(q,find,place,control){
 const rows=[
  ['a2','a3','b2','b3','c0','c1'],
  ['0scan.start','0fold','1scan.start','1fold','c3','2fold'],
  ['0drive','a4','1drive','b4','2drive','c4']
 ];
 const s=q.config,screen=q.controls.find(d=>d.type==='display');
 rows.forEach((row,r)=>row.forEach((k,j)=>{
   place(find(k),matrixX(j,s),matrixY(r,j,s),s.cap,s.stagger?7.8:8.48);
 }));
 // Leave the larger grid caps below the diagonal grip on A/B Drive.
 const stereoY=s.stagger?s.sendY:77;
 for(let i=0;i<2;i++)place(find('s'+i),matrixX(3,s)-(2-i)*s.stereoPitch,stereoY,s.cap,7.8);
 for(let i=0;i<3;i++)place(find(i+'levels.0'),matrixX(3+i,s),s.sendY,s.cap,s.stagger?7.8:8.05);
 for(const d of q.controls){
   if(d.dial==='macro'){
     d.pinsDown=true;
     place(d,macroX(d.slot-pageSize,s,screen),s.macroY,s.cap,s.stagger?7.8:8.48);
   }
   if(d.type==='jack'){
     // Sideways PJ301M12s. Upper cables fall between lower plug bodies.
     const cv=cvRow.indexOf(d.label),col=cv<0?patchRow.indexOf(d.label):cv+.5;
     place(d,stepX(89,204.5,col,patchRow.length),cv<0?113.5:100.7,10);
     d.sideways=true;
   }
   if(d.type==='encoder')place(d,d.x,d.y,s.encoderCap);
   if(d.action==='page')place(d,5.75+13.4*[0,5,1,2,3,4].indexOf(d.i),113.5,6.8);
   if(d.action==='edit')place(d,keyX,32.8+11*d.i,8.2);
   if(d.action==='route')place(d,matrixX(3+d.i,s),s.keyY,7.5);
 }
 place(control('view'),keyX,65.7,7.6);
 place(control('sub'),keyX,77,7.6);
 place(control('monitor'),keyX,88.3,7.6);
}
function matrixArt(study,screen){
 const {pitch,stagger,rows}=study;
 let s='';
 for(let i=0;i<3;i++){
   const x=matrixX(i*2,study)+pitch/2;
   s+=MA.type(x+(stagger?3:0),11.3,letters[i]+'   /   '+layers[i].toUpperCase(),2.75);
   const tilt=Math.atan2(stagger,pitch)*180/Math.PI;
   for(const y of rows)s+=MA.wrap(x,y+stagger/2,'<g transform="rotate('+tilt+')">'+MA.node(0,0)+'</g>');
   if(i<2)s+=MA.path('M'+(x+pitch)+' 10V65',.23);
 }
 s+=MA.path(stagger?'M98.09 10V65 M155.09 70V91':'M100.6 10V65 M157 69V91',.22);
 s+=stagger?MA.wave(100,67.55,111,.42,3):MA.wave(102,66.6,109,.42,3);
 s+=MA.node(matrixX(3,study)-1.5*study.stereoPitch,stagger?study.sendY:77);
 s+=MA.path('M83.2 20.8h10 M83.2 60.6h10',.22);
 s+=MA.type(keyX,25.9,'EDIT',2.45);
 for(let i=0;i<4;i++){
   const x=screen.x+(i-1.5)*screen.w/4;
   s+=line(macroX(i,study,screen),25.5,x,screen.y-screen.h/2-1.55,MA.gold,.24);
 }
 return s;
}
function matrixLegend(c){
 if(c.action==='route'||c.action==='edit')return '';
 if(c.action==='page')return txt(4.05,.72,c.label.toUpperCase(),2.16,MA.white,'','start');
 return txt(0,6.45,c.label.toUpperCase(),2.21,MA.white);
}
// The scope uses a 760 × 432 viewBox. Leave the existing 86-unit
// encoder row at the bottom, and give the rest of the width to the plot.
const macroHeight=78;
function macroRail(){
 let s=rect(0,0,760,macroHeight,'#102727',5)+line(0,macroHeight,760,macroHeight,'#436563',2);
 for(let i=0;i<4;i++){
   const slot=i+pageSize,k=slots[slot],x=190*i;
   const name=slotName(k).toUpperCase(),dir=pickup(slot),color=tones[owner(k)];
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
function matrixHelp(c){
 if(c.action==='monitor')return {name:'Mono check',value:mono?'Mono':'Stereo',help:'Listen to the center sum. The stereo settings stay in place.'};
 if(c.action==='edit'&&!mapping&&(bank===0||bank===5))return {name:'Edit '+letters[c.i],value:layers[c.i],help:'Jump straight to Voice from Play or Tune. On a layer page the same key changes only the layer.'};
 if(wiper(c)){
   const k=c.key,dry=k.endsWith('levels.0'),delta=get(k)-panelWipers.get(k);
   const name=dry?letters[+k[0]]+' · Dry':layers[+k[0]]+' · pre-fold';
   const help=delta?'Turn '+(delta>0?'clockwise':'counterclockwise')+' to pick up the current value. The sound holds until the pointer catches up.':
     fieldInfo(k)+(dry?' Tap the letter below to switch this path.':'');
   return {name,value:wiperText(k),help};
 }
}
function printMatrix(){
 const sheet=(hp,title,face,test,dimensions)=>`<div class="proof matrixSheet">
   <div class="row micro"><b>MODUL.ARCORE &nbsp; / &nbsp; BAMBAM + FRACAS &nbsp; / &nbsp; 64 HP</b><span>Grip study &nbsp; / &nbsp; 0${hp===42?1:2} of 02</span></div>
   <div class="row heading"><h3>${title} &nbsp; / &nbsp; ${hp} HP</h3><span>${wHP(hp).toFixed(2)} × 128.50 mm &nbsp; / &nbsp; 3U</span></div>
   <div style="width:${wHP(hp)}mm">${face}</div>
   <div class="row footnote"><p><b>${test}</b><br>${dimensions}<br>Cut both panels at the black edge. Leave 0.30 mm between them. Check with real caps and 10 mm plugs.</p>
   <div class="scale"><span class="micro">Print at 100%</span><div class="line"></div><small>50 mm between end marks</small></div></div></div>`;
 const core=vector('proofCore',false,false,0,layout(matrixStudy));
 const fx=fracasFace(22,p,m.controls,false,'matrix',true).replaceAll('-matrix','-proofFX');
 $('#sheet').innerHTML=sheet(42,'BAMBAM Core',core,matrixStudy.test,
   'Use '+matrixStudy.cap+' mm caps on all 27 Core pots and '+matrixStudy.encoderCap+' mm caps on the five encoders.')+
   sheet(22,'Fracas',fx,'Reach Fold B with every CV input patched. Turn the send without catching the key beneath it.',
   'Use 13 mm caps on SAG and Time and '+matrixStudy.cap+' mm on all other pots. White is Classic. Gold after a slash is Fonderie or Split.');
 const t=$('#sheet .trace');if(t)refreshCursor(t,cursor);
}
