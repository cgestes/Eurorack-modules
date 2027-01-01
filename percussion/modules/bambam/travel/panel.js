const ids=stereoPages.flatMap(row=>row.ids);
const fades=[[0,0,'Off'],[8,0,'Rise'],[0,8,'Fall'],[4,4,'Both'],[8,8,'Swell']];
const routes=['Follow','Trail','Oppose'];
let mode,len,amount,up,down,grid,route,reverse;
function resetSettings(){
 mode=19;len=3;amount=90;up=down=4;grid=2;route=1;reverse=false;
}
resetSettings();
let editing=false,run=null,starting=false;
const available=()=>matrixActive()&&matrixStudy.voice==='mixer';
const isOpen=()=>editing&&available()&&!mapping;
let epoch=null;
function follow(keep){
  // Editing starts a new sample loop, but it does not restart the 4/4 clock.
  if(!keep||epoch?.ctx!==audioCtx||epoch?.tempo!==p.bpm)
    epoch={ctx:audioCtx,tempo:p.bpm,start:player.current.origin};
  swap(sound,player.current.start);
}
const button=$('#stageTravel');
const name=()=>phrases[mode][0];
// The selector always edits the next launch. run.spec is the snapshot
// taken on the Travel press, including the time waiting for the downbeat.
const nextMove=()=>run&&run.spec.mode!==mode;
const selection=()=> (nextMove()?'Next · ':'')+name();
const lead=half/rate;
const impulse=Float32Array.from([...highPass.slice(1).reverse(),...highPass]);
const now=()=>audioCtx?.currentTime||0;
const fadeIndex=()=>fades.findIndex(f=>f[0]===up&&f[1]===down);
const sync=()=>({mode,bars:lengths[len],fadeIn:up/16,fadeOut:down/16,sync:grid,route,reverse});
function buffer(x){
 const buf=audioCtx.createBuffer(1,x.length,rate);
 buf.copyToChannel(x,0);
 return buf;
}
function gain(v){
 const node=audioCtx.createGain();node.gain.value=v;return node;
}
function clear(){
 if(!run)return;
 const r=run;run=null;
 const t=now();
 r.volume.gain.cancelScheduledValues(t);
 r.volume.gain.setTargetAtTime(0,t,.003);
 for(const set of r.sources)for(const src of set)src.stop(t+.02);
 setTimeout(()=>r.out.disconnect(),80);
}
function active(){return run&&now()<run.end+.002?run:null}
function setLevel(){
 if(run)run.volume.gain.setTargetAtTime(mono?0:amount*.01*p.stereo[0]*.01,now(),.006);
}
function swap(mix,at){
 const r=active();
 if(!r)return;
 if(!running||p.bpm!==r.bpm||!player.current||!mix.travelTaps){clear();return}
 const first=at===undefined;
 setLevel();
 const n=mix.audio.length;
 const kit={bpm:p.bpm,n:r.beat,gap:p.b[1]/100,trim:mix.trim};
 const curves=automation(r.spec,kit,r.phase);
 const smooth=(x,i)=>x*ease(i,half,half+240)*ease(n-1-i,half,half+240);
 // Pre-filter Side is linear. Subtracting the scaled original means the
 // unmodified player, including the Mid channel, runs on untouched.
 const {fold,dry,wetSide}=mix.travelTaps;
 const raw=spread(mix.send,p.stereo[1],mix.unison,mix.localSide,true);
 const lanes={base:raw.map(x=>x*mix.trim),wet:spread(mix.send,p.stereo[1],null,wetSide,true)};
 if(isBalance(r.spec.mode)){lanes.mid=mix.audio;lanes.dryMid=dry}
 else{lanes.f=fold.map(smooth); lanes.g=mix.send.map((v,i)=>smooth(v-fold[i],i))}
 const from=Math.max(r.start-lead,first?0:at-lead,now()+.003);
 const u=clamp((from+lead-r.start)/r.duration);
 if(from+lead+.006>=r.end)return;
 // If an edit arrives before a queued variation, retire both old sets.
 for(const set of r.sources){
   const cutoff=Math.min(r.end,from+.006);
   if(set.until<=from)continue;
   set.until=cutoff;
   set.bus.gain.cancelScheduledValues(from);
   set.bus.gain.setValueAtTime(set.from>from?0:clamp((from-set.from)/.005),from);
   set.bus.gain.linearRampToValueAtTime(0,cutoff);
   for(const src of set)src.stop(cutoff+.004);
 }
 const set=[];
 set.until=r.end;
 set.from=from;
 r.sources.add(set);
 const bus=set.bus=gain(first?1:0);
 if(!first){bus.gain.setValueAtTime(0,from);bus.gain.linearRampToValueAtTime(1,from+.005)}
 bus.connect(r.env);
 const offset=(Math.round((from+lead-player.current.origin)*rate)%n+n)%n;
 for(const [key,line] of Object.entries(curves)){
   const src=audioCtx.createBufferSource(), level=gain(0);
   src.loop=true;src.buffer=buffer(lanes[key]);
   src.connect(level).connect(bus);
   const count=line.length-1, elapsed=Math.max(0,u*count),i=Math.floor(elapsed);
   level.gain.setValueAtTime(line[i]+(line[i+1]-line[i])*(elapsed-i),from);
   if(i+1<count)level.gain.setValueCurveAtTime(line.subarray(i+1),r.start-lead+r.duration*(i+1)/count,r.duration*(count-i-1)/count);
   else level.gain.linearRampToValueAtTime(0,r.start-lead+r.duration);
   src.start(from,offset/rate);src.stop(r.end+.01);set.push(src);
   src.onended=()=>{src.disconnect();level.disconnect();if(src===set[0]){bus.disconnect();r.sources.delete(set)}}
 }
}
// A manual C close replaces the playing hit until the next boundary.
// Silence the additive image for that interval so it cannot leak a closed hat.
function choke(seconds){
 const r=active();
 if(!r||!player.current||player.current.closed)return;
 const t=now()+.004;
 const until=t+(1-player.phaseAt(t))*player.current.period;
 const level=r.gate.gain;
 level.cancelScheduledValues(t);
 level.setValueAtTime(1,t);
 level.linearRampToValueAtTime(0,Math.min(t+seconds,until));
 if(until>t+seconds)level.setValueAtTime(0,until);
 level.linearRampToValueAtTime(1,until+.002);
}
function launch(){
 clear();
 const spec=sync(), beat=Math.round(rate*60/p.bpm);
 const t=now()+.045, origin=epoch?.ctx===audioCtx?epoch.start:player.current.origin;
 const gridFrames=beat*(grid===2?4:grid);
 let offset=Math.ceil((t-origin)*rate);
 if(grid)offset=Math.ceil(offset/gridFrames)*gridFrames;
 const start=origin+offset/rate,duration=spec.bars*4*beat/rate;
 const env=gain(1),gate=gain(1),volume=gain(mono?0:amount*p.stereo[0]*.0001);
 const out=audioCtx.createChannelMerger(2),hp=audioCtx.createConvolver();
 hp.normalize=false;hp.buffer=buffer(impulse);
 env.connect(volume).connect(gate).connect(hp);hp.connect(out,0,0);
 hp.connect(gain(-1)).connect(out,0,1);out.connect(master);
 if(spec.fadeIn)smoothRamp(env.gain,start-lead,duration*spec.fadeIn,0,1);
 if(spec.fadeOut)smoothRamp(env.gain,start-lead+duration*(1-spec.fadeOut),duration*spec.fadeOut,1,0);
 run={spec,bpm:p.bpm,beat,start,duration,end:start+duration,env,volume,gate,out,
   phase:(offset%beat)/beat,sources:new Set()};
 swap(sound);
 tick();
}
function release(){
 if(!run||run.release||run.natural)return;
 const t=now();
 if(t<run.start){clear();return}
 const seconds=run.duration*run.spec.fadeOut||.025;
 if(t+lead+seconds>=run.end){run.natural=true;return}
 const pos=(t+lead-run.start)/run.duration;
 const current=fadeAt(run.spec,pos);
 run.release={time:t+lead,current,seconds};
 run.env.gain.cancelScheduledValues(t);
 smoothRamp(run.env.gain,t,seconds,current,0);
 run.end=t+lead+seconds;
}

