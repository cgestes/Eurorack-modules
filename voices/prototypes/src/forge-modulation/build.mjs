// Render the standalone listening study from the Forge DSP, keeping the player untouched.
// Run from any directory with Node and FFmpeg. Use --check to compare existing files.
import {spawnSync} from "node:child_process";
import {readFileSync,writeFileSync} from "node:fs";
import assert from "node:assert/strict";
const path=name=>new URL(name,import.meta.url);
const file=readFileSync(path('../../forge.html'),'utf8');
const core=file.split('<script id="core">')[1].split('</script>')[0];
const recipesText='const recipes=['+file.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {patch,backing,printLoop,waveNames,ratios,scenes,wav,hz,SR,recipes,modTypes,listeningPatch}=Function(core+recipesText+
 ';return {patch,backing,printLoop,waveNames,ratios,scenes,wav,hz,SR,recipes,modTypes,listeningPatch}')();
const examples=recipes.flatMap(([title,,,,,{group,slug,operators:op}],i)=>group==='Cross modulation'?
 [{slug,number:i+1,name:title.split(' · ')[1],one:modTypes[op.one],two:modTypes[op.two]}]:[]);
assert.equal(new Set(examples.map(x=>x.one+'/'+x.two)).size,36);
const patches=[
 {a:"Riddim Growl II",b:"Tanh Body",pos:72,ratio:1.5,c:2,key:29,source:"Tanh Body"},
 {a:"Vowel",b:"Classic",pos:0,ratio:2,c:1.5,key:33,source:"Sine"},
 {a:"Flange Squeeze",b:"Classic",pos:50,ratio:1.25,c:.75,key:31,source:"Saw"}
];
function loudness(x){
 const r=spawnSync("ffmpeg",["-hide_banner","-nostats","-i","-","-af","ebur128=framelog=verbose","-f","null","-"],{input:wav(x)});
 assert.equal(r.status,0);return +r.stderr.toString().match(/I:\s+(-?[.\d]+) LUFS/)[1];
}
const peak=x=>x.reduce((n,v)=>Math.max(n,Math.abs(v)),0);
const renders=[],reel=[];
for(const [id,d] of patches.entries()){
 const s={...scenes[2],key:d.key,oct:1,bpm:150,kick:[],notes:[[0,15,0],[16,3,0],[20,3,0],[24,7,0]]};
 const b=backing(2,s);
 d.freq=+hz(d.key+24).toFixed(1);
 const p=patch();p.monitor=6;p.wiring.tone=1;p.wiring.mod=1;p.drums=0;
 Object.assign(p.knobs,{0:50,1:ratios.indexOf(d.ratio),3:0,21:0,25:d.c*100,29:1,41:d.pos,42:100,43:waveNames.indexOf(d.a),44:waveNames.indexOf(d.b)});
 assert(Math.min(p.knobs[1],p.knobs[43],p.knobs[44])>=0);
 // The original study used a 26% PM index, 46% scan, 95% PD and full AM.
 // Express those same depths through the instrument's actual routes.
 const dry=printLoop(p,b);
 const routes=[[0,0,0],[0,0,26],[1,0,92],[2,0,95],[3,0,26],[4,0,100],[0,1,26,92],[5,0,100]];
 for(const [one,two] of routes){
   Object.assign(p.operators,{one,two});
   assert.deepEqual(printLoop(p,b),dry,'all modes must null at depth zero');
 }
 for(const depth of [8,26]){
  for(const [mode,[one,two,first,second=0]] of routes.entries()){
   Object.assign(p.operators,{one,two});
   p.knobs[3]=first*depth/26;p.knobs[26]=second*depth/26;
   const x=printLoop(p,b);
   if(mode>0)assert(!x.every((v,i)=>dry[i]===v));
   const adjustDb=-22-loudness(x);
   const sound=x.map(v=>v*10**(adjustDb/20));
   assert(peak(sound)<.94&&sound.every(Number.isFinite));
   const lufs=loudness(sound);assert(Math.abs(lufs+22)<.21);
   renders.push({id,depth,mode,samples:Buffer.from(wav(sound)).subarray(44).toString('base64')});
   if(id===0&&depth===26)reel.push(sound);
  }
 }
}
const all=new Float32Array(reel.length*reel[0].length);
reel.forEach((v,i)=>all.set(v,i*v.length));

