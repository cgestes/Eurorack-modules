// The reference uses comb() from Forge. The other delay uses the same
// feedback and saturator, so interpolation and phase can be heard in isolation.
function fineLine(){
 const data=new Float32Array(4096);
 let pos=0,lp=0;
 return {
  read(delay,damping){
   const at=pos-delay,i=Math.floor(at),f=at-i;
   const a=data[(i-1)&4095],b=data[i&4095],c=data[(i+1)&4095],d=data[(i+2)&4095];
   // Third-order Lagrange, interpolating the central interval.
   const y=b+f*((c-b)+(f-1)*((a-2*b+c)*.5+(f+1)*(-a+3*b-3*c+d)/6));
   lp+=damping*(y-lp);
   return y;
  },
  damped:()=>lp,
  write(x){data[pos]=Math.tanh(x);pos=(pos+1)&4095}
 };
}
function loopLength(hz,damp,negative,precise){
 const w=TAU*hz/SR*(negative ? .5 : 1),a=1-damp;
 // Remove the phase delay of the damping pole at the first mode.
 const lag=precise?Math.atan2(a*Math.sin(w),1-a*Math.cos(w))/w:a/damp;
 return clip(SR/hz-lag,3,4094);
}
function delayPair(precise,route){
 const a=precise?fineLine():comb(),b=precise?fineLine():comb();
 const series=route===1,cross=route===2;
 let d1,d2,g1,g2,damp;
 return {
  set(f1,f2,feedback,other,dark){
   damp=.93-.84*dark/100;
   d1=loopLength(f1,damp,feedback<0,precise);
   d2=loopLength(f2,damp,other<0,precise);
   g1=.996*feedback/100;g2=.996*other*.01;
  },
  tick(x,l,r){
   const a1=a.read(d1,damp),b1=b.read(d2,damp);
   const v1=a.damped(),v2=b.damped();
   a.write(x+g1*(cross?v2:v1));
   b.write((series?a1:x)+g2*(cross?v1:v2));
   return l+r===100?a1+r*.01*(b1-a1):(a1*l+b1*r)*.01;
  }
 };
}

function makePair(model,route){
 if(model<2)return delayPair(model===1,route);
 const make=()=>model===4?pressureBank():modalBank(model===3);
 const a=make(),b=make();
 // Makeup stays outside the cross-feedback path. The series tap includes it.
 const makeup=[1,1,2.1,5,1.35][model];
 const series=route===1,cross=route===2;
 let ax=0,bx=0,sa=1,sb=1;
 return {
  set(f1,f2,g1,g2,d){
   a.set(f1,g1,d);b.set(f2,g2,d);
   sa=.00045*g1;sb=.00045*g2;
  },
  tick(x,l,r){
   // A small bounded cross-excitation, sampled before either bank updates.
   const signal=Math.tanh(x);
   const next=a.tick(signal+(cross?sa*bx:0));
   const other=b.tick(series?Math.tanh(next*makeup):signal+(cross?sb*ax:0));
   ax=next;bx=other;
   return (l*next+r*other)*.01*makeup;
  }
 };
}

// Body study. Each processor takes one input, an already transposed root
// frequency, and the same two normalized gestures. Mix stays downstream.
function bodyProcessor(type,shape,pressure){
 const dark=100*(1-shape);
 if(type==='comb'){
  // Forge delay lines in parallel, tuned a fifth apart. Dampen the feedback
  // on the left of Shape, keeping the initial delayed attack intact.
  const pair=delayPair(false,0),regen=pressure*96;
  return {
   tune(hz){pair.set(hz,Math.min(5000,1.5*hz),regen,.95*regen,dark)},
   tick(x){return pair.tick(x,62,38)}
  };
 }
 const id=bodyNames.findIndex(name=>name.toLowerCase()===type);
 if(id<2)throw Error('Unknown body processor');
 const unit=bodyUnit(id);
 return {tune(hz){unit.tune(hz,shape,pressure)},tick:unit.tick};
}
