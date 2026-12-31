// Patch changes keep the other pitched layer, noise, sub and effects intact.
function setWave(layer,shape,sweep){
 const q=p.channels[layer];
 q.shape=shape;
 if(sweep&&shape>=brownShape)Object.assign(q.scan,{mode:'sweep',start:5/64,end:59/64,time:layer?146:48});
 edit=layer;selectBank(3);
 if(matrixActive())recallWipers();
 drawFace();defaultHint();refresh();
}
function initWaves(){
 const picker=$('#wavePicker'),menus=[$('#waveA'),$('#waveB')];
 menus.forEach((select,layer)=>{
  for(const [group,first,last] of [['Shapes',0,brownShape],['Tabasseur · 65 frames',brownShape,pitchedShapes.length]]){
   const opt=document.createElement('optgroup');opt.label=group;
   for(let i=first;i<last;i++)opt.append(new Option(pitchedShapes[i],i));
   select.append(opt);
  }
  select.onchange=()=>{
   setWave(layer,+select.value,$('#waveSweep').checked);
   if(!running)hit();
  };
 });
 const sync=()=>{$('#waveLoop').textContent=running?'Stop':'Loop'};
 $('#waves').onclick=()=>{
  menus.forEach((select,i)=>select.value=p.channels[i].shape);
  sync();picker.showModal();
 };
 $('#waveDone').onclick=()=>picker.close();
 $('#waveHit').onclick=()=>hit();
 $('#waveLoop').onclick=async()=>{await hit(true);sync()};
 const params=new URLSearchParams(location.search);
 for(const [i,key] of ['waveA','waveB'].entries()){
  const shape=pitchedShapes.indexOf(params.get(key));
  if(shape>=0)setWave(i,shape,true);
 }
}
initWaves();
