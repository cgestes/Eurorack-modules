// Check both factory banks. With a destination, export a listening pack.
// The renderers come from the actual standalone instruments.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
const file=path=>new URL(path,import.meta.url);
const read=path=>readFileSync(file(path),'utf8');
const bam='../../percussion/prototypes/bambam-widths.html',forge='../../voices/prototypes/forge.html';
const block=(html,id)=>html.split('<script id="'+id+'">')[1].split('</script>')[0];
const evaluate=(code,fields)=>Function(code+';return {'+fields+'}')();
const b=evaluate(block(read(bam),'synth'),'soundId,soundNames,notes,patchAt,renderMix,wav,firstWaveSound,pitchedShapes,brownShape,zicPacked');
const page=read(forge);
const f=evaluate(block(page,'core')+'const recipes=['+page.split('const recipes=[')[1].split('let P=applyRecipe')[0],
 'listeningPatch,recipes,scenes,waveNames,printLoop,backing,wav,BANK_A,BANK_B,SHAPE_B,zicPacked');
const out=process.argv[2],rows=[],buffers=[];
if(out){
 mkdirSync(join(out,'WAV'),{recursive:true});
 for(const path of [bam,forge])copyFileSync(file(path),join(out,path.split('/').pop()));
}
const norm=x=>Math.sqrt(x.reduce((s,v)=>s+v*v,0));
const diff=(a,b)=>20*Math.log10(norm(a.map((x,i)=>x-b[i]))/norm(a));
const peak=x=>x.reduce((s,v)=>Math.max(s,Math.abs(v)),0);
function meter(wav){
 const r=spawnSync('ffmpeg',['-hide_banner','-nostats','-i','-','-filter:a','ebur128=peak=true:framelog=verbose','-f','null','-'],{input:wav});
 assert.equal(r.status,0,'FFmpeg is required for the listening pack');
 const text=r.stderr.toString();
 return [+text.match(/I:\s+(-?[.\d]+) LUFS/)[1],+text.match(/Peak:\s+(-?[.\d]+) dBFS/)[1]];
}
function add(row,raw,changed,fixed,bytes,measure){
 assert(peak(raw)<1&&norm(raw)>1,row.name);
 const bankDb=diff(raw,changed),scanDb=diff(raw,fixed);
 assert(bankDb>-18,row.name+' · weak bank '+bankDb);
 assert(scanDb>-26,row.name+' · weak scan '+scanDb);
 assert(!buffers.some(x=>x.equals(bytes)),row.name+' repeats another render');
 buffers.push(bytes);
 if(out){
  const [lufs,tp]=meter(measure??bytes);
  assert(lufs>-26&&lufs<-13&&tp<0,row.name+' '+lufs+' LUFS '+tp+' dBTP');
  const filename=row.module+' '+row.number+' - '+row.table+' - '+row.name+'.wav';
  writeFileSync(join(out,'WAV',filename),bytes);
  Object.assign(row,{lufs,tp,filename});
 }
 rows.push({...row,bankDb:+bankDb.toFixed(1),scanDb:+scanDb.toFixed(1)});
}
assert.equal(b.firstWaveSound,184);
assert.equal(b.soundNames.length,204);
assert.equal(f.recipes.length,180);
for(let n=0;n<20;n++){
 const i=b.firstWaveSound+n,layer=n%2,p=b.patchAt(i),q=p.channels[layer],reply=p.channels[1-layer];
 const table=b.pitchedShapes[q.shape];
 assert(q.shape>b.brownShape&&q.scan.mode!=='hold'&&q.scan.start!==q.scan.end,p.name);
 assert.equal(reply.scan.target,q.shape);
 const original=b.renderMix(p),other=structuredClone(p),fixed=structuredClone(p);
 other.channels[layer].shape=0;
 Object.assign(other.channels[layer].scan,{mode:'hold',start:0});
 fixed.channels[layer].scan.mode='hold';
 const {audio,side,left,right}=original;
 assert(peak(left)<.981&&peak(right)<.981&&norm(side)>0,p.name);
 assert(audio.every((v,j)=>Math.abs(v-(left[j]+right[j])*.5)<1e-6),p.name+' mono');
 const repeat=x=>Float32Array.from({length:8*x.length},(_,j)=>x[j%x.length]);
 add({module:'BAMBAM',number:i+1,name:p.name,table,role:layer?'Bass B':'Punch A',bpm:p.bpm,
  url:'bambam-widths.html#'+b.soundId(i),tip:b.notes[i]},audio,b.renderMix(other).audio,b.renderMix(fixed).audio,
  Buffer.from(b.wav(audio,side)),out?Buffer.from(b.wav(repeat(audio),repeat(side))):null);
}
for(let n=0;n<20;n++){
 const i=160+n,p=f.listeningPatch(i),[title,,,tip,,{slug,group}]=f.recipes[i];
 const layer=n%2,id=layer?f.BANK_B:f.BANK_A,shape=layer?f.SHAPE_B:0;
 const scene=f.scenes[p.scene],bank=f.backing(p.scene),table=f.waveNames[p.knobs[id]];
 assert.equal(group,'Wavetables');
 assert.equal(title.split(' · ')[0],table);
 const slot=p.motion.routes.findIndex(r=>r.dest===shape&&r.src&&r.depth);
 assert(slot!==-1,title);
 const original=f.printLoop(p,bank),other=structuredClone(p),fixed=structuredClone(p);
 // Catch a short one-shot envelope accidentally silencing the second bar.
 assert(norm(original.subarray(original.length/2))>norm(original)*.1,title+' · missing second bar');
 other.knobs[id]=1;fixed.motion.routes[slot].src=0;
 const role=layer?p.knobs[27]?'A × B':p.knobs[3]?'B → A':'Oscillator B':'Carrier A';
 add({module:'Forge',number:i+1,name:title.split(' · ')[1],table,role,bpm:scene.bpm,scene:scene.name,
  url:'forge.html#'+slug,tip},original,f.printLoop(other,bank),f.printLoop(fixed,bank),Buffer.from(f.wav(original)));
}
for(const [module,api] of [['BAMBAM',b],['Forge',f]]){
 const current=rows.filter(x=>x.module===module);
 assert.deepEqual(current.map(x=>x.table),Object.keys(api.zicPacked).flatMap(name=>[name,name]));
 assert.equal(new Set(current.map(r=>r.url)).size,20);
 console.log(module,current.length,'programs · weakest source / scan changes in dB relative to output',
  Math.min(...current.map(x=>x.bankDb)),Math.min(...current.map(x=>x.scanDb)));
}
if(out){
 writeFileSync(join(out,'presets.json'),JSON.stringify(rows,null,2)+'\n');
 writeFileSync(join(out,'zic-try.txt'),rows.map(r=>[r.module,r.number,r.table,r.role,r.name,r.bpm+' BPM',r.url].join(' · ')).join('\n')+'\n');
 const data=rows.map((r,i)=>({...r,wav:buffers[i].toString('base64')}));
 writeFileSync(join(out,'index.html'),read('audition.html').replace('__TAKES__',()=>JSON.stringify(data)));
}