async function trigger(){
 if(starting||!available())return;
 if(active()){release();tick();return}
 starting=true;
 try{
   if(!running){
     if(document.documentElement.classList.contains('stage'))await startStageLoop();
     else await hit(true);
   }
   if(!running||!player.current||!available())return;
   if(!isOpen()&&!mapping&&!drags.size)toggle();
   launch();
 }finally{starting=false}
}

// Travel is a performance layer. Selecting a patch cancels the gesture
// without writing the movement or the fades into that patch.
const moves=ids.map(id=>phrases[id][0]);
const bars=lengths.map(x=>x===.5?'½ bar':x===1?'1 bar':x+' bars');
const depths=Array.from({length:101},(_,i)=>i+'%');
const steps=Array.from({length:9},(_,i)=>i?i+'/16':'Off');
const shapes=fades.map(f=>f[2]);
function control(slot,alternate=shifted){
 function field(title,choices,v,change,help){
   return {title,choices,min:0,max:choices.length-1,unit:1,v,text:choices[v],change,help};
 }
 if(slot==='mode')return field('MODE',moves,ids.indexOf(mode),v=>mode=ids[v],phrases[mode][2]);
 const current=run?.spec.mode??mode;
 if(alternate)switch(slot){
   case 0:return field('FADE IN',steps,up,v=>up=v,'Rise time in sixteenths of the phrase.');
   case 1:return field('FADE OUT',steps,down,v=>down=v,'Return time, also used for early release.');
   case 2:return isBalance(current)?
     field('FX PAN',routes,route,v=>route=v,'Follow the kick, trail it or go the other way.'):
     field('FX PAN',['—'],0,()=>{},'Only Balance moves steer the dry kick and FX independently.');
   case 3:return widthMove(current)?
     field('FLIP',['—'],0,()=>{},'This move changes width symmetrically.'):
     field('FLIP',['Normal','Reverse'],+reverse,v=>reverse=!!v,'Swap the direction of movement.');
 }
 switch(slot){
   case 0:return field('SYNC',rates,grid,v=>grid=v,'Launch now, on the next beat or on the next bar.');
   case 1:return field('LENGTH',bars,len,v=>len=v,'Duration in bars of 4/4.');
   case 2:return field('DEPTH',depths,amount,v=>{amount=v;setLevel()},'Ride the movement while the original kick keeps playing.');
   case 3:{
     const i=fadeIndex();
     return field('FADE',i<0?[...shapes,'Custom']:shapes,i<0?5:i,
       v=>{if(fades[v])[up,down]=fades[v]},'Choose a fade shape. Shift adjusts each time separately.');
   }
 }
}
function slot(i){
 const d=control(i);
 return [d.title,d.text.toUpperCase(),!d.max||active()&&d.title!=='DEPTH'?soft:mint];
}
function change(c,value){
 const d=control(c.slot);
 if(active()&&c.dial!=='mode'&&d.title!=='DEPTH'){
   showPanelValue({name:'Travel',value:'Ride Depth or pick next Mode'});
   return;
 }
 if(!d.max)return;
 const step=Math.round(value);
 d.change(c.dial==='mode'?(step%d.choices.length+d.choices.length)%d.choices.length:Math.max(d.min,Math.min(d.max,step)));
 drawEncoders(c);paintScreen();inspect(c);
}
function press(c){
 const d=control(c.slot);
 if(c.dial==='mode'){
   if(reader.open)change(c,d.v+1);
   else if(!mapping)toggle();
 }else if(d.title==='DEPTH')change(c,d.v===100?0:Math.min(100,d.v+10));
 else change(c,(d.v+1)%(d.max+1));
}
function state(){
 const a=active(),t=now();
 if(!a)return [mono?'MONO':running?'READY':'READY',-1];
 const u=clamp((t-a.start)/a.duration);
 if(t<a.start)return ['IN '+Math.ceil((a.start-t)*rate/a.beat)+' BEAT'+((a.start-t)*rate>a.beat?'S':''),-1];
 return [a.release||a.natural||u>1-a.spec.fadeOut?'FADE OUT':u<a.spec.fadeIn?'FADE IN':'LIVE',u];
}
function graph(){
 const [label,u]=state();
 const spec=run?.spec||sync();
 const beats=spec.bars*4;
 const kit={n:Math.round(rate*60/p.bpm),bpm:p.bpm,gap:p.b[1]/100,trim:sound?.trim??1};
 const X=x=>50+x*682,Y=y=>218+y*54;
 const isPan=isBalance(spec.mode),wide=widthMove(spec.mode);
 const beat=Math.min(beats-1,Math.floor(Math.max(u,0)*beats));
 const status=mono?'MONO':!p.stereo[0]?'WIDTH 0':label;
 let s=labelAt(18,118,'MODE',mint,31)+labelAt(128,118,phrases[spec.mode][0].toUpperCase(),cream,32);
 s+=labelAt(735,119,status,run?'#ff9873':amber,32,'end');
 s+=line(14,132,746,132,'#36534e',2);
 for(let i=0;i<=beats;i++){
   const x=X(i/beats);
   if(beats>20&&i%4)continue;
   s+=line(x,148,x,283,i%4?'#163131':'#335453',i%4?1.5:2);
 }
 s+=line(50,Y(0),732,Y(0),'#426462',1.8);
 s+=labelAt(13,174,'L',soft,26)+labelAt(13,282,'R',soft,26);
 let a=[],b=[],e=[];
 const max=Math.max(300,beats*10);
 for(let i=0;i<=max;i++){
   const v=i/max,m=movement(spec.mode,v,beats,run?.phase||0,kit,spec.route);
   const rel=run?.release;
   const at=run&&run.start+v*run.duration;
   const env=(rel&&at>rel.time?rel.current*(1-ease(at,rel.time,rel.time+rel.seconds)):fadeAt(spec,v))*amount*.01;
   const mix=env*m.amount*(1-m.collapse)*(spec.reverse&&!wide?-1:1);
   const pos=X(v).toFixed(1)+',';
   a.push(pos+Y(wide?-(spec.mode===4?kit.trim:m.width)*.5*mix:m.f*mix).toFixed(1));
   b.push(pos+Y(wide?(spec.mode===4?kit.trim:m.width)*.5*mix:m.g*mix).toFixed(1));
   e.push(pos+(284-138*env).toFixed(1));
 }
 s+='<polygon points="50,284 '+e.join(' ')+' 732,284" fill="#204540" opacity=".54"/>';
 const path=(arr,col,w)=>'<polyline points="'+arr.join(' ')+'" fill="none" stroke="'+col+'" stroke-width="'+w+'" stroke-linejoin="round"/>';
 s+=path(e,'#547974',2.8)+path(a,amber,5.6);
 if(a.join(' ')!==b.join(' '))s+=path(b,mint,4);
 if(u>=0)s+=line(X(u),143,X(u),286,cream,3.8)+circ(X(u),146,6,cream);
 const info=isPan?['DRY', 'FX '+routes[spec.route].toUpperCase()]:wide?['WIDTH','']:splitMove(spec.mode)?['FOLD','GRIND']:['FX',''];
 if(nextMove())s+=labelAt(16,325,'NEXT   '+name().toUpperCase(),mint,28);
 else{
   s+=labelAt(16,325,info[0],amber,28)+labelAt(126,325,info[1],mint,28);
   s+=labelAt(461,325,(spec.reverse&&!wide?'↔  ':'')+rates[spec.sync].toUpperCase()+' SYNC',soft,26,'middle');
 }
 s+=labelAt(739,325,u<0?p.bpm+' BPM':'BAR '+(1+Math.floor(beat/4))+' • '+(beat%4+1),cream,28,'end');
 return s;
}

