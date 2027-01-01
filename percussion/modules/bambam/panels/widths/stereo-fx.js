// 64 HP Stereo FX. Both channels of a bus share the knobs and pitch tracker.
// Only detector *gains* are linked. The audio never crosses between channels.
// One instance per bus, evaluated at that bus's selected SAG position.
function sagPair(percent,timeUs,link){
  if(!percent)return null;
  const amount=clamp(link*.01);
  const detector=()=>sagStage(percent,timeUs,fs,true);
  const left=amount<1&&detector(),right=amount<1&&detector(),common=amount>0&&detector();
  return pair=>{
    const a=pair.l,b=pair.r;
    const g=common?common(Math.max(Math.abs(a),Math.abs(b))):0;
    pair.l=a*(left?(1-amount)*left(a)+amount*g:g);
    pair.r=b*(right?(1-amount)*right(b)+amount*g:g);
  };
}
function stereoReturns(p,levelF,levelG,[xa,xb,xc],[ga,gb,gc]){
  const [gain,,shift,hz,drive]=p.fx;
  const bias=shift*.005,route=p.sagRoute,link=p.sagLink??0;
  const sagF=levelF&&sagPair(p.sag,p.sagUs,link);
  const sagG=levelG&&sagPair(p.sag,p.sagUs,link);
  function channel(){
    const ramp=p.fonderie?reanimate(p.ramp):null;
    const heat=p.fonderie?biteDrive(p.ramp,p.profile):null;
    const emphasis=p.fonderie?filter('bp',p.ramp[3],driveProfiles[p.profile][2]):filter('bp',hz,2.1);
    const tone=filter('lp',6800),hp1=filter('hp',120),hp2=filter('hp',120);
    const grind=levelG&&(p.splitGrind?splitGrinder(p.split,levelG):grinder(p.grind));
    return {
      shape:ramp||((x,env,pitch,progress,m)=>fold((.5+.075*gain)*x,m,bias)),
      emphasis,grind,
      finish(x,band){
        const hot=heat?heat(x,band):tone(Math.tanh((.65+.058*drive)*(x+3.6*band)));
        return levelF*hp2(hp1(hot));
      }
    };
  }
  const left=channel(),right=channel();
  const [a,b,c]=p.channels.map((q,i)=>{
    const gain=(q.fxSide??100)*.01;
    if(!gain||!(levelF&&p.send[i]||levelG&&q.grind))return ()=>0;
    // The send has its own phase network. B here is after formants but before
    // Clean Sub. Keep the existing dry copy and its gain completely independent.
    const phase=layerSide({...q,direct:true,levels:[100]});
    return voice=>gain*(voice.s+(phase?phase(voice.m):0));
  });
  const f={l:0,r:0},g={l:0,r:0},band={l:0,r:0};
  const out={l:0,r:0,input:0,ramped:0};
  // Reuse every pair over the entire 192 kHz inner loop.
  return (A,B,C,sourceB,externalB,{env,pitch,progress},m)=>{
    const sa=a(A),sb=b(B),sc=c(C);
    if(levelF){
      const sideB=externalB?0:sb;
      f.l=xa*(A.m+sa)+xb*(sourceB+sideB)+xc*(C.m+sc);
      f.r=xa*(A.m-sa)+xb*(sourceB-sideB)+xc*(C.m-sc);
      if(sagF&&route===0)sagF(f);
      out.input=.5*(f.l+f.r);
      f.l=left.shape(f.l,env,pitch,progress,m);
      f.r=right.shape(f.r,env,pitch,progress,m);
      out.ramped=.5*(f.l+f.r);
      if(sagF&&route===1)sagF(f);
      band.l=left.emphasis(f.l);
      band.r=right.emphasis(f.r);
      if(sagF&&route===2)sagF(band);
      out.l=left.finish(f.l,band.l);
      out.r=right.finish(f.r,band.r);
    }else out.l=out.r=0;
    out.fold=(out.l+out.r)*.5;
    if(levelG){
      g.l=ga*(A.m+sa)+gb*(B.m+sb)+gc*(C.m+sc);
      g.r=ga*(A.m-sa)+gb*(B.m-sb)+gc*(C.m-sc);
      if(sagG)sagG(g);
      out.l+=left.grind(g.l);
      out.r+=right.grind(g.r);
    }
    return out;
  };
}
