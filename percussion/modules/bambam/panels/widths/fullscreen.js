// Phone landscape is also usable in web views without the Fullscreen API.
// Only ask to hide browser controls on an explicit tap.
function initFullscreen(){
 const root=document.documentElement;
 const landscape=matchMedia('(orientation:landscape) and (pointer:coarse) and (max-height:540px) and (max-width:1024px)');
 const enter=$('#showStage'),leave=$('#exitStage'),expand=$('#expandStage');
 const available=()=>!!(document.fullscreenEnabled&&root.requestFullscreen);
 const active=()=>root.classList.contains('stage');
 let automatic=false,owned=false,priorY=0;
 function show(auto){
   if(!matrixActive()||active())return;
   priorY=scrollY;automatic=auto;
   expand.hidden=!available();
   root.classList.add('stage');
 }
 function close(){
   if(!active())return;
   automatic=false;
   root.classList.remove('stage');
   $('#playingValue').hidden=true;
   if(owned&&document.fullscreenElement===root)document.exitFullscreen().catch(()=>{});
   window.scrollTo(0,priorY);
 }
 async function maximize(){
   if(!available())return;
   expand.hidden=true;
   try{await root.requestFullscreen({navigationUI:'hide'})}
   catch{} // Keep the fitted panel when the browser refuses native fullscreen.
 }
 document.addEventListener('fullscreenchange',()=>{
   if(document.fullscreenElement===root){owned=true;automatic=false;expand.hidden=true}
   else if(owned){owned=false;close()}
 });
 enter.onclick=()=>{show(false);maximize()};
 expand.onclick=maximize;
 leave.onclick=close;
 document.addEventListener('keydown',e=>{
   if(e.key==='Escape'&&!e.defaultPrevented&&!$('dialog[open]')&&!mapping)close();
 },true);
 $('#prevPatch').onclick=()=>choose((preset+soundNames.length-1)%soundNames.length);
 $('#nextPatch').onclick=()=>choose((preset+1)%soundNames.length);
 $('.toolbar').addEventListener('pointerdown',()=>{$('#playingValue').hidden=true});
 const param=new URLSearchParams(location.search).get('fullscreen');
 if(param==='1')show(false);
 else if(param!=='0'){
   const rotate=()=>{
     if(landscape.matches)show(true);
     else if(automatic)close();
   };
   landscape.addEventListener('change',rotate);
   rotate();
 }
}
let feedbackTimer;
function showPanelValue({name,value}){
 if(!document.documentElement.classList.contains('stage'))return;
 const el=$('#playingValue');
 el.firstElementChild.textContent=name;
 el.lastElementChild.textContent=value;
 el.hidden=false;
 clearTimeout(feedbackTimer);
 feedbackTimer=setTimeout(()=>{el.hidden=true},1650);
}
initFullscreen();
