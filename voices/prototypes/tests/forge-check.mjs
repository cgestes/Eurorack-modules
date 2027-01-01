import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
const file=f=>new URL(f,import.meta.url);
const html=readFileSync(file('../forge.html'),'utf8');
const core=html.split('<script id="core">')[1].split('</script>')[0];
const recipesText='const recipes=['+html.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {patch,scenes,control,backing,engine,SR,printLoop,wav,recipes,applyRecipe,listeningPatch,sourceCount,routeTo,makeRoutes,connected}=Function(core+recipesText+';return {patch,scenes,control,backing,engine,SR,printLoop,wav,recipes,applyRecipe,listeningPatch,sourceCount,routeTo,makeRoutes,connected}')();
const {oscillatorWave,pmSource,cvDestinations,SHAPE_B,PM_WAVE,BANK_A,BANK_B,bankWave,waveNames,bankReader}=Function(core+';return {oscillatorWave,pmSource,cvDestinations,SHAPE_B,PM_WAVE,BANK_A,BANK_B,bankWave,waveNames,bankReader}')();
const chimere=readFileSync(file('../chimere.html'),'utf8');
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
// Check each landmark away from the corrected edges and the joins across the sweep.
const wave=(p,x)=>oscillatorWave(p,1/1024,Math.sin(2*Math.PI*p),x,1);
for(const [x,expected] of [[0,Math.SQRT1_2],[.25,.5],[.5,.75],[.75,1]]){
 assert(Math.abs(wave(.125,x)-expected)<1e-10);
}
assert(Math.abs(wave(.25,1)+1/7)<1e-10);
for(const x of [0,.125,.25,.375,.5,.625,.75,.875,1]){
 const cycle=Array.from({length:1024},(_,j)=>wave(j/1024,x));
 assert(peak(cycle)<=1 && Math.abs(cycle.reduce((sum,v)=>sum+v,0))<1e-9);
 if(x===1){
  // Sample between the smoothed edges to measure the duty cycle.
  const high=Array.from({length:128},(_,i)=>wave((i+.5)/128,x)>0);
  assert.equal(high.filter(Boolean).length,16);
 }
}
for(const x of [.25,.5,.75])for(let i=0;i<1024;i++){
 assert(Math.abs(wave(i/1024,x-1e-8)-wave(i/1024,x+1e-8))<.0001);
}
assert.equal(pmSource(-.5,1,.5),.25);
// Bank interpolation must wrap in phase, stay continuous when scanning and
// drop the top octave of harmonics before it reaches Nyquist.
assert.equal(waveNames.length,15);
assert.deepEqual(waveNames.slice(11),['Tanh Body','Flange Chain Damped','Riddim Growl II','Saw Teeth']);
for(let id=2;id<waveNames.length;id++){
 const sample=(x,p,d=.001)=>bankWave(id,p,d,0,x);
 for(const d of [.001,.013,.0225,.03,.044,.061,.17,.42]){
  for(const x of [0,.17,.5,.75,1]){
   const cycle=Array.from({length:1024},(_,j)=>sample(x,j/1024,d));
   assert(peak(cycle)<1.5);
   // A narrow band may have no fundamental at the highest pitches.
   if(id<5 || (d===.001 && waveNames[id]!=='Talk Formants'))assert(rms(cycle)>.01);
   assert(Math.abs(cycle.reduce((sum,v)=>sum+v,0))<.0001);
   assert(Math.abs(sample(x,0,d)-sample(x,1-1e-10,d))<1e-6);
  }
 }
 const active=Array.from({length:33},(_,j)=>rms(Array.from({length:512},(_,k)=>sample(j/32,k/512))));
 assert(active.filter(v=>v>.01).length>=28);
 for(let j=0;j<32;j++){
  const avg=(sample(j/32,.321)+sample((j+1)/32,.321))/2;
  assert(Math.abs(avg-sample((j+.5)/32,.321))<1e-9);
 }
}
const reader=bankReader(1);
for(const id of [3,0,2,4,1]){
 const before=reader.wave(.1,.001,.67,0,.58),after=bankWave(id,.1,.001,.58,.67);
 reader.update(id);
 assert(Math.abs(reader.wave(.1,.001,.67,0,.58)-(.84*before+.16*after))<1e-9);
}
for(let n=0;n<100;n++)reader.update(2);
assert.equal(reader.wave(.1,.001,.67,0,.58),bankWave(2,.1,.001,.58,.67));
console.log('Thirteen wavetable banks · phase wrap · interpolated frames · rapid switches');
const {phaseBend,phaseDistortion,PD_A,PD_B}=Function(core+';return {phaseBend,phaseDistortion,PD_A,PD_B}')();
// Phase distortion is monotone, fixes the cycle boundaries, and preserves
// the centre of a sine. Compare both polarities with the same clean cycle.
for(const d of [.001,.03,.17,.42]){
 const clean=bankReader(1),cycle=pd=>Array.from({length:1024},(_,j)=>clean.wave(j/1024,d,0,pd));
 for(const amount of [-100,-1,0,1,100]){
  const bend=phaseBend(amount,d);
  assert(d/(1-Math.abs(bend))<=.45);
  let previous=-1;
  for(let n=0;n<=1024;n++){
   const p=n/1024,q=phaseDistortion(p,bend);
   assert(q>previous&&q>=0&&q<=1);
   if(!amount||!(n%512))assert.equal(q,p);
   previous=q;
  }
  assert(Math.abs(cycle(amount).reduce((a,b)=>a+b,0))<1e-9);
 }
 assert(cycle(100)[256]<cycle(0)[256]);
 assert(cycle(-100)[128]>cycle(0)[128]);
}
const bite=from(19);
assert.deepEqual([PD_A,PD_B].map(id=>routeTo(bite,id).src),[4,8]);
assert.equal(bite.motion.lfo[0].shape,1);
const sweep=capture(bite);
bite.motion.routes=makeRoutes();
assert(!equal(capture(bite)[0],sweep[0]));
for(const id of [PD_A,PD_B]){
 const solo=from(13);solo.motion.routes=makeRoutes();solo.knobs[3]=0;solo.knobs[6]=2;
 solo.knobs[38]=id===PD_A?100:0;solo.knobs[4]=100-solo.knobs[38];
 for(let bank=0;bank<waveNames.length;bank++){
  solo.knobs[id===PD_A?BANK_A:BANK_B]=bank;
  solo.knobs[id]=0;
  const dry=capture(solo);
  for(const amount of [-100,100]){
   solo.knobs[id]=amount;
   const wet=capture(solo);
   assert(!equal(dry[0],wet[0])&&equal(dry[5],wet[5]));
  }
 }
}
console.log('Phase distortion · both directions · independent in all fifteen banks · CV · clean Sub');
const ghost=from(13);
assert.equal(ghost.knobs[BANK_B],1);
ghost.motion.routes=makeRoutes();
assert.equal(ghost.knobs[4]+ghost.knobs[27],0);
assert.equal(ghost.knobs[BANK_A],1);
const ghostOsc=(b,mix,index=26)=>{
 ghost.knobs[SHAPE_B]=b;ghost.knobs[PM_WAVE]=mix;ghost.knobs[3]=index;
 return capture(ghost)[0];
};
const sineB=ghostOsc(0,0);
ghost.knobs[PD_B]=-91;
assert(equal(sineB,ghostOsc(0,0)));
assert(!equal(sineB,ghostOsc(0,100)));
ghost.knobs[PD_B]=0;
assert(equal(sineB,ghostOsc(100,0)));
assert(equal(sineB,ghostOsc(0,100)));
assert(!equal(sineB,ghostOsc(100,100)));
assert(equal(ghostOsc(100,0,0),ghostOsc(100,100,0)));
ghost.knobs[38]=0;ghost.knobs[4]=100;
const soloB=ghostOsc(75,0);
ghost.knobs[0]=100;
assert(equal(soloB,ghostOsc(75,100)));
assert(!equal(soloB,ghostOsc(25,100)));
ghost.knobs[4]=0;ghost.knobs[27]=100;
assert(!equal(ghostOsc(25,0),ghostOsc(75,0)));
const dryProduct=ghostOsc(0,0,0);
for(const id of [PD_A,PD_B]){
 ghost.knobs[id]=88;
 assert(!equal(dryProduct,ghostOsc(0,0,0)));
 ghost.knobs[id]=0;
}
console.log('Full wave landmarks and continuity · independent shapes · pre-fader PM blend · ring input');
const start=from(5),stem=capture(start);
for(let index=0;index<6;index++){
 const p=from(5);p.muted[index]=true;
 const y=capture(p);
 for(let j=0;j<index;j++)assert(equal(y[j],stem[j]),'upstream changed');
 assert(!equal(y[index],stem[index]),'missing bypass '+index);
 if(index<5)assert(equal(y[5],stem[5]),'sub changed');
}
const single=from(5);single.muted[0]=true;
const noB=from(5);noB.knobs[3]=0;noB.knobs[4]=0;routeTo(noB,3).src=0;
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
for(let i=0;i<22;i++){
 const p=structuredClone(probe);
 p.knobs[i]=control[i][2];
 const y=capture(p);
 assert(y.some((v,j)=>!equal(v,ref[j])),'ineffective knob '+i);
}
console.log('22 controls · six bypasses · unchanged sub over 1,200 live blocks');
// Provide each optional control with a signal. In particular Phase needs a second gate.
const extra=from(7);extra.external=3;extra.wiring.ab=2;extra.knobs[27]=57;extra.knobs[24]=68;
const before=capture(extra,44000);
for(let i=22;i<control.length;i++){
 const p=structuredClone(extra),[,lo,hi]=control[i];
 p.knobs[i]=p.knobs[i]===hi?lo:hi;
 const after=capture(p,44000);
 assert(!equal(after[4],before[4]),'ineffective control '+control[i][0]);
 assert(equal(after[5],before[5]),'sub changed '+control[i][0]);
}
// In ADD mode the A, B and product channels sum independently. C has no direct path.
const mixer=from(11);
// The scope must contain the last 1,024 samples of the actual upper and sub taps,
// including when the renderer stops partway through the circular buffer.
const monitor=engine(mixer,bank),output=new Float32Array(3850);
const history=Array.from({length:6},()=>output.slice());
monitor.step(output,history);
const frame=monitor.info();
for(let ch=0;ch<2;ch++)for(let n=0;n<1024;n++)
 assert.equal(frame.outputs[ch*1024+((frame.total+n)&1023)],history[4+ch][frame.total-1024+n]);
