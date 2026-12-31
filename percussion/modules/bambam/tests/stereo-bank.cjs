// Run from the repo root. An optional output directory gets the original
// stereo hits and matched comparisons in library button order.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.resolve(__dirname,'../../../prototypes/bambam-widths.html'),'utf8');
const src=html.split('<script id="synth">')[1].split('</script>')[0];
const {firstStereoSound,firstWaveSound,stereoBanks,soundNames,soundId,patchAt,renderMix,stereoAuditions,notes,rate,wav}=
  Function(src+';return {firstStereoSound,firstWaveSound,stereoBanks,soundNames,soundId,patchAt,renderMix,stereoAuditions,notes,rate,wav}')();
const dir=process.argv[2];
const power=x=>x.reduce((s,v)=>s+v*v,0);
const norm=x=>Math.sqrt(power(x));
function distance(a,b){
  assert.equal(a.length,b.length);
  const x=norm(a),y=norm(b);
  return Math.sqrt(a.reduce((s,v,i)=>s+(v/x-b[i]/y)**2,0));
}
function stereo(w){
  const pair=new Float32Array(w.left.length*2);
  pair.set(w.left);
  pair.set(w.right,w.left.length);
  return pair;
}
// Compare frequency and envelope changes as well as waveform differences.
// Split each channel into four broad bands with three one-pole filters,
// then take 15 ms energy windows. Ignore a uniform change in gain.
function contour(w){
  const result=[];
  for(const a of [w.left,w.right]){
    let low=0,body=0,edge=0;
    let l=0,m=0,h=0,t=0;
    for(let i=0;i<a.length;i++){
      const v=a[i];
      low+=.0233*(v-low);body+=.145*(v-body);edge+=.487*(v-edge);
      l+=low*low;m+=(body-low)**2;h+=(edge-body)**2;t+=(v-edge)**2;
      if(i%720===719||i===a.length-1){
        result.push(Math.sqrt(l),Math.sqrt(m),Math.sqrt(h),Math.sqrt(t));
        l=m=h=t=0;
      }
    }
  }
  return result;
}
const stats=[],seen=new Set(),guide=['BAMBAM 64 HP · Stereo FX · 165–184','48 kHz stereo / 16-bit PCM',
  'Hits preserve the programmed output level. Comparisons play three groups of four strikes at matched stereo RMS.',
  '1   Mono FX (the output can still be stereo)','2   Stereo FX with Link at 0%','3   Stereo FX with the stored Link value',''];
assert.equal(rate,48000);
assert.equal(firstStereoSound,164);
assert.deepEqual(stereoBanks().map(b=>b[2].length),[4,4,4,4,4]);
assert.equal(firstWaveSound-firstStereoSound,20);
if(dir)for(const d of ['Hits','Comparisons'])fs.mkdirSync(path.join(dir,d),{recursive:true});
for(let i=firstStereoSound;i<firstWaveSound;i++){
  const p=patchAt(i),name=p.name;
  assert(p.stereoFX&&p.sagLink>0&&p.sag&&!p.channels[2].vary,name);
  const original=renderMix(p);
  assert(original.left.every((l,j)=>Math.max(Math.abs(l),Math.abs(original.right[j]))<=.981),name+' peak');
  const data=wav(original.audio,original.side);
  const key=Buffer.from(data).toString('base64');
  assert(!seen.has(key),name+' duplicate');
  seen.add(key);
  const hits=stereoAuditions(p);
  assert.deepEqual(p,patchAt(i),name+' modified on preview');
  const [mono,independent,linked]=hits;
  assert(distance(stereo(linked),stereo(original))<1e-6,name+' preview differs from recall');
  for(const hit of hits){
    assert.equal(hit.period,original.period);
    assert(Math.abs(power(stereo(hit))/power(stereo(linked))-1)<1e-6,name+' RMS mismatch');
    assert(hit.left.every((l,j)=>Math.abs((l+hit.right[j])*.5-hit.audio[j])<1e-7),name+' mono sum');
  }
  // With the three FX Side dials closed, identical detector inputs must
  // collapse all three comparisons. Any dry width and return detune remain.
  const centred=patchAt(i);
  for(const c of centred.channels)c.fxSide=0;
  const [centre,...others]=stereoAuditions(centred);
  // Fractional links blend two floating-point gains, even when equal.
  for(const o of others)for(const ch of ['left','right'])
    assert(o[ch].every((x,j)=>Math.abs(x-centre[ch][j])<1e-6),name+' centre control');
  const a=distance(stereo(mono),stereo(independent));
  const b=distance(stereo(independent),stereo(linked));
  const c=distance(stereo(mono),stereo(linked));
  const mid=distance(independent.audio,linked.audio);
  const tone=distance(contour(independent),contour(linked));
  const row=[a,b,c,mid,tone];
  console.log(i+1,name,row.map(v=>v.toFixed(3)).join(' '));
  // Listening-bank selection criteria, not thresholds of human hearing.
  assert(a>.5&&b>.5&&c>.65&&mid>.35&&tone>.06,name+' weak comparison');
  stats.push(row);
  if(dir){
    const file=(i+1)+'-'+soundId(i)+'.wav';
    fs.writeFileSync(path.join(dir,'Hits',file),data);
    const n=original.audio.length,m=new Float32Array(12*n),s=new Float32Array(12*n);
    for(let r=0;r<12;r++){
      const hit=hits[Math.floor(r/4)];
      m.set(hit.audio,n*r);
      s.set(hit.left.map((l,j)=>(l-hit.right[j])*.5),n*r);
    }
    fs.writeFileSync(path.join(dir,'Comparisons',file),wav(m,s));
    guide.push((i+1)+' · '+name+' · '+p.bpm+' BPM · Link '+p.sagLink+'%',notes[i],'');
  }
}
if(dir)fs.writeFileSync(path.join(dir,'Listening notes.txt'),guide.join('\n'));
console.log('Minima for stereo, link, combined, link in mono, link contour',
  stats[0].map((_,i)=>Math.min(...stats.map(row=>row[i])).toFixed(3)).join(' '));
