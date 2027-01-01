// The same audio and the same control-rate trajectory drive every candidate.
// Preserve CV by adding the user's change to the captured knob curve.
const indices=[12,13,14,15,32,33,40,34];
function capture(src,shot){
 if(!src.p){
  const n=2*SR,send=new Float64Array(n);
  if(src.type==='kick')send.set(kickAt(scenes[0],false).subarray(0,n));
  else{
   let seed=76254;
   for(let i=0;i<2400;i++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    send[i]=(seed/2147483648-1)*Math.exp(-i/210);
   }
  }
  return {n,dry:send,send,src,shot};
 }
 const p=structuredClone(src.p),s=scenes[p.scene];
 const b=backing(p.scene,shot?{...s,once:true,kick:[0],notes:[[0,2,0]],chokes:[]}:s);
 const n=b.n,len=shot?n:2*n,make=()=>new Float64Array(len);
 const osc=make(),dry=make(),send=make(),reference=make(),sum=make(),rows=new Float64Array(Math.ceil(len/12)*9);
 p.record=(j,d,x,echo,mix,root,k,rawA)=>{
  osc[j]=rawA;dry[j]=d;send[j]=x;reference[j]=echo;sum[j]=mix;
  if(!(j%12)){
   const at=j/12*9;
   rows[at]=root;
   for(let i=0;i<8;i++)rows[at+i+1]=k[indices[i]];
  }
 };
 // Let the oscillator, CV and resonators settle for one pattern.
 engine(p,b).step(new Float32Array(len));
 return {n,osc,dry,send,rows,reference,sum,src,shot};
}
function tune(pair,root,v,sign){
 const f1=clip(root*2**(v[0]/12),26,5000);
 const f2=clip(root*2**(v[0]/12+v[4]/1200),26,5000);
 pair.set(f1,f2,sign*v[1],v[5],v[2]);
 return [f1,f2];
}
function excite(model,take,values,route,sign){
 const {n,send,rows,src}=take,begin=send.length-n;
 const pair=makePair(model,route),out=new Float64Array(n),blend=new Float32Array(n);
 const delta=values.map((v,i)=>v-src.initial[i]),v=values.slice();
 tune(pair,src.hz,v,sign);
 for(let j=0;j<send.length;j++){
  if(rows&&!(j%12)){
   const at=j/12*9;
   for(let h=0;h<8;h++){
    const [,lo,hi]=control[indices[h]];
    v[h]=clip(rows[at+h+1]+delta[h],lo,hi);
   }
   tune(pair,rows[at],v,sign);
  }
  const sample=pair.tick(send[j],v[6],v[7]);
  if(j<begin)continue;
  out[j-begin]=sample;blend[j-begin]=v[3]*.01;
 }
 return {out,blend};
}
// K-weighted RMS for the whole clip at 48 kHz. No programme gating.
// The peak constraint takes precedence over matching on transient sounds.
function measure(samples){
 let x1=0,x2=0,y1=0,y2=0,z1=0,z2=0,energy=0,peak=0;
 for(let i=0;i<samples.length;i++){
  const x=samples[i];
  peak=Math.max(peak,Math.abs(x));
  const y=1.53512485958697*x-2.69169618940638*x1+1.19839281085285*x2+1.69065929318241*y1-.73248077421585*y2;
  const z=y-2*y1+y2+1.99004745483398*z1-.99007225036621*z2;
  x2=x1;x1=x;y2=y1;y1=y;z2=z1;z1=z;
  energy+=z*z;
 }
 return {peak,rms:Math.sqrt(energy/samples.length)};
}
function listen(samples,targetRMS,shot){
 const {rms,peak}=measure(samples);
 const gain=Math.min(.91/Math.max(1e-10,peak),targetRMS?Math.min(64,targetRMS/Math.max(1e-10,rms)):.25);
 const audio=new Float32Array(samples.length);
 for(let j=0;j<audio.length;j++)audio[j]=samples[j]*gain;
 // De-click the loop seam without fading out the next attack. One-shots
 // taper to silence. The probe and the reference comparison stay untouched.
 const target=shot ? 0 : audio[0];
 audio[audio.length-1]=target;
 for(let i=1;i<144;i++){
  const j=audio.length-1-i;
  audio[j]+=(target-audio[j])*(.5+.5*Math.cos(Math.PI*i/144));
 }
 return {audio,gain,peak:peak*gain,rms:rms*gain};
}
function render(model,take,values,route,sign,match,stock){
 const {n,dry,send,src}=take,begin=send.length-n;
 const {out,blend}=model===0?stock:excite(model,take,values,route,sign);
 const raw=dry.subarray(begin);
 // A separate stationary impulse probe, with the note and CV frozen.
 const probe=makePair(model,route),freq=tune(probe,src.hz,values,sign);
 const ir=new Float32Array(32768);
 for(let i=0;i<ir.length;i++)ir[i]=probe.tick(i?0:.25,values[6],values[7]);
 return {...monitors(take,raw,out,blend,stock.out,match),ir,freq};
}
function monitors(take,raw,out,blend,reference,match){
 const {n,src}=take;
 const wet=measure(out).rms,ref=measure(reference).rms;
 const scale=match&&wet>1e-9&&ref>1e-9?clip(ref/wet,.03125,32):1;
 const mix=new Float64Array(n);
 for(let i=0;i<n;i++){
  const amount=typeof blend==='number'?blend:blend[i];
  mix[i]=amount===0?raw[i]:amount===1?out[i]*scale:raw[i]+amount*(out[i]*scale-raw[i]);
 }
 // The unaccompanied test strikes have a much higher crest factor.
 const target=src.type==='tap' ? .022 : src.type==='kick' ? .040 : take.shot ? .050 : .068;
 const monitor=x=>listen(x,match?target:0,take.shot);
 return {mix:monitor(mix),dry:monitor(raw),wet:monitor(out),scale};
}

