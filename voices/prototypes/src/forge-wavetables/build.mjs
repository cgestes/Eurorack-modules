// Rebuild the offline listening page from the live instrument. Store settings,
// scan traces and loudness offsets. The browser renders the loops locally.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
const path=file=>new URL(file,import.meta.url);
const read=file=>readFileSync(path(file),'utf8');
const forge=read('../../forge.html');
const core=forge.split('<script id="core">')[1].split('</script>')[0];
const recipes='const recipes=['+forge.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {scenes,patch,applyRecipe,engine,backing,printLoop,wav,waveNames,routeTo,BANK_A,BANK_B,SHAPE_B}=Function(core+recipes+
 ';return {scenes,patch,applyRecipe,engine,backing,printLoop,wav,waveNames,routeTo,BANK_A,BANK_B,SHAPE_B}')();
function loudness(x){
 const r=spawnSync('ffmpeg',['-hide_banner','-nostats','-i','-','-filter:a','ebur128=framelog=verbose','-f','null','-'],{input:wav(x)});
 assert.equal(r.status,0);
 return +r.stderr.toString().match(/I:\s+(-?[.\d]+) LUFS/)[1];
}
function trace(p,b,id){
 const e=engine(p,b),loop=new Float32Array(b.n);
 e.step(loop); // same two-bar warmup as printLoop
 let start=0;
 return Array.from({length:512},(_,j)=>{
  const end=Math.ceil(b.n*(j+1)/512);
  e.step(loop.subarray(start,end));start=end;
  return +((e.info().k[id])/100).toFixed(4);
 });
}
const reel=[];
const items=[0,2,3].map((scene,route)=>{
 const p=applyRecipe(patch(),route+14),b=backing(scene);
 const shape=route?SHAPE_B:0,bank=route?BANK_B:BANK_A;
 p.scene=scene;p.monitor=6;p.trim=0;
 const scan=[],gains=[];
 for(const moving of [false,true]){
  const q=structuredClone(p);
  if(!moving)routeTo(q,shape).src=0;
  scan.push(trace(q,b,shape));
  for(let id=1;id<waveNames.length;id++){
   q.knobs[bank]=id;
   const x=printLoop(q,b),db=+(-22-loudness(x)).toFixed(1);
   assert(x.every(v=>Math.abs(v*10**(db/20))<1));
   gains.push(db);
   if(moving&&(id===1||id===route+2))reel.push(x.map(v=>v*10**(db/20)));
  }
 }
 return {scene:scenes[scene].name,target:route?'B':'A',patch:p,scan,gains,shape,bank};
});
const out='../../forge-wavetables.html';
const page=read('page.html').replace('__CORE__',()=>core).replace('__ITEMS__',()=>JSON.stringify(items));
if(process.argv.includes('--check'))assert(read(out)===page,'Run the wavetable builder to refresh the listening page.');
else {
 writeFileSync(path(out),page);
 const samples=new Float32Array(reel.reduce((n,x)=>n+x.length,0));
 let offset=0;
 for(const x of reel){samples.set(x,offset);offset+=x.length}
 writeFileSync(path('../../media/forge-wavetables.wav'),wav(samples));
}
console.log('Forge listening page · 3 signal paths,',waveNames.length-1,'banks, 2 motion settings');
