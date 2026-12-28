// node review-sag.cjs /path/to/eurozic [--write]
// Same signal into both detectors. Build a private probe, leaving Eurozic untouched.
const path=require('node:path');
const fs=require('fs'),cp=require('child_process'),assert=require('node:assert/strict');
if(!process.argv[2])throw Error('Supply the path to the Eurozic checkout');
const root=path.resolve(process.argv[2]),zicSrc=path.join(root,'src');
const preset=path.join(root,'vcv/presets/Tabasseur/Kits/Genres/Kit - Djembe Frenchcore.vcvm');
const ref=JSON.parse(fs.readFileSync(preset,'utf8')).data.sound[6].fx.a[1].drive;
assert.equal(ref.type,'Fuzz Face');
const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'bambam-sag-'));
process.on('exit',()=>fs.rmSync(dir,{recursive:true,force:true}));
const drive=path.join(dir,'drive');
const header=fs.readFileSync(path.join(zicSrc,'drive/drive.hpp'),'utf8');
for(const needle of ['SagFollower sag;','divider.clock(driven);']){
  assert.equal(header.split(needle).length,2,'Please check the probe location in drive.hpp');
}
fs.writeFileSync(path.join(dir,'tapped.hpp'),header
  .replace('SagFollower sag;','float sagTap = 0.f; SagFollower sag;')
  .replace('divider.clock(driven);','sagTap=driven; divider.clock(driven);'));
fs.writeFileSync(path.join(dir,'drive.cpp'),`#include "tapped.hpp"
#include <cstdio>
#include <cstdlib>
using namespace zic;

int main(int argc, char **argv){
  if (argc != 7) return 1;
  const float rate=std::atof(argv[1]);
  DriveSettings ds;
  ds.type=DriveType::fuzzface;
  ds.drive=std::pow(10.f, std::atof(argv[2])/20.f);
  ds.bias=std::atof(argv[3]);
  ds.sag=std::atof(argv[4])*.01f;
  ds.sagTime=std::atof(argv[5])*1e-6f;
  ds.sagHold=std::atof(argv[6]);
  auto channel=std::make_unique<DriveChannel[]>(2);
  for(int j=0;j<2;j++){ channel[j].prepare(rate);channel[j].reset(); }
  float l;
  while (std::fread(&l,sizeof l,1,stdin)==1){
    float r=l;
    drivePair(channel[0], channel[1], l, r,ds,rate);
    if(l!=r||!std::isfinite(l))return 2;
    const float row[]={channel[0].sagTap,l};
    if(std::fwrite(row,sizeof row,1,stdout)!=1)return 3;
  }
}
`);
cp.execFileSync('c++',['-std=c++20','-O2','-I',zicSrc,path.join(dir,'drive.cpp'),
  path.join(zicSrc,'drive/pedal_absent.cpp'),path.join(zicSrc,'tabasseur/tabasseur_fft_ref.cpp'),'-o',drive]);
