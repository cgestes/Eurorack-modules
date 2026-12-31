// The same world coordinates feed the overhead view and the binaural panners.
// Units are metres. Forward is -Z. u runs from zero to one over a whole move.
function room(spec,kit) {
  const {PI:pi,sin,cos}=Math, wild=spec.chaos?1:0;
  const circle=(a,r,y=0)=>[r*sin(a),y,-r*cos(a)];
  const turn=u=>wild*1.35*sin(8*pi*u)*sin(pi*u);
  const beat=kit.n/48000;
  let head=u=>spec.mode===7?[.15*sin(6*pi*u),0,-(34*u+45*u*u)]:[0,0,0];
  if(spec.mode===10)head=u=>[.42*sin(4*pi*u),0,6+4*ease(u,0,.31)-20*ease(u,.44,.98)];
  const yaw=u=>turn(u)+(spec.mode===15?2.45*sin(4*pi*u)*sin(pi*u):0)+(spec.mode===7?.36*sin(4*pi*u):
    spec.mode===8?2.45*sin(2*pi*u)*sin(pi*u):.25*sin(2*pi*u));
  const sources=[];
  function add(key,pos,level,delay=0) {sources.push({key,pos,level,delay})}
  if(spec.mode===6) {
    const angle=u=>.4+pi*(1.55*u+(3.45+wild*4)*u**3);
    const rad=u=>2.8-2.57*ease(u,.06,.88);
    add('click',u=>circle(angle(u),rad(u),.28*cos(pi*4*u)),u=>.78+.6*(1-u));
    add('weight',u=>circle(-angle(u),rad(u),-.19*sin(6*pi*u)),u=>.81+.55*(1-u));
    add('c',u=>circle(2*angle(u)+.7,1.2,.92*sin(pi*u)),()=>.43,.026);
    add('rush',u=>circle(-2*angle(u),.7,.13),u=>.47*ease(u,.55,.95));
    add('grind',u=>circle(-angle(u),2.6,.6),()=>.28,.061);
  } else if(spec.mode===7) {
    const keys=['weight','click','bc','af','click','rush','weight','cg'];
    [3,12,24,36,47,58,66,74].forEach((along,j)=>{
      const dir=j%2===0?1:-1;
      const x=dir*(1.55-.13*j), y=.28*sin(j*1.5);
      add(keys[j],()=>[x,y,-along],()=>1.15);
      add('rush',()=>[x,y+.9,-along],()=>.55,.032);
      add(keys[j],()=>[-dir*4.8,1.2,-along-1.6],()=>.42,.009);
    });
  } else if(spec.mode===8) {
    const close=u=>.35+2.4*(1-u);
    const gate=u=>.37+.63*(.5+.5*cos(2*pi*(4*u+(14+16*wild)*u**3)))**.6;
    const phase=u=>pi*(.22+2*u+4*u**3);
    const grip=u=>ease(u,.06,.4)*(1-ease(u,.86,.96));
    add('high',u=>circle(.2*sin(phase(u)),.8+10*ease(u,0,.4)),u=>1.02*(1-ease(u,.05,.6)));
    add('alt',u=>circle(1.46,close(u),.3),u=>1.04*grip(u)*gate(u));
    add('warp',u=>circle(-1.6,close(u),-.35),u=>1.17*grip(u)*gate(u));
    add('snap',u=>circle(phase(u),.62,.37*cos(phase(u))),u=>.31*grip(u)*(1-.83*gate(u)));
    add('rush',u=>circle(-.76*phase(u),.7,-.2),u=>.86*grip(u)*gate(u));
    add('c',u=>circle(-phase(u),1.9,1.1),u=>.54*(1-ease(u,.45,.65)),.069);
  } else if(spec.mode===9) {
    // All five emitters spiral inwards. Leave a short bass-only hole.
    const pull=u=>ease(u,0,.91);
    const fall=u=>(1-ease(u,.86,.906))*(1.55-.9*pull(u));
    ['a','weight','c','grind','rush'].forEach((key,j)=>{
      const theta=u=>2*pi*(j/5+.65*u+(3+wild*3)*u**4);
      add(key,u=>circle(theta(u),.14+(2.6+.15*j)*(1-pull(u)),
        .75*sin(theta(u)+j)*(1-pull(u))),u=>fall(u)*(key==='rush'?.17+.65*u:1));
    });
  } else if(spec.mode===10) {
    // The listener's path crosses the central plane near the last quarter.
    for(const dir of [-1,1]) {
      add(dir<0?'click':'weight',()=>[dir*.46,0,0],()=>1.4);
      add(dir<0?'grind':'c',()=>[dir*1.6,dir*.85,-1.7],()=>1.1,.017);
      add('rush',()=>[dir*.8,-dir*.41,-5],u=>.18+u,.035);
    }
    add('high',()=>[0,0,4],u=>1-ease(u,.26,.61));
    add('weight',()=>[.21,.2,-8.5],u=>.96*ease(u,.63,.85));
  } else if(spec.mode===11) {
    // A front anchor stays fixed relative to the head while the other
    // emitters tumble in both elevation and azimuth.
    add('a',u=>circle(yaw(u),.82),()=>.82);
    ['weight','grind','c','rush'].forEach((key,j)=>{
      add(key,u=>{
        const angle=2*pi*(u+(1.35+wild)*u*u)+j*pi*.5;
        const tilt=1.38*sin(1.63*angle+j);
        return circle(angle,1.3*cos(tilt),1.3*sin(tilt));
      },()=>j===3?.46:1.04);
    });
  } else if(spec.mode===12) {
    const crossings=u=>.28+3*u+(7+6*wild)*u*u;
    for(const dir of [-1,1]) {
      add(dir<0?'click':'weight',u=>circle(dir*pi*crossings(u),1.55-u,.24*dir),()=>1);
      // Reset each departing fragment only while its gain is zero.
      const age=u=>(crossings(u)+(dir>0?1:0))%2;
      add(dir<0?'shred':'rush',u=>circle(dir*(.39+1.4*age(u)),.45+age(u),-.28*dir),
        u=>1.35*ease(age(u),.035,.16)*(1-ease(age(u),.72,1.94)),.024);
    }
  } else if(spec.mode===13) {
    const collapse=u=>ease(u,.64,.96);
    add('click',()=>[.18,0,-1.2],u=>1.25-u);
    // Eight distinct taps enter in turn, with increasingly short paths.
    for(let j=0;j<8;j++) {
      const dir=j%2?1:-1;
      const enter=u=>ease(u,.075*j,.075*j+.065);
      const mix=u=>enter(u)*(.68+.3*(1-collapse(u)))/(1+.085*j);
      add(['weight','click','c','grind'][j%4],u=>circle(dir*(1.12+.55*(j%4)+.44*sin(9*u+j)),
        .26+(1.72+.14*j)*(1-collapse(u)),.46*sin(j)*(1-collapse(u))),mix,
        (j+1)*beat*(wild?.09375:.076));
    }
  } else if(spec.mode===14) {
    add('forward',u=>circle(-1.48-.55*sin(6*pi*u),1.6-u,.22),()=>1.24);
    add('backward',u=>circle(1.48+.55*sin(6*pi*u),1.6-u,-.22),()=>1.24);
    add('click',u=>circle(0,.85+4*u),u=>1-ease(u,0,.63));
    add('rush',u=>circle(2*pi*u,.48),u=>.52*ease(u,.68,1));
  } else if(spec.mode===15) {
    // Close grains follow the listener's ears. The dry layers stay in
    // world space and recede as the listener turns away.
    add('a',u=>[-.45-4*u,.18,-.9-3*u],()=>1);
    add('body',u=>[.5+5*u,-.2,-1+4*u],()=>1);
    add('c',u=>[0,.25+u,-.9-6*u],()=>.58);
    for(const dir of [-1,1]) {
      add(dir<0?'drone':'shred',u=>circle(yaw(u)+dir*1.35,.17+.18*(1-u),.07*dir),
        u=>ease(u,0,.56)*(.76+.22*sin(2*pi*(6*u+dir*u*u))));
    }
  } else if(spec.mode===16) {
    // Four stationary speakers. Move the listener, with a short glide
    // between steps to avoid sample discontinuities.
    const stations=[[1.7,0,-1.8],[-1.7,.32,1.6],[-1.8,-.4,-1.6],[1.7,.16,1.6]];
    const count=spec.bars*4;
    head=u=>{
      const t=u*count;
      const pos=t+Math.max(0,t-count/2)+(wild?6:2)*Math.max(0,t-.75*count);
      const i=Math.floor(pos), k=ease(pos-i,.81,1);
      return stations[i%4].map((x,j)=>.73*(x+k*(stations[(i+1)%4][j]-x)));
    };
    stations.forEach((point,j)=>add(['click','weight','grind','high'][j],()=>point,()=>1));
    add('c',()=>[0,1.9,0],()=>.42,.013);
  } else if(spec.mode===17) {
    const bounce=u=>Math.tanh(3.2*cos(pi*(4*u+(8+wild*6)*u*u)));
    for(let j=0;j<4;j++) {
      add(['click','weight','grind','c'][j],u=>[
        (j%2?-1:1)*1.3*bounce(Math.max(0,u-j*.023)),.16*j-.21,-.5+.52*j
      ],()=>1.3/(1+.53*j),j*.15625*beat);
    }
  } else throw Error('Unknown listener movement');
  return {head,yaw,sources};
}

