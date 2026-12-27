// Run the exact renderer from the standalone HTML. Use --write to refresh the audio reel.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
const local=file=>new URL(file,import.meta.url);
const html=readFileSync(local('../index.html'),'utf8');
const dsp=html.split('<script id="synth">')[1].split('</script>')[0];
const {SR,scenes,models,initial,synth,mix,wav}=Function(dsp+';return {SR,scenes,models,initial,synth,mix,wav}')();
const source=process.argv.indexOf('--bambam');
if(source!==-1){
 const original=readFileSync(process.argv[source+1],'utf8').split('<script id="synth">')[1].trimStart();
 const snapshot=dsp.split('/* begin classic */')[1].split('/* end classic */')[0].trim();
 assert(snapshot.endsWith('return {audio,motion,delay,period,send};\n}'));
 assert(original.startsWith(snapshot));
 console.log('BAMBAM Classic mono renderer matches the supplied checkout.');
}
function meter(samples){
 const bytes=wav(samples);
 const m=spawnSync('ffmpeg',['-hide_banner','-nostats','-i','-','-filter:a','ebur128=peak=true:framelog=verbose','-f','null','-'],{input:bytes});
 if(m.error)throw m.error;
 assert.equal(m.status,0);
 const log=m.stderr.toString();
 return [+log.match(/I:\s+(-?[.\d]+) LUFS/)[1],+log.match(/Peak:\s+(-?[.\d]+) dBFS/)[1]];
}
const scan=process.argv.includes('--meter');
const reel=[],oneNote=[];
function same(a,b){
 return a.length===b.length && a.every((v,i)=>v===b[i]);
}
let max=0,count=0,worstTP=-Infinity;
function checkBuffer(x,length){
 assert.equal(x.length,length);
 let peak=0;
 for(const v of x)peak=Math.max(peak,Math.abs(v));
 assert(peak>.005&&peak<=.881,`unexpected sample peak ${peak}`);
 assert(Math.abs(x.at(-1))<.0001);
 max=Math.max(max,peak);
 count++;
}
for(const [scene,s] of scenes.entries()){
 const n=Math.round(480*SR/s.bpm);
 let baseline;
 const levels=[];
 for(const [voice,v] of models.entries()){
  const settings={...initial(scene),voice,params:v.defaults};
  const stems=synth(settings);
  if(!baseline)baseline=stems;
  assert.deepEqual(stems.notes,baseline.notes);
  for(const key of ['sub','short','full'])assert(same(stems[key],baseline[key]),key);
  if(voice)assert(!same(stems.body,baseline.body));
  const upper=mix(stems,{...settings,monitor:3});
  checkBuffer(upper,n);
  if(scan){
   const [l]=meter(upper);
   assert(Math.abs(l+22)<=.2,`${s.name} ${v.name} ${l} LUFS`);
   levels.push(l.toFixed(1));
  }
  for(const low of [0,1,2]){
   const use={...settings,low};
   const mixed=mix(stems,use);
   checkBuffer(mixed,n);
   if(scan){
    const [,tp]=meter(mixed);
    assert(tp<0,`${s.name} ${v.name} low=${low} ${tp} dBTP`);
    worstTP=Math.max(worstTP,tp);
   }
   const solo=mix(stems,{...use,monitor:1}),kick=mix(stems,{...use,monitor:2});
   checkBuffer(solo,n);checkBuffer(kick,n);
   if(low===0)assert(same(upper,solo));
   else assert(!same(upper,solo));
   assert(same(kick,mix(baseline,{...use,monitor:2})));
  }
  const main=mix(stems,settings);
  const bytes=wav(main);
  const data=new DataView(bytes.buffer);
  assert.equal(bytes.length,n*2+44);
  assert.equal(data.getUint32(24,true),48000);
  assert.equal(data.getUint16(22,true),1);
  if(s.voice===voice)reel.push(main);
  const held=synth({...settings,hold:true});
  assert.deepEqual(held.notes,[[0,32,0]]);
  assert(!same(held.body,stems.body));
  const sustain=mix(held,settings);
  checkBuffer(sustain,n);
  if(s.name==='Dubstep'){
   const bed=mix({...held,body:new Float32Array(n)},settings);
   if(oneNote.length)assert(same(oneNote[0].bed,bed));
   oneNote.push({bed,sustain});
   if(scan)console.log(v.name,'held mix [LUFS, dBTP]',meter(sustain));
  }
  for(const edge of [0,100]){
   const extreme=synth({...settings,params:[edge,edge,edge]});
   checkBuffer(mix(extreme,{...settings,low:2}),n);
   assert(!same(extreme.body,stems.body));
  }
 }
 console.log(s.name,models[s.voice].name,s.bpm+' BPM',scan?'upper LUFS '+levels.join(' / '):'');
}
const samples=new Float32Array(reel.reduce((n,x)=>n+x.length,0));
let pos=0;
for(const a of reel){samples.set(a,pos);pos+=a.length}
console.log(count,'buffers checked. Peak',max.toFixed(4),'Reel length',(pos/SR).toFixed(3),'s');
if(scan)console.log('Worst of 84 mixes',worstTP,'dBTP. Reel [LUFS, dBTP]',meter(samples));
const note=new Float32Array(oneNote.length*oneNote[0].sustain.length);
oneNote.forEach(({sustain},i)=>note.set(sustain,sustain.length*i));
if(scan)console.log('One note [LUFS, dBTP]',meter(note));
if(process.argv.includes('--write')){
 writeFileSync(local('../media/seven-lines.wav'),wav(samples));
 writeFileSync(local('../media/one-note.wav'),wav(note));
}