const osc=(a,b,product,depth=mixer.knobs[26])=>{
 const p=structuredClone(mixer);
 p.knobs[38]=a;p.knobs[4]=b;p.knobs[27]=product;p.knobs[26]=depth;
 return capture(p)[0];
};
const isolated=[osc(80,0,0),osc(0,48,0),osc(0,0,16)];
assert.equal(peak(osc(0,0,0,100)),0);
assert(isolated.every(x=>peak(x)>.01));
assert(!equal(isolated[0],osc(80,0,0,0))); // C → B → A still works with B down
assert(!equal(isolated[1],osc(0,48,0,0)));
assert(!equal(isolated[2],osc(0,0,16,0)));
assert(osc(80,48,16).every((v,i)=>Math.abs(v-isolated[0][i]-isolated[1][i]-isolated[2][i])<1e-6));
const returns=(first,second)=>{
 const p=structuredClone(mixer);
 p.knobs[15]=100;p.knobs[40]=first;p.knobs[34]=second;
 return capture(p)[2];
};
const first=returns(100,0),second=returns(0,100);
assert(peak(first)>.01&&peak(second)>.01&&!equal(first,second));
assert.equal(peak(returns(0,0)),0);
assert(returns(100,100).every((v,i)=>Math.abs(v-first[i]-second[i])<1e-6));
// The rack fader only changes the direct kick, even if EXT IN and Strike both use it.
mixer.external=1;
const kickDown={...mixer,kickLevel:0};
const withKick=capture(mixer);
assert(capture(kickDown).every((tap,i)=>equal(tap,withKick[i])));
assert(!equal(printLoop(mixer,bank),printLoop(kickDown,bank)));
assert(equal(printLoop({...mixer,monitor:1},bank),printLoop({...kickDown,monitor:1},bank)));
console.log('Independent A, B, product, R1, R2 and direct kick · modulation-only C');
const repeatScore={...scenes[0],kick:[0],bpm:150,notes:[[0,2,0],[4,2,0]]};
const repeatBank=backing(0,repeatScore);
const stemsFor=(p,b,input)=>{
 const stems=Array.from({length:6},()=>new Float32Array(b.n));
 engine(p,b).step(new Float32Array(b.n),stems,input);
 return stems;
};
const reset=from(0);reset.knobs[29]=1;
const sameAttack=x=>equal(x.slice(96,6100),x.slice(19200+96,19200+6100));
assert(sameAttack(stemsFor(reset,repeatBank)[0]));
reset.knobs[29]=0;assert(!sameAttack(stemsFor(reset,repeatBank)[0]));
const r=from(9);r.motion.routes=makeRoutes();r.knobs[10]=r.knobs[22]=0;r.knobs[15]=100;
const chokeBank=backing(0,{...repeatScore,chokes:[5]});
for(const blend of [0,50,100]){
 r.knobs[34]=blend;r.knobs[40]=100-blend;
 const tail=stemsFor(r,chokeBank);
 const silenced=stemsFor({...r,choke:3},chokeBank);
 assert(peak(tail[2].subarray(24100))>1e-4);
 assert.equal(peak(silenced[2].subarray(24100)),0);
 assert(equal(tail[1],silenced[1])&&equal(tail[5],silenced[5]));
}
const dryInput=from(0);dryInput.knobs[10]=dryInput.knobs[11]=0;dryInput.drums=0;
const fileData=Float32Array.from({length:2400},(_,i)=>.3*Math.sin(2*Math.PI*i/160));
const inputBank=backing(0,repeatScore,fileData);
const silence=stemsFor(dryInput,inputBank);
assert.equal(peak(silence[4]),0);
for(let external=1;external<=5;external++){
 const withInput=stemsFor({...dryInput,external},inputBank,inputBank.short);
 assert(peak(withInput[4])>1e-3);
 assert(equal(withInput[5],silence[5]));
}
const sustained=from(0);sustained.knobs[10]=0;sustained.knobs[22]=80;sustained.hold=true;
const burst=structuredClone(sustained);burst.knobs[24]=0;
assert(rms(stemsFor(sustained,bank)[1].subarray(24000))>.01);
assert(rms(stemsFor(burst,bank)[1].subarray(24000))<1e-10);
console.log(control.length+' controls · both feedback tails · phase reset · noise contour · five external inputs');
const scan=process.argv.includes('--meter');
const demos=new Map(),extended=new Map();
assert.equal(all.length,17);
assert.equal(all.filter(b=>b.score.once).length,1);
for(const {score:s} of all){
 assert(s.key>=24&&s.key<=36&&s.bpm>=80&&s.bpm<=320);
 assert(s.kick.every(k=>Number.isInteger(k)&&k>=0&&k<32));
 let end=0;
 for(const [start,len] of s.notes){
  assert(Number.isInteger(start)&&start>=end&&len>0&&start+len<=32,s.name);
  end=start+len;
 }
}
assert.equal(recipes.length,228);
assert.equal(new Set(recipes.map(r=>r[0])).size,228);
const slugs=recipes.map(r=>r[5].slug).filter(Boolean);
assert.equal(new Set(slugs).size,slugs.length,'Listening links must be unique');
// Underpass uses opposite depths from the same LFO for pitch and Wet.
{
 const p=from(28);
 assert.equal(routeTo(p,2).src,8);
 assert.equal(routeTo(p,45).src,9);
 assert.equal(routeTo(p,15).src,8);
 assert.equal(routeTo(p,15).depth,-9);
 assert.equal(sourceCount,10);
 assert.throws(()=>makeRoutes(Array(9).fill([2,8,1])),/eight/);
 // Eight independent amounts can share a source and sum on a destination.
 const q=patch();q.knobs[0]=50;
 q.motion.routes=makeRoutes(Array.from({length:8},(_,j)=>[0,8,j===7?-5:5]));
 Object.assign(q.motion.lfo[0],{shape:4,beats:8});
 const e=engine(q,bank);e.step(new Float32Array(4800));
 assert(Math.abs(e.info().k[0]-80)<.001);
 q.motion.lfo[0].phase=180;
 e.step(new Float32Array(4800));
 assert(Math.abs(e.info().k[0]-20)<.001);
 q.motion.routes=makeRoutes([[0,8,20],[0,9,20],['chord',9,20]]);
 Object.assign(q.motion.lfo[1],{shape:4,beats:8});
 e.step(new Float32Array(4800));
 assert(Math.abs(e.info().k[0]-50)<.001);
 assert.equal(e.info().chord,2);
}
const factory=recipes.map((_,i)=>from(i));
// The companion must describe the exact visible waveforms and slot order.
const book=JSON.parse(readFileSync(file('../patch-book.html'),'utf8').split('<script id="data" type="application/json">')[1].split('</script>')[0]).F;
assert.equal(book.recipes.length,factory.length);
for(const [i,p] of factory.entries()){
 const {settings,readout,name}=book.recipes[i];
 assert.equal(name,recipes[i][0]);
 assert.equal(settings[31],p.knobs[31],name+' body');
 assert.equal(settings[48],p.trim,name+' trim');
 for(const [key,value] of Object.entries(book.recipes[i].panel))
  assert.equal(value.setting,value.switch?p.wiring[key]:p.knobs[key],name+' panel '+key);
 for(const [j,env] of p.motion.env.entries())
  for(const [key,value] of Object.entries(env))assert.equal(settings['env'+(j+1)+'.'+key],value,name);
 assert(!('gesture' in settings));
 for(const [key,value] of Object.entries(p.operators))assert.equal(settings['op.'+key],value,name);
 for(const [j,lfo] of p.motion.lfo.entries()){
  for(const [key,value] of Object.entries(lfo))assert.equal(settings['lfo'+(j+1)+'.'+key],value,name);
 }
 for(const [j,row] of p.motion.routes.entries()){
  for(const [key,value] of Object.entries(row)){
   const id='slot'+(j+1)+'.'+key;
   assert.equal(settings[id],value,name+' '+id);assert(readout[id]);
  }
 }
}
for(const [i,p] of factory.entries()){
 for(const [j,target] of factory.entries()){
  if(i===j)continue;
  assert.deepEqual(applyRecipe(structuredClone(p),j),target);
 }
}
for(const j of cvDestinations)assert(factory.some(p=>routeTo(p,j)),control[j][0]);
for(const j of control.keys())assert(factory.some(p=>p.knobs[j]!==factory[0].knobs[j]),control[j][0]);
console.log(factory.length*(factory.length-1),'ordered patch loads match · all 48 controls and 39 CV destinations used');
// The kick bank needs only note gates. Listen without any backing or
// sidechain, then check the corresponding dry attack and the untouched Sub.
const kicks=recipes.flatMap((r,i)=>r[5].group==='Mean kicks'?[i]:[]);
assert.deepEqual(kicks,[216,217,218,219,220,221,222,223]);
assert.deepEqual(new Set(kicks.map(i=>recipes[i][1][31])),new Set([0,2,3,4,5]));
for(const i of kicks){
 const p=listeningPatch(i),name=recipes[i][0];
 assert.equal(scenes[p.scene].name,'Kick line');
 assert.equal(p.external,0);assert.equal(p.knobs[11],0);
 assert.equal(p.motion.amp,1);
 assert(p.motion.routes.every(r=>!connected(r)||r.src===6||r.src===7));
 p.drums=0;p.scene=scenes.findIndex(s=>s.once);
 const wet=capture(p,SR/2);
 assert(peak(wet[4].subarray(0,2400))>.05,name+' attack');
 assert(rms(wet[4].subarray(-2400))<.005,name+' tail');
 p.muted[2]=true;
 const dry=capture(p,SR/2);
 assert(!equal(wet[4],dry[4]),name+' inaudible body');
 assert(equal(wet[5],dry[5]),name+' altered Sub');
}
for(const type of [2,3,4,5]){
 const programs=recipes.slice(0,216).filter(r=>r[1][31]===type);
 assert.equal(programs.length,4);
 const p=listeningPatch(216);
 p.motion.routes=makeRoutes();p.knobs[31]=type;p.knobs[14]=0;
 const a=capture(p)[4];p.knobs[14]=100;
 assert(!equal(a,capture(p)[4]),'Shape '+type);
}
console.log('Eight independent kicks · four bodies · dry comparison · Sub isolation');
// Processors and six noise patches used to silence the oscillators twice.
// Compare the example audio with the old send, then lift each fader alone.
const quietPairs=[24,47,52,55,60,72,...Array.from({length:25},(_,j)=>104+j)];
for(const n of quietPairs){
 const p=listeningPatch(n-1),b=all[p.scene],ids=[38,4,27];
 assert.deepEqual(ids.map(id=>p.knobs[id]),[0,0,0]);
 assert.equal(p.knobs[10],35);
 const render=()=>{
  const out=new Float32Array(b.n);
  engine(p,b).step(out);
  return out;
 };
 const original=render();
 p.knobs[10]=0;
 assert(equal(original,render()),'Changed original audio on '+n);
 p.knobs[10]=35;
 for(const id of ids){
  p.knobs[id]=70;
  assert(render().some((v,j)=>Math.abs(v-original[j])>.001),n+' '+control[id][0]+' inaudible');
  p.knobs[id]=0;
 }
}
console.log('31 identical two-bar examples · 93 independent oscillator fader changes');
let max=0,worstTP=-Infinity,count=0;
for(let i=0;i<recipes.length;i++){
 const p=from(i);
 assert.equal(p.knobs.length,control.length);
 assert(Number.isInteger(p.trim*2)&&Math.abs(p.trim)<=16);
 assert(!('rate' in p));
 assert.equal(p.motion.lfo.length,2);
 for(const l of p.motion.lfo)assert(l.beats>0&&l.shape>=0&&l.shape<6);
 assert([0,1,2].includes(p.exciter));
 const [,,routes,,,{slug,scene,group,external=0}]=recipes[i];
 assert(Object.values(p.wiring).every(v=>[0,1,2].includes(v)));
 assert([0,1,2,3].includes(external));
 if(external){
  // Strike is the only second send. A disconnected jack with Strike
  // down must leave silence. With a signal it must pass the effect.
  const isolated=from(i);isolated.knobs[11]=0;isolated.scene=scene;
  assert.equal(peak(capture(isolated,32000)[4]),0);
  assert(peak(capture({...isolated,external},32000)[4])>.001);
 }
 assert.equal(p.motion.routes.length,8);
 assert.equal(p.motion.routes.filter(connected).length,routes.length);
 assert(!('cv' in p||'depth' in p||'gesture' in p.motion));
 for(const [id,source,depth] of routes){
  assert(cvDestinations.includes(id));
  assert(Number.isInteger(source)&&source>=4&&source<sourceCount);
  assert(Number.isInteger(depth)&&Math.abs(depth)<=100);
 }
 if(slug){
  assert(!demos.has(slug)&&!extended.has(slug)&&scenes[scene]);
  (group?extended:demos).set(slug,listeningPatch(i));
 }
 p.knobs.forEach((v,j)=>assert(v>=control[j][1]&&v<=control[j][2]));
 let upper;
 for(const [scene,bank] of all.entries()){
  const x=new Float32Array(bank.n);p.scene=scene;
  const single=bank.score.once;
  p.monitor=single?1:0;
  const unit=engine(p,bank);
  unit.step(x);
  if(single){
   assert(unit.info().ended);
   const more=new Float32Array(4096).fill(1);unit.step(more);
   assert.equal(peak(more),0);
   const saved=printLoop(p,bank);
   assert(saved.length<=x.length&&equal(saved,x.subarray(0,saved.length)),recipes[i][0]);
  }
  const a=peak(x);assert(a>(single ? .002 : .05)&&a<=.876,recipes[i][0]+' scene '+scene+' peak '+a);max=Math.max(max,a);count++;
  // Verify the ordinary disconnected Rack as well as each processor's
  // suggested input. Trim against the same source used in its audition.
  if(external){
   const connected=new Float32Array(bank.n);
   engine({...p,external},bank).step(connected);
   assert(peak(connected)>(single ? .002 : .05)&&peak(connected)<=.876);
   if(scan){
    const tp=meter(connected)[1];assert(tp<0,recipes[i][0]+' connected '+scene+' '+tp);worstTP=Math.max(worstTP,tp);
   }
  }
  if(scan){
   const tp=meter(x)[1];assert(tp<0,recipes[i][0]+' scene '+scene+' '+tp);worstTP=Math.max(worstTP,tp);
   if(!scene){
    const y=new Float32Array(bank.n);
    engine({...p,monitor:6,external},bank).step(y);
    upper=meter(y)[0];assert(Math.abs(upper+22)<1,recipes[i][0]+' DnB '+upper);
   }
  }
 }
 console.log(recipes[i][0],scan?upper+' LUFS (upper, DnB)':'');
}
for(const edge of [1,2]){
 const p=from(4);p.knobs=control.map(c=>c[edge]);p.trim=16;
 p.motion.routes=makeRoutes(cvDestinations.slice(0,8).map(i=>[i,8,100]));
 const e=engine(p,bank),x=new Float32Array(bank.n);e.step(x);
 assert(peak(x)<=.876);
}
console.log(count,'pattern and hit renders · peak',max.toFixed(5),scan?worstTP+' dBTP':'');
// Hold a single pitch to isolate the kick envelope and the clocked wobble
// from any rhythm in the note pattern. Measure Upper on the second beat.
for(const slug of ['backdraft','jaw-lock']){
 const p=demos.get(slug),beat=Math.round(SR*60/scenes[p.scene].bpm);
 const upper=capture({...p,hold:true},beat*2)[4];
 const hit=rms(upper.subarray(beat,beat+SR*.05));
 const swell=rms(upper.subarray(beat*1.4,beat*1.6));
 assert(swell>.05&&swell>3*hit,slug);
}
const pipe=capture(demos.get('steam-pipe'));
assert(peak(pipe[0])===0&&peak(pipe[5])===0&&rms(pipe[4])>.01);
console.log('Backdraft kick ducking · Jaw lock beat cycle · Steam pipe without oscillators');
const reel=new Float32Array(bank.n*6);
for(let i=1;i<=6;i++){
 const p=from(i);p.monitor=1;p.knobs[21]=64;
 const x=printLoop(p,bank);reel.set(x,bank.n*(i-1));
}
if(scan)console.log('Comparison [LUFS,dBTP]',meter(reel));
console.log((reel.length/SR).toFixed(2),'seconds');
if(process.argv.includes('--write'))writeFileSync(file('../media/forge-six-patches.wav'),wav(reel));

