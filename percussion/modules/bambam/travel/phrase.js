// Phrase time advances independently of the kick loop. Pan is negative left,
// positive right. Width multiplies only the effect returns, except for Vacuum.
const phrases = [
  ['Kickback',1,'Throw the punch and offbeat in opposite directions, harder with each kick.'],
  ['Slingshot',2,'Pull the distortion to the left, fling it right, then ease back.'],
  ['Orbit',4,'Sweep from side to side, opening the image at each crossing.'],
  ['Expansion',4,'Start narrow, spread the tail wide, then snap back on the downbeat.'],
  ['Vacuum',2,'Pull the whole stereo image into the centre. Let go on the downbeat.'],
  ['Scissors',4,'Cross Fold and Grind in opposite directions, doubling the speed twice.'],
  ['Scissors 3D',4,'Punch and Grind fly past Bass and Fold in tightening circles. Texture doubles their speed.'],
  ['Tunnel',4,'Rush between eight pairs of sounds and reflections. Each pass gets faster and closer.'],
  ['Time Freeze',4,'Leave the kick behind and turn through a cloud of flickering, reversed fragments.']
];
const lengths = [.5, 1, 2, 4, 8, 16];
const rates = ['Now','Beat','Bar'];
const clamp = x => Math.min(1, Math.max(0, x));
function ease(x,a,b) {
  const v=clamp((x-a)/(b-a));
  return v*v*(3-2*v);
}

function movement(mode, u, beats, phase, kit) {
  const t=u*beats, pos=t+phase, hit=Math.floor(pos), z=pos-hit;
  const gap=kit.gap || .42;
  let f=0, g=0, width=kit.trim, collapse=0;
  let amount=1, colour=Math.sin(Math.PI*u);
  switch (mode) {
    case 0: {
      const throwAt=ease(z,.08,.17)*(1-ease(z,.84,.95));
      f=g=(hit%2 ? -1 : 1)*throwAt*(-.77+1.73*ease(z,gap-.14,gap+.05));
      amount=.35+.65*clamp(hit/(beats-1));
      width=.12+.55*(1-Math.abs(f));
      colour=amount;
      break;
    }
    case 1:
      f=g=-.97*ease(u,0,.475)+1.94*ease(u,.475,.569)-.97*ease(u,.85,1);
      width*=1-.96*Math.abs(f);
      break;
    case 2: {
      const angle=Math.PI*2*u*Math.max(1,Math.sqrt(beats/2));
      f=g=-.91*Math.sin(angle)*Math.sin(Math.PI*u);
      width=kit.trim*(1-.94*Math.abs(f))+.23*Math.cos(angle)*colour;
      break;
    }
    case 3:
      width=.06+1.68*kit.trim*ease(u,.02,.94);
      colour=ease(u,.1,.84);
      break;
    case 4:
      collapse=ease(u,.02,.82);
      colour=Math.sin(Math.PI*collapse);
      break;
    case 5: {
      const cycles=Math.max(4,beats)*(Math.min(u,.5)/4+Math.min(Math.max(0,u-.5),.25)/2+Math.max(0,u-.75));
      const reach=ease(u,0,.375);
      f=-.94*reach*Math.sin(Math.PI*cycles);
      g=-f;
      width*=1-.89*reach;
      collapse=ease(u,.875,.9375);
      colour=reach;
      break;
    }
  }
  // Fade the edit into and out of the unchanged loop, including mid-hit launches.
  const ramp=.022/(60/kit.bpm);
  amount*=ease(t,0,ramp)*ease(beats-t,0,ramp);
  return {f,g,width,amount,collapse,colour};
}

// Add only the change in Side. At zero depth, before launch and after the
// last frame, the only signals in the decoder are the factory Mid and Side.
function automation(spec, kit, phase) {
  const beats=spec.bars*4;
  const n=beats*256+1;
  const lines={};
  for(const key of ['base','wet','f','g',...(spec.grit?['grit','hotF','hotG']:[])])
    lines[key]=new Float32Array(n);
  for(let i=0;i<n;i++) {
    const m=movement(spec.mode,i/(n-1),beats,phase,kit);
    const v=m.amount*(1-m.collapse);
    const hot=spec.grit ? .88*v*m.colour : 0;
    const sign=spec.reverse ? 1 : -1;
    lines.base[i]=-m.amount*m.collapse;
    lines.wet[i]=(v-hot)*m.width-v*kit.trim;
    lines.f[i]=sign*(v-hot)*m.f;
    lines.g[i]=sign*(v-hot)*m.g;
    if(spec.grit) {
      lines.grit[i]=hot*m.width;
      lines.hotF[i]=sign*hot*m.f;
      lines.hotG[i]=sign*hot*m.g;
    }
  }
  return lines;
}

function unpack([peak,encoded]) {
  const raw=atob(encoded);
  const x=new Float32Array(raw.length/2);
  for(let i=0;i<x.length;i++)
    x[i]=((raw.charCodeAt(2*i)|raw.charCodeAt(2*i+1)<<8)<<16>>16)*peak/32767;
  return x;
}

function monoBuffer(ctx, samples) {
  const b=ctx.createBuffer(1,samples.length,ctx.sampleRate);
  b.copyToChannel(samples,0);
  return b;
}

function gainNode(ctx, value) {
  const g=ctx.createGain();
  g.gain.value=value;
  return g;
}

function highPass(ctx,data) {
  const filter=ctx.createConvolver();
  filter.normalize=false;
  filter.buffer=monoBuffer(ctx,Float32Array.from(data.kernel));
  return filter;
}

