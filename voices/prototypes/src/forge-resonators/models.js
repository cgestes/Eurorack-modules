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

// Complex poles rotate a stored displacement and velocity. Changing pitch
// rotates the existing state at the new rate without jumping a read head.
// Ratios are voicings for this instrument. Neither bank replays the input.
const skins=[[1,1.58,2.14,2.34,2.89,3.54],[1,.85,.67,.47,.29,.2]];
const plates=[[1,1.41,2.23,3.16,5.73,8.12,13.37,21.31,32.46,54.21],
              [.56,.72,1,.91,.85,.79,.78,.72,.68,.51]];
function modalBank(plate){
 const [ratios,levels]=plate?plates:skins;
 let smooth=0;
 const n=ratios.length,vec=()=>new Float64Array(n);
 const re=vec(),im=vec(),cos=vec(),sin=vec(),amount=vec(),strike=vec();
 return {
  set(root,feedback,dark){
   const f=Math.abs(feedback)*.01,d=dark*.01;
   const length=(plate ? .125 : .043)*Math.pow(plate?22:15,f*f);
   let sum=0;
   for(let j=0;j<n;j++){
    // Reverse polarity selects a second family of partials with a weaker root.
    const ratio=ratios[j]*(feedback<0&&j ? 1+.055*Math.sin(j*2.7) : 1);
    const freq=root*ratio,w=TAU*Math.min(freq/SR,.45);
    const roll=clip((.45*SR-freq)/(.10*SR));
    const treble=plate ? .58*ratio**.60 : .90*ratio;
    const t60=length/(1+d*(.28+treble));
    const radius=Math.exp(-Math.log(1000)/(SR*t60));
    cos[j]=radius*Math.cos(w);sin[j]=radius*Math.sin(w);
    const a=levels[j]*(feedback<0&&!(j%2) ? .44 : 1)*roll/(1+d*d*(ratio-1)*(plate ? .11 : .52));
    sum+=a;
    // Square-root energy scaling with a little extra control on long modes.
    strike[j]=Math.pow(1-radius,.65);
    amount[j]=a;
   }
   const norm=1/Math.sqrt(Math.max(.1,sum));
   for(let j=0;j<n;j++)amount[j]*=norm;
  },
  tick(x){
   // Keep the low modes from masking the metal strike on bass notes.
   if(plate){smooth+=.09*(x-smooth);x-=.74*smooth}
   let y=0;
   for(let j=0;j<n;j++){
    const a=re[j],b=im[j];
    re[j]=cos[j]*a-sin[j]*b+strike[j]*x;
    im[j]=sin[j]*a+cos[j]*b;
    y+=amount[j]*re[j];
   }
   return y;
  }
 };
}
// Broad, short resonances for sustained sources. The filters are the same
// trapezoidal state-variable design as Forge Tone, here in parallel.
function pressureBank(){
 const bottom=svf(),middle=svf(),edge=svf();
 let air,body,hot;
 return {
  set(root,feedback,dark){
   const f=Math.abs(feedback)/100;
   bottom.set(root,1.1+f*f*7);
   middle.set(Math.min(17000,root*(feedback<0?2.38:3.13)),.8+3*f);
   edge.set(Math.min(18300,root*(feedback<0?6.31:8.7)),.62+1.4*f);
   air=.95-.009*dark;body=feedback<0 ? .45 : 1;
   hot=1.35+f;
  },
  tick(x){
   const b=bottom.tick(x,'band'),m=middle.tick(x,'band'),e=edge.tick(x,'band');
   return Math.tanh(hot*(body*b+.76*m+air*e));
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