function sampleAt(x,t) {
  const i=Math.floor(t), j=((i%x.length)+x.length)%x.length;
  return x[j]+(t-i)*(x[(j+1)%x.length]-x[j]);
}

function materials(kit,spec,frames) {
  const lanes={};
  for(const [key,packed] of Object.entries(kit.listener.pcm))lanes[key]=unpack(packed);
  const {a,b=new Float32Array(kit.n),c,high}=lanes;
  const fold=spec.grit?lanes.hotF:lanes.fold, grind=spec.grit?lanes.hotG:lanes.grind;
  const blend=(x,g,y,h)=>x.map((v,j)=>v*g+y[j]*h);
  const click=blend(blend(grind,.93,a,.52),1,c,.15);
  const weight=blend(fold,.96,b,.84);
  // Overlap three Hann-windowed slices with deterministic pitch and position jitter.
  function cloud(wave,anchor,start,end,size,pitch) {
    const out=new Float32Array(frames);
    let seed=143;
    const rand=()=>(seed=(16807*seed)%2147483647)/2147483647;
    for(let i=0;i<frames;) {
      const u=i/frames, w=size(u), rate=pitch(u)*(1+.045*(rand()-.5));
      const centre=kit.n*(anchor+.055*(rand()-.5))+start+(end-start)*u;
      for(let j=0;j<w&&i+j<frames;j++) {
        const window=.5-.5*Math.cos(2*Math.PI*j/w);
        out[i+j]+=.73*window*sampleAt(wave,centre+rate*(j-w*.5));
      }
      i+=Math.floor(w/3);
    }
    return out;
  }
  const rush=cloud(blend(fold,.65,b,.72),.72,-450,370,()=>2700,u=>1+u*.36);
  const result={click,weight,a,body:b,c,grind,rush,high};
  if(spec.mode===7)Object.assign(result,{
    bc:blend(b,.94,c,.46),af:blend(a,.32,fold,.9),cg:blend(c,.61,grind,.9)
  });
  if(spec.mode===8)Object.assign(result,{
    snap:cloud(c,.026,10,0,u=>1370-880*u,u=>-.45-.84*u),
    warp:cloud(fold,.66,-80,650,u=>3700-2300*u,u=>-.6-1.4*u),
    alt:cloud(b,.78,15,-700,u=>4000-3250*u,u=>1.4-.92*u)
  });
  if(spec.mode===12||spec.mode===15) {
    result.shred=cloud(grind,.21,-150,210,()=>1320,u=>-1-.74*u);
    if(spec.mode===15)result.drone=cloud(fold,.66,-82,84,()=>3350,u=>.52+.08*Math.sin(16*u));
  }
  if(spec.mode===14) {
    // Opposite read heads scan the full beat in overlapping windows.
    // Pitch crosses zero on the right while the left-hand slices speed up.
    const material=blend(click,.68,weight,.93);
    result.forward=cloud(material,0,0,kit.n*4,u=>2450-1780*u,u=>.56+1.52*u);
    result.backward=cloud(material,.88,0,-kit.n*3,u=>3200-1550*u,u=>1-2.42*u);
  }
  return result;
}

