// node voices/prototypes/tests/gorge.cjs [output-dir]
// Check the standalone engine, print the drive comparison and optionally render WAVs.
const { readFileSync, mkdirSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');
const assert = require('node:assert/strict');
const html = readFileSync(join(__dirname, '../gorge.html'), 'utf8');
const core = html.split('<script id="engine">')[1].split('</script>')[0];
const {SR, beat, patches, defaults, render, fft, wav} =
  Function(core + ';return {SR, beat, patches, defaults, render, fft, wav}')();
const pcm = Buffer.from(html.split('id="pcm">')[1].split('</script>')[0], 'base64');
const source = {rate:24000, data:Float32Array.from({length:pcm.length/2}, (_, i)=>pcm.readInt16LE(i*2)/32768)};
const root = process.argv[2];
if (root) mkdirSync(join(root, 'samples'), {recursive:true});
const save = (path, data) => {
  const bytes = Buffer.from(wav(data));
  assert.equal(bytes.readUInt32LE(4), bytes.length - 8);
  assert.equal(bytes.readUInt32LE(24), SR);
  assert.equal(bytes.readUInt16LE(34), 24);
  assert.equal(bytes.readUInt32LE(40), data.length * 3);
  assert.equal(bytes.length % 2, 0);
  if (root) writeFileSync(join(root, path+'.wav'), bytes);
};
const rms = data => Math.sqrt(data.reduce((s,x)=>s+x*x,0)/data.length);
function take(i, change={}) {
  const p = {...defaults,...patches[i],...change}, data = render(p, source);
  assert.equal(data.length, Math.round(4*p.bars*beat*SR));
  assert(data.every(x=>Math.abs(x)<.87001), p.id);
  assert(rms(data)>.01, p.id);
  assert(Math.abs(data[0])+Math.abs(data.at(-1))<.00001);
  return data;
}
const n = 131072, {re,im,run} = fft(n, false);
function metrics(data) {
  run(data,0);
  let total=0, sum=0, high=0;
  for(let i=0;i<=n/2;i++) {
    const f=i*SR/n, power=(re[i]**2+im[i]**2)*(i===0||i===n/2?1:2);
    total+=power;
    sum+=f*power;
    if(f>=2000 && f<8000) high+=power;
  }
  assert(Math.abs(total*n/data.length-rms(data)**2)<1e-6);
  return [10*Math.log10(high/total), sum/total];
}
console.log('Sub muted • relative power 2–8 kHz (dB) • spectral centroid (Hz)');
for (const i of [0,1,3]) {
  const values = {};
  for (const [label, change] of Object.entries({
    before:{order:'before'}, after:{}, off:{order:'off'}, noVowels:{throat:false}, noComb:{metal:false}
  })) {
    const audio = take(i, {bass:false,...change});
    values[label] = metrics(audio);
    console.log(patches[i].name, label, values[label][0].toFixed(2), Math.round(values[label][1]));
  }
  if (i===0) assert(values.after[1]>values.noVowels[1]*1.8);
  if (i===1) assert(values.before[0]>values.after[0]+2.5);
  if (i===3) assert(values.before[0]>values.after[0]+10);
}
const shots=[], loops=[];
for(const [i,p] of patches.entries()) {
  shots.push(take(i)); loops.push(take(i,{bars:2}));
  save('samples/'+p.id+'-F1',shots[i]);
  save('samples/'+p.id+'-F1-174bpm',loops[i]);
}
assert.deepEqual(shots[0],take(0));
assert.deepEqual(take(2,{input:true}),take(2,{input:true,metal:false,order:'before',throat:false,phaser:false,bass:false}));
assert.deepEqual(shots[3],take(3,{start:99,pitch:-12}));
assert.deepEqual(shots[2],take(2,{index:100}));
for(const note of [24,41]) for (const comb of [80,720])
  take(1,{note,comb,feedback:92,flutter:40,phase:100,drive:28,travel:100,shift:12});

// One sequence with half-second grid marks for easy A/B navigation.
// A short straight excerpt from the same start point as the Rust jaw input.
const demo = new Float32Array(18*SR);
function place(t,data,db) {
  const gain=10**(db/20);
  for(let i=0;i<data.length;i++) demo[Math.round(t*SR)+i]=data[i]*gain;
}
const hinge=new Float32Array(shots[2].length);
const start=Math.floor(patches[2].start*.01*source.data.length);
for(let i=0;i<hinge.length;i++) {
  const j=start+(i>>1);
  hinge[i]=(i&1?(source.data[j]+source.data[j+1])*.5:source.data[j])*Math.min(1,i/300,(hinge.length-i-1)/1800);
}
place(0,shots[0],-2); place(1.5,shots[1],-5);
place(3,hinge,-3); place(4.5,take(2,{input:true}),-2);
place(6,shots[2],-5); place(7.5,shots[3],-1);
place(9,shots[4],-5); place(10.5,shots[5],-2);
place(12,loops[0],-2); place(15,loops[1],-5);
assert(demo.every(x=>Math.abs(x)<.9));
save('gorge',demo);
console.log('Six shots, six loops, bypasses, extremes, spectra and WAV encoding passed.');
