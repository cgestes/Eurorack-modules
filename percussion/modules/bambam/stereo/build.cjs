const fs=require('node:fs'),assert=require('node:assert/strict');
// Offline 64 HP routing comparison. Use --write to regenerate the page and AAC reel.
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const pages=path.resolve(__dirname,'../../../prototypes');
const deployed=path.resolve(pages,'../../rack/prototypes/percussion');
const name='bambam-stereo.html',reel='media/bambam-stereo.m4a';
const raw=fs.readFileSync(path.join(pages,'bambam-widths.html'),'utf8').split('<script id="synth">')[1].split('</script>')[0];
const api=code=>Function(code+';return {patchAt, render, renderMix, spread, matrix, rate}')();
const main=api(raw);
assert.equal(main.rate,48000);
function change(src,from,to){
 assert(src.includes(from)&&src.indexOf(from)===src.lastIndexOf(from),'Review hook '+from);
 return src.replace(from,to);
}
// Hold the gain on BOTH direct side components at the route trim, independently of the wet balance.
// For this test use the active route maximum at the selected balance.
let pre=change(raw,'const [sa,sb,sc]=p.muteSide?[]:p.channels.map(layerSide);',`
 const [la,lb,lc]=[Math.max(ma,xa,ga),Math.max(mb,xb,gb),Math.max(mc,xc,gc)];
 const [sa,sb,sc]=p.muteSide?[]:p.channels.map(q=>layerSide({...q,direct:true,levels:[100]}));`);
pre=change(pre,'q.stack&&q.direct','q.stack');
pre=change(pre,'.93*ma*a.s+.84*mb*bass.s+.52*mc*c.s','.93*la*a.s+.84*lb*bass.s+.52*lc*c.s');
for(const c of 'abc')pre=change(pre,'*m'+c+'*s'+c+'(', '*l'+c+'*s'+c+'(');
const hold=api(pre);
// Independent left and right passes: add/subtract per-voice unison difference and phase side
// into the sends *only*, before the unchanged SAG/shape/drive/return path. Use B before sine correction.
let lr=change(raw,'const [sa,sb,sc]=p.muteSide?',`
 const [wa,wb,wc]=p.channels.map(q=>layerSide({...q,direct:true,levels:[100]}));
 const [sa,sb,sc]=p.muteSide?`);
lr=change(lr,'const rawF=xa*a.m+xb*srcB+xc*c.m;',`
 const L=p.sign;
 const Afx=a.m+L*(a.s+(wa?wa(a.m):0));
 const Bfx=bass.m+L*(bass.s+(wb?wb(bass.m):0));
 const Cfx=c.m+L*(c.s+(wc?wc(c.m):0));
 const rawF=xa*Afx+xb*Bfx+xc*Cfx;`);
