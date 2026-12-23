// Run with Node, no packages required. Exercise the exact sound code in the offline page.
import { readFileSync, writeFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';
const local = name => new URL(name, import.meta.url);
const html = readFileSync(local('index.html'), 'utf8');
const code = html.split('<script id="synth">')[1].split('</script>')[0];
const {patches,patchAt,render,fold,knees,rate,spread,matrix,wav}=Function(code+';return {patches,patchAt,render,fold,knees,rate,spread,matrix,wav}')();
const db = x => 20*Math.log10(x);
const rms = a => Math.sqrt(a.reduce((s,x)=>s+x*x,0)/a.length);
const peak = a => a.reduce((s,x)=>Math.max(s,Math.abs(x)),0);

// Test both polarities of all breakpoints, the zero-input condition and the slope changes.
for(const m of [-1,-.5,0,.5,1]){
  const [a,b,c]=knees(m);
  assert(.5<a && a<b && b<c);
  for(const bias of [-.5,0,.5]){
    assert.equal(fold(0,m,bias),0);
    for(const sign of [-1,1]){
      const xs=[0,a,b,c,7].map(x=>sign*x-bias);
      for(let j=1;j<xs.length;j++){
        const slope=(fold(xs[j],m,bias)-fold(xs[j-1],m,bias))/(xs[j]-xs[j-1]);
        assert(Math.abs(slope-(j%2?1:-1))<1e-10);
      }
    }
  }
}
for(const [i,patch] of patches.entries()){
  const p=patchAt(i), {audio}=render(p);
  assert.equal(audio.length,Math.round(60*rate/p.bpm));
  assert.equal(wav(audio).length,44+2*audio.length);
  assert(Number.isFinite(rms(audio)) && rms(audio)>.03 && peak(audio)<.94);
  assert(Math.abs(audio[0])<.001 && audio.at(-1)===0);
  assert.deepEqual(render(p).audio,audio);
  const dry=render({...p,bypass:true}).audio;
  assert.notDeepEqual(dry,audio);
  assert.deepEqual(dry,render({...p,send:[false,false,false]}).audio);
  assert.equal(peak(render({...p,on:[false,false,false]}).audio),0);
  console.log(patch.name, audio.length,'frames, peak',db(peak(audio)).toFixed(2),'dBFS, RMS',db(rms(audio)).toFixed(2),'dBFS');
}
const base=patchAt(0), isolated={...base,on:[false,true,false]};
for(const bpm of [100,200,260]){
  const {audio,delay}=render({...isolated,bpm});
  assert.equal(peak(audio.slice(0,Math.floor(delay*rate))),0);
  assert(peak(audio.slice(Math.ceil(delay*rate),Math.ceil(delay*rate)+rate*.005))>.02);
}
const {audio:dry,delay}=render({...isolated,bypass:true});
const hz=isolated.b[0];
// Hann-windowed coherent projection on six cycles inside B, skipping the initial transient.
function fundamental(x){
  const n=Math.round(6*rate/hz), offset=Math.round((delay+.01)*rate);
  let re=0, im=0;
  for(let i=0;i<n;i++){
    const angle=2*Math.PI*hz*i/rate;
    const value=x[offset+i]*(.5-.5*Math.cos(2*Math.PI*i/n));
    re+=value*Math.cos(angle);im+=value*Math.sin(angle);
  }
  return 4*Math.hypot(re,im)/n;
}
let deltas=[];
for(const gain of [0,20,40,60,79,100]){
  for(const move of [-100,0,82,100]){
    const p=structuredClone(isolated);p.fx[0]=gain;p.fx[1]=move;
    const result=render(p).audio;
    deltas.push(db(fundamental(result)/fundamental(dry)));
  }
}
console.log('49 Hz, bass only, 24 fold/motion settings vs bypass, min / max dB',Math.min(...deltas).toFixed(3),Math.max(...deltas).toFixed(3));
assert(deltas.every(x=>Math.abs(x)<.75));

// Goertzel power on one whole hit, with no window. Integer Hz bins correspond
// to padding the beat with silence to 1 second. Include DC and the band edge.
function power(x,f){
  const c=2*Math.cos(2*Math.PI*f/rate);
  let a=0,b=0;
  for(let i=0;i<x.length;i++){const y=x[i]+c*a-b;b=a;a=y}
  return Math.max(0,a*a+b*b-c*a*b);
}
function bass(x){
  let e=power(x,0);
  for(let f=1;f<=240;f++)e+=2*power(x,f);
  return Math.sqrt(e);
}
function checkStereo({audio,send},width,cents){
  const wide=spread(send,cents);
  const {left,right,side}=matrix(audio,wide,width);
  const mono=matrix(audio,wide,0);
  assert(audio.every((v,i)=>mono.left[i]===v && mono.right[i]===v));
  assert(rms(side)>.005 && peak(left)<.981 && peak(right)<.981);
  const halfLevel=matrix(audio,wide,width/2);
  // The tail can reach the last subnormal Float32 step.
  assert(side.every((v,i)=>Math.abs(v-2*halfLevel.side[i])<=2**-149));
  const bytes=wav(audio,side), pcm=new DataView(bytes.buffer);
  assert.equal(bytes.length,44+4*audio.length);
  assert.equal(pcm.getUint16(22,true),2);
  assert.equal(pcm.getUint32(28,true),4*rate);
  const m=new Float32Array(audio.length),s=new Float32Array(audio.length);
  for(let i=0;i<audio.length;i++){
    assert(Math.abs((left[i]+right[i])/2-audio[i])<6e-8);
    const l=pcm.getInt16(44+4*i,true),r=pcm.getInt16(46+4*i,true);
    m[i]=(l+r)/2;s[i]=(l-r)/2;
    // PCM has a single integer zero for both signs of floating-point zero.
    assert(m[i]===Math.round(32767*audio[i]));
    assert(s[i]===Math.round(32767*side[i]));
  }
  const leak=db(bass(s)/bass(m));
  assert(leak < -90,'Excess 0–240 Hz side signal, '+leak+' dB relative to mid');
  return {audio,side,leak};
}
// A tone in the return must produce two real pitch offsets. Width alone
// also needs to work at zero detune.
const hzTest=2213;
const tone=Float32Array.from({length:rate*.6},(_,i)=>Math.sin(2*Math.PI*hzTest*i/rate));
const shifted=spread(tone,20);
for(const direction of [-1,1]){
  assert(power(shifted,hzTest*2**(direction*20/1200))>1000*power(shifted,hzTest));
}
assert(rms(spread(tone,0))>.1);
for(const p of [{...base,bypass:true},{...base,send:[false,false,false]},{...base,on:[false,false,false]}]){
  assert.equal(peak(spread(render(p).send,20)),0);
}
const clips=[],comparison=[],leaks=[];
for(const [i,patch] of patches.entries()){
  const source=render(patchAt(i));
  const clip=checkStereo(source,...patch.stereo);
  const wide=checkStereo(source,100,0),detuned=checkStereo(source,100,20);
  clips.push(clip);
  leaks.push(clip.leak,wide.leak,detuned.leak);
  console.log(patch.name,'0–240 Hz PCM Side/Mid dB, preset / full width at 0 and ±20 ct',
    ...[clip,wide,detuned].map(c=>c.leak.toFixed(1)));
  if(i===0)comparison.push({audio:source.audio,side:new Float32Array(source.audio.length)},wide,detuned,clip);
}
console.log('Stereo downmix is PCM-exact. Worst 0–240 Hz Side/Mid',Math.max(...leaks).toFixed(2),'dB');

// Each example section lasts four hits. Keep the original mono folder study
// separate so the effect of moving the thresholds can be heard in isolation.
if(process.argv.includes('--write')){
  function bars(name,parts){
    const out=new Float32Array(parts.reduce((n,c)=>n+4*c.audio.length,0));
    const side=parts[0].side?new Float32Array(out.length):null;
    let offset=0;
    for(const part of parts)for(let i=0;i<4;i++){
      out.set(part.audio,offset);if(side)side.set(part.side,offset);offset+=part.audio.length;
    }
    writeFileSync(local(name+'.wav'),wav(out,side));
  }
  bars('four-kicks',clips);
  bars('stereo-comparison',comparison);
  const fixed=patchAt(0);fixed.fx[1]=0;
  const variants=[render({...base,bypass:true}).audio,render(fixed).audio,clips[0].audio];
  const target=Math.min(...variants.map(x=>.85*rms(x)/peak(x)));
  bars('fold-comparison',variants.map(x=>{const scale=target/rms(x);return {audio:x.map(y=>y*scale)}}));
}

if(process.argv.includes('--spice')){
  const {execFileSync}=await import('node:child_process');
  const {mkdtempSync,rmSync}=await import('node:fs');
  const {join}=await import('node:path');
  const {tmpdir}=await import('node:os');
  const {fileURLToPath}=await import('node:url');
  const cwd=mkdtempSync(join(tmpdir(),'bambam-'));
  try{
    execFileSync('ngspice',['-b',fileURLToPath(local('folder.cir'))],{cwd,stdio:'pipe'});
    const lines=readFileSync(join(cwd,'sweep.txt'),'utf8').trim().split('\n');
    assert.equal(lines.length,9*2881);
    let err=0,maxMid=0,maxOut=0,maxAmp=0;
    for(const [i,line] of lines.entries()){
      const [x,m,bias,mid,out,...amps]=line.trim().split(/\s+/).map(Number);
      assert.equal(amps.length,6);
      assert(Math.abs(x-(-7.2+i%2881*.005))<1e-8);
      assert.equal(m,Math.floor(i/(3*2881))-1);
      assert.equal(bias,(Math.floor(i/2881)%3-1)*.15);
      const ideal=.3*fold(x/.3,m,bias/.3);
      err=Math.max(err,Math.abs(out-ideal));
      maxMid=Math.max(maxMid,Math.abs(mid));
      maxOut=Math.max(maxOut,Math.abs(out));
      maxAmp=Math.max(maxAmp,peak(amps));
    }
    console.log('DC points',lines.length,'max deviation mV',(1000*err).toFixed(3));
    console.log('Peak volts, first sum / output / steering drivers',...[maxMid,maxOut,maxAmp].map(x=>x.toFixed(3)));
    assert(err<.003 && Math.max(maxMid,maxOut,maxAmp)<8);
  }finally{rmSync(cwd,{recursive:true,force:true})}
}
