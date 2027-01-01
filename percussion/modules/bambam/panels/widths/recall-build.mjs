// Adapt the common panel and audio player without changing the historical studies.
export function recallPlayer({replace,read}){
 const after=(s,t)=>replace(s,s+'\n '+t);
 replace('function choose(n){',read('../../../../../tools/recall/library.js')+'\n'+read('recall.js')+'\nfunction choose(n){\n library.reset();');
 after('function selectBank(n){','library.close();');
 after('function nextView(index){','library.close();');
 after('function finishTurn(index){','if(library.open)return;');
 after('function activate(c,index,position){',
  "if(matrixActive()&&c.action==='page'&&c.i===0&&(shifted||library.open)&&!mapping){\n"+
  '   if(!library.open)selectBank(travel.available()?bank:0);\n'+
  '   shifted=false;previousPage=-1;cursor=hoverTime=null;library.toggle();return;\n }');
 after('function dialState(c){',"if(library.open&&c.dial==='slot')return library.control(c.slot);");
 after('function modify(c,v,index){',"if(library.open&&c.dial==='slot')return library.turn(c.slot,v);");
 after('function pressDial(c,index=m.controls.indexOf(c)){',"if(library.open&&c.dial==='slot')return library.press(c.slot);");
 after('function displaySlot(slot){','if(library.open){const d=library.control(slot);return [d.name.toUpperCase(),d.text,mint]}');
 after('function scopeMarkup(interactive){','if(interactive&&library.open)return recallDisplay();');
 replace('!travel.open&&drags.size===1','!travel.open&&!library.open&&drags.size===1');
 replace('!mapping&&!travel.open)startAssignment','!mapping&&!travel.open&&!library.open)startAssignment');
 replace("assigning?1:travel.dial(c)?travel.position(c):position(k)","assigning?1:library.open&&c.dial==='slot'?dialState(c).v/dialState(c).max:travel.dial(c)?travel.position(c):position(k)");
 after('initFullscreen();', "if(location.hash==='#recall'&&matrixActive()){selectBank(travel.available()?bank:0);library.toggle()}\nfor(const host of [device,values])library.bindHold(host,el=>{\n const c=m.controls[el.closest('.control')?.dataset.n];\n return c?.dial==='slot'?c.slot:-1;\n});");
 // Use the same audio-clock grid as the C variation queue.
 replace('function play(master,left,right,loop,keep,fade=ramp){','function play(master,left,right,loop,keep,fade=ramp,onBeat=false){');
 replace('    const ctx=master.context,at=ctx.currentTime+.008;\n    const phase=keep?phaseAt(at):0;',
  '    const ctx=master.context,min=ctx.currentTime+.008;\n'+
  '    const at=onBeat&&current?.source.loop?current.origin+Math.ceil((min-current.origin)/current.period)*current.period:min;\n'+
  '    const phase=keep&&!onBeat?phaseAt(at):0;');
 replace('function begin(keep){','function begin(keep,onBeat=false){');
 replace('mono?audio:right,running,keep);','mono?audio:right,running,keep,undefined,onBeat);');
 replace('function stop(){travel.clear();running=false;', 'function stop(){library.disarm();travel.clear();running=false;');
 after('async function hit(loop=false){','if(!loop&&library.pending)library.commit(library.pending.token);');
}
