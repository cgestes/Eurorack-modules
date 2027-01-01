// Spread the rows across the available height. Counter-scale each shaft,
// key and socket around its own centre so it stays round. Only the live
// SVG changes. The physical drawing and printed panel stay at 1:1.
function fitStage(){
 const face=$('#device svg.face');
 if(!face)return;
 const active=document.documentElement.classList.contains('stage');
 const mixer=matrixStudy.voice==='mixer';
 $('#stageKeys').classList.toggle('alt',!mixer);
 if(active)face.setAttribute('preserveAspectRatio','none');
 else face.removeAttribute('preserveAspectRatio');
 const box=face.getBoundingClientRect(),panel=face.viewBox.baseVal;
 if(!box.width||!box.height)return;
 const sx=box.width/panel.width,sy=box.height/panel.height;
 const scale=Math.min(sx*1.08,sy);
 // Leave room for the transport without moving the physical drawing.
 const compact=active&&mixer&&innerWidth>innerHeight;
 // Keep Mode beside Travel. Fit all four dials to the left of the
 // transport, with a little extra clearance on the narrowest screens.
 const first=225.6;
 const end=compact?($('.stagePair').getBoundingClientRect().left-box.left)/sx:0;
 const pitch=Math.min(15.6,(end-first-8)/3);
 const rowScale=Math.min(scale,sx*Math.max(.96,pitch/12.5));
 for(const part of face.querySelectorAll('.control, .mount')){
   const base=part.dataset.mountAt??part.getAttribute('transform');
   if(active){
     part.dataset.mountAt=base;
     const c=m.controls[part.dataset.n];
     const i=c?.dial==='mode'?3:['1subLevel','s1','s0'].indexOf(c?.key);
     const row=compact&&i>=0;
     const offset=row?translate(first+i*pitch-outputX(i===3?4:i),i===3?82.7-outputY(4):0):'';
     const size=row?rowScale:scale;
     part.setAttribute('transform',base+' '+offset+' scale('+size/sx+' '+size/sy+')');
   }else if(part.dataset.mountAt){
     part.setAttribute('transform',base);
     delete part.dataset.mountAt;
   }
 }
}

// WebKit can leave the first resume suspended or reject it when the audio
// device starts up. Retry once on that context, before scheduling any audio.
async function startStageLoop(){
 const play=$('#stagePlay');
 if(running)return hit(true);
 if(play.hasAttribute('aria-busy'))return;
 $('#playingValue').hidden=true;
 play.setAttribute('aria-busy','true');
 play.lastElementChild.textContent='Wait';
 let timer;
 try{
   const ctx=connectAudio().context;
   for(let attempt=0;ctx.state!=='running'&&attempt<2;attempt++){
     try{
       await Promise.race([ctx.resume(),new Promise((_,reject)=>{
         timer=setTimeout(()=>reject(new Error('Audio start timed out')),2000);
       })]);
     }catch(err){
       if(attempt||ctx.state!=='suspended'||err.name==='NotAllowedError')throw err;
     }finally{clearTimeout(timer)}
   }
   if(ctx.state==='running'&&!running&&!document.hidden&&document.documentElement.classList.contains('stage'))await hit(true);
 }catch(err){read('Playback error','',err.message)}
 finally{
   play.removeAttribute('aria-busy');
   if(!running){
     play.lastElementChild.textContent='Loop';
     showPanelValue({name:'Audio paused',value:'Tap Loop again'});
   }
 }
}

// Phone landscape is also usable in web views without the Fullscreen API.
// Only ask to hide browser controls on an explicit tap.
function initFullscreen(){
 const root=document.documentElement;
 const landscape=matchMedia('(orientation:landscape) and (pointer:coarse) and (max-height:540px) and (max-width:1024px)');
 const enter=$('#showStage'),leave=$('#exitStage'),expand=$('#expandStage');
 const more=$('#stageMore'),bar=$('#transportBar');
 const available=()=>!!(document.fullscreenEnabled&&root.requestFullscreen);
 const active=()=>root.classList.contains('stage');
 let automatic=false,owned=false,priorY=0;
 const observer=new ResizeObserver(()=>{if(active())fitStage()});
 function menu(on){
   root.classList.toggle('stageMenu',on);
   more.setAttribute('aria-expanded',String(on));
   more.lastElementChild.textContent=on?'Close':'More';
   $('#playingValue').hidden=true;
 }
 function show(auto){
   if(!matrixActive()||active())return;
   priorY=scrollY;automatic=auto;
   expand.hidden=!available();
   root.classList.add('stage');
   fitStage();
   observer.observe(device);
 }
 function close(){
   if(!active())return;
   automatic=false;
   observer.disconnect();
   menu(false);
   root.classList.remove('stage');
   fitStage();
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
 $('#stagePlay').onclick=startStageLoop;
 $('#stageTravel').onclick=travel.trigger;
 more.onclick=()=>menu(!root.classList.contains('stageMenu'));
 document.addEventListener('pointerdown',e=>{
   if(root.classList.contains('stageMenu')&&!bar.contains(e.target)&&!more.contains(e.target))menu(false);
 },true);
 document.addEventListener('keydown',e=>{
   if(!active()||e.key!=='Escape'||e.defaultPrevented||$('dialog[open]')||mapping)return;
   if(root.classList.contains('stageMenu')){menu(false);more.focus()}
   else close();
 },true);
 $('#prevPatch').onclick=()=>choose((preset+soundNames.length-1)%soundNames.length);
 $('#nextPatch').onclick=()=>choose((preset+1)%soundNames.length);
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
 if(!document.documentElement.matches('.stage:not(.stageMenu)'))return;
 const el=$('#playingValue');
 el.firstElementChild.textContent=name;
 el.lastElementChild.textContent=value;
 el.hidden=false;
 clearTimeout(feedbackTimer);
 feedbackTimer=setTimeout(()=>{el.hidden=true},1650);
}
initFullscreen();
