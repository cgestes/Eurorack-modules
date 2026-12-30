// Render the three paths from the same 64 HP synth for the listening test and signal guide.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const pages=path.resolve(__dirname,'../../../prototypes');
const raw=fs.readFileSync(path.join(pages,'bambam-widths.html'),'utf8').split('<script id="synth">')[1].split('</script>')[0];
const api=code=>Function(code+';return {patchAt, render, renderMix, spread, matrix, rate, soundNames}')();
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
 const [la,lb,lc]=p.channels.map(q=>p.sign*(q.fxSide??100)*.01);
 const [wa,wb,wc]=p.channels.map(q=>layerSide({...q,direct:true,levels:[100]}));
 const [sa,sb,sc]=p.muteSide?`);
lr=change(lr,'const rawF=xa*a.m+xb*srcB+xc*c.m;',`
 const Afx=a.m+la*(a.s+(wa?wa(a.m):0));
 const Bfx=bass.m+lb*(bass.s+(wb?wb(bass.m):0));
 const Cfx=c.m+lc*(c.s+(wc?wc(c.m):0));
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

// Index and voice used for the fully wet pass in the listening study.
const examples=[[124,1],[86,1],[26,2],[93,1],[97,1],[113,1]];
function compare(p){
 // Keep the first two reference paths mono even on stereo factory sounds.
 // Independent passes can verify each scaled send with the link open. A linked
 // detector needs both channels at once, as in the actual player.
 const mono={...p,stereoFX:false};
 const separate=twin(mono);
 const open=main.renderMix({...p,stereoFX:true,sagLink:0});
 for(const k of ['audio','side','left','right'])assert.deepEqual(open[k],separate[k],p.name+' '+k);
 const variants=[main.renderMix(mono),hold.renderMix(mono),p.sagLink?main.renderMix({...p,stereoFX:true}):separate];
 const base=variants[0].audio;
 assert.deepEqual(base,variants[1].audio);
 return variants.map(v=>{
   const m=avg(v.left,v.right);
   assert(rms(diff(m,v.audio))<1e-7);
   return {...v,ratio:round(dB(v.side,v.audio)),delta:round(dB(diff(v.audio,base),base))};
 });
}
module.exports={main,compare,forceWet,examples,change};
