// node melody/modules/dynamiteur/tests/check.mjs : what the twelve fills promise, on every starting patch.
import {readFileSync} from 'node:fs';
const src=readFileSync(new URL('../../../prototypes/detonneur.html',import.meta.url),'utf8').match(/<script id="engine">([\s\S]*?)<\/script>/)[1];
const E=new Function(src+';return {PRESETS,KICKS,kickNames,buildSong,SCALES,scaleNames,mod,strikes,Derailleur,Dynamiteur,CELLS,RATES,EVERY,SIZES,KICK,figure,blowHome,fxHome}')();
const copy=x=>JSON.parse(JSON.stringify(x)),key=x=>JSON.stringify(x),K=E.KICK,everyone=[1,1,1,1],kickOnly=[0,0,0,1],at=name=>E.CELLS.findIndex(c=>c[0]===name);
let failed=0;const tally=new Map(),count=(name,bad,n=1)=>{const t=tally.get(name)||[0,0];tally.set(name,[t[0]+bad,t[1]+n])};
const report=(name,bad,total,extra='')=>{if(bad)failed++;console.log((bad?'FAIL ':'ok   ')+name+': '+bad+' of '+total+(extra?' · '+extra:''))};
const songOf=(p,pass=0,kick=E.KICKS[E.kickNames[p.kick]])=>E.buildSong(p,pass,kick);
// Plays the pair of expanders as the page does. hands(boom,n) presses the pads before step n.
function perform(song,steps,set={},aim=kickOnly,hands=()=>{},dice=0,from=0){
  const rack=new E.Derailleur(),boom=new E.Dynamiteur(dice),fx={...E.fxHome,grid:0},all={...E.blowHome,...set},out=[];
  for(let n=0;n<steps;n++){const T=(from+n)%song.total;hands(boom,n);out.push({lists:boom.step(n,T,song,rack.step(n,T,song,fx),all,aim,(v,t)=>rack.note(v,t,song,fx)),now:boom.now})}
  return out;
}
const bare=x=>key(x.lists[K].map(({t,...e})=>e)),tap=(b,c)=>{b.press(c);b.release(c,true)},hits=x=>x.filter(e=>e.midi),lane=(run,v)=>run.map(x=>x.lists[v]);
const starts=(run,v)=>lane(run,v).flatMap((x,n)=>hits(x).map(e=>+(n+e.off).toFixed(4)));

report('every bar has sixteen steps',E.CELLS.filter(c=>c[1].length!==16||/[^xyr._]/.test(c[1])).length,12);
report('the counted shares add up to one at each place',[0,1,2,3].filter(i=>Math.abs(E.CELLS.reduce((s,c)=>s+c[2][i],0)-1)>.025).length,4);
E.CELLS.forEach((c,i)=>E.SIZES.forEach(b=>{const f=E.figure(i,b);count('SIZE is the length of the fill',b&&f.length!==4*b?1:0);if(b>=4)count('a longer size ends as drawn',f.endsWith(E.figure(i,0))?0:1)}));

