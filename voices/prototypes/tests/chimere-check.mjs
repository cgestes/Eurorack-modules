import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
const file=f=>new URL(f,import.meta.url);
const html=readFileSync(file('../chimere.html'),'utf8');
const core=html.split('<script id="core">')[1].split('</script>')[0];
const previous=readFileSync(file('../index.html'),'utf8').split('<script id="synth">')[1].split('</script>')[0];
assert(core.split('function svf()')[0].trim()===previous.split('function initial(')[0].trim());
const {patch,scenes,backing,engine,weights,SR,printLoop,wav}=Function(core+';return {patch,scenes,backing,engine,weights,SR,printLoop,wav}')();
const amp=x=>x.reduce((m,v)=>Math.max(m,Math.abs(v)),0);
let peak=0,tests=0;
function signal(x){
 const level=amp(x);
 assert(level>1e-4&&level<.876,'peak '+level);
 peak=Math.max(peak,level);tests++;
}
const near=(a,b,tol=1e-10)=>assert(Math.abs(a-b)<tol,a+' vs '+b);
const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const corner=i=>({x:i%2,y:i>>1});
const stems=n=>Array.from({length:6},()=>new Float32Array(n));
const sample=(p,b,n=8192)=>{
 const e=engine(p,b),out=new Float32Array(n),channels=stems(n);
 e.step(out,channels);signal(out);
 return {channels,out,info:e.info()};
};
const p=patch(),bank=backing(0);
for(let x=0;x<=20;x++)for(let y=0;y<=20;y++){
 const w=weights({...p,x:x/20,y:y/20});
 near(w.reduce((a,b)=>a+b),1);near(w[1]+w[3],x/20);near(w[2]+w[3],y/20);
}
const mid=sample({...p,x:.5,y:.5},bank);
for(let v=0;v<4;v++){
 const {channels,info}=sample({...p,...corner(v)},bank);
 assert(equal(channels[4],mid.channels[4]));
 assert(equal(channels[5],channels[v]));
 assert(amp(channels[v])>.001);
 near(info.gains[v],1);
}
for(let a=0;a<4;a++)for(let b=a+1;b<4;b++)for(const blend of [0,.17,.5,.84,1]){
 const {channels,info}=sample({...p,mode:'pair',a,b,blend},bank);
 near(info.gains[a],1-blend);near(info.gains[b],blend);
 assert(equal(channels[4],mid.channels[4]));
 for(let i=0;i<channels[5].length;i++)
  near(channels[5][i],Math.sqrt(1-blend)*channels[a][i]+Math.sqrt(blend)*channels[b][i],2e-7);
}
// Compare a running morph against the identical source with no changes.
// Channel 4 is the single sub, channel 5 the upper mix.
const stable=engine(p,bank),moving=engine(p,bank);
const chunk=new Float32Array(128),s=stems(128),t=stems(128);
let prev=weights(p)[0],maxChange=0;
for(let block=0;block<1024;block++){
 if(block%97===0)moving.update({...p,...corner((block/97)%4)});
 stable.step(chunk,s);moving.step(chunk,t);
 for(let i=0;i<5;i++)assert(equal(s[i],t[i]),'morph changed stem '+i);
 const gains=moving.info().gains;
 near(gains.reduce((a,b)=>a+b),1);
 maxChange=Math.max(maxChange,Math.abs(prev-gains[0]));prev=gains[0];
}
assert(maxChange<.5);
for(const period of [1,2,4])for(let i=0;i<5;i++)
 near(weights({...p,mode:'orbit',period},i*period/8)[[0,1,3,2,0][i]],1);
for(const [scene,style] of scenes.entries()){
 const b=backing(scene);
 for(const mode of ['xy','pair','orbit']){
  const q={...p,mode,scene,hold:mode==='pair',drums:mode==='xy'?2:1};
  const e=engine(q,b),x=new Float32Array(b.n);
  e.step(x);signal(x);
  assert.equal(e.info().pos,0);
  for(const end of [0,100]){
   const knobs=q.knobs.map((k,i)=>i===8?end?12:-12:end);
   e.update({...q,knobs,cv:[2,2,2,2,3,1,1,3,5]});
   const y=new Float32Array(20000);e.step(y);signal(y);
  }
 }
 console.log(style.name,style.bpm+' BPM passed');
}
const demo={...p,scene:1,mode:'orbit',period:4,hold:true,monitor:1,drums:0};
const reel=printLoop(demo,backing(demo.scene));
assert.equal(reel.length,2*backing(1).n);signal(reel);
const bytes=wav(reel);
if(process.argv.includes('--meter')){
 const r=spawnSync('ffmpeg',['-hide_banner','-nostats','-i','-','-filter:a','ebur128=peak=true:framelog=verbose','-f','null','-'],{input:bytes});
 assert.equal(r.status,0);const log=r.stderr.toString();
 const tp=+log.match(/Peak:\s+(-?[.\d]+) dBFS/)[1];
 assert(tp<0);console.log('Orbit WAV',log.match(/I:\s+(-?[.\d]+) LUFS/)[1],'LUFS,',tp,'dBTP');
}
if(process.argv.includes('--write'))writeFileSync(file('../media/chimere-orbit.wav'),bytes);
console.log(tests,'buffers · peak',peak.toFixed(5),'· 441 XY points, 6 pairs, 1024 blocks with identical sub and generators ·', (reel.length/SR).toFixed(2),'s orbit');
