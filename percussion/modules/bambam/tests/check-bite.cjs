// node check-bite.cjs [--write]
// Render the current three-position switch against the original listening test.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const src=fs.readFileSync(path.join(__dirname,'../plus.html'),'utf8').split('<script id="synth">')[1].split('</script>')[0];
function engine(code){
  return Function(code+';return {patchAt,render,renderMix,circuitExamples,filter,wav,rate,os,linkFracasPots}')();
}
const {patchAt,render,renderMix,circuitExamples,filter,wav,rate,os,linkFracasPots}=engine(src);
const bandOnly=p=>render({...p,sagRoute:2});
const rms=x=>Math.sqrt(x.reduce((s,v)=>s+v*v,0)/x.length);
const db=v=>20*Math.log10(v);
const blocks=[];
let frames=0;
for(const [id,settings] of [['sag',{}],['furnace',{sag:160,sagUs:10000}],['twin-bus',{sag:160,sagUs:10000}]]){
  const [name,base,opts]=circuitExamples[id];
  const p={...patchAt(base),...opts,...settings,muteGrind:true};
  const off={...p,sag:0},cold={...p,ramp:p.ramp.slice()};
  cold.ramp[4]=0;
  assert.deepEqual(bandOnly(off).send,render(off).send);
  assert.deepEqual(bandOnly(cold).send,render({...cold,sag:0}).send);
  const a=render(p),b=bandOnly(p);
  if(id==='furnace'){
    const [,base,settings]=circuitExamples['sag-bite'];
    assert.deepEqual(render({...patchAt(base),...settings}).send,b.send);
  }
  assert.deepEqual(a.scope,b.scope);
  const pair=[a.send,b.send].map(x=>x.map((v,i)=>v*Math.min(1,i/32,(x.length-i-1)/192)));
  const levels=pair.map(rms);
  const peak=Math.max(...pair.map((x,j)=>x.reduce((s,v)=>Math.max(s,Math.abs(v)/levels[j]),0)));
  const gain=Math.min(.15,.83/peak);
  const starts=[],balance=[];
  for(const [j,x] of pair.entries()){
    const y=x.map(v=>v*gain/levels[j]);
    assert(y.every(v=>Number.isFinite(v)&&Math.abs(v)<.84));
    assert(Math.abs(db(rms(y)/gain))<.001);
    starts.push((frames/rate).toFixed(2));
    // The filter helper runs at rate*os. Scale Hz to use it at the output rate.
    const band=y.map(filter('bp',p.ramp[3]*os,2));
    const low=y.map(filter('lp',300*os)).map(filter('lp',300*os));
    balance.push(db(rms(band)/rms(low)));
    for(let i=0;i<4;i++){blocks.push(y);frames+=y.length}
    const pause=new Float32Array(Math.round(rate*(j?.5:.2)));
    blocks.push(pause);frames+=pause.length;
  }
  console.log(name,p.ramp[3]+' Hz, '+p.ramp[4]+' dB Heat',starts.join(' → ')+' s',
    'change in Bite / low band ratio',(balance[1]-balance[0]).toFixed(2),'dB');
}
const reel=new Float32Array(frames);
let cursor=0;
for(const block of blocks){reel.set(block,cursor);cursor+=block.length}
if(process.argv.includes('--write'))fs.writeFileSync(path.join(__dirname,'../audio/SAG-Bite.wav'),wav(reel));

// Demo 33 in context. Play up, center and down with each folder.
// Apply one trim to both channels of a hit, preserving its stereo image.
const [,base,settings]=circuitExamples['sag-bite'];
const panel={...patchAt(base),...structuredClone(settings)};
linkFracasPots(panel);
const takes=[];
let length=0;
for(const fonderie of [true,false]){
  for(const sagRoute of [0,1,2]){
    const {audio,side}=renderMix({...panel,fonderie,sagRoute});
    const level=Math.hypot(rms(audio),rms(side));
    assert(level>0&&Number.isFinite(level));
    console.log(fonderie?'Fonderie':'Classic',['Pre','Post','Band'][sagRoute],(length/rate).toFixed(2)+' s');
    for(let i=0;i<4;i++){takes.push({at:length,audio,side,level});length+=audio.length}
    length+=Math.round(rate*(sagRoute===2?.5:.2));
  }
}
const mid=new Float32Array(length),sideOut=new Float32Array(length);
const target=.85*Math.min(...takes.map(t=>t.level));
for(const {at,audio,side,level} of takes){
  const k=target/level;
  for(let i=0;i<audio.length;i++){
    mid[at+i]=audio[i]*k;
    sideOut[at+i]=side[i]*k;
    assert(Math.abs(mid[at+i])+Math.abs(sideOut[at+i])<1);
  }
}
if(process.argv.includes('--write'))fs.writeFileSync(path.join(__dirname,'../audio/SAG-three-way.wav'),wav(mid,sideOut));