// New sounds in context. Keep the original six-patch reel as a compatibility check.
const takes=[0,2,3,5].map((scene,i)=>{
 const p=from(7+i);p.scene=scene;p.monitor=1;
 return printLoop(p,all[scene]);
});
const expanded=new Float32Array(takes.reduce((n,x)=>n+x.length,0));
let at=0;
for(const take of takes){expanded.set(take,at);at+=take.length}
if(scan)console.log('Expanded reel [LUFS,dBTP]',meter(expanded));
if(process.argv.includes('--write'))writeFileSync(file('../media/forge-expanded.wav'),wav(expanded));

// Two bars per listening link. Match Voice levels here, leaving the patch trims intact.
if(scan||process.argv.includes('--write')){
 const gap=Math.round(.12*SR);
 const length=[...demos.values()].reduce((n,p)=>n+all[p.scene].n+gap,0)-gap;
 const contrasts=new Float32Array(length);
 let offset=0;
 for(const [slug,p] of demos){
  const take=printLoop(p,all[p.scene]),gain=10**((-22-meter(take)[0])/20);
  const matched=take.map(x=>x*gain),[lufs,tp]=meter(matched);
  assert(peak(matched)<1&&Math.abs(lufs+22)<.2&&tp<0);
  console.log((offset/SR).toFixed(2)+' s',slug,lufs,'LUFS',tp,'dBTP');
  contrasts.set(matched,offset);offset+=matched.length+gap;
 }
 console.log((length/SR).toFixed(2)+' seconds of new sounds');
 if(process.argv.includes('--write'))writeFileSync(file('../media/forge-contrasts.wav'),wav(contrasts));
}

