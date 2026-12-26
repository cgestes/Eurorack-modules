import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
const file=f=>new URL(f,import.meta.url);
const html=readFileSync(file('forge.html'),'utf8');
const core=html.split('<script id="core">')[1].split('</script>')[0];
const recipesText='const recipes=['+html.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {patch,scenes,control,backing,engine,SR,printLoop,wav,recipes,applyRecipe}=Function(core+recipesText+';return {patch,scenes,control,backing,engine,SR,printLoop,wav,recipes,applyRecipe}')();
const chimere=readFileSync(file('chimere.html'),'utf8');
assert.equal(core.split('/* begin classic */')[1].split('/* end classic */')[0],chimere.split('/* begin classic */')[1].split('/* end classic */')[0]);
assert(!/recipe|preset|weights\(|\.mode\b|\.voice\b/i.test(core));
const peak=x=>x.reduce((m,v)=>Math.max(m,Math.abs(v)),0);
const rms=x=>Math.sqrt(x.reduce((s,v)=>s+v*v,0)/x.length);
const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const meter=samples=>{
 const m=spawnSync('ffmpeg',['-hide_banner','-nostats','-i','-','-filter:a','ebur128=peak=true:framelog=verbose','-f','null','-'],{input:wav(samples)});
 assert.equal(m.status,0);
 const log=m.stderr.toString();
 return [+log.match(/I:\s+(-?[.\d]+) LUFS/)[1],+log.match(/Peak:\s+(-?[.\d]+) dBFS/)[1]];
};
const all=scenes.map((_,i)=>backing(i));
const bank=all[0];
function capture(p,length=16000){
 const e=engine(p,all[p.scene]);
 const taps=Array.from({length:6},()=>new Float32Array(length)),x=new Float32Array(length);
 e.step(x,taps);assert(x.every(Number.isFinite));
 return taps;
}
const from=i=>applyRecipe(patch(),i);
const start=from(5),stem=capture(start);
for(let index=0;index<6;index++){
 const p=from(5);p.muted[index]=true;
 const y=capture(p);
 for(let j=0;j<index;j++)assert(equal(y[j],stem[j]),'upstream changed');
 assert(!equal(y[index],stem[index]),'missing bypass '+index);
 if(index<5)assert(equal(y[5],stem[5]),'sub changed');
}
const single=from(5);single.muted[0]=true;
const noB=from(5);noB.knobs[3]=0;noB.knobs[4]=0;noB.cv[3]=0;
assert(equal(capture(single)[0],capture(noB)[0]));
const metal=from(4);metal.knobs[10]=0;metal.knobs[15]=100;
const tail=capture(metal,bank.n);
const interval=x=>rms(x.subarray(Math.ceil(bank.n/8)+100,Math.floor(bank.n*9/32)));
assert.equal(interval(tail[1]),0);assert(interval(tail[2])>.0001);
metal.knobs[13]=0;const short=capture(metal,bank.n);
assert(interval(tail[2])>interval(short[2])*4);
console.log('Regen test · silent input between hits, loop RMS',interval(tail[2]).toFixed(6),'vs',interval(short[2]).toFixed(6));
const dry=from(0);dry.knobs[10]=0;dry.knobs[11]=0;const zero=capture(dry);
assert(zero.slice(1,5).every(x=>peak(x)===0));
assert(peak(zero[5])>.1);
// On one continuously running voice, all edits to the upper path leave the sub invariant.
const stable=engine(start,bank),live=engine(start,bank);
const scratch=new Float32Array(128),stems=()=>Array.from({length:6},()=>scratch.slice());
const a=stems(),b=stems();
for(let j=0;j<1200;j++){
 if(j%100===0){
  const u=from((j/100)%recipes.length);u.knobs[21]=start.knobs[21];live.update(u);
 }
 stable.step(scratch,a);live.step(scratch,b);assert(equal(a[5],b[5]));
}
const probe=from(5);probe.knobs[5]=0;probe.knobs[0]=70;
const ref=capture(probe);
for(let i=0;i<control.length;i++){
 const p=structuredClone(probe);
 p.knobs[i]=control[i][2];
 const y=capture(p);
 assert(y.some((v,j)=>!equal(v,ref[j])),'ineffective knob '+i);
}
console.log('22 controls · six bypasses · unchanged sub over 1,200 live blocks');
const scan=process.argv.includes('--meter');
let max=0,worstTP=-Infinity,count=0;
for(let i=0;i<recipes.length;i++){
 const p=from(i);
 p.knobs.forEach((v,j)=>assert(v>=control[j][1]&&v<=control[j][2]));
 let upper;
 for(const [scene,bank] of all.entries()){
  const x=new Float32Array(bank.n);p.scene=scene;engine(p,bank).step(x);
  const a=peak(x);assert(a>.05&&a<=.876);max=Math.max(max,a);count++;
  if(scan){
   const tp=meter(x)[1];assert(tp<0);worstTP=Math.max(worstTP,tp);
   if(!scene){
    const y=new Float32Array(bank.n);
    engine({...p,monitor:6},bank).step(y);
    upper=meter(y)[0];assert(Math.abs(upper+22)<1);
   }
  }
 }
 console.log(recipes[i][0],scan?upper+' LUFS (upper, DnB)':'');
}
for(const edge of [1,2]){
 const p=from(4);p.knobs=control.map(c=>c[edge]);p.trim=16;
 for(let i=0;i<control.length;i++)if(![1,5,6].includes(i)){p.cv[i]=1;p.depth[i]=100}
 const e=engine(p,bank),x=new Float32Array(bank.n);e.step(x);
 assert(peak(x)<=.876);
}
console.log(count,'starter mixes · peak',max.toFixed(5),scan?worstTP+' dBTP':'');
const reel=new Float32Array(bank.n*6);
for(let i=1;i<=6;i++){
 const p=from(i);p.monitor=1;p.knobs[21]=64;
 const x=printLoop(p,bank);reel.set(x,bank.n*(i-1));
}
if(scan)console.log('Comparison [LUFS,dBTP]',meter(reel));
console.log((reel.length/SR).toFixed(2),'seconds');
if(process.argv.includes('--write'))writeFileSync(file('forge-six-patches.wav'),wav(reel));
