// node melody/modules/detonneur/tests/check.mjs : properties of the engine, on every starting patch.
import {readFileSync} from 'node:fs';
const src=readFileSync(new URL('../../../prototypes/detonneur.html',import.meta.url),'utf8').match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const E=new Function(src+';return {PRESETS,KICKS,kickNames,buildSong,SCALES,scaleNames,FORMS,BARS,CHANGES,COLORS,EACH,RHYTHMS,LINES,INTERVALS,mod,chordAt}')();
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
{ // NEW gives new tunes, and extremes stay playable.
  const p=copy(E.PRESETS[0]),seen=new Set();
  for(let s=0;s<500;s++){p.seeds[1]=s;const l=build(p).lanes[1];seen.add(l.onsets.map(t=>t+':'+l.midi[t]).join())}
  report('500 tune numbers give different leads',500-seen.size,500);
  let bad=0,n=0;
  const range={density:100,offbeat:100,span:100,pull:100,length:100,rhythm:3,steps:[2,32],shift:15,loose:100,kick:[-100,100],line:4,register:[-2,3],leap:100,repeat:100,slide:100,contrast:100,ending:[0,16],with:2,timing:[-100,100],copy:100,delay:16,interval:5};
  const g={energy:[-100,100],vary:100,key:11,scale:6,changes:7,each:3,color:4,form:6,bars:3,swing:[50,75]};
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