// All extended sounds use their listening-link setup. A short sampler
// includes three contrasting examples from each family.
const sampler=['underpass','vespers','pressure-valve','launch-rail','two-tone','glass-floor',
 'high-water','arc-flash','solvent','water-tower','talkback','black-box'];
const harmonySampler=['iron-fifth','neon-rain','double-spring','relay-chatter','four-hands','stretch-marks'];
assert.equal(extended.size,200);
assert.equal(demos.size,8);
const audio=new Set(),clips=new Map();
for(const [slug,p] of extended){
 const take=printLoop(p,all[p.scene]);
 assert(peak(take)>.02&&peak(take)<=.876,slug);
 audio.add(createHash('sha256').update(wav(take)).digest('hex'));
 if(scan||process.argv.includes('--write')){
  const [lufs,tp]=meter(take);
  assert(tp<0&&lufs>-30&&lufs<-12,slug+' '+lufs+' LUFS '+tp+' dBTP');
  if(sampler.includes(slug)||harmonySampler.includes(slug)){
   const gain=10**((-22-lufs)/20);
   const matched=take.map(x=>x*gain);
   const [level,peakDB]=meter(matched);
   assert(peak(matched)<1&&Math.abs(level+22)<.2&&peakDB<0,slug);
   clips.set(slug,matched);
  }
 }
}
assert.equal(audio.size,200);
if(clips.size)for(const [list,name] of [[sampler,'128'],[harmonySampler,'harmony']]){
 const gap=Math.round(.12*SR);
 const mix=new Float32Array(list.reduce((n,slug)=>n+clips.get(slug).length+gap,0)-gap);
 let offset=0;
 for(const slug of list){
  console.log((offset/SR).toFixed(2)+' s',slug);
  mix.set(clips.get(slug),offset);offset+=clips.get(slug).length+gap;
 }
 console.log((mix.length/SR).toFixed(2)+' s sampler');
 if(process.argv.includes('--write'))writeFileSync(file('../media/forge-'+name+'.wav'),wav(mix));
}

