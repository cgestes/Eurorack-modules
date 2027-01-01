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
  // to the centre. Club and all Stereo moves never send to this path.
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
      src.stop(when+duration+lead);
      nodes.push([src,level]);
    }
    let shift=0;
    if(isListener(spec.mode)) {
      const count=spec.bars*4*128;
      // Leave both FIR wings inside the shot. WebKit can retire the last
      // source before the centre convolver has flushed its remaining frames.
      // One extra control point covers interpolation at the boundary.
      const guard=lead+duration/count;
      const envelope=Float32Array.from({length:count+1},(_,i)=>
        ease(i*duration/count,guard,.117)*ease((count-i)*duration/count,guard,.046));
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
    for(const {gain} of buses) {
      if(spec.fadeIn)smoothRamp(gain,when,duration*spec.fadeIn,0,1);
      if(spec.fadeOut)smoothRamp(gain,when+duration*(1-spec.fadeOut),duration*spec.fadeOut,1,0);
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
    const seconds=run.spec.fadeOut?run.duration*run.spec.fadeOut:.025;
    // Already in the final fade. Let it finish on the original downbeat.
    if(now+seconds+lead>=run.end)return;
    const u=(now+lead-run.start)/run.duration;
    const amount=fadeAt(run.spec,u);
    for(const {gain} of run.buses) {
      gain.cancelScheduledValues(now);
      smoothRamp(gain,now,seconds,amount,0);
    }
    run.end=now+seconds+lead;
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
