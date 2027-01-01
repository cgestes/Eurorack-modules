// The defaults leave C's original signal path and deterministic seeds intact.
const textureDefaults={
  comb:0,combDamp:35,bend:0,burst:0,crush:0,vary:0,
  filterType:0,cutoff:2300,qRes:48,envAmt:0,envTime:84,
  noiseSide:0
};
function varyTexture(q,hit){
  let seed=Math.imul((hit||0)+1,0x9e3779b1);
  function offset(){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    return (seed/2147483648-1)*q.vary*.01;
  }
  // Vary the strike and decay inside a fixed beat. Never move A, B or the clock.
  return {pitch:2**(offset()*.17),level:1+.22*offset(),length:1-.32*Math.abs(offset()),
    tilt:offset()*.72,jitter:offset()*.18,seed:(127+Math.round(offset()*1e8))|0};
}
// Zero-delay feedback state variable filter on the full C signal (metal + noise)
// before Drive, with an exponential envelope starting at C Delay.
function cFilter(q){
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
  let sideActive=false;
  return pair=>{
    if((count++&15)===0){
      const g=Math.tan(Math.PI*clamp(q.cutoff*2**env,45,18000)/fs);
      a=1/(1+g*(g+k));b=g*a;c=g*b;env*=envStep;
    }
    pair.m=mid(pair.m);
    if(sideActive||pair.s){sideActive=true;pair.s=side(pair.s)}
  };
}
// Tuned feedback comb resonator after the metal + noise mix. Positive feedback
// builds steel/string harmonics at Ring; negative feedback builds hollow odd
// pipe harmonics matched to Ring. Separate L/R lines widen subtly in stereo.
function combResonator(q,ring){
  const wet=Math.abs(q.comb)*.01,neg=q.comb<0;
  const g=(neg?-1:1)*(.28+.69*wet**.65);
  const mix=Math.min(1,wet*2.5),norm=Math.sqrt(1-g*g);
  const dampHz=18000*(900/18000)**(q.combDamp*.01);
  const lpCoeff=1-Math.exp(-tau*dampHz/fs);
  const base=clamp(fs/(neg?2*ring:ring),4,4090);
  const spread=q.noiseSide?.006*q.noiseSide*.01:0;
  function line(delay){
    const buf=new Float64Array(4096);
    const i0=Math.floor(delay),frac=delay-i0,i1=i0+1;
    let w=0,lp=0;
    return x=>{
      const r0=buf[(w-i0)&4095],r1=buf[(w-i1)&4095];
      const d=r0+frac*(r1-r0);
      lp+=lpCoeff*(d-lp);
      let y=x+g*lp;
      if(y>3||y<-3)y=3*Math.tanh(y/3);
      buf[w]=y;
      w=(w+1)&4095;
      return x+mix*(y*norm-x);
    };
  }
  const left=line(base*(1-spread)),right=line(base*(1+spread));
  let sideActive=!!spread;
  return pair=>{
    if(!sideActive&&!pair.s){
      pair.m=left(pair.m);
      return;
    }
    sideActive=true;
    const l=left(pair.m+pair.s),r=right(pair.m-pair.s);
    pair.m=.5*(l+r);
    pair.s=.5*(l-r);
  };
}
// Sample-and-hold decimation with progressive upper-range bit-step.
function sampleCrusher(q){
  const amount=q.crush*.01,wet=Math.min(1,q.crush/8);
  const rateHz=38000*(600/38000)**amount;
  const step=rateHz/fs;
  const quant=q.crush>50?2**(10-6.5*(q.crush-50)/50):0;
  let phase=1,holdL=0,holdR=0;
  const stepBit=v=>quant?Math.round(v*quant)/quant:v;
  return pair=>{
    const l=pair.m+pair.s,r=pair.m-pair.s;
    phase+=step;
    if(phase>=1){
      phase-=Math.floor(phase);
      holdL=stepBit(l);
      holdR=stepBit(r);
    }
    const outL=l+wet*(holdL-l),outR=r+wet*(holdR-r);
    pair.m=.5*(outL+outR);
    pair.s=.5*(outL-outR);
  };
}
// Multi-hit clap/flam/ratchet envelope before Comb and Filter.
function burstEnvelope(q,decay,jitter){
  const b=q.burst*.01,wet=Math.min(1,q.burst/15);
  const hits=Math.round(2+4*b);
  const span=Math.min(.42*decay*.001,.010+.068*b);
  const step=span/(hits-1);
  const times=[];
  let seed=211;
  for(let k=0;k<hits-1;k++){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    const off=k?(seed/2147483648-1)*.11+jitter*.08:0;
    times.push(Math.max(0,k*step*(1+off)));
  }
  times.push(span);
  const tauSpike=.34*step,skew=q.noiseSide?.0018*q.noiseSide*.01:0;
  function gainAt(t){
    if(t<0)return 0;
    if(t>=span)return 1;
    let k=0;
    while(k+1<hits-1&&t>=times[k+1])k++;
    const u=t-times[k];
    return clamp(u/.0002)*Math.exp(-u/tauSpike)*1.12;
  }
  return (strike,pair)=>{
    const gL=1+wet*(gainAt(strike)-1);
    if(!pair.s&&!skew){
      pair.m*=gL;
      return;
    }
    const gR=skew?1+wet*(gainAt(strike-skew)-1):gL;
    const l=(pair.m+pair.s)*gL,r=(pair.m-pair.s)*gR;
    pair.m=.5*(l+r);
    pair.s=.5*(l-r);
  };
}
// Six-oscillator metallic square bank (TR-808 style) and two-op inharmonic FM.
const squareSix=[1,1.231,1.342,1.653,1.952,2.152];
function metalExtended(shape,t){
  if(shape===4){
    let s=0;
    for(let j=0;j<6;j++)s+=Math.tanh(3.4*Math.sin(t*squareSix[j]));
    return .28*s;
  }
  if(shape===5)return .72*Math.sin(t+2.4*Math.sin(2.414*t))+.36*Math.sin(1.618*t+1.7*Math.sin(3.73*t));
  return metal(shape,t);
}
function textureFrame(q,ring,decay,noise,hit){
  if(!(q.comb||q.bend||q.burst||q.crush||q.filterType||q.noiseSide||q.vary))return null;
  const v=q.vary?varyTexture(q,hit):null;
  const frame={ring:ring*(v?.pitch??1),decay:decay*(v?.length??1),level:v?.level??1,
    phase:0,diff:0,hiss:0,airSide:0};
  const first=noiseSource(q.color,frame.ring,v?.seed);
  const second=q.noiseSide?noiseSource(q.color,frame.ring,(v?.seed??127)^0x42c13b69):null;
  // With independent sources M and S, correlation before drive = 1 - Air side.
  const midGain=Math.sqrt(1-.005*q.noiseSide),sideGain=Math.sqrt(.005*q.noiseSide);
  const comb=q.comb?combResonator(q,frame.ring):null;
  const svf=q.filterType?cFilter(q):null;
  const crush=q.crush?sampleCrusher(q):null;
  const burst=q.burst?burstEnvelope(q,frame.decay,v?.jitter??0):null;
  const bendOct=q.bend/12,bendTau=clamp(.28*frame.decay,12,75)*.001;
  // Tuned noise follows Pitch Bend when both are active.
  let tunedZ1=0,tunedZ2=0,tunedA=0,tunedB=0,tunedC=0,tunedCount=0;
  const bendTuned=q.bend&&q.color===0;
  const rawWhite=bendTuned?noiseSource(1,frame.ring,v?.seed):null;
  const rawWhiteS=bendTuned&&q.noiseSide?noiseSource(1,frame.ring,(v?.seed??127)^0x42c13b69):null;
  let tunedSZ1=0,tunedSZ2=0;
  let prev=0,prevS=0;
  const pair={m:0,s:0};
  frame.tick=strike=>{
    // Advance the original noise even through C Delay, exactly like Classic.
    const m=bendTuned?rawWhite():first();
    const s=bendTuned?(rawWhiteS?rawWhiteS():0):(second?second():0);
    if(strike<0)return;
    let ratio=1;
    if(q.bend){
      ratio=2**(bendOct*Math.exp(-strike/bendTau));
      frame.phase+=frame.ring/fs*(ratio-1);
    }
    let hm=m+(v?.tilt??0)*prev,hs=s+(v?.tilt??0)*prevS;
    prev=m;prevS=s;
    if(bendTuned){
      if((tunedCount++&15)===0){
        const hz=clamp(frame.ring*ratio*2.7,80,14000);
        const g=Math.tan(Math.PI*hz/fs),k=1/.9;
        tunedA=1/(1+g*(g+k));tunedB=g*tunedA;tunedC=g*tunedB;
      }
      const bpM=tunedA*tunedZ1+tunedB*(hm-tunedZ2),lpM=tunedZ2+tunedB*tunedZ1+tunedC*(hm-tunedZ2);
      tunedZ1=2*bpM-tunedZ1;tunedZ2=2*lpM-tunedZ2;hm=bpM*1.9;
      if(rawWhiteS){
        const bpS=tunedA*tunedSZ1+tunedB*(hs-tunedSZ2),lpS=tunedSZ2+tunedB*tunedSZ1+tunedC*(hs-tunedSZ2);
        tunedSZ1=2*bpS-tunedSZ1;tunedSZ2=2*lpS-tunedSZ2;hs=bpS*1.9;
      }
    }
    frame.hiss=midGain*hm;
    frame.diff=sideGain*hs;
  };
  frame.process=(strike,m,s)=>{
    pair.m=m;pair.s=s;
    if(burst)burst(strike,pair);
    if(comb)comb(pair);
    if(svf)svf(pair);
    if(crush)crush(pair);
    return pair;
  };
  return frame;
}
