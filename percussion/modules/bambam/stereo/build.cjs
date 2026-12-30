const fs=require('node:fs'),assert=require('node:assert/strict');
// Offline 64 HP routing comparison. Use --write to regenerate the page and AAC reel.
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const pages=path.resolve(__dirname,'../../../prototypes');
const deployed=path.resolve(pages,'../../rack/prototypes/percussion');
const name='bambam-stereo.html',reel='media/bambam-stereo.m4a';
const {main,compare,forceWet,examples,change}=require('./routes.cjs');
const parts=[],samples=[];
function pack(p,id,wet,full,channels){
 const variants=compare(p);
 const peak=variants.reduce((a,v)=>Math.max(a,...[v.left,v.right].map(buf=>buf.reduce((pk,x)=>Math.max(pk,Math.abs(x)),0))),0);
 const sets=variants.map(v=>{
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
   return {ratio:v.ratio,delta:v.delta,pcm};
 });
 assert.equal(sets[0].pcm[0],sets[1].pcm[0]);
 if(id===97)assert.deepEqual(sets,[sets[0],sets[0],sets[0]]);
 return {id,name:p.name,bank:wet===2?'Hats':id<=96?'Frenchcore':id<=112?'Gabber':'Brostep',
   n:wet===1?'B':'C',bpm:p.bpm,width:p.stereo[0],sets};
}
for(const [id,wet] of examples){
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
