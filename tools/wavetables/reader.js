// Shared by the two standalone players. Build once outside the sample loop.
// Coefficients already contain 1/N. Mirror the positive frequencies and use
// an unscaled inverse FFT for each progressively band-limited octave.
const zicSize=2048,zicOctaves=9,zicLimit=1<<(zicOctaves-1);
const zicCycles=(()=>{
 const N=zicSize,rev=new Uint16Array(N),re=new Float64Array(N),im=new Float64Array(N);
 const cos=new Float64Array(N/2),sin=new Float64Array(N/2);
 for(let i=0;i<N;i++)rev[i]=(rev[i>>1]>>1)|((i&1)*(N>>1));
 for(let i=0;i<N/2;i++){cos[i]=Math.cos(2*Math.PI*i/N);sin[i]=Math.sin(2*Math.PI*i/N)}
 return (frames,coefficients,normalize=false)=>{
  const levels=Array.from({length:zicOctaves},()=>new Float32Array(frames*N));
  const a=new Float64Array(zicLimit+1),b=new Float64Array(zicLimit+1);
  for(let frame=0;frame<frames;frame++){
   a.fill(0);b.fill(0);coefficients(frame,a,b);
   const offset=frame*N;
   for(let level=0;level<levels.length;level++){
    re.fill(0);im.fill(0);
    for(let n=1;n<=(1<<level);n++){
     re[rev[n]]=re[rev[N-n]]=a[n];
     im[rev[n]]=b[n];im[rev[N-n]]=-b[n];
    }
    for(let half=1;half<N;half*=2){
     const stride=N/(2*half);
     for(let base=0;base<N;base+=2*half){
      for(let j=base,k=0;j<base+half;j++,k+=stride){
       const h=j+half,r=cos[k]*re[h]-sin[k]*im[h],s=cos[k]*im[h]+sin[k]*re[h];
       re[h]=re[j]-r;im[h]=im[j]-s;re[j]+=r;im[j]+=s;
      }
     }
    }
    levels[level].set(re,offset);
   }
   if(normalize){
    let power=0,peak=0;
    for(const v of re){power+=v*v;peak=Math.max(peak,Math.abs(v))}
    const gain=Math.min(.43/Math.sqrt(power/N),.999/peak);
    for(const row of levels)for(let j=offset;j<offset+N;j++)row[j]*=gain;
   }
  }
  return levels;
 };
})();
function zicBank(name,steps,gain=1){
 // AudioWorkletGlobalScope does not guarantee atob or TextDecoder.
 const src=zicPacked[name],alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
 const data=new Uint8Array(Math.floor(src.length*3/4));
 let bytes=0,bits=0,word=0;
 for(const c of src){
  if(c==='=')break;
  word=(word<<6)|alphabet.indexOf(c);bits+=6;
  if(bits>=8){bits-=8;data[bytes++]=word>>bits}
 }
 const view=new DataView(data.buffer,0,bytes),offsets=[];
 let pos=0;
 for(let i=0;i<=64;i++){
  offsets.push(pos);pos+=2+4*view.getUint16(pos,true);
 }
 if(pos!==bytes)throw Error('Invalid bank '+name);
 return zicCycles(steps+1,(frame,a,b)=>{
  const off=offsets[frame*64/steps],count=view.getUint16(off,true);
  for(let n=1;n<=count;n++){
   a[n]=view.getInt16(off+4*n-2,true)*gain/32768;
   b[n]=view.getInt16(off+4*n,true)*gain/32768;
  }
 });
}
function zicRead(data,steps,x,p){
 const u=x*steps,i=Math.min(steps-1,Math.floor(u)),y=u-i;
 const q=p*zicSize,j=Math.floor(q),z=q-j,h=(j+1)%zicSize;
 const a=i*zicSize,b=a+zicSize;
 return (1-y)*(data[a+j]+(data[a+h]-data[a+j])*z)+y*(data[b+j]+(data[b+h]-data[b+j])*z);
}
function zicWave(levels,steps,x,p,d){
 let level=zicOctaves-1,f=Math.abs(d)*zicLimit;
 while(level>0&&f>=.48){level--;f*=.5}
 const lo=zicRead(levels[level],steps,x,p);
 if(level===0||f<=.36)return lo;
 return lo+(zicRead(levels[level-1],steps,x,p)-lo)*((f-.36)/.12);
}
