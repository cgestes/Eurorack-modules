// Run from any directory. --meter adds FFmpeg true-peak and loudness checks.
// --write stages the one-shots and manifest under tmp/bambam-library and
// exports the offline player bundle with zip. The demo has no normalization.
import {readFileSync,writeFileSync,mkdirSync,mkdtempSync,copyFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {execFileSync,spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const base=fileURLToPath(new URL('..',import.meta.url));
const synth=file=>readFileSync(join(base,file),'utf8').split('<script id="synth">')[1].split('</script>')[0];
assert.equal(synth('plus.html'),synth('panels/index.html'));
const {patchAt,renderMix,notes,rate,banks,soundNames,soundId,wav,studies,additions}=Function(
  synth('plus.html')+';return {patchAt,renderMix,notes,rate,banks,soundNames,soundId,wav,studies,additions}')();
const write=process.argv.includes('--write'),meter=process.argv.includes('--meter');
const out=join(base,'../../../tmp/bambam-library');
if(write)mkdirSync(out,{recursive:true});
const stage=write?mkdtempSync(join(out,'take-')):null;
assert(banks.length===20&&banks.every(b=>b.length===4));
assert.equal(additions.length,60);
assert.equal(additions.filter(s=>s.limit).length,14);
assert.equal(notes.length,80);
assert.equal(new Set(soundNames.map((_,i)=>soundId(i))).size,80);
const peak=x=>x.reduce((s,v)=>Math.max(s,Math.abs(v)),0);
const db=x=>20*Math.log10(x);
function measure(pcm){
  // Repeat at the actual tempo for the 400 ms BS.1770 meter windows.
  const input=Buffer.concat(Array(5).fill(pcm.subarray(44)));
  const summary=spawnSync('ffmpeg',['-hide_banner','-nostats','-f','s16le','-ar',String(rate),'-ac','2','-i','-',
    '-af','ebur128=peak=true','-f','null','-'],{input,stdio:['pipe','ignore','pipe']});
  assert.equal(summary.status,0,'FFmpeg must support ebur128 and true peak');
  const report=summary.stderr.toString().split('Summary:').pop();
  return {lufs:Number(report.match(/I:\s+([-\d.]+)/)[1]),dbtp:Number(report.match(/Peak:\s+([-\d.]+)/)[1])};
}
function lowBand(x){
  // Whole-hit DFT including DC. Normalize to the TOTAL Mid energy so that
  // a hi-hat with virtually no bass has a meaningful reference too.
  let low=0;
  for(let hz=0;hz<=240;hz++){
    const c=2*Math.cos(2*Math.PI*hz/rate);
    let u=0,v=0;
    for(const s of x){const y=s+c*u-v;v=u;u=y}
    low+=Math.max(0,u*u+v*v-c*u*v)*(hz?2:1);
  }
  return low/rate;
}
const voices=new Set(),manifest=[],meters=[],hits=[];
let maxLeak=-Infinity,loudest=-Infinity;
for(let i=20;i<soundNames.length;i++){
  const p=patchAt(i),entry=additions[i-20],slug=soundId(i);
  const [family,bank]=studies[Math.floor(i/4)-5];
  assert.equal(p.name,soundNames[i]);
  assert.equal(notes[i],entry.tip);
  assert(entry.tip&&p.bpm>=100&&p.bpm<=260);
  assert.equal(p.send.some(Boolean),!!entry.fx);
  assert.equal(p.channels.some(q=>q.grind),!!entry.grind);
  const r=renderMix(p,{captureLayers:true});
  assert.equal(r.audio.length,Math.round(60*rate/p.bpm));
  for(const [j,key] of ['a','b','c'].entries()){
    const q=p.channels[j];
    assert.equal(peak(r.taps[j])>0,p[key][4]>0,p.name+' '+key);
    assert(q.shape>=0&&q.color>=0&&q.clip>=0&&q.scan.target>=0);
    if(p[key][4])assert(q.direct||p.send[j]||q.grind);
    if(q.scan.mode!=='hold')assert(q.scan.start!==q.scan.end&&q.scan.time<=p[key][3]);
  }
  const bytes=wav(r.audio,r.side),view=new DataView(bytes.buffer);
  const digest=createHash('sha256').update(bytes).digest('hex');
  assert(!voices.has(digest),'Duplicate hit '+p.name);voices.add(digest);
  const top=Math.max(peak(r.left),peak(r.right));
  assert(top>.09&&top<.88,p.name+' sample peak '+top);
  const side=new Float64Array(r.audio.length);
  let energy=0;
  for(let j=0;j<side.length;j++){
    const l=view.getInt16(44+4*j,true),right=view.getInt16(46+4*j,true),mid=(l+right)/2;
    side[j]=(l-right)/2;
    assert(mid===Math.round(32767*r.audio[j])&&side[j]===Math.round(32767*r.side[j]));
    energy+=mid*mid;
  }
  const leak=10*Math.log10(lowBand(side)/energy);
  maxLeak=Math.max(maxLeak,leak);
  assert(leak< -85,p.name+' low Side '+leak);
  const file='WAV/'+family+'/'+String(i+1)+'-'+slug+'-'+p.bpm+'.wav';
  if(meter){
    const {lufs,dbtp}=measure(bytes);
    assert(Number.isFinite(lufs)&&dbtp<=-2,p.name+' meter '+lufs+' '+dbtp);
    meters.push([i+1,p.name,lufs,dbtp,db(top).toFixed(2),leak.toFixed(2)]);
  }
  if(write){
    mkdirSync(join(stage,'WAV',family),{recursive:true});
    writeFileSync(join(stage,file),bytes);
  }
  loudest=Math.max(loudest,db(top));
  hits.push(r);
  manifest.push({number:i+1,family,bank,id:slug,file,tip:entry.tip,limit:entry.limit||null,patch:p});
  // Mutating any returned control must not overwrite factory data.
  const original=JSON.stringify(p);
  p.channels[0].levels[0]=-1;p.channels[1].scan.time=-1;
  for(const key of ['a','b','c','fx','grind','stereo'])p[key][0]=-1;
  assert.equal(JSON.stringify(patchAt(i)),original);
}
console.log(voices.size,'different new stereo hits. Exact mono recovery. Max peak',loudest.toFixed(2),'dBFS.');
console.log('Worst PCM Side 0–240 Hz / broadband Mid',maxLeak.toFixed(2),'dB.');
if(meter)console.log('Highest true peak',Math.max(...meters.map(row=>row[3])),'dBTP.');
if(write){
  mkdirSync(join(stage,'panels'));
  for(const path of ['plus.html','panels/index.html'])copyFileSync(join(base,path),join(stage,path));
  const guide=readFileSync(join(base,'docs/PATCHES.md'),'utf8')
    .replaceAll('../../../prototypes/bambam-plus.html','plus.html')
    .replaceAll('../../../prototypes/bambam-fracas.html','panels/index.html');
  writeFileSync(join(stage,'PATCHES.md'),guide);
  writeFileSync(join(stage,'settings.json'),JSON.stringify(manifest,null,2)+'\n');
  if(meter)writeFileSync(join(stage,'meters.csv'),['Patch,Sound,Loop LUFS,True peak dBTP,Sample peak dBFS,Low Side vs total Mid dB',...meters.map(row=>row.join(','))].join('\n')+'\n');
  const order=manifest.map(s=>s.number+'  '+s.family+' / '+s.bank+' / '+s.patch.name+' · '+s.patch.bpm+' BPM'+(s.limit?' · LIMIT · '+s.limit:''));
  writeFileSync(join(stage,'zic-try.txt'),['BAMBAM · 60 one-shots','Open plus.html or panels/index.html and choose Browse 80. The original 20 sounds stay in both players.','All WAV files are single stereo hits. LIMIT marks a playable approximation.','',...order].join('\n')+'\n');
  // Two identical hits per sound, in library order. Preserve factory levels.
  const n=2*hits.reduce((s,r)=>s+r.audio.length,0);
  const mid=new Float32Array(n),side=new Float32Array(n);
  let offset=0;
  for(const r of hits)for(let k=0;k<2;k++){
    mid.set(r.audio,offset);side.set(r.side,offset);offset+=r.audio.length;
  }
  writeFileSync(join(stage,'audition.wav'),wav(mid,side));
  execFileSync('zip',['-q','-X','-r',stage+'.zip','.'],{cwd:stage});
  copyFileSync(stage+'.zip',join(base,'downloads/BAMBAM-60.zip'));
  console.log('Offline pack staged at',stage);
}
