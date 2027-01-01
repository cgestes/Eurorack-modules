const $=id=>document.getElementById(id);
const models=[
 ['Twin comb','Current Forge','Two tuned echoes','Each line plays back a delayed copy of the attack. Listen for the gap before the first return, then the repeating hollow tail.'],
 ['Fine comb','Cubic delay','Same echoes, finer tuning','Cubic interpolation preserves more treble. Damping compensation follows the first resonance more closely. The gaps between repeats remain.'],
 ['Skin','6 modes per bank','A struck membrane','Six frequencies ring together from the instant of impact. The upper modes die away first. Try BAMBAM punch and listen for weight just behind the attack.'],
 ['Plate','10 modes per bank','A metallic spray','Ten unevenly spaced frequencies sustain a bright, dissonant tail. Try Steam pipe with lower Damp for more upper partials.'],
 ['Pressure','3 driven bands','Short, dense resonance','Three broad bands feed a soft saturator. Try Split pulse or Teeth. Raise Regen to push a narrow growl through the dry voice.']
];
const specs=[
 ['R1 tune',-12,24,' st'],['R1 regen',-100,100,'%'],['Damp',0,100,'%'],['Wet',0,100,'%'],
 ['R2 offset',-1200,1200,' ct'],['R2 regen',-100,100,'%'],['R1 level',0,100,'%'],['R2 level',0,100,'%']
];
function icon(index){
 const line=path=>'<path d="'+path+'"/>';
 let paths='';
 if(index<2){
  for(let i=0;i<6;i++){
   const x=4+i*13,d=16*Math.exp(-i*.26);
   paths+=line(index?'M'+(x-3)+' 19Q'+x+' '+(19-2*d)+' '+(x+2)+' 19T'+(x+7)+' 19h3':'M'+x+' '+(19-d)+'v'+2*d);
  }
  if(!index)paths+=line('M1 19h74');
 }else if(index===2){
  for(let i=1;i<=5;i++)paths+='<ellipse cx="38" cy="'+(13+i*1.6)+'" rx="'+(6*i)+'" ry="'+(2.5*i)+'"/>';
 }else if(index===3){
  for(let i=0;i<4;i++)paths+=line('M4 '+(15+4*i)+'l43 -12 25 9 -43 12Z');
 }else{
  paths+=line('M0 33C11 33 9 4 17 4S22 33 34 33 M17 33C31 33 30 10 39 10S48 33 60 33 M35 33C46 33 50 16 58 16S66 33 76 33');
 }
 return '<svg viewBox="0 0 76 38" stroke="currentColor" fill="none" stroke-width="1.55" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">'+paths+'</svg>';
}
let selected=2,held=false,src=sources[2],shot=false,monitor='mix',axis='time',values,route,sign;
const current=()=>held?0:selected;
const worker=new Worker(URL.createObjectURL(new Blob([$('engine').textContent],{type:'text/javascript'})));
const clips=new Map();
let busy=false,revision=0,waiting=false;
function request(){
 if(busy||waiting)return;
 const model=[current(),0,selected,2,4,3,1].find(i=>!clips.has(i));
 if(model===undefined)return;
 busy=true;
 worker.postMessage({src,revision,model,shot,values,route,sign,match:$('match').checked});
}
worker.onmessage=({data})=>{
 busy=false;
 if(data.revision===revision){
  clips.set(data.model,data.result);
  if(data.model===current())refresh();
  else if(data.model===0)plot();
 }
 request();
};
worker.onerror=e=>{stop();$('status').textContent='Render failed';console.error(e.message)};
let timer;
function change(slow=false){
 revision++;clips.clear();
 clearTimeout(timer);
 waiting=slow;
 if(slow)timer=setTimeout(()=>{waiting=false;request()},65);
 refresh();
 request();
}
// All models use the same timeline. Crossfade at the current position,
// including after a parameter edit that finishes while the pattern runs.
let ctx,master,voice,playing=false,origin=null;
function volume(){
 fill($('vol'));
 if(master)master.gain.setTargetAtTime($('vol').value/100,ctx.currentTime,.01);
}
function initAudio(){
 try{if(navigator.audioSession)navigator.audioSession.type='playback'}catch{}
 if(!ctx){
  ctx=new AudioContext();
  master=ctx.createGain();master.gain.value=$('vol').value/100;
  master.connect(ctx.destination);
 }
 if(ctx.state!=='running')ctx.resume().catch(()=>{stop();$('status').textContent='Tap Play again'});
}
function release(){
 if(!voice)return;
 const {sound,gain,start}=voice,now=ctx.currentTime;
 voice=null;sound.onended=null;
 gain.gain.cancelScheduledValues(now);
 gain.gain.setValueAtTime(Math.max(0,Math.min(1,(now-start)/.016)),now);
 gain.gain.linearRampToValueAtTime(0,now+.016);
 sound.stop(now+.018);
}
function stop(){
 playing=false;origin=null;release();
 try{if(navigator.audioSession)navigator.audioSession.type='auto'}catch{}
 $('cursor').style.display='none';
 status();
}
function play(single){
 if(!single&&playing&&!shot){stop();return}
 initAudio();
 release();origin=null;playing=true;
 if(single!==shot){shot=single;change()}
 else refresh();
}
function soundClip(clip){
 if(!playing||!clip||voice?.clip===clip)return;
 const sound=ctx.createBufferSource(),gain=ctx.createGain(),now=ctx.currentTime;
 if(!clip.buffer){
  const b=ctx.createBuffer(1,clip.audio.length,48000);
  b.copyToChannel(clip.audio,0);clip.buffer=b;
 }
 sound.buffer=clip.buffer;sound.loop=!shot;
 const start=now+.004;
 const offset=origin===null?0:start-origin;
 if(shot&&offset>=sound.buffer.duration){stop();return}
 release();
 sound.connect(gain);gain.connect(master);
 gain.gain.setValueAtTime(origin===null?1:0,start);
 gain.gain.linearRampToValueAtTime(1,start+.016);
 if(origin===null)origin=start;
 voice={sound,gain,clip,start};
 sound.onended=()=>{if(voice?.sound===sound){voice=null;stop()}};
 sound.start(start,offset%sound.buffer.duration);
}
function follow(){
 if(voice){
  const pos=Math.max(ctx.currentTime-origin,0)/voice.sound.buffer.duration;
  $('cursor').style.display='block';
  $('cursor').style.left=((shot?Math.min(pos,1):pos%1)*100)+'%';
 }
 requestAnimationFrame(follow);
}
function status(){
 const ready=clips.has(current()),loop=playing&&!shot,one=playing&&shot;
 $('play').classList.toggle('on',loop);$('shot').classList.toggle('on',one);
 $('play').querySelector('span').textContent=loop?'Stop':'Play loop';
 $('play').querySelector('path').setAttribute('d',loop?'M2 2H14V14H2Z':'M2 1L15 8L2 15Z');
 $('status').classList.toggle('busy',!ready);
 $('status').textContent=!ready?'Rendering':clips.get(current())[monitor].peak<1e-6?'Silent':one?'One hit':loop?'Playing':'Ready';
 $('save').disabled=!ready;
}
function choose(id,key){
 for(const b of $(id).children)b.setAttribute('aria-pressed',String(b.dataset.id===String(key)));
}
function refresh(){
 const i=current(),result=clips.get(i),clip=result?.[monitor];
 choose('models',i);choose('listen',monitor);choose('graph',axis);
 $('active').textContent=models[i][0];$('reference').hidden=i===0;
 $('description').textContent=models[i][2];
 $('note').textContent=monitor==='dry'?'Dry bypasses both resonators. Choose Mix or Return to hear the selected model.':models[i][3];
 $('compare').setAttribute('aria-pressed',String(held));
 $('compare').disabled=selected===0||monitor==='dry';
 $('info').textContent=src.p?(shot?'Root hit':src.pattern+' · '+src.bpm+' BPM'):'Single strike';
 $('duration').textContent=clip?(clip.audio.length/48000).toFixed(2)+' s':'—';
 $('pitch').textContent=result?result.freq.map(x=>x.toFixed(1)).join(' / ')+' Hz':'…';
 soundClip(clip);status();drawWave();plot();request();
}
function selectModel(i){
 selected=i;held=false;refresh();
}
function compare(down){
 if(down&&(selected===0||monitor==='dry')||held===down)return;
 held=down;refresh();
}
function fill(el){
 el.style.setProperty('--pct',(el.value-el.min)/(el.max-el.min)*100+'%');
}
function read(i){
 const el=$('param'+i);
 const v=Number(el.value);
 if(i===1){sign=v<0?-1:1;values[i]=Math.abs(v)}
 else values[i]=v;
 fill(el);
 $('out'+i).textContent=(specs[i][1]<0&&v>0?'+':'')+v+specs[i][3];
}
function reset(){
 values=src.initial.slice();route=src.route;sign=src.sign;
 $('route').selectedIndex=route;
 for(let i=0;i<8;i++){
  $('param'+i).value=values[i]*(i===1?sign:1);
  read(i);
 }
 change();
}
for(const [i,[name,min,max]] of specs.entries()){
 const label=document.createElement('label');
 label.className='control';
 label.innerHTML='<span class="row"><span>'+name+'</span><output id="out'+i+'"></output></span><input type="range" min="'+min+'" max="'+max+'" id="param'+i+'" aria-label="'+name+'">';
 $('controls').append(label);
 const el=$('param'+i);
 el.oninput=()=>{read(i);change(true)};
 el.ondblclick=()=>{el.value=src.initial[i]*(i===1?src.sign:1);el.oninput()};
}
for(const [i,model] of models.entries()){
 const b=document.createElement('button');b.dataset.id=i;b.className='model';
 b.innerHTML='<span class="micro">0'+(i+1)+'</span>'+icon(i)+'<b>'+model[0]+'</b><small>'+model[1]+'</small>';
 b.onclick=()=>selectModel(i);
 $('models').append(b);
}
for(const [i,s] of sources.entries())$('source').add(new Option((s.id?'#'+String(s.id).padStart(3,'0')+'  ·  ':'')+s.name,i));
$('source').value=2;
$('source').onchange=()=>{
 $('source').blur();
 release();origin=null;src=sources[$('source').selectedIndex];
 reset();
};
$('route').onchange=()=>{route=$('route').selectedIndex;$('route').blur();change()};
$('reset').onclick=reset;
$('match').onchange=()=>change();
$('vol').oninput=volume;
$('play').onclick=()=>play(false);
$('shot').onclick=()=>play(true);
for(const b of $('listen').children)b.onclick=()=>{compare(false);monitor=b.dataset.id;refresh()};
for(const b of $('graph').children)b.onclick=()=>{axis=b.dataset.id;choose('graph',axis);plot()};
$('compare').onpointerdown=e=>{
 if(e.button!==0)return;
 e.currentTarget.setPointerCapture(e.pointerId);compare(true);
};
for(const evt of ['pointerup','pointercancel','lostpointercapture','blur'])$('compare').addEventListener(evt,()=>compare(false));
$('compare').oncontextmenu=e=>e.preventDefault();
addEventListener('blur',()=>compare(false));
addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||e.target.tagName==='SELECT')return;
 if(e.code==='Space'||e.code==='Enter'&&e.target===$('compare')){
  e.preventDefault();
  if(e.target===$('compare'))compare(true);
  else if(!e.repeat){if(playing)stop();else play(false)}
 }
 if(e.repeat)return;
 if(e.code==='KeyC')compare(true);
 if(/^[1-5]$/.test(e.key))selectModel(+e.key-1);
 if(e.code==='Escape'){compare(false);stop()}
});
addEventListener('keyup',e=>{
 if(['KeyC','Space','Enter'].includes(e.code))compare(false);
});
$('save').onclick=()=>{
 const clip=clips.get(current())?.[monitor];
 if(!clip)return;
 const url=URL.createObjectURL(new Blob([wav(clip.audio)],{type:'audio/wav'}));
 const link=document.createElement('a');
 link.href=url;link.download=[src.name,models[current()][0],monitor,shot?'hit':'loop'].join('-').replaceAll(' ','-')+'.wav';
 link.click();setTimeout(()=>URL.revokeObjectURL(url),20000);
};