lr=change(lr,'const inputG=ga*a.m+gb*bass.m+gc*c.m;', 'const inputG=ga*Afx+gb*Bfx+gc*Cfx;');
const stereo=api(lr);
const combine=(a,b,f)=>Float32Array.from(a,(v,i)=>f(v,b[i]));
const avg=(a,b)=>combine(a,b,(x,y)=>(x+y)*.5);
const diff=(a,b)=>combine(a,b,(x,y)=>x-y);
const rms=a=>Math.sqrt(a.reduce((s,v)=>s+v*v,0)/a.length);
const dB=(a,b)=>20*Math.log10(rms(a)/rms(b));
const round=v=>Number.isFinite(v)?+v.toFixed(2):null;
function twin(p){
 const l=stereo.render({...p,sign:1}),r=stereo.render({...p,sign:-1});
 const audio=avg(l.audio,r.audio),send=avg(l.send,r.send);
 const local=combine(l.send,r.send,(x,y)=>(x-y)*.5);
 if(l.localSide)for(let i=0;i<local.length;i++)local[i]+=l.localSide[i];
 const wide=main.spread(send,p.stereo[1],l.unison,local);
 return {audio,...main.matrix(audio,wide,p.stereo[0])};
}
function forceWet(p,j){
 const q=p.channels[j],f=p.send[j]?q.levels[1]:0,g=q.grind?q.levels[2]:0,d=q.direct?q.levels[0]:0,
 wet=Math.max(f,g),trim=Math.max(d,wet);
 assert(wet);
 if(j===1)q.subLevel??=d;
 q.direct=false;q.levels=[0,f*trim/wet,g*trim/wet];
}
const parts=[],samples=[];
function pack(p,id,wet,full,channels){
 const variants=[main.renderMix(p),hold.renderMix(p),twin(p)];
 const base=variants[0].audio;
 assert.deepEqual(base,variants[1].audio);
 const peak=variants.reduce((a,v)=>Math.max(a,...[v.left,v.right].map(buf=>buf.reduce((pk,x)=>Math.max(pk,Math.abs(x)),0))),0);
 const sets=variants.map(v=>{
   const m=avg(v.left,v.right);
   assert(rms(diff(m,v.audio))<1e-7);
   const ratio=dB(v.side,v.audio),delta=dB(diff(v.audio,base),base);
   const n=v.audio.length;
   const mid=Buffer.alloc(n*2),side=Buffer.alloc(n*2),stereo=Buffer.alloc(n*4);
   for(let j=0;j<n;j++){
     // Use the same headroom across the three routings. The mono null survives quantisation.
     const a=Math.round(28200*v.audio[j]/peak),b=Math.round(28200*v.side[j]/peak);
     mid.writeInt16LE(a,2*j);side.writeInt16LE(b,2*j);
     stereo.writeInt16LE(a+b,4*j);stereo.writeInt16LE(a-b,4*j+2);
   }
   if(full){
     // Integer loops at the native tempo, with a pause before each two-second boundary.
     const slot=Buffer.alloc(2*48000*4),hits=Math.floor(1.86*48000/n);
     assert(hits>=4);
     for(let j=0;j<hits;j++)stereo.copy(slot,j*stereo.length);
     samples.push(slot);
   }
   // Deduplicate repeated Mid or Side stems within this patch, including the control case.
   const pcm=[mid,side].map(channel=>{
     const s=channel.toString('base64');
     if(!channels.has(s))channels.set(s,channels.size);
     return channels.get(s);
   });
   return {ratio:round(ratio),delta:round(delta),pcm};
 });
 assert.equal(sets[0].pcm[0],sets[1].pcm[0]);
 if(id===97)assert.deepEqual(sets,[sets[0],sets[0],sets[0]]);
 return {id,name:p.name,bank:wet===2?'Hats':id<=96?'Frenchcore':id<=112?'Gabber':'Brostep',
   n:wet===1?'B':'C',bpm:p.bpm,width:p.stereo[0],sets};
}
for(const [id,wet] of [[124,1],[86,1],[26,2],[93,1],[97,1],[113,1]]){
 const p=main.patchAt(id-1),channels=new Map();
 const pair=[pack(p,id,wet,false,channels)];
 forceWet(p,wet);
 pair.push(pack(p,id,wet,true,channels));
 const partsJSON=JSON.stringify(pair).replaceAll('<','\\u003c');
 parts.push('<script>addPatch('+partsJSON+', [\n'+[...channels.keys()].map(s=>JSON.stringify(s)).join(',\n')+'\n])</script>');
}
const template=fs.readFileSync(path.join(__dirname,'player.html'),'utf8');
const playback=fs.readFileSync(path.resolve(pages,'../shared/bambam/playback.js'),'utf8');
const player=change(template,'/* AUDIO SESSION */',()=>playback);
const html=change(player,'<!-- PATCHES -->',()=>parts.join('\n'));
const source=path.join(pages,name);
const audio=path.join(pages,reel);
const copy=path.join(deployed,reel);
if(process.argv.includes('--write')){
 fs.mkdirSync(path.dirname(copy),{recursive:true});
 // AAC is only used for the separate, script-free listening reel.
 execFileSync('ffmpeg',['-v','error','-y','-f','s16le','-ar','48000','-ac','2','-i','pipe:0',
  '-c:a','aac','-b:a','256k','-movflags','+faststart','-metadata',
  'title=BAMBAM · Current / Parallel / Stereo FX',audio],{input:Buffer.concat(samples)});
 fs.copyFileSync(audio,copy);
 fs.writeFileSync(source,html);
}else{
 assert(fs.readFileSync(source,'utf8')===html,'Stale stereo page. Run build.cjs --write.');
 assert(fs.readFileSync(audio).equals(fs.readFileSync(copy)),'Stale Rackapp audio');
}
console.log('6 patches × 2 balances × 3 routes, 48 kHz. All parallel Mid signals match.');