// The Body comparison starts at the dry split (or the gated A socket).
// Skip patch-specific tank CV and return levels. Keep note movement, the
// oscillator modulation and the warm-up pass identical across all designs.
function renderBody(type,take,values,soloA,match){
 const [tune,shape,pressure,mix]=values;
 const {n,rows,src}=take,input=soloA&&take.osc?take.osc:take.dry;
 const begin=input.length-n,dry=input.subarray(begin),out=new Float64Array(n);
 const processor=bodyProcessor(type,shape*.01,pressure*.01);
 const ratio=2**(tune/12);
 let previous=-1,peakAt=0;
 for(let j=0;j<input.length;j++){
  if(j%12===0){
   const f=clip((rows?rows[j/12*9]:src.hz)*ratio,26,5000);
   if(f!==previous||type==='throat')processor.tune(f);
   previous=f;
  }
  const sample=processor.tick(input[j]);
  if(j<begin)continue;
  const i=j-begin;
  out[i]=sample;
  if(Math.abs(dry[i])>Math.abs(dry[peakAt]))peakAt=i;
 }
 // Center the spectral window on the same input transient for all modes.
 return {...monitors(take,dry,out,mix*.01,dry,match),peakAt};
}
let lastSource,take,stock,lastRevision;
self.onmessage=({data})=>{
 const {src,shot,revision,model,values,route,sign,match,bodyType,soloA}=data;
 const key=src.name+shot;
 if(lastSource!==key){
  take=capture(src,shot);
  lastSource=key;
 }
 if(bodyType){
  const result=renderBody(bodyType,take,values,soloA,match);
  self.postMessage({model,revision,result},[result.dry.audio.buffer,result.wet.audio.buffer,result.mix.audio.buffer]);
  return;
 }
 if(lastRevision!==revision){
  stock=excite(0,take,values,route,sign);
  lastRevision=revision;
 }
 const result=render(model,take,values,route,sign,match,stock);
 self.postMessage({model,revision,result},[result.ir.buffer,result.dry.audio.buffer,result.wet.audio.buffer,result.mix.audio.buffer]);
};
