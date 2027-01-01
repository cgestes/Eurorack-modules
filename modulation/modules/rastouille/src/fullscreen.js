// The rack and Forge host this same document. Their frames own their sizing and transport.
if(window === window.top) stage=fullscreenPlayer();
else $('#showStage').hidden=true;

function fullscreenPlayer(){
 const root=document.documentElement,app=$('#stage'),deck=$('#deck'),menu=$('#stageMenu');
 const more=$('#stageMore'),play=$('#stagePlay'),expand=$('#expandStage'),screen=$('#screenKey');
 const help=$('#fullscreenHelp'),entry=$('#showStage'),message=$('#playingValue');
 const landscape=matchMedia('(orientation:landscape) and (pointer:coarse) and (max-height:540px) and (max-width:1024px)');
 const installed=navigator.standalone===true||matchMedia('(display-mode: standalone)').matches;
 const browserFull=matchMedia('(display-mode: fullscreen)');
 let automatic=false,owned=false,priorY=0,timer,zoom=false,picking=false,tilesKey='';
 const active=()=>!app.hidden;
 const parts=new Map(),placed=[],rack=panel.closest('.rack');
 const observer=new ResizeObserver(fit);
 // Both sizes share one set of LCD targets and the same encoder gestures.
 $('.glass').append($('#tiles'));
 $('#mirrorKeys').hidden=false;
 $('#mirrorHome').onclick=()=>edit(0,2);
 $('#mirrorLeft').onclick=()=>edit(-1);
 $('#mirrorRight').onclick=()=>edit(1);
 $('#mirrorPush').onclick=()=>edit(0,1);
 $('#traces').innerHTML=repeat(5,i=>'<path d="M0 '+(8+2*i)+' C54 '+(8+2*i)+' 58 '+(24-2*i)+' 80 12 S103 '+(2+i*2)+' 160 '+(8+i*2)+'"/>');

 // Move the real editor, leaving its listeners, selections and model intact.
 function place(selector,destination){
   const el=$(selector),marker=document.createComment(selector);
   el.before(marker);
   placed.push(()=>marker.replaceWith(el));
   $(destination).append(el);
   return marker;
 }
 // Ctrl-P still prints the original 1:1 plate, even from the enlarged LCD.
 let rackSlot;
 window.addEventListener('beforeprint',()=>{
   if(!active())return;
   observer.disconnect();
   restore();
   rack.removeAttribute('style');
   rackSlot.before(rack);
 });
 window.addEventListener('afterprint',()=>{
   if(!active())return;
   deck.append(rack);fit();observer.observe(deck);
 });
 function show(auto){
   if(active())return;
   priorY=scrollY;automatic=auto;
   cancelKeys();
   rackSlot=place('.rack','#deck');
   place('#tiles','#deck');
   place('#presets','#soundBank');
   place('#pause','#shortcuts');
   place('#reading','#readout');
   place('.transport .group','#clock');
   place('#restart','#clock');
   place('#modelrow','#stageModel');
   place('#patch-desc','#stageModel');
   place('.pitch','#pitchTab');
   for(const name of ['.patch-head','.patch.keys','#matrix','#xpatch','#tip'])place(name,'#inputTab');
   app.hidden=false;
   root.classList.add('stage');
   mount();sync();gainUpdate();syncExpand();observer.observe(deck);
 }
 function close(){
   if(!active())return;
   cancelKeys();menu.close();help.close();
   if(picking)edit(0,2);
   automatic=false;zoom=false;observer.disconnect();
   clearTimeout(timer);message.hidden=true;
   restore();
   rack.removeAttribute('style');
   for(const {node} of parts.values()){
     if(!node.hasAttribute('data-jack-key'))continue;
     for(const attr of ['data-jack-key','role','aria-label','tabindex'])node.removeAttribute(attr);
   }
   parts.clear();
   for(const undo of placed.splice(0))undo();
   $('#tiles').removeAttribute('style');
   app.hidden=true;root.classList.remove('stage');gainUpdate();
   if(owned&&document.fullscreenElement===root)document.exitFullscreen().catch(()=>{});
   entry.focus({preventScroll:true});window.scrollTo(0,priorY);
 }
 function restore(){
   for(const {node,home} of parts.values())node.setAttribute('transform',home);
   panel.querySelector('[data-part=meters]')?.remove();
   panel.setAttribute('viewBox','0 0 '+(hp*5.08-.3+(xShown?20.32:0))+' 128.5');
 }
 function placePart(name,x,y,s,sy=s){
   parts.get(name).node.setAttribute('transform','translate('+x+' '+y+') scale('+s+' '+sy+')');
 }
 function mount(){
   if(!active())return;
   parts.clear();
   for(const node of panel.querySelectorAll('[data-part]'))parts.set(node.dataset.part,{node,home:node.getAttribute('transform')});
   // Shortcuts on the four trigger and four CV sockets point to the existing patch rows.
   for(const i of ids){
     for(const [j,label] of ['Pulse trigger','Set CV input'].entries()){
       const jack=parts.get('jack'+i+j).node;
       jack.dataset.jackKey=(j?'cv':'hit')+i;
       jack.setAttribute('role','button');
       jack.setAttribute('aria-label',label+' '+(i+1));
       jack.setAttribute('tabindex','0');
     }
   }
   fit();
 }
 function socket(e){
   const id=e.target.closest('[data-jack-key]')?.dataset.jackKey;
   if(!id)return;
   e.preventDefault();
   const control=$('#'+id);
   if(id.startsWith('hit')){
     if(control.disabled)feedback(+id.slice(-1),'Trigger','Linked');
     else control.click();
   }else{
     openMenu('inputTab');
     control.focus();
   }
 }
 panel.addEventListener('click',socket);
 panel.addEventListener('keydown',e=>{if(!e.repeat&&['Enter',' '].includes(e.key))socket(e)});
 function box(el,x,y,w,h){
   Object.assign(el.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px'});
 }
 function fit(){
   if(!active())return;
   const w=deck.clientWidth,h=deck.clientHeight;
   if(!w||!h)return;
   const wide=w>h*1.08,quick=$('#quick'),pt=hp*5.08-.3;
   const band=Math.min(h*.26,Math.max(58,h*.17));
   const enlarged=zoom;
   deck.classList.toggle('wide',wide||enlarged);
   app.classList.toggle('upright',!wide&&!enlarged);
   deck.classList.toggle('zoom',enlarged);
   screen.setAttribute('aria-expanded',zoom);
   screen.title=zoom?'Return to panel':'Enlarge LCD';
   screen.setAttribute('aria-label',screen.title);
   restore();
   if(!wide&&!enlarged){
     // The original upright drawing, including X, always keeps its aspect ratio.
     const mw=pt+(xShown?20.32:0),scale=Math.min(w/mw,(h-band)/128.5);
     const width=scale*mw,height=scale*128.5;
     const top=(h-band-height)/2;
     box(rack,(w-width)/2,top,width,height);
     box(screen,(w-width)/2+(pt/2-17.5)*scale,top+10.75*scale,35*scale,20*scale);
     box($('#tiles'),(w-width)/2+(pt/2-16.175)*scale,top+12.055*scale,32.35*scale,17.39*scale);
     box(quick,(w-Math.min(w*.96,580))/2,h-band,Math.min(w*.96,580),band);
     return;
   }
   box(rack,0,0,w,h);
   panel.setAttribute('viewBox','0 0 '+w+' '+h);
   // Landscape is the same faceplate folded into two banks. Use a single
   // scale per control, including its hit target, so the shafts stay round.
   const split=enlarged ? 0 : w*(xShown ? .575 : .505),room=w-split;
   let trim='';
   if(!enlarged){
     const bank=split*(xShown?.81:1),col=bank/4;
     const d=Math.min(col/18,h/87),row=h*.192;
     if(s7Panel)placePart('waves',0,h*.043-32.5*row/17.5,bank/pt,row/17.5);
     for(const i of ids){
       const x=col*(i+.5);
       for(let j=0;j<3;j++)placePart('pot'+i+j,x,h*.117+j*row,d);
     }
     const start=h*.615,jx=bank/(s7Panel?6:4),jy=(h-start)/3;
     const jackSize=Math.min(jy/12.2,jx/11);
     for(let i=0;i<(s7Panel?6:4);i++){
       for(let k=0;k<3;k++)placePart('jack'+i+k,jx*(i+.5),start+jy*(k+.43),jackSize);
     }
     trim='<path d="M'+split+' 0V'+h+' M'+(.02*bank)+' '+start+'H'+(.98*bank)+'" fill="none" stroke="#856c40"/>';
     if(xShown){
       trim+='<path d="M'+bank+' 0V'+h+'" stroke="#856c40"/>';
       const mid=(split+bank)/2;
       for(const i of ids)placePart('mod'+i,mid,(i+.46)*h*.179,d*.92);
       for(const i of [0,1])placePart('xjack'+i,mid,h*(.78+i*.14),jackSize);
     }
   }
   // The enlarged view keeps all physical channel keys and EDIT within reach.
   const side=enlarged&&wide,base=h-band;
   const sw=side?Math.min(w*.73,base*1.70):Math.min(room*.95,base*(enlarged?1.18:1.13));
   const cx=side?w*.40:split+room/2,sh=sw*20/35;
   const top=side?(base-sh)/2:Math.max(3,(base*.72-sh)/2);
   placePart('screen',cx,top+sh/2,sw/35);
   box(screen,cx-sw/2,top,sw,sh);
   // Match the glass inside its bezel, in the same 35 × 20 units as drawPanel.
   box($('#tiles'),cx-sw*16.175/35,top+sh*1.305/20,sw*32.35/35,sh*17.39/20);
   const qw=Math.min(room*.94,Math.max(510,w*.55));
   box(quick,split+(room-qw)/2,base,qw,band);
   const meters=[];
   if(side){
     const step=base/5.5,x=w*.854;
     for(const i of ids){
       const y=(i+.55)*step;
       placePart('key'+i,x,y,step/11);
       meters.push(txt(w*.946,y+.04*step,'',Math.min(step*.27,w*.019),WHITE,0,'data-meter="'+i+'"'));
     }
     placePart('edit',w*.9,4.65*step,step/13);
   }else{
     const step=room/5.35,k=Math.min(step/12,(base-top-sh)/13);
     const ky=(base+top+sh)*.5-k*.75;
     for(const i of ids){
       const x=split+(i+.66)*step;
       placePart('key'+i,x,ky,k);
       meters.push(txt(x,ky+6.6*k,'',Math.min(k*2.35,step/4.5),WHITE,.2,'data-meter="'+i+'"'));
     }
     placePart('edit',split+room-step*.77,ky,k*.72);
   }
   panel.querySelector(':scope > g').insertAdjacentHTML('beforeend','<g data-part="meters" pointer-events="none">'+trim+meters.join('')+'</g>');
   updateMeters();
 }
 function updateMeters(){
   showTiles();
   if(!active())return;
   for(const e of panel.querySelectorAll('[data-meter]')){
     const i=+e.dataset.meter;
     e.textContent=read(i,33)?'MUTE':format(value[i],2);
     e.setAttribute('fill',selected()===i?GOLD:WHITE);
   }
 }
 // Transparent targets sit over the actual Pico framebuffer. Modes and
 // variations switch immediately on turn or tap, with no auto-cancel.
 function showTiles(){
   const row=read(0,30),mode=read(0,31),shape=read(0,32);
   const page=read(0,37),cursor=read(0,38),count=read(0,39);
   const editing=page&&cursor<0,tapping=read(0,34);
   const key=[row,mode,shape,page,cursor,count,tapping,selected(),read(selected(),15),field(),active()].join();
   if(tilesKey===key)return;
   tilesKey=key;
   $('#pause').hidden=active()&&!!(row||page);
   if(picking!==!!(row||page)){
     picking=!!(row||page);
     deck.classList.toggle('picking',picking);
     for(const id of ['menuKey','modeKey','pitchKey','inputsKey'])$('#'+id).hidden=picking;
     for(const id of ['applyPick','cancelPick','tiles'])$('#'+id).hidden=!picking;
     message.hidden=true;
     fit();
   }
   $('#minusKey').hidden=$('#plusKey').hidden=!editing||!!tapping;
   $('#mirrorPush').textContent=field()<0?'Menu':'Push EDIT';
   if(!picking)return;
   $('#cancelPick').textContent=row?'Overview':tapping||page===2&&!editing?'Back':'Overview';
   const rowNext=mode===2?'Loop':mode===4?'Capture':'Shape';
   $('#mirrorPush').textContent=$('#applyPick').textContent=row===1?rowNext:row===2?'Done':tapping?'Tap':editing?'Done':
     page===2&&!cursor?(read(selected(),15)?'Switch off':'Switch on'):menuLabel(cursor)==='BACK'?'Back':'Open';
   $('#modeTiles').hidden=$('#shapeTiles').hidden=!row;
   $('#shapeTiles').classList.toggle('carousel',!!row&&mode===2);
   $('#menuTiles').hidden=cursor<0;
   $('#tiles').setAttribute('aria-label',row?'Choose a mode and variation':page===2?'Quantizer settings':'Channel menu');
   function targets(id,items,chosen,action){
     const holder=$(id);
     holder.replaceChildren(...items.map(([i,label])=>{
       const b=document.createElement('button');
       b.setAttribute('aria-label',label);
       b.setAttribute('aria-pressed',chosen===i);
       b.title=label;
       // A touch release on a channel can enlarge the LCD under that
       // finger before Chrome sends its click. Only accept taps begun
       // on this tile, plus keyboard and assistive activation.
       let pressed=false;
       b.onpointerdown=()=>{pressed=true};
       b.onpointercancel=()=>{pressed=false};
       b.onclick=e=>{
         if(e.detail && !pressed)return;
         pressed=false;
         wasm.encode(i,action);refresh();plot();
         $('#encoder').focus({preventScroll:true});
       };
       return b;
     }));
   }
   if(page){
     if(!editing)targets('#menuTiles',Array.from({length:count},(_,i)=>[i,menuLabel(i)]),cursor,9);
     return;
   }
   targets('#modeTiles',modes.map((name,i)=>[i,name]),mode,4);
   const indices=mode===2?[-2,-1,0,1,2].map(n=>(shape+n+17)%17):mode===4?[0,1]:[0,1,2,3,4,5];
   targets('#shapeTiles',indices.map(i=>[i,pickName(mode,i)]),shape,5);
 }
 function feedback(i,name,val){
   if(!active())return;
   message.textContent='CH '+(i+1)+' · '+name+' '+val;
   message.hidden=false;clearTimeout(timer);
   timer=setTimeout(()=>message.hidden=true,1350);
 }
 function sync(){
   if(!active())return;
   $('#pause').setAttribute('aria-pressed',paused);
   $('#toggleX').setAttribute('aria-pressed',xShown);
   play.setAttribute('aria-pressed',listening);
   const label=listening?'Mute':'Listen';
   play.lastElementChild.textContent=label;
   play.setAttribute('aria-label',label);
   play.title=$('#listenHint').textContent=ids.some(i=>read(i,15))?
      'Listen plays the quantized channels at 1 V/oct. Hold freezes the clock and mutes playback.':
      'Listen previews all four modulation outputs as pitches at 5 V/oct. The CV outputs stay unchanged.';
 }
 function openMenu(page){
   cancelKeys();
   for(const el of $$('#stageMenu [data-page]'))el.setAttribute('aria-pressed',el.dataset.page===page);
   for(const el of $$('#stageMenu .page'))el.hidden=el.id!==page;
   if(!menu.open)menu.showModal();
   menu.scrollTop=0;
 }
 for(const button of $$('#stageMenu [data-page]'))button.onclick=()=>openMenu(button.dataset.page);
 more.onclick=()=>openMenu('patchPage');
 $('#inputsKey').onclick=()=>openMenu('inputTab');
 $('#pitchKey').onclick=()=>openMenu('pitchTab');
 $('#closeMenu').onclick=()=>menu.close();
 $('#exitStage').onclick=close;
 menu.addEventListener('click',e=>{
   if(e.target.closest('.route')){menu.close();$('#encoder').focus({preventScroll:true})}
   if(e.target===menu){
     const r=menu.getBoundingClientRect();
     if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)menu.close();
   }
 });
 $('#toggleX').onclick=()=>$('#widths [data-s7="1"]'+(xShown?':not([data-x])':'[data-x]')).click();
 $('#menuKey').onclick=()=>{edit(0,8);$('#encoder').focus({preventScroll:true})};
 $('#modeKey').onclick=()=>{edit(0,3);$('#encoder').focus({preventScroll:true})};
 $('#cancelPick').onclick=()=>{
   if(read(0,34))edit(1);
   else edit(0,read(0,37)===2&&read(0,38)>=0?10:2);
 };
 $('#minusKey').onclick=()=>edit(-1);
 $('#plusKey').onclick=()=>edit(1);
 $('#applyPick').onclick=()=>edit(0,1);
 screen.onclick=()=>{if(!picking){zoom=!zoom;fit()}};
 play.onclick=async()=>{
   if(play.hasAttribute('aria-busy'))return;
   play.setAttribute('aria-busy','true');
   try{
     if(paused&&!listening)hold();
     await listen();
   }catch{
     feedback(selected(),'Audio','Tap Listen again');
   }finally{play.removeAttribute('aria-busy')}
 };
 function step(delta){
   const presets=$('#presets');
   const n=presets.options.length;
   presets.selectedIndex=(presets.selectedIndex+n+delta)%n;
   preset(+presets.value);
 }
 $('#prevPatch').onclick=()=>step(-1);
 $('#nextPatch').onclick=()=>step(1);
 document.addEventListener('keydown',e=>{
   if(!active()||e.key!=='Escape'||menu.open||help.open||e.defaultPrevented)return;
   if(picking||read(0,34)||read(0,36))edit(0,2);
   else if(zoom){zoom=false;fit()}
   else close();
 });

 // Layout-only entry also works inside mobile browsers without the Fullscreen API.
 function syncExpand(){
   expand.hidden=!!document.fullscreenElement||installed||browserFull.matches;
 }
 async function maximize(){
   if(!active()||expand.hidden)return;
   if(document.fullscreenEnabled&&root.requestFullscreen){
     try{await root.requestFullscreen({navigationUI:'hide'});return}catch{}
   }
   if(active()&&!help.open)help.showModal();
 }
 browserFull.addEventListener('change',syncExpand);
 document.addEventListener('fullscreenchange',()=>{
   if(document.fullscreenElement===root){owned=true;automatic=false}
   else if(owned){owned=false;close()}
   syncExpand();
 });
 entry.onclick=()=>{show(false);maximize()};
 expand.onclick=maximize;
 const params=new URLSearchParams(location.search),param=params.get('fullscreen');
 // Links to a patch and channel open the same view as a physical key.
 if(param==='1'){
   const patch=params.get('patch'),channel=params.get('channel');
   if([...$('#presets').options].some(o=>o.value===patch))preset(+patch);
   if(/^[1-4]$/.test(channel)){
     channelKey('start',+channel-1);
     channelKey('start');
   }
   if(params.get('menu')==='channel')edit(0,8);
   if(params.get('menu')==='quantizer'){edit(0,8);edit(1,9)}
 }
 if(param==='1'||(installed&&param!=='0'))show(false);
 else if(param!=='0'){
   const rotate=()=>{
     if(landscape.matches)show(true);
     else if(automatic)close();
   };
   landscape.addEventListener('change',rotate);rotate();
 }
 return {mount,sync,meters:updateMeters,feedback,active,clearFeedback:()=>message.hidden=true};
}