function display(){
 return '<g class="trace travelTrace" tabindex="0" role="button" aria-label="Travel. Tap to enlarge.">'+
  rect(0,0,760,432,glass,8)+macroRail()+'<g class="travelGraph">'+graph()+'</g>'+
  matrixEncoderRow()+rect(0,0,760,432,'transparent')+'</g>';
}
function exit(){editing=false}
function toggle(){
 const next=!isOpen();
 selectBank(bank);
 editing=next;previousPage=-1;cursor=hoverTime=null;
 drawFace();
}
let timer;
function tick(){
 clearTimeout(timer);
 if(!active())clear();
 const state=!run?'idle':now()<run.start?'queued':'live';
 const label=!run?'Travel':state==='queued'?'Cancel':run.release||run.natural?'Fading':'Release';
 if(button.dataset.state!==state){
   button.dataset.state=state;
   button.setAttribute('aria-pressed',!!run);
   if(available())drawFace();
 }
 button.lastElementChild.textContent=label;
 button.setAttribute('aria-label',label);
 const key=$('#reader [data-action=travel]');
 if(key)key.textContent=label;
 if(!run)return;
 if(isOpen()){
   const plot=graph();
   for(const g of document.querySelectorAll('#device .travelGraph,#reader[open] .travelGraph'))g.innerHTML=plot;
 }
 timer=setTimeout(tick,40);
}
function init(){
 const params=new URLSearchParams(location.search);
 const requested=params.get('travel');
 if(requested&&available()){
   const i=moves.findIndex(s=>s.toLowerCase().replaceAll(' ','-')===requested);
   if(i>=0)mode=ids[i];
   const shape=fades.find(f=>f[2].toLowerCase()===params.get('fade'));
   if(shape)[up,down]=shape;
   toggle();
 }
 button.dataset.state='idle';
}
return {active,available,change,choke,clear,control,display,exit,follow,init,name,selection,press,slot,swap,toggle,trigger,
 reset(){clear();resetSettings();tick()},
 get open(){return isOpen()},
 dial:c=>c?.dial==='mode'||c?.dial==='slot'&&isOpen(),
 position:c=>{const d=control(c.slot);return d.max?d.v/d.max:0}
};
