import {bank,editor} from './bank.mjs';
import {writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';

function lowBand(side,rate){
  // Whole-hit DFT on the exact integer PCM, normalized to total Mid power.
  let low=0;
  for(let f=0;f<=240;f++){
    const c=2*Math.cos(2*Math.PI*f/rate);
    let u=0,v=0;
    for(let i=0;i<side.length;i++){const y=side[i]+c*u-v;v=u;u=y}
    low+=Math.max(0,u*u+v*v-c*u*v)*(f?2:1);
  }
  return low/rate;
}
function wav(hits,rate){
  const audio=Buffer.concat(hits);
  const h=Buffer.alloc(44);
  h.write('RIFF'); h.writeUInt32LE(audio.length+36,4); h.write('WAVEfmt ',8);
  h.writeUInt32LE(16,16); h.writeUInt16LE(1,20); h.writeUInt16LE(2,22);
  h.writeUInt32LE(rate,24); h.writeUInt32LE(rate*4,28);
  h.writeUInt16LE(4,32); h.writeUInt16LE(16,34);
  h.write('data',36); h.writeUInt32LE(audio.length,40);
  return Buffer.concat([h,audio]);
}
const report=[];
for (const rate of [44100,48000]) {
  const ref=editor(rate);
  const stream=execFileSync(rate===44100?'build/probe':'build/probe48',[],{maxBuffer:64*1024*1024});
  const rows=[],hits=[];
  let offset=0;
  const variants=Object.values(ref.circuitExamples).map(([name,id,params])=>({...ref.patchAt(id),name,...params}));
  const [,base,settings]=ref.circuitExamples['sag-chain'];
  for(let i=0;i<12;i++){
    const p={...ref.patchAt(base),...structuredClone(settings),name:'Switches '+i};
    ref.linkFracasPots(p);
    variants.push({...p,fonderie:!!(i&1),splitGrind:!!(i&2),sagRoute:Math.floor(i/4)});
  }
  for(const [id,p] of [...bank(ref),...variants].entries()){
    // The historical circuit demos retain the bench's original drive profiles.
    const {audio}=id<ref.strips.soundNames.length?ref.strips.render(p):ref.render(p);
    const n=audio.length;
    const pcm=stream.subarray(offset+n*8,offset+n*12);
    hits.push(pcm);
    let sum=0,mse=0,peak=0,err=0,midPower=0,sidePower=0;
    const side=new Float64Array(n);
    for(let i=0;i<n;i++){
      const m=stream.readFloatLE(offset+i*8),s=stream.readFloatLE(offset+i*8+4);
      const l=pcm.readInt16LE(4*i),r=pcm.readInt16LE(4*i+2);
      const mid=(l+r)/2;
      side[i]=(l-r)/2;
      assert(Number.isInteger(mid) && Math.abs(mid-.6*32767*m)<.505,p.name+' mono');
      assert(Math.abs(side[i]-.6*32767*s)<.505,p.name+' stereo');
      sum+=audio[i]**2;
      mse+=(m-audio[i])**2;
      err=Math.max(err,Math.abs(m-audio[i]));
      peak=Math.max(peak,Math.abs(l),Math.abs(r));
      midPower+=mid**2; sidePower+=side[i]**2;
    }
    offset+=n*12;
    const snr=10*Math.log10(sum/mse),leak=10*Math.log10(lowBand(side,rate)/midPower);
    assert(peak>1000 && peak<32767 && sidePower>0,p.name+' peak or stereo');
    assert(snr>45 && err<.04,p.name+' reference SNR '+snr+' peak error '+err);
    assert(leak< -72,p.name+' low-band leakage '+leak);
    rows.push({id,name:p.name,snr,err,leak,peak:peak/32767});
  }
  assert.equal(stream.length,offset);
  const min=key=>Math.min(...rows.map(x=>x[key]));
  const max=key=>Math.max(...rows.map(x=>x[key]));
  console.log(rate+' Hz. '+rows.length+' OK. Worst Mid SNR '+min('snr').toFixed(2)+
    ' dB | max error '+max('err').toFixed(5)+' | low Side / total Mid '+max('leak').toFixed(2)+
    ' dB | peak '+max('peak').toFixed(4));
  report.push({rate,rows});
  if(rate===44100) {
    const demo=[16,0,14,17,7,70,ref.strips.soundNames.length].flatMap(id=>Array(4).fill(hits[id]));
    writeFileSync('build/BAMBAM-USB-preview.wav',wav(demo,rate));
  }
}
writeFileSync('build/measurements.json',JSON.stringify(report,null,2)+'\n');