for(const base of E.PRESETS)for(let s=0;s<6;s++){
  const p=copy(base);if(s)p.seeds=[s*137+3,s*137+4,s*137+5];
  const song=songOf(p),steps=Math.min(128,song.total),dry=perform(song,steps),scale=E.SCALES[E.scaleNames[p.g.scale]];
  dry.forEach((x,T)=>{
    count('no fill, no change to the kick',(x.lists[K].length?1:0)!==song.hit[T]||x.now?1:0);
    for(let v=0;v<3;v++)count('no fill, no change to the voices',hits(x.lists[v]).length?song.lanes[v].on[T]&&x.lists[v][0].midi===song.lanes[v].midi[T]?0:1:song.lanes[v].on[T]);
  });
  E.CELLS.forEach(([name,bar],c)=>{
    // A tap on beat one plays this bar out, and nothing after it.
    const wet=perform(song,32,{interval:-5,step:1},everyone,(b,n)=>{if(n===0)tap(b,c)}),first=16-E.figure(c,0).length;
    for(let n=0;n<32;n++)if(n<first||n>=16)count('a fill changes only its own beats',key(wet[n].lists)!==key(dry[n].lists)?1:0);
    for(let n=first;n<16;n++){
      count('FILL is high for the length of the fill',wet[n].now?.cell===c?0:1);
      count('RISE climbs to the end',n===15?Math.abs(wet[n].now.rise-1)>1e-9?1:0:wet[n+1].now.rise>wet[n].now.rise?0:1);
      const want=/[xyr]/.test(bar[n])?1:0;
      for(let v=0;v<4;v++){
        count('every lane plays the drawn bar',hits(wet[n].lists[v]).length!==want?1:0);
        if(bar[n]==='_')count('silence stops what was sounding',wet[n].lists[v].some(e=>e.choke)?0:1);
        for(const e of hits(wet[n].lists[v]))if(v<3)count('the voices stay in the scale',scale.includes(E.mod(e.midi-p.g.key,12))?0:1);
      }
    }
    if(name==='Ring'&&song.hit[0]&&song.hit[4])count('Ring holds the kick on one through the bar',wet[4].lists[K][0]?.hold>11.9?0:1);
    // Holding repeats it on every bar. Letting go gives the bar back at once.
    const held=perform(song,64,{},kickOnly,(b,n)=>{if(n===0)b.press(c);if(n===40)b.release(c,false)});
    for(let n=0;n<16;n++)if(song.kickAt(n)===song.kickAt(n+16))count('a held pad plays every bar',bare(held[n])!==bare(held[n+16])&&!(n===0||bar[n]==='.')?1:0);
    for(let n=40;n<64;n++)count('letting go returns to the kick, in place',key(held[n].lists)!==key(dry[n].lists)?1:0);
    // The last beat belongs to the next bar as well.
    const late=perform(song,48,{},kickOnly,(b,n)=>{if(n===13)tap(b,c)});
    for(let n=16;n<32;n++)count('a tap on the last beat plays the next bar',!!late[n].now!==n-16>=first?1:0);
    for(let n=32;n<48;n++)count('and stops there',late[n].now?1:0);
    const other=perform(song,16,{},kickOnly,(b,n)=>{if(n===0)tap(b,c)});
    for(let n=0;n<16;n++)count('voices that are not chosen play on',key(other[n].lists.slice(0,3))!==key(dry[n].lists.slice(0,3))?1:0);
  });
  // Rolls.
  E.RATES.forEach(([name,d],rate)=>{
    const run=perform(song,16,{rate,interval:-3,step:1,decay:20},kickOnly,(b,n)=>{if(n===0)tap(b,at('Roll 4'))}),roll=run.flatMap((x,n)=>n>11?hits(x.lists[K]).map(e=>({...e,t:n+e.off})):[]);
    count('a roll strikes at its rate',roll.length!==Math.ceil(4/d-1e-6)||roll.some((e,i)=>Math.abs(e.t-12-i*d)>1e-6)?1:0);
    count('INTERVAL starts a roll and STEP moves it',roll.some((e,i)=>e.midi!==song.home-3+i)?1:0);
    count('DECAY fades it',roll.some((e,i)=>Math.abs(e.vel-.8**i)>1e-9)?1:0);
    count('each strike ends before the next',roll.some((e,i)=>i+1<roll.length&&e.t+e.len>roll[i+1].t+1e-9)?1:0);
  });
  // The kick as a bass line.
  for(let t=0;t<song.total;t+=4){const n=song.kickAt(t),c=song.chords[t];count('CHORD puts the kick on the root',E.mod(n-p.g.key-scale[c.degree],12)?1:0);count('within six semitones of home',Math.abs(n-song.home)>6?1:0)}
  // The dice.
  const long={...p,g:{...p.g,bars:3}},big=songOf(long),n=big.total,run=(set,dice=0,hands,aim=kickOnly)=>perform(big,n,set,aim,hands,dice);
  const bars=r=>Array.from({length:n/16},(_,b)=>r.slice(b*16,b*16+16).some(x=>x.now)?1:0);
  E.EVERY.forEach((every,i)=>count('EVERY counts the bars',key(bars(run({every:i,chance:100})))!==key(Array.from({length:n/16},(_,b)=>every&&(b+1)%every===0?1:0))?1:0));
  count('CHANCE 0 never fills',bars(run({every:3,chance:0})).some(Boolean)?1:0);
  count('BREAK ends every section at 100',key(bars(run({break:100})))!==key(Array.from({length:n/16},(_,b)=>(b+1)%8===0?1:0))?1:0);
  const set={every:3,break:60},again=x=>key(x.map(y=>y.now));
  count('the same throw gives the same fills',again(run(set,5))!==again(run(set,5))?1:0);
  const only=run({every:2,chance:100},3,(b,i)=>{if(!i){b.choose(0,at('Stop'));b.choose(0,at('Ring'))}});
  for(const x of only)if(x.now)count('the dice keep to the chosen pads',[at('Stop'),at('Ring')].includes(x.now.cell)?0:1);
  // Two bars of fill, and wild knobs.
  const two=run({every:4,chance:100,size:4});for(let b=0;b<n/16;b++)count('8 beats reach back over two bars',!!two[b*16].now!==(b%8===6||b%8===7)?1:0);
  const wild=run({every:1,chance:100,size:s%5,rate:s%5,interval:s*4-12,step:s*3-7,decay:s*20,land:s%2},s,(b,i)=>{if(i%23===0)tap(b,(i+s)%12)},everyone);
  for(let v=0;v<4;v++){const l=lane(wild,v).flatMap((x,i)=>hits(x).map(e=>({...e,t:i+e.off})));
    l.forEach((e,i)=>count('wild settings stay playable',!(e.len>0)||!(e.off>=0&&e.off<1.5)||e.midi<12||e.midi>115||e.vel<0||e.vel>1||(v===K&&(e.midi<16||e.midi>72))||l[i+1]&&l[i+1].t<e.t?1:0))}
}
{ // Left to themselves, the dice follow the counts.
  const p=copy(E.PRESETS[6]),song=songOf(p),got=E.CELLS.map(()=>0),N=6000,set={...E.blowHome,every:3,chance:100};
  for(let d=0;d<N;d++)got[new E.Dynamiteur(d).plan(song,3,set).cell]++;
  const off=got.map((g,i)=>Math.abs(g/N-E.CELLS[i][2][0]/1.02));report('the dice pick as often as the records do',off.filter(x=>x>.02).length,12,E.CELLS.map((c,i)=>c[0]+' '+Math.round(100*got[i]/N)).join(', '));
  report('a throw changes the fills',new Set(Array.from({length:40},(_,d)=>Array.from({length:8},(_,b)=>new E.Dynamiteur(d).plan(song,b*4+3,set).cell).join())).size>35?0:1,1);
}
for(const [name,[bad,n]] of tally)report(name,bad,n);
process.exit(failed?1:0);