const code=fs.readFileSync(path.join(__dirname,'../plus.html'),'utf8').split('<script id="synth">')[1].split('</script>')[0];
let buses={},count=0;
function tap(name,process){
 if(!process)return null;
 const bus=buses[name]={in:[],out:[]};
 return x=>{const y=process(x);bus.in.push(x);bus.out.push(y);return y};
}
const {render,patchAt,circuitExamples,biteDrive,sagStage,filter,wav,rate,os}=Function('tap',code.replace(/(const sag([FG])=)(.*?);/g,"$1tap('$2',$3);")+';return {render,patchAt,circuitExamples,biteDrive,sagStage,filter,wav,rate,os}')(tap);
const F=rate*os, resample=(a)=>a.filter((_,i)=>i%os===os-1);
const rms=x=>Math.sqrt(x.reduce((s,v)=>s+v*v,0)/x.length), db=x=>20*Math.log10(x);
const snr=(r,x)=>db(rms(r)/rms(r.map((v,i)=>v-x[i]))).toFixed(2);
const cat=parts=>Float32Array.from(parts.flatMap(x=>Array.from(x)));
function zic(a,rate,amt,timeUs,hold=2){
 const r=cp.execFileSync(drive,[rate,ref.amount,ref.bias,amt,timeUs,hold].map(String),{input:Buffer.from(a.buffer,a.byteOffset,a.byteLength),maxBuffer:24e6});
 assert.equal(r.byteLength,a.length*8);
 const w=new Float32Array(r.buffer,r.byteOffset,r.byteLength/4);
 return {sag:w.filter((_,i)=>!(i%2)),out:w.filter((_,i)=>i%2)};
}
let ab=[];
function save(file){
  if(process.argv.includes('--write'))fs.writeFileSync(path.join(__dirname,'../audio',file),wav(cat(ab)));
  ab=[];
}
function pair(label,a,b,n=1) {
 const levels=[a,b].map(x=>rms(label==='Memory'?x.slice(0,x.length/3):x)),mx=Math.max(...[a,b].map((x,i)=>x.reduce((s,v)=>Math.max(s,Math.abs(v)/levels[i]),0)));
 const k=.74/mx;
 const times=[];
 for (const [j,x] of [a,b].entries()) {
   times.push((ab.reduce((s,a)=>s+a.length,0)/rate).toFixed(2));
   const u=x.map((v,i)=>v*k/levels[j]*Math.min(1,i/32,(x.length-i-1)/160));
   for(let i=0;i<n;i++)ab.push(u);
   ab.push(new Float32Array(rate*(j?.53:.23)));
 }
 console.log(label,'start times',times);
}
function wet(x,drive){
 const hp1=filter('hp',120),hp2=filter('hp',120),lp1=filter('lp',15800,.5412),lp2=filter('lp',15800,1.3066);
 return resample(x.map(v=>lp2(lp1(hp2(hp1(drive(v)))))));
}
for(const [id,[name,base,opts]] of Object.entries(circuitExamples)){
 if(!opts.sag||opts.sagRoute===2) continue; // Original six full-band demos.
 const p=Object.assign(patchAt(base),opts);
 buses={};render(p);
 for(const [which,buf] of Object.entries(buses)){
   const a=Float32Array.from(buf.in),b=Float32Array.from(buf.out);
   if(!rms(a))continue;
   const control=zic(a,F,p.sag,p.sagUs);
   count++;
   assert(+snr(control.sag,b)>100,id+' '+which+' disagrees with Eurozic at matched rates');
   const stock=zic(resample(a),rate,p.sag,p.sagUs);
   console.log(id,which,'same 4x',snr(control.sag,b),'1x at common instants',snr(stock.sag,resample(b)));
   if(id==='sag'&&which==='F'){
     const triple=cat([a,a,a.map(x=>x*.25)]);
     const c=zic(triple,F,p.sag,p.sagUs).sag;
     let step;
     const b2=triple.map((v,i)=>{if(i%a.length===0)step=sagStage(p.sag,p.sagUs);return step(v)});
     const A=wet(b2,biteDrive(p.ramp,p.profile)),B=wet(c,biteDrive(p.ramp,p.profile));
     for(let i=0;i<3;i++){
       const slice=x=>x.slice(i*x.length/3,(i+1)*x.length/3);
       console.log('hit',i+1,'SAG difference dB',db(rms(slice(c))/rms(slice(b2))).toFixed(3),'wet difference dB',db(rms(slice(B))/rms(slice(A))).toFixed(3),'wet SNR',snr(slice(B),slice(A)));
     }
     // First hit and the quiet third hit. Keep the middle hit in the reel so history is identical.
     pair('Memory',A,B,3);
     const short=a.map(sagStage(p.sag,20));
     console.log('20 us SNR',snr(zic(resample(a),rate,p.sag,20).sag,resample(short)));
   }
   if(id==='sag-iron'&&which==='F'){
     const original=zic(a,F,100*ref.sag,parseFloat(ref.sag_time)*1e6,parseFloat(ref.sag_hold));
     const A=wet(b,biteDrive(p.ramp,p.profile)),B=wet(original.out,v=>v);
     console.log('28 exact preset SAG SNR',snr(original.sag,b),'normalized wet correlation',A.reduce((s,v,i)=>s+v*B[i],0)/(A.length*rms(A)*rms(B)));
     pair('Drive',A,B,5);
   }
 }
}
assert.equal(count,8);
save('SAG-review.wav');
// Placement uses the actual wet mix (including both buses where present).
for(const id of ['sag','sag-iron','sag-scrap']){
  const [name,base,opts]=circuitExamples[id];
  const p={...patchAt(base),...opts};
  const after=render(p),before=render({...p,sagRoute:0});
  console.log(name,'moving SAG before Fold, wet RMS change (dB)',db(rms(before.send)/rms(after.send)).toFixed(2));
  pair(name,after.send,before.send,4);
}
save('SAG-placement.wav');
