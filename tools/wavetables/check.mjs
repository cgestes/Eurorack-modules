// Test the oscillator in isolation, before FM, nonlinear processing or effects.
import assert from 'node:assert/strict';
import {banks} from './banks.mjs';
const {zicSize:N,zicCycles,zicWave}=Function(banks('forge')+';return {zicSize,zicCycles,zicWave}')();
const test=zicCycles(2,(_,a,b)=>{
 for(const h of [1,2,4,8,16,32,64,128,256]){a[h]=.025;b[h]=-.05}
});
const part=(harmonic,d)=>{
 let re=0,im=0;
 for(let j=0;j<N;j++){
  const phi=2*Math.PI*harmonic*j/N;
  const x=zicWave(test,1,.75,j/N,d);
  re+=x*Math.cos(phi);im-=x*Math.sin(phi);
 }
 return 2*Math.hypot(re,im)/N;
};
const amplitude=Math.hypot(.05,.1);
for(const n of [2,4,8,16,32,64,128,256]){
 assert(Math.abs(part(n,.36/n)-amplitude)<1e-7);
 assert(Math.abs(part(n,.42/n)-.5*amplitude)<1e-7);
 assert(part(n,.48/n)<1e-7);
 assert(part(n,-.48/n)<1e-7);
 assert(Math.abs(part(n/2,.48/n)-amplitude)<1e-7);
}
for(const player of ['forge','bambam']){
 const {zicBank,zicPacked}=Function(banks(player)+';return {zicBank,zicPacked}')();
 const steps=player==='forge'?32:64;
 assert.equal(Object.keys(zicPacked).length,10);
 for(const name of Object.keys(zicPacked)){
  const rows=zicBank(name,steps).at(-1);
  let live=0;
  for(let i=0;i<=steps;i++){
   let peak=0,sum=0;
   for(const v of rows.subarray(i*N,(i+1)*N)){
    peak=Math.max(peak,Math.abs(v));sum+=v;
   }
   assert(peak<1.001&&Math.abs(sum/N)<1e-7,name);
   if(peak>.02)live++;
  }
  // Talk contains speech gaps. Kick Steps ends in a near-silent decay.
  const active={'Talk Formants':28,'Kick Steps Free':59};
  assert.equal(live,active[name]??steps+1,name);
 }
}
console.log('20 bank loads · DC, peaks, gaps · 2–256 partials at full gain, midpoint and cutoff');