// Two routing patches through Upper on the same DnB pattern, at their saved trims.
const routes=new Float32Array(bank.n*2);
for(const [i,index] of [17,18].entries()){
 const p=from(index);p.monitor=6;
 const take=printLoop(p,bank);
 if(scan)console.log(recipes[index][0],'printed loop [LUFS,dBTP]',meter(take));
 routes.set(take,bank.n*i);
}
if(process.argv.includes('--write'))writeFileSync(file('../media/forge-routes.wav'),wav(routes));

// Isolate each PD path on Phase bite without moving PM Index, the faders or the banks.
if(scan){
 const reel=new Float32Array(bank.n*3);
 for(let i=0;i<3;i++){
  const p=from(19);p.monitor=6;
  for(const id of [PD_A,PD_B].slice(i)){p.knobs[id]=0;routeTo(p,id).src=0;}
  const x=printLoop(p,bank),gain=10**((-22-meter(x)[0])/20);
  const take=x.map(v=>v*gain),[lufs,tp]=meter(take);
  assert(peak(take)<1&&Math.abs(lufs+22)<.2&&tp<0);
  reel.set(take,bank.n*i);
  console.log('Phase bite',['PD off','PD A','PD A + B'][i],lufs,'LUFS',tp,'dBTP');
 }
 if(process.argv.includes('--write'))writeFileSync(file('../media/forge-pd.wav'),wav(reel));
}