// Both the uninterrupted loop and all gain curves run on the audio clock.
// The UI samples that clock but never schedules a beat from a timer.
function transport(ctx, data, kit, depth, mono) {
  const sr=data.rate;
  if(ctx.sampleRate!==sr)throw Error('This player needs a 48 kHz audio context.');
  const period=kit.n/sr;
  const lead=(data.kernel.length-1)/(2*sr);
  const buffers={};
  for(const [key,packed] of Object.entries(kit.pcm))
    buffers[key]=monoBuffer(ctx,unpack(packed));
  buffers.centre=monoBuffer(ctx,unpack(kit.listener.centre));
  function source(key) {
    const src=ctx.createBufferSource();
    src.buffer=buffers[key];
    src.loop=true;
    return src;
  }
  const base=source('base'),mid=source('mid');
  const filter=highPass(ctx,data);
  const side=gainNode(ctx,mono?0:1), invert=gainNode(ctx,-1);
  const depthNode=gainNode(ctx,depth);
  const output=ctx.createChannelMerger(2), master=gainNode(ctx,.59);
  // Side is filtered AFTER pan, width, colour and live depth modulation.
  base.connect(filter);
  depthNode.connect(filter);
  filter.connect(side);
  side.connect(output,0,0);
  side.connect(invert).connect(output,0,1);
  mid.connect(output,0,0);
  mid.connect(output,0,1);
  // In headphone mode the same FIR protects the mono bass from changes
  // to the centre. Club and the original six moves never send to this path.
  const midDepth=gainNode(ctx,depth), upper=highPass(ctx,data);
  midDepth.connect(upper);
  upper.connect(output,0,0);
  upper.connect(output,0,1);
  output.connect(master).connect(ctx.destination);
  const firstFrame=Math.ceil(ctx.currentTime*sr)+1024;
  const origin=firstFrame/sr+lead;
  base.start(firstFrame/sr);
  mid.start(origin);
  let shot=null;
  const beatAt=time=>(time-origin)/period;

  function disconnect(run) {
    for(const [src,level] of run.nodes) {
      src.stop();
      src.disconnect();
      level.disconnect();
    }
    for(const bus of run.buses)bus.disconnect();
  }
  function current() {
    if(shot && ctx.currentTime>=shot.end) {
      disconnect(shot);
      shot=null;
    }
    return shot;
  }
  function launch(spec,take) {
    if(current())return;
    const grid=spec.sync===2?4:spec.sync;
    // Leave scheduling headroom before the FIR. Quantise to whole source
    // frames so the base, pan taps and preset's Gap remain phase-locked.
    const earliest=Math.max(0,Math.ceil(ctx.currentTime*sr)+1024-firstFrame);
    const offset=grid?Math.max(1,Math.ceil(earliest/(grid*kit.n)))*grid*kit.n:earliest;
    const phase=(offset%kit.n)/kit.n;
    const when=(firstFrame+offset)/sr;
    const duration=period*4*spec.bars;
    const bus=gainNode(ctx,1), buses=[bus], nodes=[];
    bus.connect(depthNode);
    function schedule(src,target,values,skip) {
      const level=gainNode(ctx,0);
      level.gain.setValueCurveAtTime(values,when,duration);
      src.connect(level).connect(target);
      src.start(when,skip/sr);
      src.stop(when+duration);
      nodes.push([src,level]);
    }
    let shift=0;
    if(spec.mode>=6) {
      const count=spec.bars*4*128;
      const envelope=Float32Array.from({length:count+1},(_,i)=>
        ease(i*duration/count,0,.117)*ease((count-i)*duration/count,0,.034));
      const remove=envelope.map(x=>-x);
      shift=offset%kit.n-(phase>.5?kit.n:0);
      function replace(target,key,buffer,sign) {
        schedule(source(key),target,remove,offset%kit.n);
        const src=ctx.createBufferSource();
        src.buffer=buffer;
        schedule(src,target,sign<0?remove:envelope,take.half+shift);
      }
      replace(bus,'base',take.side,spec.reverse?-1:1);
      if(!spec.club) {
        const centre=gainNode(ctx,1);
        centre.connect(midDepth);
        buses.push(centre);
        replace(centre,'centre',take.mid,1);
      }
    } else {
      // Start each tap at the kick's exact frame. Unconnected looping
      // sources can lose phase in Chrome before the first live trigger.
      for(const [key,values] of Object.entries(automation(spec,kit,phase)))
        schedule(source(key),bus,values,offset%kit.n);
    }
    shot={spec,nodes,buses,start:when+lead,end:when+lead+duration,duration,phase,
      shift:shift/(4*spec.bars*kit.n),beat:offset/kit.n};
    return shot;
  }
  function release() {
    const run=current();
    if(!run||run.releasing)return;
    const now=ctx.currentTime;
    if(now<=run.start-lead) {
      disconnect(run);
      shot=null;
      return;
    }
    run.releasing=true;
    for(const bus of run.buses) {
      bus.gain.setValueAtTime(1,now);
      bus.gain.linearRampToValueAtTime(0,now+.025);
    }
    run.end=Math.min(run.end,now+.025+lead);
  }
  function stop() {
    const t=ctx.currentTime;
    master.gain.setValueAtTime(master.gain.value,t);
    master.gain.linearRampToValueAtTime(0,t+.015);
    mid.onended=()=>master.disconnect();
    base.stop(t+.02);
    mid.stop(t+.02);
    if(shot)for(const [src] of shot.nodes)src.stop(t+.02);
  }
  return {
    period,origin,beatAt,current,launch,release,stop,
    depth:v=>{
      for(const node of [depthNode,midDepth])node.gain.setTargetAtTime(v,ctx.currentTime,.009);
    },
    mono:on=>side.gain.setTargetAtTime(on?0:1,ctx.currentTime,.009)
  };
}
