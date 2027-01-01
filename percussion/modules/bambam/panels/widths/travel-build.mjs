// Bundle the same gestures as Travel Live. Only the 64 HP player needs
// the editable, single-pass taps and the physical control bindings.
export function travelPlayer({replace,read}){
 const curves=read('../../travel/movement.js');
 replace('const drags=new Map();',`const drags=new Map();
const travel=(()=>{
${curves}
${read('../../travel/panel.js')}
})();`);

 // Fold and Grind have independent SAG states. Capture the L/R average
 // of Fold before Grind is added, then match the normal return filters.
 replace('  const tap1=filter',`  const travelTaps=cycle&&captureLayers?{
    fold:new Float32Array(n),dry:new Float32Array(n),wetSide:new Float32Array(n)
  }:null;
  const foldLP1=travelTaps&&filter('lp',15800,.5412),foldLP2=travelTaps&&filter('lp',15800,1.3066);
  const dryDC=travelTaps&&filter('hp',14),dryLP1=travelTaps&&filter('lp',15800,.5412),dryLP2=travelTaps&&filter('lp',15800,1.3066);
  let isolatedFold,isolatedDry;
  const tap1=filter`);
 replace('return {audio,motion,delay,period,send,', 'return {travelTaps,audio,motion,delay,period,send,');
 replace('function spread(send,cents,unison=null,localSide=null){',
   'function spread(send,cents,unison=null,localSide=null,raw=false){');
 replace('  // Filter AFTER transposition','  if(raw)return shifted.slice(half,half+n);\n  // Filter AFTER transposition');
 replace('return {left,right,side};','return {left,right,side,trim};');

 // Share the existing player and the C variation queue. No second kick clock.
 replace('   const active=p;\n   variableLoop','   travel.follow(keep);\n   const active=p;\n   variableLoop');
 replace('function stop(){running=false;if(audioCtx)', 'function stop(){travel.clear();running=false;if(audioCtx)');
 replace('async function hit(loop=false){','async function hit(loop=false){\n if(!loop)travel.clear();');
 replace('function choose(n){','function choose(n){\n travel.clear();');
 replace('pause:()=>player.stop(audioCtx.currentTime)', 'pause:()=>{travel.clear();player.stop(audioCtx.currentTime)}');
 replace('   player.choke(master,','   travel.choke(p.mods.choke*.001);\n   player.choke(master,');
 replace('initFullscreen();','initFullscreen();\ntravel.init();');

 // The output key follows the processor bank in the live model. The
 // front drawing filters out that bank before rendering its own controls.
 replace('m.controls.forEach((c,n)=>{', 'm.controls.forEach((c,index)=>{\n   const n=m.liveControls?m.liveControls.indexOf(c):index;');

 // The dial and trigger are independent of page selection. Show a turn
 // in the scope header, without displacing the current encoder row.
 replace('function assigned(c){', "function assigned(c){\n if(c.dial==='mode')return null;");
 replace("if(dial&&!dial.dial&&!mapping){", `if(dial?.dial==='mode'){
   meta='TRAVEL  '+travel.selection().toUpperCase();
 }else if(dial&&!dial.dial&&!mapping){`);
 replace(' const repeated=previousPage===i;',` if(action==='travel'){travel.trigger();return}
 if(action==='page'&&i===0&&travel.available()){
   if(travel.open)openEncoderPage(setupPage);
   else travel.toggle();
   drawFace(index);inspect(c);return;
 }
 const repeated=previousPage===i;`);
 replace('function nextView(index){','function nextView(index){\n travel.exit();');
 replace('function selectBank(n){','function selectBank(n){\n travel.exit();');
 replace('function finishTurn(index){','function finishTurn(index){\n if(travel.open)return;');
 replace('function scopeMarkup(interactive){', 'function scopeMarkup(interactive){\n if(travel.open&&interactive&&sound)return travel.display();');
 replace('function refreshCursor(root,t){',"function refreshCursor(root,t){\n if(root.classList.contains('travelTrace'))return;");
 replace("if(c.action==='page')return physicalPage(bank)===c.i;", "if(c.action==='page')return travel.open||library.open?c.i===0:physicalPage(bank)===c.i;");
 replace("     if(rotary){\n       const d=dialState(c);",`     if(action==='travel')a11y+='data-travel="'+travel.phase+'" aria-description="'+travel.keyLabel+'" ';
     if(rotary){
       const d=dialState(c);`);
 replace('function displaySlot(slot){','function displaySlot(slot){\n if(travel.open)return travel.slot(slot);');
 replace('function dialState(c){','function dialState(c){\n if(travel.dial(c))return travel.control(c.slot);');
 replace("const k=assigned(c),color=slotColor(k),R=5.68;", "const k=assigned(c),color=travel.dial(c)?mint:slotColor(k),R=5.68;");
 replace('arc(assigning?1:position(k),','arc(assigning?1:travel.dial(c)?travel.position(c):position(k),');
 replace('function modify(c,v,index){', 'function modify(c,v,index){\n if(travel.dial(c)){travel.change(c,v);return}');
 replace("if(c.dial==='slot'&&!mapping&&drags.size===1){", "if(c.dial==='slot'&&!mapping&&!travel.open&&drags.size===1){");
 replace("if(c.dial==='slot'){\n   const {min,max,v,unit=1}=dialState(c);",
   "if(c.type==='encoder'){\n   const {min,max,v,unit=1}=dialState(c);");
 replace('drag.pos=clamp(drag.pos+dy*step,min,max);',`drag.pos+=dy*step;
   if(c.dial!=='mode')drag.pos=clamp(drag.pos,min,max);`);
 replace("if(c.dial!=='slot')return;\n if(learning()||!bank)editSlot(c,index);",
   "if(c.type!=='encoder')return;\n if(travel.dial(c))travel.press(c);\n else if(learning()||!bank)editSlot(c,index);");
 replace("if(c.dial==='slot'&&e.shiftKey&&!mapping)startAssignment", "if(c.dial==='slot'&&e.shiftKey&&!mapping&&!travel.open)startAssignment");
}
