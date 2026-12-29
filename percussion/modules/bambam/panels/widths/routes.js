// Routing alternatives for the 64 HP face.
const routeStudies={
 stagger:matrixStagger,grid:matrixGrid,
 blend:{...matrixStagger,pattern:'blend',title:'Blend'},
 arches:{...matrixStagger,pattern:'arches',title:'Arches',
   copy:'Three backlit keys sit above each send bank. Tap across the letters to compare voices, then try turning the lower knobs with the CV row patched.',
   test:'Press B in each group. Turn Dry B above the CV plugs. Check access from both sides.'},
 weave:{...matrixStagger,pattern:'weave',title:'Weave',
   copy:'Each letter shares a column with its knob. Alternate heights open space on both sides of each cap. Try switching B from Dry to Fold by feel.',
   test:'Pinch the three Dry pots from the sides. Find the B keys by touch in the mixer.'},
 pads:{...matrixStagger,pattern:'pads',title:'Keypad',
   copy:'Play a voice across a row. The three columns switch Dry, Fold and Grind. The sockets move closer together to clear the keys.',
   test:'Try all three B routes with one hand in the mixer, then pull the plug nearest Dry C.'}
};
// Ordered across the panel in section coordinates. The key
// letter and the gain always address the same voice, even in the weave.
function routePair(pattern,bank,i){
 const x=bank===0?matrixX(3+i,matrixStagger):8.23+(3*(bank-1)+i)*sendPitch;
 if(pattern==='pads'){
   const potX=bank===0?140.5+21*i:32.55+(3*(bank-1)+i)*14.33;
   const potY=bank===0?(i===1?81.8:76.7):((bank+i)%2?75.35:83.2);
   return {
     pot:{x:potX,y:potY,d:8,legendY:6.85},
     key:{x:[205.91,6.65,20.75][bank],y:85.6+14.1*i,d:10.8}
   };
 }
 const arch=pattern==='arches';
 // Echo the upper stagger so a diagonal pinch on the Level row still fits.
 const raised=(3*bank+i)%2===1;
 const high=!arch&&raised;
 const top=arch?(raised?69.6:73.6):73.15;
 return {
   pot:{x,y:top+(high?0:arch?14.15:14.4),d:8,legendY:high?7.8:-6.55,pinsDown:high},
   key:{x,y:top+(high?14.4:0),d:arch?10:9.5}
 };
}
function routeCore(q,find,control){
 const pattern=q.config.pattern;
 for(let i=0;i<3;i++){
   if(pattern==='blend'){
     Object.assign(control('route',i),{x:164.2+18.75*i,y:79.4,d:11});
     continue;
   }
   const {pot,key}=routePair(pattern,0,i);
   Object.assign(find(i+'levels.0'),pot);
   Object.assign(control('route',i),key);
 }
 for(const jack of q.controls.filter(c=>c.type==='jack')){
   if(pattern==='pads'){
     // Upright with tabs up. Keep all eight CV inputs above the trigger and outputs.
     const upper=cvRow.indexOf(jack.label);
     jack.sideways=false;
     jack.x=88.5+13*(upper<0?patchRow.indexOf(jack.label):upper+.5);
     jack.y=upper<0?112.95:98.5;
   }else jack.y=jack.y>108?114.25:101.75;
 }
 if(pattern==='pads'){
   control('sub').y=76;
   control('monitor').y=86.6;
   Object.assign(find('s0'),{x:101.8,y:76.7});
   Object.assign(find('s1'),{x:120.8,y:81.8});
 }
}
function routeFX(geom,pattern){
 for(const p of geom.parts){
   if(p.type==='knob'&&p.id>=14)Object.assign(p,routePair(pattern,1+p.bank,(p.id-14)%3).pot);
   if(p.type==='key')Object.assign(p,routePair(pattern,1+p.bank,p.id%3).key);
   if(p.type!=='jack')continue;
   if(pattern==='pads'){
     const upper=[3,4,5,6,7,10].indexOf(p.id);
     p.x=35.4+12.6*(upper<0?[0,1,2,8,9,11].indexOf(p.id)+.5:upper);
     p.y=upper<0?112.95:98.5;
   }else{
     if(p.y>108)p.x=8.5+(geom.w-17)*([0,1,2,null,8,9].indexOf(p.id)+.5)/6;
     p.y=p.y>108?114.25:101.75;
   }
 }
}
function routeArt(pattern,core){
 let s='';
 if(pattern==='blend'&&core){
   return MA.wave(100,67.55,52,.42,2)+MA.node(matrixX(3,matrixStagger)-1.5*matrixStagger.stereoPitch,76.7)+
    MA.path('M155.09 68V90',.27)+MA.type(184,70.8,'VOICES',2.9,MA.gold)+MA.wave(93,93.15,229,.34,2);
 }
 if(pattern==='pads'){
   s+=core?MA.wave(100,67.55,110,.42,3)+MA.path('M130.65 70V89 M198.55 70V118',.23):
     MA.path('M28.05 85V118 M68.35 70V89',.23);
   for(const bank of core?[0]:[1,2]){
     const {x}=routePair(pattern,bank,0).key;
     s+=MA.type(x,76.4,['DRY','FOLD','GRIND'][bank],2.95,MA.gold);
     for(const y of [92.65,106.75])s+=MA.node(x,y);
   }
 }else{
   if(core)s+=MA.wave(100,67.55,52,.42,2)+MA.node(matrixX(3,matrixStagger)-1.5*matrixStagger.stereoPitch,76.7);
   if(pattern==='arches'){
     for(const bank of core?[0]:[1,2]){
       const {x,y}=routePair(pattern,bank,1).key;
       for(const side of [-1,1]){
         const step=(bank===1?-4:4)/19;
         s+=MA.path('M'+(x+side*6.4)+' '+(y+6.4*step)+'l'+side*6.2+' '+6.2*step,.25);
       }
     }
   }
   const div=core?155.09:55.73;
   s+=MA.path('M'+div+' 68V92',.27);
   if(core)s+=MA.wave(93,93.15,229,.34,2);
 }
 return s;
}
// Measure a flat contact patch against the actual caps, keys and
// 10 mm plugs in both panels. An empty finger overlay is never printed.
function routeClearance(){
 const parts=[];
 for(const face of document.querySelectorAll('#device .pair .face')){

   for(const el of face.querySelectorAll('.control')){
     const c=m.controls[+el.dataset.n];
     const t=face.getScreenCTM().inverse().multiply(el.getScreenCTM());
     parts.push({el,x:t.e,y:t.f,r:+el.dataset.d/2,key:c.action==='route',plug:c.type==='jack'});
   }
 }
 const keys=parts.filter(p=>p.key),plugs=parts.filter(p=>p.plug);
 const info=$('#reachInfo'),test=!$('#padSize').hidden,diameter=+$('#padSize').value;
 const count=blendActive()?6:9;
 if(keys.length!==count){
   info.textContent='Check the routing keys in this layout.';
   return;
 }
 let clear=0,limit=Infinity;
 for(const k of keys){
   const radius=Math.min(...parts.filter(p=>p!==k).map(p=>Math.hypot(p.x-k.x,p.y-k.y)-p.r));
   limit=Math.min(limit,2*radius);
   const ok=2*radius>=diameter;
   if(ok)clear++;
   if(test)k.el.insertAdjacentHTML('beforeend',circ(0,0,diameter/2,'none','class="reach" stroke="'+(ok?'#95f6d8':'#ff735a')+'" stroke-width=".58"'));
 }
 const gap=Math.min(...keys.flatMap(k=>plugs.map(p=>Math.hypot(p.x-k.x,p.y-k.y)-p.r-k.r)));
 const result=test?clear+'/'+count+' keys clear a '+diameter+' mm circle. Mint clears, orange touches. ':'';
 const spacing=matrixStudy.voice==='mixer'?' · '+stripGaps(matrixStudy):'';
 info.textContent=result+'Smallest clear diameter at a key '+limit.toFixed(1)+' mm · '+gap.toFixed(2)+' mm minimum key to plug gap'+spacing;
}
