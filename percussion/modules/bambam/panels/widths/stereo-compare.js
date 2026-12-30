// Runs inside the library. Nothing here writes to the editor or changes
// what Load patch will recall. Keep the loop phase when switching renders.
const compare=find('.s-compare'),routeKeys=[...compare.querySelectorAll('button')];
const originalFooter=find('footer').textContent;
let routes;
function route(i){
  preview=routes[i];
  for(const [j,key] of routeKeys.entries())key.setAttribute('aria-pressed',String(i===j));
  drawPreview();
}
for(const [i,key] of routeKeys.entries()){
  key.onclick=()=>{route(i);listen(repeat,true)};
}
function preparePreview(patch){
  const enabled=family(chosen)==='Stereo';
  popup.classList.toggle('compare',enabled);
  compare.hidden=!enabled;
  find('#s-load').textContent=enabled?'Load linked ↗':'Load patch ↗';
  find('footer').textContent=enabled?'Load recalls the linked preset at its original level.':originalFooter;
  if(enabled){
    routes=stereoAuditions(patch);
    routeKeys[2].textContent='Link '+patch.sagLink+'%';
    route(2);
  }else{
    routes=null;
    preview=renderMix(patch);
    drawPreview();
  }
}
