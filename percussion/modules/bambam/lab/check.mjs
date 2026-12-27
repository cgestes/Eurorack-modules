// Run from any directory. Node alone is sufficient unless --write is used.
import { readFileSync, writeFileSync, mkdtempSync, mkdirSync, rmSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import assert from 'node:assert/strict';

const dir=dirname(fileURLToPath(import.meta.url));
const file=join(dir,'index.html');
let html=readFileSync(file,'utf8');
const readScript=(page,id)=>page.split('<script id="'+id+'">')[1].split('</script>')[0];
const current=readScript(readFileSync(join(dir,'../plus.html'),'utf8'),'synth');
if(process.argv.includes('--sync')){
  html=html.replace(readScript(html,'synth'),()=>current);
  writeFileSync(file,html);
}
assert(readScript(html,'synth')===current,'Embedded renderer is stale. Check the bank changes and run check.mjs --sync');
const src=['synth','experiments','lab-engine'].map(id=>readScript(html,id)).join('\n');
const {experiments,comparison,prototypes,additions,soundId,patchAt,renderMix,wav,rate}=Function(
  src+';return {experiments,comparison,prototypes,additions,soundId,patchAt,renderMix,wav,rate}')();
const limits=additions.flatMap((p,i)=>p.limit?[soundId(i+20)]:[]).sort();
assert.deepEqual(experiments.map(e=>e.id).sort(),limits);
assert.deepEqual(Object.keys(prototypes).sort(),limits);
assert.equal(limits.length,14);
function power(x,start=0,end=x.length){
  let sum=0;
  for(let i=start;i<end;i++)sum+=x[i]*x[i];
  return sum/(end-start);
}
function loudest({audio,side}){
  let peak=0,sum=0;
  for(let i=0;i<audio.length;i++){
    sum+=audio[i]**2+side[i]**2;
    if(i>=2400)sum-=audio[i-2400]**2+side[i-2400]**2;
    peak=Math.max(peak,sum);
  }
  return 10*Math.log10(peak/2400);
}
function validate(id,v){
  assert(v.audio.length>0&&v.audio.length===v.side.length);
  for(const x of [v.lane,v.lane2])if(x)assert(x.length===v.audio.length&&x.every(Number.isFinite));
  let peak=0;
  for(let i=0;i<v.audio.length;i++)peak=Math.max(peak,Math.abs(v.audio[i])+Math.abs(v.side[i]));
  assert(peak>.001&&peak<=.981,id+' invalid stereo peak '+peak);
}
function bassNull(id,v){
  // Test the whole rendered buffer including edge ramps and any new FX.
  for(const f of [31,60,90,120,160,200,220,240]){
    const w=2*Math.PI*f/rate;
    let r=0,j=0;
    for(let i=0;i<v.side.length;i++){
      r+=v.side[i]*Math.cos(w*i);
      j+=v.side[i]*Math.sin(w*i);
    }
    const db=20*Math.log10(2*Math.hypot(r,j)/v.side.length);
    assert(db<-95,id+' Side at '+f+' Hz is '+db+' dBFS');
  }
}
function differs(x,y){
  if(x.audio.length!==y.audio.length)return true;
  return ['audio','side'].some(key=>x[key].some((s,i)=>Math.abs(s-y[key][i])>1e-5));
}
function near(a,b,tol=1e-5){assert(Math.abs(a-b)<tol,a+' vs '+b)}
function behaviors(e,v){
  const samples=ms=>Math.round(ms*rate/1000);
  const alter=(k,value)=>{const a=e.defaults.slice();a[k]=value;return prototypes[e.id](a,e)};
  switch(e.id){
    case 'triplet-wob': {
      let count=0;
      for(let i=1;i<v.lane.length;i++)if(v.lane[i]>.5&&v.lane[i-1]<=.5)count++;
      assert.equal(count,6);
      assert(alter(2,0).lane.every(x=>x===.5));
      assert(differs(alter(4,1),alter(4,2)));
      break;
    }
    case 'talk-box': {
      const high=alter(0,98);
      assert.deepEqual(high.lane,v.lane);assert.deepEqual(high.lane2,v.lane2);
      near(v.lane[v.lane.length/2]*4000,870,.001);
      break;
    }
    case 'ratio-dive':
      near(v.lane[0]*16,8);near(v.lane.at(-1)*16,1.5);
      assert(alter(3,0).audio.every((s,i)=>i<500||i>=samples(500)||Math.abs(s-.45*Math.sin(2*Math.PI*82*(i/rate)))<1e-5));
      break;
    case 'long-slide':
      assert.deepEqual(v.marks,[.5,1.25]);
      for(const [ms,st] of [[0,0],[500,0],[640,5.84],[900,12],[1250,12],[1800,0]])
        near(v.lane[samples(ms)]*43-19,st,.05);
      break;
    case 'up-laser':
      assert(v.lane.at(-1)>v.lane[0]&&alter(1,-12).lane.at(-1)<v.lane[0]);
      break;
    case 'dub-tail': {
      const one=alter(2,0),n=Math.round(v.marks[0]*rate);
      assert(power(one.audio,n,n+samples(100))>1e-4);
      assert(power(one.audio,2*n)<1e-12&&power(v.audio,2*n)>1e-6);
      break;
    }
    case 'comb-stab': {
      const length=renderMix(patchAt(e.index)).audio.length;
      assert(power(v.audio,length)>power(alter(1,0).audio,length));
      assert(differs(alter(3,0),alter(3,1)));
      break;
    }
    case 'bit-rot': {
      const coarse=alter(0,2);
      assert(new Set(coarse.lane).size<=4);
      const changes=v.lane.reduce((total,x,i)=>total+(i>0&&x!==v.lane[i-1]?1:0),0);
      assert(changes>100&&changes<=Math.ceil(v.lane.length*5500/rate));
      break;
    }
    case 'tape-stop':
      assert(v.lane[0]>.9&&v.lane.at(-1)<.001);
      assert(v.audio.length>renderMix(patchAt(e.index)).audio.length);
      break;
    case 'pedal-shut': {
      const silent=alter(4,0);
      assert(power(silent.open.audio,samples(300),samples(320))>1e-6);
      assert.equal(power(silent.audio,samples(277)),0);
      break;
    }
    case 'rivet-ride':
      assert.deepEqual(alter(0,60).lane2,v.lane2);
      assert(v.lane[samples(500)]<.002&&v.lane2.slice(samples(500)).some(x=>x>.04));
      break;
    case 'big-crash': {
      const one=alter(4,0),two=alter(4,64);
      assert.deepEqual(one.audio.slice(0,samples(750)),two.audio.slice(0,samples(750)));
      assert(power(one.audio,samples(800),samples(860))>1e-5);
      assert(power(two.audio,samples(3300))>0&&power(one.audio,samples(3300))===0);
      break;
    }
    case 'backsplash':
      near(v.lane[samples(525)],1);
      assert(power(v.audio,samples(400),samples(510))>100*power(v.audio,0,samples(100)));
      break;
    case 'two-palms':
      assert.equal(v.marks.length,4);
      assert.deepEqual(alter(2,0).marks.map(x=>Math.round(x*1000)),[0,23,46,69]);
      break;
  }
}
const renders=[];
let maxDelta=0,controls=0;
for(const e of experiments){
  const {a,b}=comparison(e.id);
  const factory=renderMix(patchAt(e.index));
  assert.deepEqual(a.audio,factory.audio);
  assert.deepEqual(a.side,factory.side);
  assert(differs(a,b),e.id);
  validate(e.id,a);validate(e.id,b);bassNull(e.id,b);
  const delta=loudest(b)-loudest(a);
  maxDelta=Math.max(maxDelta,Math.abs(delta));
  assert(Math.abs(delta)<1,e.id+' level mismatch '+delta);
  behaviors(e,b);
  for(let k=0;k<e.controls.length;k++){
    const c=e.controls[k],values=e.defaults.slice();
    values[k]=c.unit==='°'?180:c.max===c.value?c.min:c.max;
    const variant=comparison(e.id,values).b;
    validate(e.id,variant);
    assert(differs(b,variant),e.id+' inactive control '+c.label);
    controls++;
  }
  for(const key of ['min','max'])validate(e.id,comparison(e.id,e.controls.map(c=>c[key])).b);
  renders.push({e,a,b});
  console.log(e.id,(a.audio.length/rate).toFixed(3),'→',(b.audio.length/rate).toFixed(3),'s',delta.toFixed(2),'dB');
}
console.log(limits.length,'A/B pairs,',controls,'controls, maximum 50 ms RMS difference',maxDelta.toFixed(2),'dB');

if(process.argv.includes('--write')){
  const temp=mkdtempSync(join(tmpdir(),'bambam-lab-'));
  try{
    const pack=join(temp,'BAMBAM-Lab');
    mkdirSync(join(pack,'WAV'),{recursive:true});
    copyFileSync(file,join(pack,'index.html'));
    const manifest=[],parts=[];
    const cue=['BAMBAM Sound lab','Open index.html offline. Use A for the factory sound and B for the prototype.',
      'The reel plays A, then B, once each. Times are in seconds.','', '      A       B     Experiment'];
    let cursor=0;
    for(const [i,{e,a,b}] of renders.entries()){
      const name=String(i+1).padStart(2,'0')+'-'+e.id;
      const times=[];
      for(const [tag,v] of [['A-factory',a],['B-prototype',b]]){
        times.push(cursor/rate);
        writeFileSync(join(pack,'WAV',name+'-'+tag+'.wav'),wav(v.audio,v.side));
        parts.push({v,cursor});
        cursor+=v.audio.length+Math.round(rate*(tag.startsWith('A')?.16:.45));
      }
      cue.push(times.map(t=>t.toFixed(3).padStart(7)).join(' ')+'     '+name+' · '+e.feature);
      manifest.push({number:i+1,sourcePatch:e.index+1,id:e.id,limit:e.limit,change:e.about,try:e.hint,
        controls:e.controls,factoryAt:times[0],prototypeAt:times[1]});
    }
    writeFileSync(join(pack,'settings.json'),JSON.stringify(manifest,null,2)+'\n');
    writeFileSync(join(pack,'Listen.txt'),cue.join('\n')+'\n');
    const mid=new Float32Array(cursor),side=new Float32Array(cursor);
    for(const {v,cursor} of parts){mid.set(v.audio,cursor);side.set(v.side,cursor)}
    const reel=wav(mid,side);
    writeFileSync(join(pack,'compare.wav'),reel);
    const archive=join(temp,'BAMBAM-Lab.zip');
    execFileSync('zip',['-qr',archive,'BAMBAM-Lab'],{cwd:temp});
    execFileSync('unzip',['-tq',archive]);
    copyFileSync(archive,join(dir,'BAMBAM-Lab.zip'));
    writeFileSync(join(dir,'compare.wav'),reel);
    console.log(cue.join('\n'));
  }finally{rmSync(temp,{recursive:true,force:true})}
}
