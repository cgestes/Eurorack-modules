// Download mode, shared by BAMBAM and Forge. The page renders the sound.
// This strip trims it, draws it, plays it and saves it as a WAV.
// BAMBAM's build inserts this file. forge.html carries the same text, and
// voices/prototypes/tests/forge-download.cjs checks that the two match.
function trimOneShot({channels,rate}){
 const n=channels[0].length,level=new Float32Array(n),ms=x=>Math.round(x*rate/1000);
 let peak=0,start=0,end=n;
 for(const c of channels)for(let i=0;i<n;i++){level[i]=Math.max(level[i],Math.abs(c[i]));peak=Math.max(peak,level[i])}
 if(peak<.00001)return null;
 // From 1 ms before the sound passes −60 dB to 10 ms after it falls below −72 dB.
 while(level[start]<peak*.001)start++;
 while(level[end-1]<peak*.00025)end--;
 start=Math.max(0,start-ms(1));end=Math.min(n,end+ms(10));
 const rise=start?ms(1):0,fall=Math.min(ms(5),end-start);
 const cut=channels.map(c=>{
  const x=c.slice(start,end);
  for(let i=0;i<rise;i++)x[i]*=i/rise;
  for(let i=0;i<fall;i++)x[x.length-1-i]*=i/fall;
  return x;
 });
 // Two equal sides need only one channel.
 const same=cut.length===2&&cut[0].every((x,i)=>x===cut[1][i]);
 return {channels:same?[cut[0]]:cut,rate,peak};
}
function oneShotWav({channels,rate,peak},full){
 const n=channels[0].length,width=2*channels.length,bytes=new Uint8Array(44+n*width),view=new DataView(bytes.buffer);
 const tag=(at,s)=>[...s].forEach((c,i)=>{bytes[at+i]=c.charCodeAt(0)});
 const u16=(at,x)=>view.setUint16(at,x,true),u32=(at,x)=>view.setUint32(at,x,true);
 tag(0,'RIFF');u32(4,bytes.length-8);tag(8,'WAVEfmt ');u32(16,16);u16(20,1);u16(22,channels.length);
 u32(24,rate);u32(28,rate*width);u16(32,width);u16(34,16);tag(36,'data');u32(40,n*width);
 const gain=32767*(full?10**(-1/20)/peak:1);
 channels.forEach((c,k)=>{
  for(let i=0;i<n;i++)view.setInt16(44+i*width+2*k,Math.max(-32767,Math.min(32767,Math.round(c[i]*gain))),true);
 });
 return bytes;
}
const oneShotFile=(...parts)=>parts.join(' ').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/♯/g,'s').replace(/♭/g,'b')
 .replace(/[^A-Za-z0-9]+/g,'-').replace(/^-|-$/g,'')+'.wav';
