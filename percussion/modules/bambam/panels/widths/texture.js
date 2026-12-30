// The defaults leave C's original signal path and deterministic seeds intact.
const textureDefaults={
  material:0,damping:45,inharm:50,vary:0,
  filterType:0,cutoff:2300,qRes:48,envAmt:0,envTime:84,
  modSource:0,modType:0,modDepth:65,modRatio:2,noiseSide:0
};
const textureRatios=[.25,.5,1,1.5,2,3,4,8];
// Each row defines eight modes, their excitation weights and a decay multiplier.
const materials=[
  ['Classic'],
  ['Steel',   [1,1.47,2.44,2.9,3.8,4.52,5.64,6.45], [1,.8,.44,.55,.31,.52,.33,.2],1.3],
  ['Glass',   [1,2.32,3.04,4.26,4.42,5.86,7.44,8.2],[1,.54,.27,.39,.2,.13,.12,.08],1.65],
  ['Chain',   [1,1.06,1.72,1.83,2.26,3.65,4.3,5.7],[.52,.62,.75,.9,.57,.45,.32,.28],.47],
  ['Spring',  [1,1.033,1.088,1.55,2.48,2.62,3.7,4.1],[1,.84,.42,.25,.49,.5,.21,.23],1.05],
  ['Concrete',[1,1.31,1.48,1.77,2.01,2.26,3.14,4.2],[1,.97,.55,.4,.34,.2,.17,.08],.23],
  ['Cymbal',  [1,1.4,2.23,3.18,4.39,5.23,6.18,7.9],[.26,.42,.38,.55,.63,.89,.54,.76],.96],
  ['Scrap',   [1,1.17,1.97,2.38,2.83,3.01,4.63,6.3],[.58,.85,.39,.89,.4,.7,.66,.28],.67]
];
function varyTexture(q,hit){
  let seed=Math.imul((hit||0)+1,0x9e3779b1);
  function offset(){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    return (seed/2147483648-1)*q.vary*.01;
  }
  // Vary the strike and decay inside a fixed beat. Never move A, B or the clock.
  return {pitch:2**(offset()*.17),level:1+.22*offset(),length:1-.32*Math.abs(offset()),
    tilt:offset()*.72,drift:offset()*.03,seed:(127+Math.round(offset()*1e8))|0};
}
// Zero-delay feedback state variable filter. One coefficient set per L/R pair,
// with separate integrators and an exponential envelope relative to C Delay.
function airFilter(q){
  const k=2**(1-q.qRes*.06),gain=1/Math.sqrt(Math.max(1,1/k));
  const envStep=Math.exp(-16/(.001*fs*q.envTime));
  let env=q.envAmt*.05,count=0,a,b,c;
  function channel(){
    let z1=0,z2=0;
    return x=>{
      const bp=a*z1+b*(x-z2),lp=z2+b*z1+c*(x-z2);
      z1=2*bp-z1;z2=2*lp-z2;
      if(q.filterType===1)return gain*lp;
      if(q.filterType===2)return gain*bp;
      if(q.filterType===3)return gain*(x-k*bp-lp);
      return x-k*bp;
    };
  }
  const mid=channel(),side=channel();
  return frame=>{
    if((count++&15)===0){
      const g=Math.tan(Math.PI*clamp(q.cutoff*2**env,45,18000)/fs);
      a=1/(1+g*(g+k));b=g*a;c=g*b;env*=envStep;
    }
    frame.hiss=mid(frame.hiss);
    frame.diff=side(frame.diff);
  };
}
// One stable, damped complex pole pair per mode. The impulse and a short
// noise burst excite the material. Modulation changes rotation, never radius.
function modalHead(q,frame,ratio,phase){
  const [,partials,weights,life]=materials[q.material];
  const cos=new Float64Array(8),sin=new Float64Array(8),amp=new Float64Array(8);
  const x=new Float64Array(8),y=new Float64Array(8),step=new Float64Array(8),loss=new Float64Array(8);
  const fm=q.modType===3&&q.modDepth;
  let power=0;
  for(let j=0;j<8;j++){
    const r=(j+1)*(partials[j]/(j+1))**(q.inharm*.02)*(1+frame.drift*j/7);
    const hz=frame.ring*ratio*r;
    const decay=life*frame.decay*.001/(.28+.055*q.damping*(.22+j*.34));
    loss[j]=Math.exp(-4/(fs*decay));
    step[j]=tau*hz/fs;
    cos[j]=loss[j]*Math.cos(step[j]);sin[j]=loss[j]*Math.sin(step[j]);
    amp[j]=weights[j]*clamp((17500-hz)/2500);
    power+=amp[j]**2;
    x[j]=Math.cos(tau*phase*r);y[j]=Math.sin(tau*phase*r);
  }
  const norm=.84/Math.sqrt(Math.max(.12,power));
  return ()=>{
    let sum=0;
    for(let j=0;j<8;j++){
      if(!amp[j])continue;
      let c=cos[j],s=sin[j];
      if(fm){
        const angle=Math.min(.59,step[j]*frame.scale);
        c=loss[j]*Math.cos(angle);s=loss[j]*Math.sin(angle);
      }
      const re=x[j]+frame.excite;
      x[j]=c*re-s*y[j];y[j]=s*re+c*y[j];
      sum+=amp[j]*y[j];
    }
    return norm*sum;
  };
}
function textureFrame(q,ring,decay,noise,hit){
  if(!(q.material||q.filterType||q.modType&&q.modDepth||q.noiseSide||q.vary))return null;
  const v=q.vary?varyTexture(q,hit):null;
  const frame={ring:ring*(v?.pitch??1),decay:decay*(v?.length??1),level:v?.level??1,
    drift:v?.drift??0,scale:1,phase:0,amp:1,excite:0,diff:0,hiss:0};
  const first=noiseSource(q.color,frame.ring,v?.seed);
  const second=q.noiseSide?noiseSource(q.color,frame.ring,(v?.seed??127)^0x42c13b69):null;
  // With independent sources M and S, correlation before drive = 1 - Noise Side.
  const midGain=Math.sqrt(1-.005*q.noiseSide),sideGain=Math.sqrt(.005*q.noiseSide);
  const filter=q.filterType&&airFilter(q);
  const depth=q.modDepth*.01,multiple=textureRatios[q.modRatio];
  let prev=0,prevS=0;
  frame.tick=(strike,a,b,phaseA,phaseB,ampA,ampB)=>{
    // Advance the original noise even through C Delay, exactly like Classic.
    const m=first(),s=second?second():0;
    if(strike<0)return;
    frame.hiss=midGain*(m+(v?.tilt??0)*prev);
    frame.diff=sideGain*(s+(v?.tilt??0)*prevS);
    prev=m;prevS=s;
    if(filter)filter(frame);
    frame.excite=strike<.0025 ? .026*noise*frame.hiss*(1-strike/.0025) : 0;
    if(q.modType&&depth){
      const src=q.modSource===0?b:q.modSource===1?a:q.modSource===2?
        ampB*Math.sin(tau*phaseB*multiple):ampA*Math.sin(tau*phaseA*multiple);
      const mod=Math.tanh(2.4*src);
      if(q.modType===1)frame.amp=1+depth*mod;
      if(q.modType===2)frame.amp=1-depth+depth*mod;
      if(q.modType===3)frame.scale=2**(mod*depth*2);
    }
    frame.phase+=frame.ring/fs*(frame.scale-1);
  };
  return frame;
}
