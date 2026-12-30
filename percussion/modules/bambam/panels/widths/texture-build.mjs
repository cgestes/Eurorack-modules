// Adapt the shared 64 HP synth in this player only. The older comparison
// panels and the stereo study still use the same factory sounds.
export function texturePlayer({replace,read}){
  replace('function noiseSource(color,ring){\n  let seed=127;',read('texture.js')+'\nfunction noiseSource(color,ring,seed=127){');
  replace('for(const q of p.channels)q.fxSide=100;',`for(const q of p.channels)q.fxSide=100;
  Object.assign(p.channels[2],textureDefaults);`);
  replace('function layer(i,q){','function layer(i,q,frame=null){');
  replace('const sample=(t,dt,position)=>{\n    const x=i===2?metal(q.shape,tau*t):scanSample(q,t,dt,position);',`const modal=frame&&q.material?modalHead(q,frame,1,0):null;
  if(modal)for(const h of heads)h.modal=modalHead(q,frame,h.r,h.phase);
  const sample=(t,dt,position,head)=>{
    const x=modal?head():i===2?metal(q.shape,tau*t):scanSample(q,t,dt,position);`);
  replace('let m=sample(t,dt,position),s=0;', 'let m=sample(t,dt,position,modal),s=0;');
  replace('sample(t*h.r+h.phase,dt*h.r,position);','sample(t*h.r+h.phase,dt*h.r,position,h.modal);');
  replace('    out.m=amp*drive(m);',`    if(frame){
      m*=frame.amp;
      s=(s+frame.airSide)*frame.amp;
    }
    out.m=amp*drive(m);`);
  replace('return [env*gate,ring/env*(1-noiseMix),air/env*noiseMix*hiss];',
    'return [env*gate,ring/env*(1-noiseMix),air/env*noiseMix*hiss,air/env*noiseMix];');
  replace('const texture=extended?textureMotion(x,dc,noise*.01):null;',`const frame=C&&vc&&!p.muteTexture&&!p.textureBypass?textureFrame(p.channels[2],fc,dc,noise*.01,p.textureHit):null;
  const decayC=frame?frame.decay:dc;
  const texture=extended?textureMotion(x,decayC,noise*.01):null;`);
  replace('const [aLayer,bLayer,cLayer]=p.channels.map((q,i)=>layer(i,q));',
    'const [aLayer,bLayer,cLayer]=p.channels.map((q,i)=>layer(i,q,i===2?frame:null));');
  replace('const panActive=p.channels.some(', 'const panActive=!!(frame&&p.channels[2].noiseSide)||p.channels.some(');
  replace('const nextNoise=noiseSource(p.channels[2].color,fc);','const nextNoise=!frame&&noiseSource(p.channels[2].color,fc);');
  replace('const hiss=nextNoise();\n    const strike=t-lag*.001,z=strike*1000/dc;',`const strike=t-lag*.001,z=strike*1000/decayC;
    if(frame)frame.tick(strike,a.m,bass.m,pitchA,cycles,ampA*ea,ampB*eb);
    const hiss=frame?frame.hiss:nextNoise();
    const cPhase=frame?frame.ring*strike+frame.phase:fc*strike;
    const cLevel=frame?ampC*frame.level:ampC;`);
  replace('const [gate,metalScale,air]=texture(strike,hiss);',`const [gate,metalScale,air,airGain]=texture(strike,hiss);
      if(frame)frame.airSide=frame.diff*(airGain||0);`);
  replace('c=cLayer(ampC*gate,fc*strike,','c=cLayer(cLevel*gate,cPhase,');
  replace('}else c=cLayer(ampC*ec,fc*strike,fc/fs,strike,noise*.01,hiss);',`}else{
      if(frame)frame.airSide=frame.diff*noise*.01;
      c=cLayer(cLevel*ec,cPhase,fc/fs,strike,noise*.01,hiss);
    }`);
  replace("'Setup','Stereo FX']", "'Setup','Stereo FX','Material','Filter','Modulation']");
  replace('3,0,2,4][n];','3,0,2,4,1,2,5][n];');
  replace("['0fxSide','1fxSide','2fxSide','@sagLink','s1']];",`['0fxSide','1fxSide','2fxSide','@sagLink','s1'],
   i===2?row('material','damping','inharm','vary','shape'):null,
   i===2?row('filterType','cutoff','qRes','envAmt','envTime'):null,
   i===2?row('modSource','modType','modDepth','modRatio','noiseSide'):null];
 if(i===2)side[4]='2noiseSide';`);
  replace("i===2&&bank===2?setupPage:i===4&&bank===4?stereoPage:i;",`edit===2&&i===1&&bank===1?12:edit===2&&i===5&&bank===5?14:
     edit===2&&i===2&&bank===2?13:i===2&&(bank===2||bank===13)?setupPage:i===4&&bank===4?stereoPage:i;`);
  replace("const levers=new Set(",read('texture-controls.js')+'\nconst levers=new Set(');
  replace(" ['C · Envelope',moreRows[2]]",` ...textureGroups.map(([,title,,keys])=>['C · '+title,keys.map(k=>'2'+k)]),
 ['C · Envelope',moreRows[2]]`);
  replace("if(k.endsWith('fxSide'))return",`const tex=textureGroups.find(g=>g[3].includes(k.slice(1))&&k[0]==='2');
 if(tex)return k==='2noiseSide'?'Side ⇧4 · Tune ×2 ⇧4':({12:'Voice',13:'Shape',14:'Tune'})[tex[2]]+' ×2 '+(mapEncoder(tex[2],k));
 if(k.endsWith('fxSide'))return`);
  replace('const mapLocation=k=>{',`function mapEncoder(n,k){
 const i=pages[2].rows[n-1].indexOf(k);
 return i===4?'⇧4':'E'+(i+1);
}
const mapLocation=k=>{`);
  replace("studies.push(...hardBanks());",read('texture-bank.js')+`
studies.push(...hardBanks());
const firstTextureSound=(banks.length+studies.length)*4;
const extraBanks=extendedBanks();
studies.push(...textureBanks(),...extraBanks.texture);
const afterTexture=(banks.length+studies.length)*4;
studies.push(...extraBanks.live);
const texturePreset=i=>i>=firstTextureSound&&i<afterTexture;`);
  replace("p.channels[1].subLevel=s.sub;",`p.channels[1].subLevel=s.sub;
  if(s.tex)Object.assign(p.channels[2],s.tex);
  if(s.fxSide){
    p.stereoFX=true;
    p.sagLink=s.sagLink;
    p.channels.forEach((q,i)=>q.fxSide=s.fxSide[i]);
  }
  if(s.muted!=null)p.on[s.muted]=false;
  if(s.dryOnly!=null){
    const i=s.dryOnly,q=p.channels[i];
    q.parkedFX=[q.direct?q.levels[0]:0,p.send[i]?q.levels[1]:0,q.grind?q.levels[2]:0];
    q.levels=[Math.max(...q.parkedFX),0,0];
    q.direct=true;p.send[i]=q.grind=false;
  }`);
  replace("const families=['All','Frenchcore'", "const families=['All','Texture','Live','Frenchcore'");
  replace("const page=['Voice','Shape','Scan','Side','Tune','Scan ×2','Tune ×2','Scan ×2','Play ×2'][i];",
    "const page=['Voice','Shape','Scan','Side','Tune','Scan ×2','Tune ×2','Scan ×2','Play ×2','Setup','Stereo FX','Voice ×2','Shape ×2','Tune ×2'][i];");
  replace('    if(current.closed)current.closed.stop(at);',`    if(current.closed)current.closed.stop(at);
    if(current.previous)current.previous.stop(at+fade+.002);`);
  replace('      source.disconnect();amp.disconnect();\n      if(current?.source===source)current=null;',`      source.disconnect();
      if(current?.gain!==gain||current.source===source)amp.disconnect();
      if(current?.source===source)current=null;`);
  replace('current={source,gain,start:at,period:data.duration,origin:at-offset};','current={source,gain,amp,start:at,period:data.duration,origin:at-offset};');
  replace('  return {play,stop,choke,phaseAt,get current()',`  function queue(master,left,right){
    const cursor=current,ctx=master.context;
    const {period,origin,amp}=cursor;
    const audio=ctx.createBuffer(2,left.length,rate);
    audio.copyToChannel(left,0);audio.copyToChannel(right,1);
    const at=origin+Math.ceil((ctx.currentTime+.012-origin)/period)*period;
    const source=ctx.createBufferSource();
    source.buffer=audio;source.loop=true;source.connect(amp);
    cursor.previous=cursor.source;cursor.previous.stop(at);
    cursor.source=source;
    source.onended=()=>{
      source.disconnect();
      if(current!==cursor||cursor.source===source)amp.disconnect();
    };
    source.start(at);
    return at;
  }
  return {play,stop,choke,queue,phaseAt,get current()`);
  replace('function begin(keep){',read('texture-loop.js')+`\nfunction begin(keep){`);
  replace('player.play(master,mono?audio:left,mono?audio:right,running,keep);',`player.play(master,mono?audio:left,mono?audio:right,running,keep);
 if(running&&player.current){
   const active=p;
   variableLoop(player,master,linked?p:{...p,bypass:true,muteGrind:true},mono,next=>{
     if(p!==active||queued)return;
     if(!linked)p.textureHit=(p.textureHit||0)+1;
     sound=next;paintScreen();textureUI?.trace();
   });
 }`);
  replace('if(sound?.cycle!==running)queued=SYNTHESIZE;',`if(varies(p)){p.textureHit=(p.textureHit||0)+1;queued=SYNTHESIZE}
   if(sound?.cycle!==running)queued=SYNTHESIZE;`);
  replace('let chosen,preview,group=', 'let chosen,preview,auditionHit=0,group=');
  replace('audition.play(master,preview.left,preview.right,loop,false);',`const sample=patchAt(chosen);
     if(varies(sample)){
       sample.textureHit=++auditionHit;
       preview=renderMix(sample,{cycle:loop});
     }
     audition.play(master,preview.left,preview.right,loop,false);
     if(loop)variableLoop(audition,master,sample,false);`);
  replace('</style>\n</head>',read('texture-lab.css')+'</style>\n</head>');
  replace('<button id="strike">HIT</button>', '<button id="textureOpen" aria-haspopup="dialog">Texture</button><button id="strike">HIT</button>');
  replace('</main>', '</main>\n'+read('texture-lab.html'));
  replace('let preset=12,p,edit=1,linked=true,patched=false;', 'let textureUI;\nlet preset=12,p,edit=1,linked=true,patched=false;');
  replace('function choose(n){', 'function choose(n){\n textureUI?.reset(n);');
  replace('const firstPage=edit===2?',`if(!p.on[edit])edit=p.on.findIndex((on,j)=>on&&p['abc'[j]][4]);
 const firstPage=edit===2?`);
  replace('selectBank(n<20?0:firstPage);showSound(n);',`if(texturePreset(n))edit=2;
 selectBank(texturePreset(n)?textureGroups[textureTab(n)][2]:n<20?0:firstPage);
 if(texturePreset(n)&&textureTab(n)===3&&matrixActive())shifted=true;
 showSound(n);`);
  replace('function refresh(stage=SYNTHESIZE){','function refresh(stage=SYNTHESIZE){\n textureUI?.sync();');
  replace('if(resume)begin(true);\n paintScreen();','if(resume)begin(true);\n paintScreen();textureUI?.trace();');
  replace('function syncTransport(){', 'function syncTransport(){\n textureUI?.sync();');
  replace('initFullscreen();',read('texture-ui.js')+'\ninitFullscreen();\ntextureUI=initTextureLab();');
}