const fft=(re,im)=>{
 const n=re.length;
 for(let i=1,j=0;i<n;i++){
   let bit=n/2;
   for(;j&bit;bit>>=1)j^=bit;
   j^=bit;if(i<j)[re[i],re[j]]=[re[j],re[i]];
 }
 for(let len=2;len<=n;len*=2){
  const co=Math.cos(-2*Math.PI/len),si=Math.sin(-2*Math.PI/len);
  for(let i=0;i<n;i+=len){
   let a=1,b=0;
   for(let j=i;j<i+len/2;j++){
    const k=j+len/2,x=re[k]*a-im[k]*b,y=re[k]*b+im[k]*a;
    re[k]=re[j]-x;im[k]=im[j]-y;re[j]+=x;im[j]+=y;
    const c=a*co-b*si;b=b*co+a*si;a=c;
   }
  }
 }
};
// Compare the first sustained note with a Hann window starting at 250 ms.
const n=32768;
for(const take of renders){
 const z=Buffer.from(take.samples,'base64');
 const start=12000;
 const x=Float64Array.from({length:n},(_,i)=>z.readInt16LE(2*(start+i))/32768*(.5-.5*Math.cos(2*Math.PI*i/n)));
 const power=x.reduce((s,v)=>s+v*v,0);
 const y=new Float64Array(n);
 fft(x,y);
 const bands=new Float64Array(80);
 let high=0,total=0;
 for(let k=0;k<=n/2;k++){
  const hz=k*SR/n,energy=(x[k]**2+y[k]**2)*(k===0||k===n/2?1:2);
  if(hz<10000)bands[Math.floor(hz/125)]+=energy;
  if(hz>=2000)high+=energy;
  total+=energy;
 }
 assert(Math.abs(total/(n*power)-1)<1e-8);
 Object.assign(take,{high:+(100*high/total).toFixed(1),bands:Array.from(bands,v=>+(10*Math.log10(Math.max(1e-8,v/total))).toFixed(2))});
}

// The complete factory bank, two bars of Voice per example. Track offsets
// let the browser seek in the single WAV without loading a second synthesizer.
const clips=[];
let total=0;
for(const example of examples){
 const p=listeningPatch(example.number-1),clip=printLoop(p,backing(p.scene));
 const gain=10**((-22-loudness(clip))/20);
 const matched=clip.map(v=>v*gain);
 assert(peak(matched)<.96&&Math.abs(loudness(matched)+22)<.21,example.name);
 example.at=total/SR;
 total+=matched.length;clips.push(matched);
}
const sampler=new Float32Array(total);
clips.forEach((v,i)=>sampler.set(v,Math.round(examples[i].at*SR)));
const bankWav=wav(sampler);
const page=readFileSync(path('page.html'),'utf8').replace('__DATA__',()=>JSON.stringify({sampleRate:SR,patches,renders,examples}));
const audio=wav(all);
function save(name,bytes){
 const dest=path(name);
 if(process.argv.includes('--check'))assert(readFileSync(dest).equals(Buffer.from(bytes)),name+' is stale');
 else writeFileSync(dest,bytes);
}
save('../../forge-modulation.html',page);
save('../../media/forge-modulation.wav',audio);
save('../../../../rack/prototypes/voices/media/forge-modulation.wav',audio);
save('../../media/forge-cross-modulation.wav',bankWav);
save('../../../../rack/prototypes/voices/media/forge-cross-modulation.wav',bankWav);
console.log('All 36 presets ·',sampler.length/SR,'seconds');
console.log('Forge modulation ·',renders.length,'takes ·',all.length/SR,'seconds in the reel');