function saveOneShot(cut,file,full=true){
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([oneShotWav(cut,full)],{type:'audio/wav'}));
 a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
}
// sound() returns {channels,rate}, null while it renders, or {live} when only a recording can catch it.
// exact() can replace it in the file when the page shows something close, such as a loop.
function downloadStrip({button,sound,exact=()=>null,name,hit,step,record,steppers=[],show,hide}){
 const root=document.documentElement,el=document.createElement('section');
 el.id='oneShotStrip';el.hidden=true;el.setAttribute('aria-label','Download a one shot');
 el.innerHTML=`<style>
#oneShotStrip{position:sticky;bottom:0;z-index:6;box-sizing:border-box;width:100%;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:8px;
 padding:8px max(10px,env(safe-area-inset-right)) max(8px,env(safe-area-inset-bottom)) max(10px,env(safe-area-inset-left));
 background:#171b1b;border-top:1px solid #797359;box-shadow:0 -4px 22px #0007;color:#f7f4ed;font:600 13px/1.2 -apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif;
 -webkit-user-select:none;user-select:none;-webkit-text-size-adjust:100%}
#oneShotStrip[hidden]{display:none}
#oneShotStrip :is(div,span){box-sizing:border-box;min-width:0}
#oneShotStrip button{margin:0;min-width:40px;height:44px;min-height:0;padding:0 11px;border:1px solid #424749;border-radius:6px;background:#282c2e;color:#f7f4ed;font:inherit;white-space:nowrap;cursor:pointer;touch-action:manipulation}
#oneShotStrip button:active{background:#393f40}
#oneShotStrip button:focus-visible{outline:2px solid #ffc664;outline-offset:1px}
#oneShotStrip button:disabled{opacity:.45;cursor:default}
#oneShotStrip .os-sound{display:flex;flex:1 1 230px;max-width:620px}
#oneShotStrip .os-sound button{font:24px/1 Arial;padding:0;color:#ffd88d;border-radius:6px 0 0 6px}
#oneShotStrip .os-sound button:last-child{border-radius:0 6px 6px 0}
#oneShotStrip .os-wave{position:relative;flex:1;height:44px;background:#0e1414;border-block:1px solid #424749;overflow:hidden}
#oneShotStrip canvas{position:absolute;inset:0;width:100%;height:100%}
#oneShotStrip.busy canvas{opacity:.35}
#oneShotStrip .os-wave :is(b,output){position:absolute;left:8px;right:8px;font-size:12px;line-height:15px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-shadow:0 0 3px #0e1414,0 0 3px #0e1414,0 0 5px #0e1414}
#oneShotStrip .os-wave b{top:4px}
#oneShotStrip .os-wave output{bottom:4px;color:#a6cfc6;font-weight:500}
#oneShotStrip :is(.os-set,.os-do){display:flex;gap:6px}
#oneShotStrip .os-set:empty{display:none}
#oneShotStrip .os-step{display:flex}
#oneShotStrip .os-step button{min-width:36px;padding:0;font-size:19px;font-weight:400;border-radius:6px 0 0 6px}
#oneShotStrip .os-step button:last-child{border-radius:0 6px 6px 0}
#oneShotStrip .os-step span{display:grid;align-content:center;justify-items:center;width:52px;height:44px;white-space:nowrap;font-size:13px;border-block:1px solid #424749;background:#1e2324;font-variant-numeric:tabular-nums}
#oneShotStrip small{font-size:9.5px;letter-spacing:.05em;color:#a9b3b1;text-transform:uppercase}
#oneShotStrip .os-full[aria-pressed=true]{color:#94dcc8;border-color:#4b7c70;background:#17342f}
#oneShotStrip .os-save{background:#f2c168;border-color:#f2c168;color:#241d12;font-weight:700}
#oneShotStrip .os-save:active{background:#ffd88d}
#oneShotStrip .os-close{font-size:20px;font-weight:400;padding:0}
@media(max-width:700px){#oneShotStrip:has(.os-step) .os-sound{flex-basis:100%;max-width:none}#oneShotStrip button{padding-inline:9px}}
@media(max-width:520px){#oneShotStrip .os-sound{flex-basis:100%}}
@media(max-width:420px){#oneShotStrip .os-set .os-step{flex:1}#oneShotStrip .os-step span{flex:1}#oneShotStrip .os-set{flex:1 0 100%}}
@media(min-width:560px){#oneShotStrip:not(:has(.os-step)){flex-wrap:nowrap}}
@media(max-height:540px) and (min-width:701px){#oneShotStrip{flex-wrap:nowrap;gap:6px;padding-top:5px;padding-bottom:max(5px,env(safe-area-inset-bottom))}
 #oneShotStrip button,#oneShotStrip .os-wave,#oneShotStrip .os-step span{height:42px}#oneShotStrip button{padding-inline:8px}#oneShotStrip .os-step button{min-width:34px}#oneShotStrip .os-sound{flex-basis:130px}}
/* Fullscreen: the panel gives up the height of the strip and stays whole. */
@media screen{
 .oneShot.stage main{height:calc(100vh - var(--strip));height:calc(100dvh - var(--strip));padding-bottom:0}
 .stage #oneShotStrip{position:fixed;left:0}
 .oneShot.fullRack .rackMode main{height:calc(100% - var(--strip));padding-bottom:0}
 .fullRack #oneShotStrip{position:relative}
}
@media print{#oneShotStrip{display:none}}
</style>
<div class="os-sound"><button aria-label="Previous sound">‹</button><div class="os-wave"><canvas width="900" height="88" aria-hidden="true"></canvas><b></b><output></output></div><button aria-label="Next sound">›</button></div>
<div class="os-set"></div>
<div class="os-do"><button class="os-full" aria-pressed="true" title="Raise the peak to −1 dB. Off keeps the level you hear.">Full level</button><button class="os-hit">Hit</button><button class="os-save">↓ Save WAV</button><button class="os-close" aria-label="Close download mode">×</button></div>`;
 document.querySelector('main').after(el);
 const $=s=>el.querySelector(s),[prev,next]=el.querySelectorAll('.os-sound button');
 const canvas=$('canvas'),full=$('.os-full'),save=$('.os-save'),read=$('output');
 let cut=null,live=false,waiting=false,notice=0;
 const values=steppers.map(({label,value,step})=>{
  const group=document.createElement('div');group.className='os-step';group.setAttribute('role','group');group.setAttribute('aria-label',label);
  group.innerHTML=`<button aria-label="${label} down">−</button><span><small>${label}</small><b></b></span><button aria-label="${label} up">+</button>`;
  const [down,up]=group.querySelectorAll('button');
  down.onclick=()=>step(-1);up.onclick=()=>step(1);
  $('.os-set').append(group);
  return ()=>{group.querySelector('b').textContent=value()};
 });
 function draw(){
  const c=canvas.getContext('2d'),{width:w,height:h}=canvas;
  c.clearRect(0,0,w,h);if(!cut)return;
  c.fillStyle='#94713a';
  const n=cut.channels[0].length;
  for(let x=0;x<w;x++){
   let lo=0,hi=0;
   for(let i=Math.floor(x*n/w),to=Math.max(i+1,Math.floor((x+1)*n/w));i<to&&i<n;i++)
    for(const k of cut.channels){lo=Math.min(lo,k[i]);hi=Math.max(hi,k[i])}
   const scale=.47*h/cut.peak;
   c.fillRect(x,h/2-hi*scale,1,Math.max(1.5,(hi-lo)*scale));
  }
 }
 function write(){
  clearTimeout(notice);
  read.textContent=live||(cut?(cut.channels[0].length/cut.rate).toFixed(2)+' s · '+(cut.channels.length===2?'Stereo':'Mono'):
   el.classList.contains('busy')?'Rendering…':'Silent');
 }
 function store(){
  const file=name().file,better=exact();
  waiting=false;saveOneShot(better?trimOneShot(better):cut,file,full.getAttribute('aria-pressed')==='true');
  read.textContent='Saved '+file;clearTimeout(notice);notice=setTimeout(write,2600);
 }
 function sync(){
  if(el.hidden)return;
  const now=sound();
  live=now?.live||'';
  el.classList.toggle('busy',!now);
  if(now)cut=live?null:trimOneShot(now);
  $('.os-wave b').textContent=name().title;
  for(const v of values)v();
  save.textContent=live?'Record hit':'↓ Save WAV';
  save.disabled=!!now&&!live&&!cut;
  full.disabled=!!live;
  draw();write();
  if(waiting&&now){if(cut)store();else waiting=false}
 }
 const measure=()=>root.style.setProperty('--strip',el.offsetHeight+'px');
 new ResizeObserver(measure).observe(el);
 function toggle(on=el.hidden){
  if(on===!el.hidden)return;
  if(on)show?.();
  el.hidden=!on;root.classList.toggle('oneShot',on);button.setAttribute('aria-pressed',String(on));
  measure();waiting=false;
  if(on)sync();else hide?.();
 }
 button.setAttribute('aria-pressed','false');
 button.onclick=()=>toggle();
 prev.onclick=()=>step(-1);next.onclick=()=>step(1);
 $('.os-hit').onclick=()=>hit();
 $('.os-close').onclick=()=>{toggle(false);button.focus()};
 full.onclick=()=>full.setAttribute('aria-pressed',String(full.getAttribute('aria-pressed')!=='true'));
 save.onclick=()=>{
  if(live)record();
  else if(el.classList.contains('busy'))waiting=true;
  else if(cut)store();
 };
 el.addEventListener('keydown',e=>{
  if(e.key==='Escape'){e.preventDefault();e.stopPropagation();toggle(false);button.focus()}
 });
 return {sync,toggle,get open(){return !el.hidden},get full(){return full.getAttribute('aria-pressed')==='true'}};
}
