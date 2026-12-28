// Run the two self-contained pages' actual renderers. No npm dependencies.
import { readFileSync, writeFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
const local = file => new URL('../'+file,import.meta.url);
function engine(file){
  const script=readFileSync(local(file),'utf8').split('<script id="synth">')[1].split('</script>')[0];
  const extra=file==='plus.html'?',tables,pitchedShapes,basicShapes,oscillator,noiseColors,noiseSource,fs,brownBand,brownShape,scanPosition,scanSample,renderMix':'';
  return Function(script+';return {patchAt,render,matrix,spread,wav,rate'+extra+'}')();
}
const old=engine('index.html'), plus=engine('plus.html');
const {patchAt,render,matrix,spread,wav,rate}=plus;
const peak=x=>x.reduce((max,v)=>Math.max(max,Math.abs(v)),0);
function take(core,p,file){
  if(core.renderMix){
    const r=core.renderMix(p,{external:file});
    return {...r,bytes:core.wav(r.audio,r.side)};
  }
  const r=core.render(p,file),wide=core.spread(r.send,p.stereo[1]);
  return {bytes:core.wav(r.audio,core.matrix(r.audio,wide,p.stereo[0]).side)};
}
// Whole-beat DFT of the exported PCM with 1 Hz bin spacing, including DC.
function power(x,hz,sampleRate=rate){
  const c=2*Math.cos(2*Math.PI*hz/sampleRate);
  let u=0,v=0;
  for(let i=0;i<x.length;i++){const y=x[i]+c*u-v;v=u;u=y}
  return Math.max(0,u*u+v*v-c*u*v);
}
function low(x){
  let energy=power(x,0);
  for(let f=1;f<=240;f++)energy+=2*power(x,f);
  return energy;
}
const file=Float32Array.from({length:rate/4},(_,j)=>Math.sin(2*Math.PI*257*j/rate));
const demo=[];
for(let i=0;i<4;i++){
  const p=patchAt(i),classic=take(plus,p);
  assert.deepEqual(classic.bytes,take(old,old.patchAt(i)).bytes);
  p.send[1]=true;p.b[4]=64;
  assert.deepEqual(take(plus,p,file).bytes,take(old,{...old.patchAt(i),send:p.send,b:p.b},file).bytes);
  const q=patchAt(i+4),edit=take(plus,q);
  assert.notDeepEqual(edit.audio,classic.audio);
  assert(peak(edit.left)<.981&&peak(edit.right)<.981&&peak(edit.side)>.01);
  assert(edit.audio.at(-1)===0);
  demo.push(classic,edit);
}
console.log('All four Classic WAVs and external B Fold variants match index.html byte for byte.');
// Each single-cycle table is DC-free, wraps continuously and actually feeds
// both layers. Include a negative phase as the unison heads can start there.
const shapes=Object.values(plus.tables);
for(const [index,cycle] of shapes.entries()){
  assert.equal(cycle[0],cycle.at(-1));
  assert(Math.abs(cycle.slice(0,-1).reduce((a,b)=>a+b)/(cycle.length-1))<1e-6);
  assert.equal(peak(cycle),1);
  const shape=plus.basicShapes.length+index;
  for(const phase of [-.03,-1e-18,0,.1,.572,.99]){
    const sample=t=>plus.oscillator(shape,t,1/2048);
    assert(Math.abs(sample(phase)-sample(phase+1))<1e-9);
  }
}
for(const layer of [0,1]){
  const p=patchAt(0),sources=[];
  p.solo=layer;p.bypass=true;
  for(let i=0;i<shapes.length;i++){
    Object.assign(p.channels[layer],{shape:plus.basicShapes.length+i,count:3,cents:31});
    const clip=render(p);
    assert(peak(clip.audio)>.01&&peak(clip.unison)>.001);
    for(const previous of sources)assert.notDeepEqual(clip.audio,previous);
    sources.push(clip.audio);
  }
}
// Tabasseur Brown Noise is a pitched source. Pin reference sample values,
// table RMS, harmonic rolloff, frame interpolation and oscillator phase wrap.
const brown=plus.brownBand(0);
assert.equal(brown.length,65);
for(const frame of brown){
  assert.equal(frame.length,2049);
  assert.equal(frame[0],frame[2048]);
  const x=frame.subarray(0,2048);
  assert(Math.abs(Math.sqrt(x.reduce((s,v)=>s+v*v,0)/2048)-.25)<1e-6);
  assert(Math.abs(power(x,2,2048)/power(x,1,2048)-.25)<1e-6);
}
for(const [f,k,v] of [[0,0,-.151485369],[33,59,.039235801],[64,123,-.179162994]])
  assert(Math.abs(brown[f][k]-v)<1e-6);
// Optional full comparison with Eurozic's own generator, using its reference FFT.
const referenceArg=process.argv.indexOf('--eurozic');
if(referenceArg!==-1){
  const {execFileSync}=await import('node:child_process');
  const {mkdtempSync,rmSync}=await import('node:fs');
  const {tmpdir}=await import('node:os');
  const {join,resolve}=await import('node:path');
  const src=resolve(process.argv[referenceArg+1],'src'),dir=mkdtempSync(join(tmpdir(),'bambam-'));
  try{
    const bin=join(dir,'brown-reference');
    const units=['tabasseur_wavetable','tabasseur_fft_ref','vital_absent'].map(file=>join(src,'tabasseur',file+'.cpp'));
    execFileSync('c++',['-std=c++20','-O2','-I'+src,...units,'-x','c++','-','-o',bin],{
      input:`#include "tabasseur/tabasseur_wavetable.hpp"
#include <cstdio>
int main(){
  using namespace tabasseur;
  Wavetable::wantVitalSpectral=false;
  for(int i=0;i<builtinCount();++i) if(std::string(builtinName(i))=="Brown Noise"){
    const auto table=buildBuiltin(i);
    const auto &samples=table->levels[0];
    return std::fwrite(samples.data(),sizeof(float),samples.size(),stdout)==samples.size()?0:1;
  }
  return 1;
}`
    });
    const raw=execFileSync(bin);
    assert.equal(raw.length,brown.length*2048*4);
    let maxError=0,pos=0;
    for(const frame of brown)for(let k=0;k<2048;k++)
      maxError=Math.max(maxError,Math.abs(frame[k]-raw.readFloatLE(4*pos++)));
    assert(maxError<1e-6);
    console.log('Eurozic Brown Noise',pos,'samples, maximum absolute difference',maxError);
  }finally{rmSync(dir,{recursive:true,force:true})}
}
const read=(t,pos)=>plus.oscillator(plus.brownShape,t,49/plus.fs,pos);
assert.equal(read(0,1),brown[64][0]);
assert.equal(read(-.25,4.5/64),.5*(brown[4][1536]+brown[5][1536]));
assert.equal(read(.75,4.5/64),read(-.25,4.5/64));
const sweep={mode:'sweep',start:.75,end:.25,time:100};
assert.deepEqual([-.01,0,.05,.1,.2].map(t=>plus.scanPosition(sweep,t)),[.75,.75,.5,.25,.25]);
assert.deepEqual([0,.025,.05,.1,.2].map(t=>plus.scanPosition({...sweep,mode:'return'},t)),[.75,.5,.25,.75,.75]);
assert.equal(plus.scanPosition({...sweep,mode:'hold'},.05),.75);
for(const i of [0,1]){
  const p=patchAt(0),q=p.channels[i];
  p.solo=i;p.bypass=true;
  const t=.2375,dt=49/plus.fs;
  assert.equal(plus.scanSample(q,t,dt,0),plus.oscillator(q.shape,t,dt));
  assert(Math.abs(plus.scanSample(q,t,dt,1)-plus.oscillator(q.scan.target,t,dt))<1e-7);
  q.shape=plus.brownShape;
  const frozen=render(p);
  q.scan={...sweep};
  const moving=render(p);
  assert.notDeepEqual(frozen.audio,moving.audio);
  assert.deepEqual(render(p).audio,moving.audio);
  q.scan.end=q.scan.start;
  const stationary=render(p);
  q.scan.mode='hold';
  assert.deepEqual(render(p).audio,stationary.audio);
  q.scan={...sweep};
  q.count=9;q.pan=100;q.cents=50;
  assert(peak(render(p).unison)>.001);
}
// With B alone, shifting Gap by an exact sample count should translate
// the whole scan and leave the waveform intact up to floating point error.
const timed=patchAt(12);
timed.solo=1;timed.bypass=true;timed.b[3]=142;
timed.b[1]=0;
const immediate=render(timed);
timed.b[1]=40;
const delayed=render(timed),offset=Math.round(delayed.delay*rate);
assert.equal(peak(delayed.audio.subarray(0,offset)),0);
for(let k=0;k<rate*.14;k++)assert(Math.abs(delayed.audio[offset+k]-immediate.audio[k])<1e-6);
console.log('Pitched Brown Noise, both scan directions, Return, Hold, morph, unison and Gap passed.');
// Compare mean spectral power in 64 bins per octave at 250–500 and
// 4000–8000 Hz, before the VCA, distortion or resampling.
function meanPower(signal,start){
  let total=0;
  for(let i=0;i<64;i++)total+=power(signal,start+Math.round(i*start/64),plus.fs);
  return total/64;
}
const texture=patchAt(0);
texture.solo=2;texture.c[1]=0;
const strike=render(texture).audio;
for(const color of [1,2,3]){
  const x=Float32Array.from({length:plus.fs},plus.noiseSource(color,520));
  const slope=10*Math.log10(meanPower(x,4000)/meanPower(x,250))/4;
  console.log(plus.noiseColors[color],'noise dB/octave',slope.toFixed(2));
  assert(Math.abs(slope+3*(color-1))<.5);
  texture.channels[2].color=color;
  texture.c[1]=0;
  assert.deepEqual(render(texture).audio,strike);
  texture.c[1]=100;
  const burst=render(texture);
  assert(peak(burst.audio)>.01);
  assert.deepEqual(render(texture).audio,burst.audio);
  assert.equal(peak(burst.unison),0);
}
function checkStereo(r,width){
  const {audio,wide}=r;
  const mono=matrix(audio,wide,0), stereo=matrix(audio,wide,width);
  assert(audio.every((v,i)=>mono.left[i]===v && mono.right[i]===v));
  const pcm=new DataView(wav(audio,stereo.side).buffer);
  const m=new Float32Array(audio.length),s=new Float32Array(audio.length);
  for(let i=0;i<audio.length;i++){
    const l=pcm.getInt16(44+4*i,true),r=pcm.getInt16(46+4*i,true);
    m[i]=(l+r)*.5;s[i]=(l-r)*.5;
    assert(m[i]===Math.round(32767*audio[i]));
    assert(s[i]===Math.round(32767*stereo.side[i]));
  }
  const leak=10*Math.log10(low(s)/low(m));
  assert(leak < -90,'Excess 0–240 Hz PCM Side/Mid '+leak);
  return leak;
}
const leaks=[],waves=[],motion=[],sides=[];
for(let i=0;i<16;i++){
  const q=patchAt(4+i),r=i<4?demo[i*2+1]:take(plus,q);
  for(const ch of q.channels.slice(0,2))assert.notEqual(ch.shape,ch.scan.target);
  assert(peak(r.left)<.981&&peak(r.right)<.981&&peak(r.side)>.01);
  if(i>=12){
    const dry=take(plus,{...q,muteSide:true});
    assert.equal(dry.localSide,null);
    for(const k of ['audio','send','unison','motion'])assert.deepEqual(r[k],dry[k]);
    assert.notDeepEqual(r.side,dry.side);
    sides.push(dry,r);
  }else if(i>=8){
    const fixed=patchAt(4+i);
    for(const channel of fixed.channels)channel.scan.mode='hold';
    const still=take(plus,fixed);
    assert.notDeepEqual(still.audio,r.audio);
    motion.push(still,r);
  }else if(i>=4)waves.push(r);
  const values=[checkStereo(r,q.stereo[0])];
  for(const cents of [0,20])values.push(checkStereo({...r,wide:spread(r.send,cents,r.unison,r.localSide)},100));
  leaks.push(...values);
  console.log(q.name,'Side/Mid, 0–240 Hz, preset / full width at 0 and ±20 ct (dB)',...values.map(v=>v.toFixed(2)));
}
for(const i of [0,1,2]){
  const p=patchAt(0),q=p.channels[i];
  p.solo=i;
  p.send.fill(false);
  const dry=render(p);
  assert(peak(dry.audio)>.01);assert.equal(peak(dry.send),0);
  q.direct=false;
  assert.equal(peak(render(p).audio),0);
  p.send[i]=true;
  const folded=render(p).audio;
  assert(peak(folded)>.01);
  p.bypass=true;assert.equal(peak(render(p).audio),0);
  p.bypass=false;q.levels[1]=0;assert.equal(peak(render(p).audio),0);
  q.grind=true;
  const ground=render(p).audio;
  assert(peak(ground)>.01);assert.notDeepEqual(folded,ground);
  p.muteGrind=true;assert.equal(peak(render(p).audio),0);
  p.muteGrind=false;q.levels[2]=0;assert.equal(peak(render(p).audio),0);
  q.levels=[100,100,100];
  const both=render(p).audio;
  assert.notDeepEqual(both,folded);assert.notDeepEqual(both,ground);
  p.send[i]=q.grind=false;q.direct=true;
  assert.deepEqual(render(p).audio,dry.audio);
  q.drive=75;
  const colors=[];
  for(const clip of [0,1,2,3]){
    q.clip=clip;
    const result=render(p).audio;
    assert.notDeepEqual(result,dry.audio);
    for(const prev of colors)assert.notDeepEqual(result,prev);
    colors.push(result);
  }
  q.drive=0;q.shape=2;q.fold=24;
  const single=render(p);
  assert.notDeepEqual(single.audio,dry.audio);
  q.count=9;q.stack=0;
  assert.deepEqual(render(p).audio,single.audio);
  q.stack=100;q.cents=50;q.pan=100;
  const stack=render(p);
  assert.notDeepEqual(stack.audio,single.audio);
  assert(peak(spread(stack.send,0,stack.unison))>.0005);
  q.pan=0;
  const narrow=render(p);
  assert.deepEqual(narrow.audio,stack.audio);assert.equal(peak(narrow.unison),0);
  q.cents=0;assert.notDeepEqual(render(p).audio,narrow.audio);
  q.levels[0]=0;assert.equal(peak(render(p).audio),0);
}
console.log('A/B/C solo, independent routes, bypasses, saturation, stacks, detune and pan passed.');
// Single voices with both effects silent isolate the new paths. Moving
// Widen must scale even a heavily driven copy without reshaping it.
const together=patchAt(16);
together.bypass=together.muteGrind=true;
together.c[4]=12;
for(const q of together.channels)Object.assign(q,{widen:100,sideDrive:90});
const solos=together.channels.map((_,i)=>{
  const p=patchAt(16);
  p.bypass=p.muteGrind=true;p.c[4]=12;p.solo=i;
  const q=p.channels[i];
  assert.equal(q.count,1);
  Object.assign(q,{widen:100,sideDrive:90});
  const full=take(plus,p);
  assert(peak(full.side)>.0005&&peak(full.send)===0&&peak(full.unison)===0);
  p.stereo[1]=20;
  assert.deepEqual(take(plus,p).side,full.side);
  q.widen=25;
  const quarter=take(plus,p);
  // Float32 rounding at the very end of C's filter decay can be subnormal.
  assert(quarter.wide.every((x,j)=>Math.abs(x-full.wide[j]*.25)<1e-12));
  q.sideDrive=0;
  const clean=take(plus,p);
  assert.notDeepEqual(quarter.wide,clean.wide);
  assert.deepEqual(clean.audio,full.audio);
  q.widen=0;
  assert.equal(peak(take(plus,p).side),0);
  q.widen=100;q.direct=false;
  assert.equal(peak(take(plus,p).side),0);
  q.direct=true;q.levels[0]=0;
  assert.equal(peak(take(plus,p).side),0);
  return full;
});
const combined=take(plus,together);
assert(combined.wide.every((v,i)=>Math.abs(v-solos.reduce((s,r)=>s+r.wide[i],0))<1e-6));
const short=patchAt(19);
short.solo=2;short.c=[1400,100,0,8,90];short.bypass=true;
assert(peak(take(plus,short).side)>.001);
console.log('Independent layer Side, post-drive Widen, quiet C and 8 ms noise passed.');
// Compare the direct B fundamental against the stock sine. Analyze six
// cycles after the attack with a Hann window, at the Frenchcore tuning.
const bass=patchAt(0);
bass.solo=1;bass.bypass=true;
function fundamental(p){
  const {audio,delay}=render(p);
  const hz=p.b[0],offset=Math.round((delay+.01)*rate),n=Math.round(6*rate/hz);
  let re=0,im=0;
  for(let i=0;i<n;i++){
    const phase=2*Math.PI*hz*i/rate;
    const sample=audio[offset+i]*(.5-.5*Math.cos(2*Math.PI*i/n));
    re+=sample*Math.cos(phase);im+=sample*Math.sin(phase);
  }
  return 4*Math.hypot(re,im)/n;
}
const baseline=fundamental(bass),deltas=[];
for(let shape=0;shape<plus.pitchedShapes.length;shape++)for(const count of [1,3,9])for(const drive of [0,70,100]){
  Object.assign(bass.channels[1],{shape,count,cents:50,drive});
  deltas.push(20*Math.log10(fundamental(bass)/baseline));
}
assert(peak(deltas)<.2);
console.log('Clean sub, 49 Hz direct B, settings / min dB / max dB',deltas.length,Math.min(...deltas).toFixed(3),Math.max(...deltas).toFixed(3));
bass.channels[1].anchor=false;
assert(Math.abs(20*Math.log10(fundamental(bass)/baseline))>.2);
for(const bpm of [100,260]){
  const p=patchAt(5);
  p.bpm=bpm;p.stereo=[100,20];p.send.fill(true);
  for(const q of p.channels)Object.assign(q,{count:9,pan:100,cents:50,stack:100,drive:85,grind:true,fold:50,widen:100,sideDrive:100});
  const all=take(plus,p);
  assert(peak(all.left)<.981&&peak(all.right)<.981);
  leaks.push(checkStereo(all,100));
}
console.log('PCM mono recovery exact. Worst 0–240 Hz Side/Mid across all expanded banks and stress checks',Math.max(...leaks).toFixed(2),'dB');
function writeDemo(file,hits){
  const mid=new Float32Array(hits.reduce((n,r)=>n+4*r.audio.length,0)),side=new Float32Array(mid.length);
  let pos=0;
  for(const hit of hits)for(let k=0;k<4;k++){
    mid.set(hit.audio,pos);side.set(hit.side,pos);pos+=hit.audio.length;
  }
  writeFileSync(local('audio/'+file),wav(mid,side));
}
if(process.argv.includes('--write')){
  writeDemo('plus-comparison.wav',demo);
  const colors=[1,2].map(color=>{
    const p=patchAt(8);p.channels[2].color=color;
    return take(plus,p);
  });
  writeDemo('waves-comparison.wav',[...colors,...waves]);
  writeDemo('motion-comparison.wav',motion);
  writeDemo('side-comparison.wav',[demo[0],...sides]);
  writeFileSync(local('audio/reanimated.wav'),sides[1].bytes);
}
