// Shared by the two standalone players. The adapter exposes only digital
// sound fields. No cable, panel position or favourite ever enters a slot.
function soundLibrary({instrument,version=1,upgrade,blocks,kits,defaults,protections,capture,apply,stage,cancel,hints,repaint}) {
 const all=Object.values(blocks).flatMap(b=>b.keys);
 if(new Set(all).size!==all.length||Object.keys(defaults).length!==all.length||all.some(k=>!(k in defaults)))
  throw Error('Each digital field needs exactly one owner');
 const scopes=['All',...Object.keys(blocks)],guards=Object.keys(protections);
 const options=['Timing',...guards],locked=new Set(guards);
 const prefix='modularcore.'+instrument+'.library.',key=prefix+version,slots=8;
 const picks=Object.fromEntries(scopes.map(s=>[s,0]));
 const keys=s=>s==='All'?all:blocks[s].keys;
 const select=(obj,list)=>Object.fromEntries(list.map(k=>[k,structuredClone(obj[k])]));
 const bank={All:kits.map(([name,detail,...mix])=>{
  if(mix.length!==scopes.length-1)throw Error('Incomplete kit '+name);
  return {name,detail,values:Object.assign({},...mix.map((index,j)=>blocks[scopes[j+1]].items[index][2]))};
 })};
 for(const s of scopes.slice(1))bank[s]=blocks[s].items.map(([name,detail,values])=>{
  if(Object.keys(values).some(k=>!keys(s).includes(k)))throw Error('Wrong scope for '+name);
  return {name,detail,values};
 });
 const memory=Object.fromEntries(scopes.map(s=>[s,Array(slots).fill(null)]));
 // Accept only this version's complete block snapshots, never partial overlays.
 function valid(a,b){
  if(Array.isArray(b))return Array.isArray(a)&&a.length===b.length&&b.every((v,i)=>valid(a[i],v));
  if(b&&typeof b==='object')return a&&Object.keys(a).length===Object.keys(b).length&&Object.keys(b).every(k=>valid(a[k],b[k]));
  return typeof b==='number'?Number.isFinite(a):typeof b===typeof a;
 }
 try{
  const raw=localStorage.getItem(key);
  const saved=raw===null&&upgrade?upgrade(JSON.parse(localStorage.getItem(prefix+(version-1)))):JSON.parse(raw);
  for(const s of scopes)for(let i=0;i<slots;i++){
   const v=saved?.[s]?.[i];
   if(v&&valid(v,select(defaults,keys(s))))memory[s][i]=v;
  }
 }catch{}
 let open=false,scope='All',option=0,slot=0,immediate=false,pending=null,preview=null,undo=null;
 let notice='',confirm=false,active='',serial=0;
 const num=i=>String(i+1).padStart(2,'0');
 function choice(){
  const bankIndex=picks[scope],i=bankIndex-bank[scope].length;
  return i<0?bank[scope][bankIndex]:{name:'User '+num(i),detail:memory[scope][i]?'Saved '+scope+' settings':'Empty slot',values:memory[scope][i]};
 }
 function excluded(){return new Set([...locked].flatMap(k=>protections[k]))}
 function pick(){
  const item=choice();
  if(!item.values)return null;
  const skip=excluded();
  const values={};
  for(const k of keys(scope))if(!skip.has(k))values[k]=item.values[k]??defaults[k];
  return {values,name:scope+' / '+item.name};
 }
 function save(){
  const previous=memory[scope][slot];
  memory[scope][slot]=select(capture(),keys(scope));
  try{localStorage.setItem(key,JSON.stringify(memory))}
  catch{memory[scope][slot]=previous;notice='Save failed · storage unavailable';return}
  picks[scope]=bank[scope].length+slot;
  notice='Saved '+scope+' · User '+num(slot);
 }
 function restore(){
  if(!preview)return;
  const original=preview;preview=null;apply(original);
 }
 function disarm(){
  if(pending){pending=null;cancel()}
 }
 function commit(token){
  if(!pending||pending.token!==token)return;
  const change=pending;pending=null;
  undo={name:active,values:select(capture(),Object.keys(change.values))};
  active=change.name;notice='Loaded '+active;
  apply(change.values);repaint();
 }
 function turn(i,value){
  if(!open||preview)return;
  const range=control(i).range;
  const n=Math.max(0,Math.min(range[1],Math.round(value)));
  if(n===control(i).v)return;
  notice='';confirm=false;
  if(i===0){scope=scopes[n];if(picks[scope]>=bank[scope].length)slot=picks[scope]-bank[scope].length}
  if(i===1){
   picks[scope]=n;
   if(n>=bank[scope].length)slot=n-bank[scope].length;
  }
  if(i===2)option=n;
  if(i===3)slot=n;
  repaint();
 }
 function press(i){
  if(!open||preview)return;
  const yes=confirm;confirm=false;notice='';
  if(yes&&i!==3){notice='Save cancelled';repaint();return}
  if(i===0)return turn(0,scope==='All'?1:0);
  if(i===1){
   disarm();
   const change=pick();
   if(!change)notice='Empty slot · hold 4 to save';
   else{
    pending={...change,token:++serial};
    if(immediate||!stage(pending))return commit(pending.token);
   }
  }
  if(i===2){
   if(!option)immediate=!immediate;
   else{
    const g=options[option];
    if(locked.has(g))locked.delete(g);else locked.add(g);
   }
   if(pending){disarm();notice='Cue cancelled · press 2 to requeue'}
  }
  if(i===3){
   if(yes)save();
   else if(pending){disarm();notice='Cue cancelled'}
   else if(undo){
    // A protection re-enabled after loading also applies on the way back.
    const other=undo,skip=excluded();
    const fields=Object.keys(other.values).filter(k=>!skip.has(k));
    undo={name:active,values:select(capture(),fields)};
    active=other.name;notice='A/B · '+(active||'Previous sound');apply(select(other.values,fields));
   }else notice='Load a sound first';
  }
  repaint();
 }
 function hold(i){
  if(!open||preview)return;
  confirm=false;
  if(pending){notice='Cancel cue first with 4';repaint();return}
  if(i===1){
   const change=pick();
   if(!change)notice='Empty slot';
   else{
    preview=select(capture(),Object.keys(change.values));
    apply(change.values,true);
   }
  }
  if(i===3){confirm=true;notice=(memory[scope][slot]?'Overwrite ':'Save ')+scope+' · User '+num(slot)+'?'}
  repaint();
 }
 function release(){
  if(preview){restore();notice='Audition ended';repaint()}
 }
 function close(){
  open=false;confirm=false;restore();disarm();notice='';
 }
 function reset(){close();undo=null;active=''}
 function toggle(){if(open)close();else open=true;repaint()}
 function control(i){
  const guard=options[option],entry=choice();
  const labels=['Scope','Sound',option?'Protect':'Timing','User slot'];
  const texts=[scope,entry.name,option?guard+(locked.has(guard)?' on':' off'):immediate?'Now':'Next',num(slot)+(memory[scope][slot]?' used':' free')];
  const v=[scopes.indexOf(scope),picks[scope],option,slot][i];
  const max=[scopes.length,bank[scope].length+slots,options.length,slots][i]-1;
  return {name:labels[i],text:texts[i],v,min:0,max,unit:1,range:[0,max],set:x=>turn(i,x)};
 }
 function screen(){
  const item=choice(),entry=pick(),blocked=entry?hints(scope,entry.values):[];
  const state=confirm?'CONFIRM':preview?'AUDITION':pending?'CUED':entry?.name===active?'LOADED':'BROWSE';
  const action=confirm?'Press 4 to save · any other key cancels':preview?'Release 2 to return':pending?'Next trigger · 4 cancels':notice||'Press 2 to load · hold to audition';
  return {state,scope,name:item.name,detail:item.detail,action,
   marker:num(picks[scope])+' / '+(bank[scope].length+slots),
   guidance:pending?pending.name:blocked.slice(0,2).join(' · ')||('Protected  '+(guards.filter(g=>locked.has(g)).join(' / ')||'none')),
   blocked:blocked.length>0,guide:confirm?'4 confirm':pending?'4 cancel':'4 A/B · hold to save',
   fields:[0,1,2,3].map(control)};
 }
 // Timed presses share the existing physical and expanded-screen hit areas.
 function bindHold(host,index){
  let holdTimer,point;
  host.addEventListener('pointerdown',e=>{
   if(!open||point||e.button!==0)return;
   const i=index(e.target);
   if(i!==1&&i!==3)return;
   point={id:e.pointerId,x:e.clientX,y:e.clientY,held:false};
   holdTimer=setTimeout(()=>{if(point&&open){point.held=true;hold(i)}},480);
  },true);
  host.addEventListener('pointermove',e=>{
   if(point?.id!==e.pointerId)return;
   if(point.held)e.stopImmediatePropagation();
   else if(Math.hypot(e.clientX-point.x,e.clientY-point.y)>=3)clearTimeout(holdTimer);
  },true);
  const end=e=>{
   if(point?.id!==e.pointerId)return;
   clearTimeout(holdTimer);const held=point.held;point=null;
   if(!held)return;
   if(e.type==='pointerup'){
    // Let the normal cancel handler clear the drag without also tapping.
    e.stopImmediatePropagation();
    e.target.dispatchEvent(new PointerEvent('pointercancel',{bubbles:true,pointerId:e.pointerId}));
   }
   release();
  };
  for(const name of ['pointerup','pointercancel','lostpointercapture'])host.addEventListener(name,end,true);
  window.addEventListener('blur',()=>{clearTimeout(holdTimer);point=null;release()});
 }
 return {get open(){return open},get pending(){return pending},get scope(){return scope},get preview(){return !!preview},
  control,screen,bindHold,toggle,close,reset,commit,press,turn,hold,release,disarm,bank,scopes};
}
