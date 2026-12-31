// Download mode. The strip holds the hit on the scope: the last one heard or edited.
// Name a single voice, so a kick and its texture can be saved separately.
function takeName(){
 const heard=q=>[...letters].filter((_,i)=>q.on[i]&&q['abc'[i]][4]&&(q.solo<0||q.solo===i)).join('');
 const voices=heard(p);
 return voices===heard(reference(preset))?'':voices.split('').join('+');
}
oneShot=downloadStrip({
 button:$('#oneShot'),
 sound:()=>queued||!sound?null:{channels:mono?[sound.audio]:[sound.left,sound.right],rate},
 // A loop can cut a long texture at the beat. The file keeps its tail.
 exact(){
  if(!sound.cycle)return null;
  const hit=renderMix(linked?p:{...p,bypass:true,muteGrind:true});
  return {channels:mono?[hit.audio]:[hit.left,hit.right],rate};
 },
 name:()=>({title:[p.name,takeName()].filter(Boolean).join(' · '),file:oneShotFile('BAMBAM',p.name,takeName())}),
 hit:()=>{if(running)stop();hit()},
 step:d=>choose((preset+soundNames.length+d)%soundNames.length),
 // One shots never loop. Keep the hit that was playing.
 show:()=>{if(running)stop()}
});
$('#oneShot').addEventListener('click',()=>{
 if(oneShot.open&&document.documentElement.classList.contains('stageMenu'))$('#stageMore').click();
});
if(new URLSearchParams(location.search).get('download')==='1')oneShot.toggle(true);
