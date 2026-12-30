// Run from the repository root. Add an output directory for 48 stereo
// one-shots, a short audition per family and a listening order.
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const html=readFileSync(new URL('../../../prototypes/bambam-widths.html',import.meta.url),'utf8');
const src=html.split('<script id="synth">')[1].split('</script>')[0];
const {renderMix,patchAt,wav,soundId,notes,rate,soundNames,hardBanks}=Function(src+';return {renderMix,patchAt,wav,soundId,notes,rate,soundNames,hardBanks}')();
const dir=process.argv[2],list=[],files=new Set(),rows=[];
assert.equal(soundNames.length,128);
assert.equal(new Set(soundNames.map((_,i)=>soundId(i))).size,128);
let i=80;
for(const family of ['Frenchcore','Gabber','Brostep']){
  const pages=hardBanks().filter(b=>b[0]===family);
  assert.deepEqual(pages.map(b=>b[2].length),[4,4,4,4]);
  const cue=[],mid=[],side=[];
  if(dir)mkdirSync(join(dir,family),{recursive:true});
  for(const [,title,sounds] of pages){
    for(const sound of sounds){
      const p=patchAt(i),id=soundId(i);
      assert.equal(p.name,sound.name);
      assert(notes[i].length>25);
      assert(p.channels.every(q=>q.shape>=0&&q.clip>=0&&q.color>=0&&q.scan.target>=0));
      const {audio,left,right,side:s}=renderMix(p);
      const data=Buffer.from(wav(audio,s));
      const loop=renderMix(patchAt(i),{cycle:true});
      assert.deepEqual(left,loop.left); assert.deepEqual(right,loop.right);
      const signature=data.toString('base64');
      assert(!files.has(signature),p.name);
      files.add(signature);
      let peak=0,power=0,stereo=0,flat=0;
      for(let j=0;j<audio.length;j++){
        const l=data.readInt16LE(44+4*j),r=data.readInt16LE(46+4*j);
        assert((l+r)/2===Math.round(audio[j]*32767),p.name+' mono');
        assert(Math.abs((left[j]+right[j])*.5-audio[j])<1e-6);
        power+=audio[j]**2;stereo+=s[j]**2;
        peak=Math.max(peak,Math.abs(left[j]),Math.abs(right[j]));
        if(Math.abs(audio[j])>.94399)flat++;
      }
      const db=x=>+(10*Math.log10(x)).toFixed(2);
      rows.push([i+1,p.name,db(power/audio.length),db(stereo/power),peak.toFixed(3),flat].join('\t'));
      assert(peak<.981&&power/audio.length>.001&&stereo>0,p.name+' output');
      if(dir)writeFileSync(join(dir,family,(i+1)+'-'+id+'.wav'),data);
      list.push([i+1,family,title,p.name,p.bpm+' BPM',notes[i],sound.limit||''].join(' · ').replace(/ · $/,''));
      if((i%4)===0||(i%4)===2){
        cue.push(p.name);
        // Keep playback gain and native tempo. Two hits per sound and a
        // short pause between patches, with the original mono-safe encoding.
        const silence=new Float32Array(Math.round(.14*rate));
        mid.push(audio,audio,silence); side.push(s,s,silence);
      }
      i++;
    }
  }
  if(dir){
    const concat=parts=>{
      const out=new Float32Array(parts.reduce((n,part)=>n+part.length,0));
      let offset=0;
      for(const part of parts){out.set(part,offset);offset+=part.length}
      return out;
    };
    writeFileSync(join(dir,family+'.wav'),wav(concat(mid),concat(side)));
    list.push('Preview · '+cue.join(' / '),'');
  }
}
assert.equal(i,128);
if(dir)writeFileSync(join(dir,'zic-try.txt'),list.join('\n')+'\n');
console.log(['ID\tPatch\tMid dBFS\tSide/Mid dB\tPeak\tCeiling samples',...rows].join('\n'));
