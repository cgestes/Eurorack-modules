// Run from the checkout with node voices/prototypes/tests/forge-resonators.mjs
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const html=readFileSync(new URL('../forge-resonators.html',import.meta.url),'utf8');
const core=html.split('<script id="engine" type="text/plain">')[1].split('</script>')[0];
const sources=JSON.parse(html.split('const sources=')[1].split(';\nfunction wav(')[0]);
const {capture,excite,render,makePair}=Function('self',core+';return {capture,excite,render,makePair}')({});
assert.equal(sources.length,13);
let checks=0;
for(const src of sources){
 for(const shot of [false,true]){
  const t=capture(src,shot),args=[t,src.initial,src.route,src.sign],stock=excite(0,...args);
  if(src.p){
   const start=t.send.length-t.n;
   for(let j=0;j<t.n;j++){
    const i=start+j;
    assert.equal(stock.out[j],t.reference[i],src.name+' return');
    const mix=t.dry[i]+stock.blend[j]*(stock.out[j]-t.dry[i]);
    assert(Math.abs(t.sum[i]-mix)<1e-6,src.name+' wet blend');
   }
  }
  for(let m=0;m<5;m++){
   const r=render(m,...args,true,stock);
   for(const {audio,rms,peak} of [r.dry,r.wet,r.mix]){
    assert.equal(audio.length,t.n);
    assert(rms>0&&peak<=.91001,src.name+' '+m);
    assert(audio.every(x=>Math.abs(x)<=.91001));
    assert.equal(audio.at(-1),shot?0:audio[0]);
   }
   if(!src.p)assert(Math.abs(r.wet.rms-(src.type==='tap'?.022:.040))<1e-6);
   // Delays have a gap, mode and filter banks respond immediately.
   assert.equal(r.ir.findIndex(x=>Math.abs(x)>1e-9)===0,m>=2);
   if(src.id===109&&m===0){
    // Isolate both first arrivals on the static Water tower impulse.
    for(const [left,right,ms] of [[100,0,21.6],[0,100,14.4]]){
     const pair=makePair(0,0);
     pair.set(...r.freq,94,91,52);
     let index=0;
     while(index<1200&&!pair.tick(index?0:.25,left,right))index++;
     assert(Math.abs(index/48-ms)<.05);
    }
   }
   checks++;
  }
 }
}
// Silence, feedback at both signs and extremes of pitch during a tail.
for(let m=0;m<5;m++)for(let route=0;route<3;route++){
 const pair=makePair(m,route);
 for(let i=0;i<96000;i++){
  if(i%600===0){
   const high=i%1200===0;
   pair.set(high?5000:26,high?26:5000,high?-100:100,100,high?100:0);
  }
  const y=pair.tick(i%1024?0:.9,100,100);
  assert(Math.abs(y)<100);
 }
 assert.equal(Math.abs(pair.tick(1,0,0)),0);
}
console.log(checks+' source, playback and model combinations passed. Both stock returns and blends match Forge.');
