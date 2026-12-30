// node melody/modules/derailleur/tests/check.mjs : what the twelve effects promise, on every starting patch.
import {readFileSync} from 'node:fs';
const src=readFileSync(new URL('../../../prototypes/detonneur.html',import.meta.url),'utf8').match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const E=new Function(src+';return {PRESETS,KICKS,kickNames,buildSong,SCALES,scaleNames,mod,bend,strikes,Derailleur,FX,X,LOOP,fxHome,GRIDS}')();
const copy=x=>JSON.parse(JSON.stringify(x)),key=x=>JSON.stringify(x),all=[1,1,1],X=E.X,PLACE=['gather','negative','borrow'],PITCH=['reach','recover','hinge','slip','quote','braid','colour'];
const full=(k,side)=>({...E.fxHome,[k]:side*(k==='slip'?2:100)});
let failed=0;const tally=new Map(),count=(name,bad,n=1)=>{const t=tally.get(name)||[0,0];tally.set(name,[t[0]+bad,t[1]+n])};
const report=(name,bad,total,extra='')=>{if(bad)failed++;console.log((bad?'FAIL ':'ok   ')+name+': '+bad+' of '+total+(extra?' · '+extra:''))};
const songOf=p=>E.buildSong(p,0,E.KICKS[E.kickNames[p.kick]]);
function perform(song,steps,amount={},hands=()=>{}){
  const rack=new E.Derailleur(),set={...E.fxHome,grid:0,...amount},out=[];
  for(let n=0;n<steps;n++){hands(rack,n);out.push(rack.step(n,n%song.total,song,set))}
  return out;
}
const heard={};let runs=0;
for(const base of E.PRESETS)for(let s=0;s<20;s++){
  const p=copy(base);if(s)p.seeds=[s*137+3,s*137+4,s*137+5];runs++;
  const song=songOf(p),dry=perform(song,64),scale=E.SCALES[E.scaleNames[p.g.scale]],inScale=m=>scale.includes(E.mod(m-p.g.key,12));
  // A tune may leave the scale by itself, with a lead-in. An effect may only do it with a note the tune has bent.
  const bent=song.lanes.map(l=>new Set(l.onsets.map(t=>l.alter[t]))),fits=(v,x)=>bent[v].has(x.alter||0)&&inScale(x.midi-(x.alter||0));
  dry.forEach((voices,T)=>voices.forEach((x,v)=>{const l=song.lanes[v];count('no pads, no change',x.length!==l.on[T]||x.length&&(x[0].midi!==l.midi[T]||Math.abs(x[0].len-Math.max(.25,l.length[T]))>1e-9)?1:0)}));
  E.FX.forEach((k,e)=>{
    count('a knob at the centre changes nothing',key(perform(song,64,{[k]:0},(r,n)=>{if(!n){r.press(e,all);r.release(e,true)}}))!==key(dry)?1:0);
    for(const side of [-1,1]){
      const name=k+(side<0?' left':' right');let changed=0;
      for(let v=0;v<3;v++){
        const l=song.lanes[v],b=E.bend(song,v,1<<e,full(k,side)),notes=b.filter(Boolean),was=l.onsets;
        for(let t=0;t<song.total;t++)if(!!b[t]!==!!l.on[t]||b[t]&&(b[t].midi!==l.midi[t]||b[t].cut))changed++;
        for(const x of notes){
          count('every note is in range, and fits before the next',x.midi<12||x.midi>115||!(x.len>0)||x.len>x.gap+1e-9||E.strikes(x).some(h=>h.off+h.len>x.gap+1e-9)?1:0);
          if(name!=='colour right')count('only Colour turned right leaves the scale',fits(v,x)?0:1);
          if(PITCH.includes(k)&&k!=='colour'&&l.pulled[x.t])count('notes pulled to the chord stay on it',(l.fits?.(x.t)||song.chords[x.t].has)(x.s)?0:1);
        }
        if(PITCH.includes(k))count('pitch effects leave the rhythm alone',key(notes.map(x=>x.t))!==key([...was])?1:0);
        if(PLACE.includes(k))count('placing effects keep every pitch, in order',key(notes.map(x=>x.midi))!==key(was.map(t=>l.midi[t]))?1:0);
        if(['hinge','braid','trill','colour','borrow'].includes(k)){
          // Further round means more of the same: what half a turn touches, a full turn touches too.
          const half=E.bend(song,v,1<<e,{...full(k,side),[k]:side*50}),sign=(x,t)=>x?x.midi+'/'+(x.cut||1):'-',plain=t=>l.on[t]?l.midi[t]+'/1':'-';
          for(let t=0;t<song.total;t++)if(k==='borrow'?t%16===0:sign(half[t],t)!==plain(t)){
            const same=k==='borrow'?[...Array(16)].every((_,i)=>sign(half[t+i],t+i)===plain(t+i))||[...Array(16)].every((_,i)=>sign(half[t+i],t+i)===sign(b[t+i],t+i)):k==='colour'||sign(b[t],t)===sign(half[t],t);
            if(k!=='colour')count('turning further keeps what already changed',same?0:1);
          }
        }
      }
      heard[name]=(heard[name]||0)+(changed>=song.total/16);
    }
    const wet=perform(song,64,{},(r,n)=>{if(n===20)r.press(e,all);if(n===36)r.release(e,false)});
    for(let n=0;n<64;n++)if(n<20||n>=36)count('letting go returns to the tune, in place',key(wet[n])!==key(dry[n])?1:0);
    const one=perform(song,40,{},(r,n)=>{if(n===8){r.press(e,[0,1,0]);r.release(e,true)}});
    for(let n=0;n<40;n++)count('a pad aimed at voice 2 leaves 1 and 3 alone',key([one[n][0],one[n][2]])!==key([dry[n][0],dry[n][2]])?1:0);
  });
  // Tap stays, hold ends, and holding a lit pad takes it out.
  E.GRIDS.forEach((size,grid)=>{
    const r=new E.Derailleur(),on=[],e=X.reach;
    for(let n=0;n<96;n++){if(n===3){r.press(e,all);r.release(e,true)}if(n===35)r.press(e,all);if(n===51)r.release(e,false);if(n===67){r.press(e,all);r.release(e,true)}r.step(n,n%song.total,song,{...E.fxHome,grid});on.push(+r.on(e,0))}
    const up=n=>Math.ceil(n/size)*size,want=on.map((_,n)=>+(n>=up(3)&&n<up(67)&&!(n>=up(35)&&n<up(51))));
    count('tap stays, hold ends, holding a lit pad mutes it',key(on)!==key(want)?1:0);
  });
  const many=perform(song,96,{bounce:-60+s*6,reach:s*10-100,slip:s%9-4,colour:-80,trill:s%2?80:-80},(r,n)=>{if(n%7===0){r.press((n+s)%13,all);r.release((n+s)%13,true)}});
  for(const voices of many)for(const [v,hits] of voices.entries())for(const x of hits)count('stacked pads stay in scale and in range',![...bent[v],0].some(a=>inScale(x.midi-a))||x.midi<12||x.midi>115||!(x.len>0)||!(x.off>=0&&x.off<16)?1:0);
  for(const [grid,size] of E.GRIDS.entries()){
    const at=32,w=perform(song,at+size*3,{grid},(r,n)=>{if(n===at)r.press(E.LOOP,all)}),line=n=>key(w[n].map((x,v)=>x.map(h=>[h.off,h.len])));
    for(let n=at+1;n+size<w.length;n++)if((n-at)%size)count('loop repeats its slice',line(n)!==line(n+size)?1:0);
    for(let v=0;v<3;v++){let sounding=false;for(let n=0;n<at;n++)for(const x of w[n][v])if(n>=at-size||n+x.len>at-size&&!w.slice(n+1,at-size+1).some(y=>y[v].length))sounding=true;
      count('loop keeps every voice that was sounding',sounding&&!w.slice(at,at+size).some(x=>x[v].length)?1:0)}
  }
  {const r=new E.Derailleur(),amount={...E.fxHome,quote:60},line=()=>key(r.line(song,1,1<<X.quote,amount).map(x=>x&&x.midi)),a=line();r.roll();const b=line();r.back();count('the dice come back',line()!==a?1:0);count('the dice change the picks',a===b&&song.lanes[1].onsets.length>40?1:0)}
  if(song.parts[0].letter===0){
    const L=song.L,r=new E.Derailleur(),run=(from,play)=>Array.from({length:L},(_,i)=>{play?.(i);return key(r.step(from+i,i,song,{...E.fxHome,grid:0}))});
    const first=run(0,i=>{if(i===5)r.press(X.reach,[0,1,0]);if(i===13)r.release(X.reach,false)});r.keep(0);const second=run(L);r.forget(0);const third=run(2*L),plain=perform(song,L).map(key);
    for(let i=0;i<L;i++){count('keep brings the moves back',first[i]!==second[i]?1:0);count('forget removes them',third[i]!==plain[i]?1:0)}
  }
}
for(const [name,[bad,n]] of tally)report(name,bad,n);
const rare=Object.entries(heard).filter(([,n])=>n<runs*.9);
report('both sides of every knob change a note a bar, in 9 runs of 10',rare.length,24,'least: '+Object.entries(heard).sort((a,b)=>a[1]-b[1]).slice(0,4).map(([k,n])=>k+' '+n).join(', ')+' of '+runs);
{ // The demo plays each bar twice. The second one has to sound different.
  const song=songOf(E.PRESETS[0]),diff=E.FX.map((k,e)=>{let d=0;for(let v=0;v<3;v++){const b=E.bend(song,v,1<<e,E.fxHome),l=song.lanes[v];for(let i=0;i<16;i++){const t=e*16%song.total+i;if(!!b[t]!==!!l.on[t]||b[t]&&(b[t].midi!==l.midi[t]||b[t].cut))d++}}return d});
  report('the recorded tour changes four steps or more in every bar',diff.filter(d=>d<4).length,12,E.FX.map((k,i)=>k+' '+diff[i]).join(', '));
}
process.exit(failed?1:0);
