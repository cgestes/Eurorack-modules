// The stereo study plays one hit. Keep that window for the published measurements,
// including texture-only patches which can fill extra beats in the player loop.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {compare,examples,forceWet,main,change}=require('../stereo/routes.cjs');
// Sum whole-hit energy at 1 Hz intervals through 240 Hz, as in firmware/check.mjs.
// Use the actual L/R outputs, independent of the engine's internal Side stem.
function bassLeak({left,right,audio}){
 const side=left.map((l,i)=>(l-right[i])/2);
 let low=0;
 for(let f=0;f<=240;f++){
   const k=2*Math.cos(2*Math.PI*f/main.rate);
   let a=0,b=0;
   for(let i=0;i<side.length;i++){const y=side[i]+k*a-b;b=a;a=y}
   low+=Math.max(0,a*a+b*b-k*a*b)*(f?2:1);
 }
 return 10*Math.log10(low/main.rate/audio.reduce((s,v)=>s+v*v,0));
}
function measurements(){
 const wetLane=new Map(examples);
 const worst=[-Infinity,-Infinity,-Infinity];
 const measure=p=>compare(p).map((render,i)=>{
   // The live single-pass implementation must reproduce the pre-existing
   // independent L/R experiment with the lever on and the link at zero.
   if(i===2){
     const live=main.renderMix({...p,stereoFX:true});
     for(const k of ['audio','side','left','right'])assert.deepEqual(live[k],render[k],p.name+' '+k);
   }
   const leak=bassLeak(render);
   assert(leak < -65,p.name+' route '+i+' low Side '+leak);
   worst[i]=Math.max(worst[i],leak);
   return [render.ratio,render.delta];
 });
 const data=Array.from({length:128},(_,i)=>{
   const p=main.patchAt(i),lane=wetLane.get(i+1);
   const factory=measure(p);
   if(lane===undefined)return {factory};
   forceWet(p,lane);
   return {factory,lane,wet:measure(p)};
 });
 console.log('Worst Side through 240 Hz / total Mid (dB) for Current, Parallel, Stereo FX',worst.map(n=>n.toFixed(2)));
 return data;
}
// Probe the two real detector inputs with an isolated voice. Verify the sample
// streams, including both band filters, rather than looking for knob names.
function checkSag(){
 const raw=fs.readFileSync(path.resolve(__dirname,'../../../prototypes/bambam-widths.html'),'utf8').split('<script id="synth">')[1].split('</script>')[0];
 let taps;
 const recordSag=(k,v)=>{(taps[k]??=[]).push(v);return v};
 let src=change(raw,'input=sagIn?', "recordSag('raw',rawF);input=sagIn?");
 src=change(src,'const sagF=!stereoWet','const stageF=!stereoWet');
 src=change(src,'const sagIn=p.sagRoute',"const sagF=stageF?x=>stageF(recordSag('F',x)):null;const sagIn=p.sagRoute");
 src=change(src,'const sagG=grind?sagStage(p.sag,p.sagUs):null;', "const stageG=grind?sagStage(p.sag,p.sagUs):null,sagG=stageG?x=>stageG(recordSag('G',x)):null;");
 src=change(src,'const driven=sagDrive?', "recordSag('folded',folded);const driven=sagDrive?");
 src=change(src,'hot=heat(sagDrive?', "recordSag('folded',ramped);hot=heat(sagDrive?");
 const {patchAt,render,filter,driveProfiles,sagStage}=Function('recordSag',src+';return {patchAt,render,filter,driveProfiles,sagStage}')(recordSag);
 const p=patchAt(16);
 p.on=[false,true,false];p.send=[false,true,false];
 p.channels[1].grind=true;p.channels[1].levels=[0,80,80];
 Object.assign(p,{sag:95,sagUs:11000,ramp:[74,17,60,800,15,-9]});
 p.fx[5]=p.grind[5]=64;
 assert.equal(sagStage(0,p.sagUs),null);
 const run=opts=>{taps={};return render({...p,...opts}).send};
 for(const splitGrind of [false,true]){
   const g=run({splitGrind,bypass:true});
   const off=run({splitGrind,bypass:true,sag:0});
   assert(g.some((x,i)=>x!==off[i]));
   assert(!taps.F&&!taps.G);
   for(const fonderie of [false,true]){
     const outputs=[];
     for(const sagRoute of [0,1,2]){
       const opts={splitGrind,fonderie,sagRoute};
       const both=run(opts);
       assert.deepEqual(taps.G,taps.raw);
       const bp=fonderie?filter('bp',p.ramp[3],driveProfiles[p.profile][2]):filter('bp',p.fx[3],2.1);
       assert.deepEqual(taps.F,[taps.raw,taps.folded,taps.folded.map(bp)][sagRoute]);
       const f=run({...opts,muteGrind:true});
       outputs.push(f);
       assert(!taps.G);
       assert.deepEqual(run({...opts,bypass:true}),g);
       assert(!taps.F);
       assert.deepEqual(run({...opts,bypass:true,sag:0}),off);
       assert(both.every((x,i)=>Math.abs(x-g[i]-f[i])<1e-6));
     }
     for(const [a,b] of [[0,1],[0,2],[1,2]])assert(outputs[a].some((x,i)=>x!==outputs[b][i]));
   }
 }
 console.log('SAG inputs and summed returns passed for 2 folders × 2 grinders × 3 positions. Zero bypassed.');
}
module.exports={measurements,checkSag};
if(require.main===module){
 checkSag();
 const bank=measurements();
 console.log('128 factory patches. Changed Mid with stereo FX',bank.filter(x=>x.factory[2][1]!=null).length);
 console.log('Full Dist',bank.filter(x=>x.wet).map(x=>x.wet.flat()));
}