// Compare the same modulated B through A at equal integrated loudness.
if(scan){
 const brostep=all[2],demo=new Float32Array(3*brostep.n);
 for(const [i,mix] of [0,50,100].entries()){
  const p=from(13);p.scene=2;p.monitor=6;p.knobs[PM_WAVE]=mix;
  const take=printLoop(p,brostep),gain=10**((-22-meter(take)[0])/20);
  const matched=take.map(x=>x*gain);
  assert(peak(matched)<1);
  const [lufs,tp]=meter(matched);
  assert(Math.abs(lufs+22)<.2 && tp<0);
  demo.set(matched,i*brostep.n);
  console.log('Ghost B',mix+'% PM Wave',lufs,'LUFS',tp,'dBTP');
 }
 if(process.argv.includes('--write'))writeFileSync(file('../media/forge-pm-wave.wav'),wav(demo));
}

// Match the listening study. Only the selected oscillator bank changes within each pair.
if(scan){
 const takes=[];
 for(const [i,scene] of [0,2,3].entries()){
  const p=from(14+i);p.trim=0;p.scene=scene;p.monitor=6;
  for(const bank of [1,i+2]){
   p.knobs[i===0?BANK_A:BANK_B]=bank;
   const x=printLoop(p,all[scene]),gain=10**((-22-meter(x)[0])/20);
   const take=x.map(v=>v*gain),[lufs,tp]=meter(take);
   assert(peak(take)<1 && Math.abs(lufs+22)<.2 && tp<0);
   takes.push(take);
  }
 }
 const reel=new Float32Array(takes.reduce((sum,t)=>sum+t.length,0));
 let pos=0;
 for(const t of takes){reel.set(t,pos);pos+=t.length}
 console.log('Wavetable comparisons [LUFS,dBTP]',meter(reel));
 if(process.argv.includes('--write'))writeFileSync(file('../media/forge-wavetables.wav'),wav(reel));
}