function surface(id){
 const canvas=$(id),w=canvas.clientWidth,h=canvas.clientHeight,r=devicePixelRatio;
 canvas.width=w*r;canvas.height=h*r;
 const ctx=canvas.getContext('2d');
 ctx.scale(r,r);
 return {ctx,w,h};
}
function drawWave(){
 const {ctx,w,h}=surface('wave');
 const clip=clips.get(current())?.[monitor];
 if(!clip)return;
 const {audio,peak}=clip;
 ctx.fillStyle='#809390';
 for(let i=0;i<w;i+=3){
  let y=0;
  const end=Math.min(audio.length,Math.floor((i+3)*audio.length/w));
  for(let j=Math.floor(i*audio.length/w);j<end;j++)y=Math.max(y,Math.abs(audio[j]));
  const size=Math.max(1,y*h/(peak||1));
  ctx.fillRect(i,(h-size)/2,2,size);
 }
}
// Real-valued input, radix-2 FFT. Keep a spectrum alongside each impulse.
function spectrum(ir){
 const n=ir.length,x=Float64Array.from(ir),y=new Float64Array(n);
 for(let i=1,j=0;i<n;i++){
  let b=n>>1;
  for(;j&b;b>>=1)j^=b;
  j^=b;
  if(i<j)[x[i],x[j]]=[x[j],x[i]];
 }
 for(let m=2;m<=n;m*=2){
  for(let i=0;i<m/2;i++){
   const angle=-2*Math.PI*i/m,c=Math.cos(angle),s=Math.sin(angle);
   for(let j=i;j<n;j+=m){
    const l=j+m/2,re=c*x[l]-s*y[l],im=s*x[l]+c*y[l];
    x[l]=x[j]-re;y[l]=y[j]-im;x[j]+=re;y[j]+=im;
   }
  }
 }
 const bins=new Float32Array(n/2);
 let peak=1e-10;
 for(let i=0;i<bins.length;i++){
  bins[i]=Math.hypot(x[i],y[i]);
  peak=Math.max(peak,bins[i]);
 }
 return bins.map(b=>Math.max(-60,20*Math.log10(b/peak)));
}
function plot(){
 const {ctx,w,h}=surface('plot'),left=axis==='time'?2:25,right=w-3,bottom=h-21,top=6;
 const width=right-left,height=bottom-top,mid=(top+bottom)/2;
 const line=(x,y,x2,y2)=>{ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x2,y2);ctx.stroke()};
 const freq=x=>24*500**(x/width);
 ctx.strokeStyle='#303737';ctx.fillStyle='#95a2a0';ctx.font='10.5px Menlo,monospace';
 for(let j=0;j<=4;j++){
  const y=top+j*height/4;
  line(left,y,right,y);
  if(axis==='freq'){ctx.textAlign='right';ctx.fillText(-j*15,left-5,y+3)}
 }
 const ticks=axis==='time'?[0,20,40,60,80]:(w<450?[30,100,500,2000,10000]:[30,60,120,250,500,1000,2000,5000,10000]);
 for(const tick of ticks){
  const x=left+width*(axis==='time'?tick/80:Math.log(tick/24)/Math.log(500));
  line(x,top,x,bottom);
  ctx.textAlign='center';
  const text=(tick>=1000?tick/1000+'k':tick)+(tick===ticks.at(-1)?(axis==='time'?' ms':' Hz'):'');
  const half=ctx.measureText(text).width/2;
  ctx.fillText(text,Math.max(left+half,Math.min(right-half,x)),h-4);
 }
 function curve(result,ref){
  if(!result)return;
  ctx.strokeStyle=ref?'#83cbb9':'#ff965e';
  ctx.lineWidth=ref?1.1:1.55;
  ctx.globalAlpha=ref ? .7 : 1;
  ctx.setLineDash(ref?[4,2]:[]);
  ctx.beginPath();
  const ir=result.ir;
  if(axis==='time'){
   const n=.08*48000;
   let peak=0;
   for(let j=0;j<n;j++)peak=Math.max(peak,Math.abs(ir[j]));
   if(!peak)return;
   for(let j=0;j<n;j++)ctx.lineTo(left+j*width/n,mid-ir[j]*height*.495/peak);
  }else{
   const bins=result.spectrum??=spectrum(ir);
   for(let j=0;j<width;j++){
    const a=Math.round(freq(j)*ir.length/48000),b=Math.round(freq(j+1)*ir.length/48000);
    let db=bins[a];
    for(let k=a+1;k<b;k++)db=Math.max(db,bins[k]);
    ctx.lineTo(left+j,top-db*height/60);
   }
  }
  ctx.stroke();
 }
 if(current()!==0)curve(clips.get(0),true);
 curve(clips.get(current()),false);
}
addEventListener('resize',()=>{plot();drawWave()});
volume();reset();follow();
