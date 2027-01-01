// The 64 HP front owns its wipers, EDIT/ON/FX buttons, macros, Travel and
// clock. A sound owns only encoder targets in the selected block.
const library=(()=>{
 const defaults=encoderDefaults();
 delete defaults['@bpm'];
 const spatial=k=>k.startsWith('@')||k==='r5'||/pan|widen|sideDrive|fxSide|noiseSide/.test(k);
 const layer=i=>Object.keys(defaults).filter(k=>!spatial(k)&&(k[0]===String(i)||k[0]==='abc'[i]));
 const blocks={
  Punch:{keys:layer(0),items:[
   ['Classic','Single sine · clean clip',{}],
   ['Hammer','Tanh Body · diode snap',{'0shape':16,'0clip':1,'0scan.mode':2,'0scan.time':28,'0scan.end':440}],
   ['Snap','Chirp Fold · short return',{'0shape':11,'0scan.mode':2,'0scan.end':583,'0scan.time':17,'0clip':2}],
   ['Sweep','Sine to hard sync',{'0scan.mode':1,'0scan.target':6,'0scan.time':76,'0scan.end':520}],
   ['Knock','Octave · three close voices',{'0shape':5,'0clip':3,'0count':1,'0stack':34,'0cents':7}],
   ['Laser','FM to pulse · fast return',{'0shape':7,'0scan.mode':2,'0scan.target':3,'0scan.time':36}],
   ['Crush','Kick Steps · fuzz',{'0shape':15,'0clip':2,'0scan.mode':1,'0scan.time':45}],
   ['Hydraulic','Damped chain · wide stack',{'0shape':17,'0count':2,'0stack':58,'0cents':31,'0scan.mode':2,'0scan.time':110}]
  ]},
  Bass:{keys:layer(1),items:[
   ['Round','Single sine · diode',{}],
   ['Rubber','Triangle to octave · soft return',{'1shape':1,'1scan.mode':2,'1scan.target':5,'1scan.time':120,'1clip':3}],
   ['Zaag','Seven saw voices · fuzz',{'1shape':19,'1count':3,'1stack':81,'1cents':38,'1clip':2,'1scan.mode':1,'1scan.time':188}],
   ['Reese','Slow detune around a saw',{'1shape':2,'1count':1,'1stack':88,'1cents':14,'1clip':3}],
   ['Vowels','Saw through moving formants',{'1shape':2,'1+formant':85,'1+resonance':79,'1+vtime':229}],
   ['Glide','Pulse · rise a fifth over four hits',{'1shape':3,'1+slide':1,'1+interval':7,'1+glide':177}],
   ['Growl','Riddim sweep · resonant throat',{'1shape':18,'1scan.mode':2,'1scan.time':285,'1+formant':41,'1+vstart':73,'1+vend':10,'1+vtime':205}],
   ['Reverse','Climbing Band · falling legato',{'1shape':10,'1scan.mode':1,'1scan.time':288,'1+slide':2,'1+interval':-12,'1+glide':256}]
  ]},
  Texture:{keys:layer(2),items:[
   ['Air','White hiss · high pass',{'2color':1,'2filterType':3,'2cutoff':4800,'2+tail':155,'2+metal':32}],
   ['Glass','FM clang · bright steel comb',{'2shape':5,'2comb':86,'2combDamp':14,'2+metal':184,'2+tail':19}],
   ['Scrap','Hollow comb · crushed impacts',{'2shape':2,'2comb':-80,'2combDamp':42,'2crush':44,'2vary':31,'2+rattle':72,'2color':3}],
   ['Spring','Elastic comb · rising bend',{'2shape':3,'2comb':88,'2combDamp':20,'2bend':-16,'2+metal':210}],
   ['Chain','808 cluster · choked burst',{'2shape':4,'2burst':46,'2+rattle':78,'2vary':55,'2+closeat':144,'2+choke':27}],
   ['Clap','Four-hit burst · crushed snap',{'2color':1,'2burst':56,'2bend':18,'2crush':32,'2filterType':2,'2cutoff':1900,'2qRes':54}],
   ['Rattle','Pink noise · falling band pass',{'2color':2,'2+rattle':92,'2filterType':2,'2cutoff':1750,'2qRes':67,'2envAmt':63,'2envTime':140}],
   ['Steam','Slow white swell · high pass',{'2color':1,'2+attack':85,'2+curve':2,'2+tail':250,'2filterType':3,'2cutoff':2700}]
  ]},
  Space:{keys:Object.keys(defaults).filter(spatial),items:[
   ['Centre','Centre the layers · dry sides down',{'0pan':0,'1pan':0,'2pan':0,'0fxSide':0,'1fxSide':0,'2fxSide':0}],
   ['Wide','Clean width on all three layers',{'0widen':22,'1widen':57,'2widen':79,'2noiseSide':56}],
   ['Side drive','Saturated bass sides · Bite cut',{'1widen':78,'1sideDrive':89,r5:-4}],
   ['Dirty sides','Driven punch and air',{'0widen':38,'0sideDrive':60,'2widen':92,'2sideDrive':82,'2noiseSide':78}],
   ['Split','Keep punch centred · spread texture',{'0pan':0,'0fxSide':0,'1fxSide':24,'2widen':96,'2noiseSide':92}],
   ['Pump','Linked SAG · broad returns',{'@sagLink':100,'1widen':36,'2widen':49}],
   ['Unstable','Hot sides · unlinked SAG',{'0widen':72,'0sideDrive':86,'1widen':92,'1sideDrive':65,'2noiseSide':74}],
   ['Cinema','Narrow bass · broad air',{'0widen':17,'1pan':20,'1fxSide':14,'2widen':87,'2noiseSide':100}]
  ]}
 };
 function capture(){
  return Object.fromEntries(Object.keys(defaults).map(k=>[k,k.endsWith('scan.end')?p.channels[+k[0]].scan.end*640:get(k)]));
 }
 function apply(values){
  for(const [k,v] of Object.entries(values)){
   if(!targets.includes(k))continue;
   if(k.endsWith('scan.end'))p.channels[+k[0]].scan.end=v/640;
   else if(v!==get(k))set(k,v);
  }
  tools.reset(p.mods);refresh();
  if(onBeat){rebuild(false);begin(true,true)}
 }
 // The engine renders complete hits. Give it a short render lead, then
 // schedule the replacement buffer from the audio clock, on the grid.
 let timer,onBeat=false;
 function stage({token}){
  if(!running||!player.current?.source.loop)return false;
  const {origin,period}=player.current;
  const now=audioCtx.currentTime,at=origin+Math.ceil((now+.012-origin)/period)*period;
  function launch(){
   const wait=at-audioCtx.currentTime-.065;
   if(wait>0){timer=setTimeout(launch,Math.max(4,wait*1000));return}
   onBeat=running;
   try{library.commit(token)}finally{onBeat=false}
  }
  timer=setTimeout(launch,Math.max(0,(at-now-.065)*1000));
  return true;
 }
 function hints(scope,v){
  const tips=[],whole=scope==='All';
  for(const [i,s] of ['Punch','Bass','Texture'].entries()){
   if(!whole&&scope!==s)continue;
   const name='ABC'[i];
   if(!p.on[i])tips.push('Enable '+name);
   else if(!p['abc'[i]][4])tips.push('Raise '+name+' Level');
   else if(!p.channels[i].levels.some(Boolean))tips.push('Raise '+name+' trim');
   else if(i===2&&v['2color']===1&&!p.c[1])tips.push('Turn C toward noise');
   else if(i===2&&v['2bend']&&!v['2burst']&&p.c[1]===100&&v['2color']!==0)tips.push('Turn C toward metal');
  }
  if(whole||scope==='Space'){
   if(mono)tips.push('Switch to stereo');
   else if(!p.stereo[0])tips.push('Raise Width');
   if(v.r5&&!p.fonderie)tips.push('Enable Fonderie for Bite cut');
   if(v['@sagLink']&&!p.stereoFX)tips.push('Enable Stereo FX for link');
   else if(v['@sagLink']&&!p.sag)tips.push('Raise SAG');
  }
  return tips;
 }
 // The previous selector started at three voices. Keep its saved
 // positions sounding the same, including stacks parked at zero gain.
 function upgrade(saved){
  for(const scope of ['All',...Object.keys(blocks)]){
   if(!Array.isArray(saved?.[scope]))continue;
   for(const v of saved[scope]){
    if(!v||typeof v!=='object')continue;
    delete v['@profile'];
    for(const k of ['0count','1count','2count'])if(Number.isInteger(v[k])&&v[k]>=0&&v[k]<4)v[k]++;
   }
  }
  return saved;
 }
 return soundLibrary({instrument:'bambam',version:2,upgrade,blocks,defaults,capture,apply,stage,cancel:()=>clearTimeout(timer),hints,
  kits:[
   ['Piston','Sine pair · white air · centre',0,0,0,0],
   ['Glass jaw','Hammer · rubber · glass · wide',1,1,1,1],
   ['Saw mill','Crush · zaag · chain · side drive',6,2,4,2],
   ['Scrapyard','Hydraulic · growl · scrap · dirty',7,6,2,3],
   ['Tunnel','Knock · reese · steam · cinema',4,3,7,7],
   ['Clap talk','Laser · vowels · clap · split',5,4,5,4]
  ],protections:{Tune:['a0','b0'],Time:['a1','b1','c2'],Levels:['0levels.0','1levels.0','2levels.0','1anchor']},
  repaint:()=>{const el=document.activeElement;drawFace(el?.closest('#device .control')?.dataset.n)}
 });
})();
function recallDisplay(){
 const r=library.screen(),accent=r.state==='BROWSE'?mint:amber;
 const lineText=(y,s,c,size)=>labelAt(24,y,s,c,Math.min(size,710/(.59*s.length)));
 return '<g class="trace travelTrace" tabindex="0" role="button" aria-label="Recall · '+r.scope+' · '+r.name+' · '+r.state+'">'+
  rect(0,0,760,432,glass,8)+rect(0,0,760,51,'#10302e',7)+
  lineText(36,'RECALL   /   '+r.scope.toUpperCase(),mint,26)+labelAt(736,36,r.state,accent,25,'end')+
  lineText(117,r.name,cream,54)+labelAt(736,110,r.marker,soft,24,'end')+
  lineText(161,r.detail,soft,25)+line(24,184,736,184,'#36534e',2)+
  lineText(223,r.guidance,r.blocked?amber:mint,25)+lineText(271,r.action,accent,26)+
  lineText(319,'3 toggle   /   '+r.guide+'   /   '+pageName(0).toUpperCase()+' exit',soft,22)+
  matrixEncoderRow()+rect(0,0,760,432,'transparent')+'</g>';
}
