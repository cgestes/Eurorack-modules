// Spread the rows across the available height. Counter-scale each shaft,
// key and socket around its own centre so it stays round. Only the live
// SVG changes. The physical drawing and printed panel stay at 1:1.
function fitStage(){
 const face=$('#device svg.face');
 if(!face)return;
 const active=document.documentElement.classList.contains('stage');
 if(active)face.setAttribute('preserveAspectRatio','none');
 else face.removeAttribute('preserveAspectRatio');
 const box=face.getBoundingClientRect(),panel=face.viewBox.baseVal;
 if(!box.width||!box.height)return;
 // Use the decorative rail over the macros for the app controls.
 // On short screens extend just that rail until their hit boxes clear M1–4.
 // All 102 hardware positions keep a common coordinate system.
 const rail=active&&innerWidth>innerHeight?$('.stagePair').getBoundingClientRect().height:0;
 // The first 8 mm are above the macro touch targets on every 64 HP layout.
 const sy=Math.min(box.height/H,(box.height-rail)/(H-8));
 const extra=Math.max(0,box.height/sy-H);
 panel.y=-extra;panel.height=H+extra;
 const sx=box.width/panel.width;
 const scale=Math.min(sx*1.08,sy);
 face.style.setProperty('--trim',(-extra/2)+'px');
 const background=face.querySelector(':scope > g > rect:first-child');
 background.setAttribute('y',-extra);
 background.setAttribute('height',H+extra);
 for(const part of face.querySelectorAll('.control, .mount')){
   const base=part.dataset.mountAt??part.getAttribute('transform');
   if(active){
     part.dataset.mountAt=base;
     part.setAttribute('transform',base+' scale('+scale/sx+' '+scale/sy+')');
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
 const installed=navigator.standalone===true||matchMedia('(display-mode: standalone)').matches;
 const help=document.getElementById('fullscreenHelp');
 const browserFull=matchMedia('(display-mode: fullscreen)');
 browserFull.addEventListener('change',syncExpand);
 function syncExpand(){
   expand.hidden=installed||!!document.fullscreenElement||browserFull.matches;
 }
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
   syncExpand();
   root.classList.add('stage');
   fitStage();
   observer.observe(device);
 }
 function close(){
   if(!active())return;
   automatic=false;
   observer.disconnect();
   menu(false);help.close();
   root.classList.remove('stage');
   fitStage();
   if(owned&&document.fullscreenElement===root)document.exitFullscreen().catch(()=>{});
   window.scrollTo(0,priorY);
 }
 // Only a user gesture can enter browser fullscreen. A direct link and
 // automatic rotation fit the panel and leave the fullscreen key available.
 async function maximize(){
   if(!active()||installed||browserFull.matches||document.fullscreenElement)return;
   menu(false);
   if(document.fullscreenEnabled&&root.requestFullscreen){
     try{
       await root.requestFullscreen({navigationUI:'hide'});
       return;
     }catch{} // Embedded browsers can advertise fullscreen and still deny it.
   }
   if(!active()||help.open)return;
   const ios=/iPhone|iPod|iPad/.test(navigator.userAgent)||
     (navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
   document.getElementById('safariHelp').hidden=!ios;
   document.getElementById('browserHelp').hidden=ios;
   help.showModal();
 }
 document.addEventListener('fullscreenchange',()=>{
   if(document.fullscreenElement===root){owned=true;automatic=false}
   else if(owned){owned=false;close()}
   syncExpand();
 });
 enter.onclick=()=>{show(false);maximize()};
 expand.onclick=maximize;
 leave.onclick=close;
 $('#stagePlay').onclick=startStageLoop;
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
 const map=$('#parameterMap');
 if(!map.open&&(param==='1'||(installed&&param!=='0')))show(false);
 else if(param!=='0'){
   const rotate=()=>{
     // Keep a visible parameter list anchored after the panel above it resizes.
     const box=map.getBoundingClientRect();
     if(!active()&&map.open&&box.bottom>0&&box.top<innerHeight){
       requestAnimationFrame(()=>map.scrollIntoView());
     }else if(landscape.matches)show(true);
     else if(automatic)close();
   };
   landscape.addEventListener('change',rotate);
   if(!map.open)rotate();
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