// Prepare the upper band once per selection. Playback then costs two mono
// buffers, regardless of the number of sources or the phone's HRTF speed.
async function renderRoom(data,kit,spec,stale=()=>false) {
  const {head,yaw,sources}=room(spec,kit);
  const sr=data.rate, length=kit.n*spec.bars*4;
  const half=Math.floor(kit.n/2), pre=sr/2, latency=(data.kernel.length-1)/2;
  const frames=pre+length+half+latency;
  const ctx=new OfflineAudioContext(2,frames,sr);
  const filter=highPass(ctx,data);
  filter.connect(ctx.destination);
  const waves=materials(kit,spec,length);
  const count=Math.ceil(frames/128);
  const times=Array.from({length:count+1},(_,i)=>clamp((i*frames/count-pre)/length));
  function path(node,key,points) {
    for(let i=0;i<3;i++)node[key+'XYZ'[i]].setValueCurveAtTime(
      Float32Array.from(points,p=>p[i]),0,frames/sr);
  }
  const heads=times.map(head);
  path(ctx.listener,'position',heads);
  path(ctx.listener,'forward',times.map(u=>[Math.sin(yaw(u)),0,-Math.cos(yaw(u))]));
  const tunnel=spec.mode===7;
  // Limit Doppler on compressed gestures. Without this a half-bar tunnel
  // would sweep the listener past emitters at several hundred m/s.
  // Soften the time-of-flight change during very fast jumps.
  const propagation=sr/343*Math.min(1,spec.bars/4)*(spec.mode===16?.1:1);
  let stamp=performance.now();
  for(const {key,pos,level,delay} of sources) {
    if(performance.now()-stamp>12) {
      await new Promise(resolve=>setTimeout(resolve,0));
      stamp=performance.now();
    }
    if(stale())return null;
    const points=times.map(pos);
    const dist=points.map(([x,y,z],i)=>Math.hypot(x-heads[i][0],y-heads[i][1],z-heads[i][2]));
    let start=0,end=count;
    // Keep only the audible section of each pass, plus a tapered tail.
    if(tunnel) {
      while(start<count && dist[start]>24)start++;
      while(end>start && dist[end]>24)end--;
    }
    const first=Math.floor(start*frames/count),last=Math.floor(end*frames/count);
    const buf=ctx.createBuffer(1,last-first,sr), x=buf.getChannelData(0), wave=waves[key];
    let dark=0;
    for(let j=start;j<end;j++) {
      const a=Math.floor(j*frames/count), b=Math.floor((j+1)*frames/count);
      const d0=dist[j], dd=(dist[j+1]-d0)/(b-a);
      const amp=level(times[j]), inc=(level(times[j+1])-amp)/(b-a);
      for(let i=a;i<b;i++) {
        const d=d0+(i-a)*dd;
        // Advance the direct path by the common Web Audio HRTF latency (~6.3 ms).
        const v=sampleAt(wave,i-pre+304-propagation*d-delay*sr);
        dark+=(v-dark)*.18;
        const gain=tunnel?(1-ease(d,18,24))/Math.sqrt(1+(d/2.9)**3.6):1/Math.sqrt(.7+.5*d*d);
        x[i-first]=(amp+inc*(i-a))*(dark+(v-dark)/(1+d*.115))*gain;
      }
    }
    const pan=ctx.createPanner();
    pan.panningModel='HRTF';
    pan.rolloffFactor=0;
    path(pan,'position',points);
    const src=ctx.createBufferSource();
    src.buffer=buf;
    src.connect(pan).connect(filter);
    src.start(first/sr);
  }
  const audio=await ctx.startRendering();
  if(stale())return null;
  const left=audio.getChannelData(0),right=audio.getChannelData(1);
  // Match the kick's upper-band RMS, using a soft knee to contain fly-bys.
  const origin=pre+latency, target=kit.listener.rms*([.96,1.04,.98][spec.mode-6]??1);
  let gain=1;
  const knee=.46, shape=v=>knee*Math.tanh(gain*v/knee);
  for(let pass=0;pass<6;pass++) {
    let energy=0,n=0;
    for(let i=origin;i<origin+length;i+=11) {
      energy+=shape(left[i])**2+shape(right[i])**2;
      n+=2;
    }
    if(!(energy>0))throw Error('No binaural output');
    gain*=target/Math.sqrt(energy/n);
  }
  // An immediate mid-hit trigger reads up to half a beat either side of
  // the planned trajectory. This keeps the material on the running grid.
  const mid=ctx.createBuffer(1,length+2*half,sr), side=ctx.createBuffer(1,mid.length,sr);
  const m=mid.getChannelData(0),s=side.getChannelData(0);
  for(let i=0;i<m.length;i++) {
    const j=origin-half+i, l=shape(left[j]), r=shape(right[j]);
    m[i]=.5*(l+r);
    s[i]=.5*(l-r);
  }
  return {mid,side,half};
}
