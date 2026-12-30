// node melody/modules/detonneur/tests/check.mjs : properties of the engine, on every starting patch.
import {readFileSync} from 'node:fs';
const src=readFileSync(new URL('../../../prototypes/detonneur.html',import.meta.url),'utf8').match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const E=new Function(src+';return {PRESETS,KICKS,kickNames,buildSong,SCALES,scaleNames,FORMS,BARS,CHANGES,COLORS,EACH,eachNames,RHYTHMS,LINES,INTERVALS,CADENCES,SUBS,TRANSFORMS,mod}')();
const copy=x=>JSON.parse(JSON.stringify(x)),kickOf=p=>E.KICKS[E.kickNames[p.kick]];
const build=(p,pass=0,kick=kickOf(p))=>E.buildSong(p,pass,kick);
let failed=0;
function report(name,bad,total,extra=''){if(bad)failed++;console.log((bad?'FAIL ':'ok   ')+name+': '+bad+' of '+total+(extra?' · '+extra:''))}
const seeds=Array.from({length:60},(_,i)=>i*137+3);
const reseed=(p,s)=>(p.seeds=[s,s+1,s+2],p);

{ // Raising Density only adds, and never moves a note that was playing.
  let bad=0,n=0;
  for(const base of E.PRESETS)for(const s of seeds.slice(0,20))for(let v=0;v<3;v++){
    const p=reseed(copy(base),s);
    if(p.v[v].timing>0)p.v[v].timing=0;
    for(const q of p.v)if(q!==p.v[v])q.with=0;
    let last=null;
    for(let d=0;d<=100;d+=5){
      p.v[v].density=d;const lane=build(p).lanes[v];
      if(last)for(let t=0;t<lane.on.length;t++)if(last.on[t]){n++;if(!lane.on[t]||lane.midi[t]!==last.midi[t])bad++}
      last=lane;
    }
  }
  report('density keeps every note',bad,n);
}
{ // Dodge leaves the kick alone, follow lands on it first.
  let bad=0,n=0,miss=0,m=0;
  for(const base of E.PRESETS)for(const s of seeds)for(const name of ['Four','Broken','Drum & bass']){
    const p=reseed(copy(base),s);for(const q of p.v){q.with=0;q.steps=16;q.density=60}
    for(const q of p.v)q.kick=-100;
    let song=build(p,0,E.KICKS[name]);
    for(const l of song.lanes)for(const t of l.onsets){n++;bad+=song.hit[t]}
    for(const q of p.v)q.kick=100;
    song=build(p,0,E.KICKS[name]);
    for(const l of song.lanes)for(let t=0;t<song.total;t++)if(song.hit[t]){m++;if(!l.on[t])miss++}
  }
  report('dodge 100 never plays on the kick',bad,n);report('follow 100 covers every kick',miss,m);
}
{ // Gaps: the partner is never doubled. With: same rhythm.
  let bad=0,n=0,diff=0,m=0;
  for(const base of E.PRESETS)for(const s of seeds){
    const p=reseed(copy(base),s);for(const q of p.v){q.with=0;q.kick=0}
    Object.assign(p.v[2],{with:2,timing:-100,delay:0,density:70});
    let song=build(p);for(const t of song.lanes[2].onsets){n++;bad+=song.lanes[1].on[t]}
    p.v[2].timing=100;song=build(p);
    for(let t=0;t<song.total;t++){m++;if(song.lanes[1].on[t]!==song.lanes[2].on[t])diff++}
  }
  report('gaps 100 stays out of the partner',bad,n);report('with 100 doubles the partner',diff,m);
}
{ // Canon: B again, later, at an interval.
  let bad=0,n=0;
  for(const s of seeds)for(const delay of [2,4,8,16]){
    const p=reseed(copy(E.PRESETS[4]),s);p.g.changes=0;
    for(const q of p.v)q.pull=100;
    Object.assign(p.v[2],{delay,register:1});
    const {lanes:[,b,c],total}=build(p);
    for(let t=0;t<total;t++){n++;const u=E.mod(t-delay,total);if(c.on[t]!==b.on[u]||(c.on[t]&&c.midi[t]!==b.midi[u]))bad++}
  }
  report('canon repeats the partner exactly',bad,n);
}
{ // Harmony.
  let out=0,off=0,n=0;
  for(const base of E.PRESETS)for(const s of seeds)for(let sc=0;sc<E.scaleNames.length;sc++){
    const p=reseed(copy(base),s);p.g.scale=sc;p.v[0].pull=0;p.v[1].pull=100;p.v[2].pull=100;
    const song=build(p),set=E.SCALES[E.scaleNames[sc]];
    song.lanes.forEach((l,v)=>l.onsets.forEach(t=>{n++;if(!set.includes(E.mod(l.midi[t]-p.g.key,12)))out++;if(v&&!song.chords[t].has(l.degree[t]))off++}));
  }
  report('every note is in the scale',out,n);report('chord pull 100 is always in the chord',off,n);
}
{ // Form: letters repeat, contrast 0 makes B the same tune, vary 0 repeats exactly.
  let rep=0,same=0,pass=0,moved=0,n=0;
  for(const base of E.PRESETS)for(const s of seeds){
    const p=reseed(copy(base),s);p.g.form=3;p.g.changes=0;p.g.vary=0;for(const q of p.v){q.ending=0;q.with=0}
    const at=(song,v,i,t)=>{const l=song.lanes[v],T=i*song.L+t;return l.on[T]?l.midi[T]:0};
    let a=build(p),b=build(p,5);
    for(let v=0;v<3;v++)for(let t=0;t<a.L;t++){n++;if(at(a,v,0,t)!==at(a,v,1,t)||at(a,v,0,t)!==at(a,v,3,t))rep++;for(let i=0;i<4;i++)if(at(a,v,i,t)!==at(b,v,i,t))pass++}
    for(const q of p.v)q.contrast=0;a=build(p);
    for(let v=0;v<3;v++)for(let t=0;t<a.L;t++)if(at(a,v,0,t)!==at(a,v,2,t))same++;
    p.g.vary=60;a=build(p,0);b=build(p,1);
    for(let v=0;v<3;v++)for(let t=0;t<a.total;t++)if(at(a,v,0,t)!==at(b,v,0,t))moved++;
  }
  report('every A is the same tune',rep,n);report('contrast 0 makes B equal A',same,n);report('vary 0 repeats exactly',pass,n);
  report('vary 60 changes something',moved?0:1,1,moved+' step differences');
}
// The second row, behind SHIFT. Each promise on every starting patch.
const alone=p=>{for(const q of p.v)Object.assign(q,{with:0,ending:0,slide:0});p.g.vary=0;return p};
const each=f=>{for(const base of E.PRESETS)for(const s of seeds.slice(0,20))f(reseed(copy(base),s),s)};
const heard=l=>l.onsets.map(t=>t+':'+l.midi[t]).join();
{
  let bad=0,n=0,kicked=0,packed=0;
  each(p=>{alone(p);for(const q of p.v)q.kick=0;const a=build(p);for(const q of p.v)q.clump=100;const b=build(p);a.lanes.forEach((l,v)=>{n++;if(l.onsets.length!==b.lanes[v].onsets.length)bad++;if(heard(l)!==heard(b.lanes[v]))packed++});
    for(const q of p.v){q.kick=-100;q.steps=16}const c=build(p);for(const l of c.lanes)for(const t of l.onsets)kicked+=c.hit[t]});
  report('Clump adds and removes nothing',bad,n);report('Clump respects a dodged kick',kicked,n);report('Clump moves notes',packed>n/2?0:1,1,packed+' of '+n+' lines');
}
{
  let bad=0,n=0,moved=0,same=0,m=0;
  each(p=>{alone(p);const a=build(p);for(const q of p.v)q.miss=33;const b=build(p);a.lanes.forEach((l,v)=>{const k=b.lanes[v];for(let i=0;i<a.parts.length;i++){const own=l.onsets.filter(t=>Math.floor(t/a.L)===i).length;n++;if(own-k.onsets.filter(t=>Math.floor(t/a.L)===i).length!==Math.floor(own*.33+1e-9))bad++}for(const t of k.onsets)if(!l.on[t]||l.midi[t]!==k.midi[t]||l.length[t]!==k.length[t])moved++})
    for(const q of p.v)Object.assign(q,{miss:0,anticipate:100,loose:0,offbeat:0,contrast:0,rhythm:0,steps:16,kick:0,density:25});const c=build(p);for(const l of c.lanes)for(const t of l.onsets){m++;if(t%4!==3)same++}});
  report('Miss 33 leaves out every third note',bad,n);report('Miss moves no other note',moved,n);report('Anticipate 100 plays the beats a sixteenth early',same,m);
}
{
  let bad=0,n=0,lost=0,kick=0,wrong=0;
  each(p=>{alone(p);for(const q of p.v){q.kick=-100;q.pull=100}const a=build(p);for(const q of p.v)q.restrike=4;const b=build(p);a.lanes.forEach((l,v)=>{const k=b.lanes[v];for(const t of l.onsets){n++;if(!k.on[t]||k.midi[t]!==l.midi[t]||k.again[t])lost++}for(const t of k.onsets){if(k.again[t]&&b.hit[t])kick++;if(!b.chords[t].has(k.degree[t]))wrong++}});
    for(const q of p.v)Object.assign(q,{restrike:0,accent:25,contrast:0});const c=build(p);for(const [v,l] of c.lanes.entries()){const k=p.v[v].steps,first=l.onsets.filter(t=>t<k&&t<c.L);if(!first.length)continue;if(first.filter(t=>l.vel[t]===1).length!==Math.round(first.length/4))bad++}});
  report('Restrike keeps every written note',lost,n);report('Restrike stays off a dodged kick',kick,n);report('and follows the chords',wrong,n);report('Accent 25 stresses a quarter of the notes',bad,n);
}
{
  let up=0,down=0,back=0,home=0,air=0,few=0,n=0;const at=(s,l,i)=>l.onsets.filter(t=>Math.floor(t/s.L)===i);
  each(p=>{alone(p);p.g.changes=0;for(const q of p.v){q.pull=0;q.length=100}const a=build(p),turn=k=>{for(const q of p.v)q.transform=E.TRANSFORMS.indexOf(k);return build(p)};
    const [U,I,R,A,B]=['Up','Invert','Reverse','Answer','Breath'].map(turn);
    a.lanes.forEach((l,v)=>{for(let i=0;i<a.parts.length;i++){const x=at(a,l,i),d=(s,t=x)=>t.map(t=>s.lanes[v].degree[t]);if(!x.length)continue;n++;const w=d(a);
      if(d(U).some((s,k)=>s!==w[k]+1))up++;if(d(I).some((s,k)=>Math.abs(s+w[k]-2*w[0])>1))down++;if(d(R).join()!==w.slice().reverse().join())back++;
      if(d(A).at(-1)!==0)home++;if(B.lanes[v].onsets.some(t=>Math.floor(t/a.L)===i&&(t%a.L>=a.L-8||t%a.L+B.lanes[v].length[t]>a.L-8+1e-9)))air++}});
    for(const q of p.v){q.transform=0;q.richness=3}for(const l of build(p).lanes)if(new Set(l.onsets.map(t=>E.mod(l.degree[t],7))).size>3)few++});
  report('Up is one step higher',up,n);report('Invert mirrors the line',down,n);report('Reverse keeps the rhythm and plays the pitches backwards',back,n);report('Answer ends at home',home,n);report('Breath is silent for the last half bar',air,n);report('Richness 3 uses three notes',few,n);
}
{
  let out=0,off=0,other=0,end=0,n=0,sections=0;
  each((p,s)=>{const a=build(p),g=p.g;g.changes=6;g.form=3;g.bars=1+s%3;g.cadence=0;for(const q of p.v)q.pull=100;const plain=build(p);
    for(let k=1;k<E.SUBS.length;k++){g.subB=k;const b=build(p),set=E.SCALES[E.scaleNames[g.scale]];b.lanes.forEach(l=>l.onsets.forEach(t=>{n++;if(!set.includes(E.mod(l.midi[t]-g.key,12)))out++;if(!b.chords[t].has(l.degree[t]))off++}));
      for(let t=0;t<b.total;t++)if(b.parts[Math.floor(t/b.L)].name!=='B'&&b.chords[t].name!==plain.chords[t].name)other++;if(E.EACH[E.eachNames[g.each]]>b.L)continue; // a chord longer than the section has no second half in it
      sections++;if(!b.chords.some((c,t)=>c.name!==plain.chords[t].name||c.index!==plain.chords[t].index))end++}
    g.subB=0;for(let k=1;k<E.CADENCES.length;k++){g.cadence=k;const want=E.CADENCES[k][1],c=build(p).chords,seen=[...new Map(c.map(x=>[x.index,x.degree])).values()];sections++;if(seen.slice(-want.length).join()!==want.slice(-seen.length).join())end++}
    g.cadence=0;g.energyB=-100;const q=build(p);q.lanes.forEach((l,v)=>{if(p.v[v].with||l.onsets.some(t=>q.parts[Math.floor(t/q.L)].name==='B'))return;if(l.onsets.map(t=>t+'').join()!==plain.lanes[v].onsets.filter(t=>q.parts[Math.floor(t/q.L)].name!=='B').map(t=>t+'').join())other++})});
  report('other chords stay in the scale',out,n);report('chord pull 100 follows them',off,n);report('Sub B and Energy B leave the other sections alone',other,n);report('every swap and every cadence is heard',end,sections);
}
{
  let shared=0,lost=0,soon=0,late=0,n=0;
  each(p=>{alone(p);for(const q of p.v)q.kick=0;Object.assign(p.v[2],{...p.v[1],with:2,timing:100,copy:100,interval:2});const whole=build(p).lanes[1];
    for(const every of [2,3]){Object.assign(p.v[2],{split:1,every});const s=build(p),[,b,c]=s.lanes;for(let t=0;t<s.total;t++){n++;if(b.on[t]&&c.on[t])shared++;const l=b.on[t]?b:c.on[t]?c:null;if(!!l!==!!whole.on[t]||l&&l.midi[t]!==whole.midi[t])lost++}}
    Object.assign(p.v[2],{split:0,every:1,timing:-100,copy:0,gap:4,density:100});let s=build(p),[,b,c]=s.lanes;for(const t of c.onsets)for(let k=0;k<4;k++)if(b.on[E.mod(t-k,s.total)])soon++;
    Object.assign(p.v[2],{timing:100,copy:100,gap:1,drift:1});for(const q of p.v)q.pull=0;p.g.changes=0;for(const pass of [0,2]){s=build(p,pass);[,b,c]=s.lanes;for(let t=0;t<s.total;t++){const u=E.mod(t-pass*s.total/16-(t>>4),s.total);if(c.on[t]!==b.on[u]||c.on[t]&&c.midi[t]!==b.midi[u])late++}}});
  report('Split never plays a note twice',shared,n);report('two hands together play the whole line',lost,n);report('Gap 4 waits four steps',soon,n);report('Drift falls a step behind on every bar, across passes',late,n);
}
{ // NEW gives new tunes, and extremes stay playable.
  const p=copy(E.PRESETS[0]),seen=new Set();
  for(let s=0;s<500;s++){p.seeds[1]=s;const l=build(p).lanes[1];seen.add(l.onsets.map(t=>t+':'+l.midi[t]).join())}
  report('500 tune numbers give different leads',500-seen.size,500);
  let bad=0,n=0;
  const range={density:100,offbeat:100,span:100,pull:100,length:100,rhythm:3,steps:[2,32],shift:15,loose:100,kick:[-100,100],line:4,register:[-2,3],leap:100,repeat:100,slide:100,contrast:100,ending:[0,16],with:2,timing:[-100,100],copy:100,delay:16,interval:5,
    anticipate:[-100,100],clump:100,miss:100,accent:100,restrike:4,transform:6,richness:[1,7],landings:2,lead:8,glide:2,split:1,gap:[1,8],every:[1,8],drift:4,alter:[-6,6]};
  const g={energy:[-100,100],vary:100,key:11,scale:6,changes:7,each:3,color:4,form:6,bars:3,swing:[50,75],subA:5,subB:5,subC:5,subD:5,cadence:6,energyA:[-100,100],energyB:[-100,100],energyC:[-100,100],energyD:[-100,100]};
  let r=1;const rnd=()=>(r=Math.imul(r,48271)%2147483647,Math.abs(r)/2147483647);
  const pick=(o)=>Object.fromEntries(Object.entries(o).map(([k,x])=>{const [a,b]=Array.isArray(x)?x:[0,x],u=rnd();return [k,u<.25?a:u>.75?b:Math.round(a+(b-a)*rnd())]}));
  const t0=performance.now();let worst=0;
  for(let i=0;i<1500;i++){
    const q={...copy(p),g:pick(g),v:[pick(range),pick(range),pick(range)],seeds:[i,i+1,i+2]},t1=performance.now(),song=build(q,i);
    worst=Math.max(worst,performance.now()-t1);
    for(const l of song.lanes)for(const t of l.onsets){n++;if(!(l.midi[t]>=12&&l.midi[t]<=115)||!(l.length[t]>0))bad++}
  }
  report('random settings stay playable',bad,n,'slowest build '+worst.toFixed(1)+' ms, mean '+((performance.now()-t0)/1500).toFixed(1)+' ms');
}
for(const p of E.PRESETS){
  const s=build(p);
  console.log('\n'+p.name+' · '+s.parts.map(x=>x.name).join(' ')+' · '+[...new Set(s.chords.map(c=>c.name))].join(' '));
  s.lanes.forEach((l,v)=>console.log('  '+'ABC'[v]+' '+Array.from({length:32},(_,t)=>(t%16?'':'|')+(l.on[t]?'x':s.hit[t]&&v===0?'.':'-')).join('')+'  '+l.onsets.filter(t=>t<32).map(t=>['C','Db','D','Eb','E','F','F#','G','Ab','A','Bb','B'][l.midi[t]%12]+(Math.floor(l.midi[t]/12)-1)).join(' ')));
}
process.exit(failed?1:0);
