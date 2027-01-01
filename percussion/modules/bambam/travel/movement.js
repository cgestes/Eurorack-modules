// Phrase time advances independently of the kick loop. Pan is negative left,
// positive right. The Balance moves also steer the dry kick above the crossover.
const phrases = [
  ['Kickback',1,'Throw the punch and offbeat in opposite directions, harder with each kick.'],
  ['Slingshot',2,'Pull the distortion to the left, fling it right, then ease back.'],
  ['Orbit',4,'Sweep from side to side, opening the image at each crossing.'],
  ['Expansion',4,'Start narrow, spread the tail wide, then snap back on the downbeat.'],
  ['Vacuum',2,'Pull the whole stereo image into the centre. Let go on the downbeat.'],
  ['Scissors',4,'Cross Fold and Grind in opposite directions, doubling the speed twice.'],
  ['Scissors 3D',4,'Punch and Grind fly past Bass and Fold in tightening circles. Texture doubles their speed.'],
  ['Tunnel',4,'Rush between eight pairs of sounds and reflections. Each pass gets faster and closer.'],
  ['Time Freeze',4,'Leave the kick behind and turn through a cloud of flickering, reversed fragments.'],
  ['Black Hole',4,'Pull every source into a tightening spiral, then leave just the bass before the drop.'],
  ['Catapult',4,'Draw back, launch through a wall of kicks and leave the echoes behind.'],
  ['Vertigo',4,'Keep Punch dead ahead while the rest of the room tumbles around two axes.'],
  ['Scissors X',4,'Each crossing sheds a fragment of Grind or Fold that flies behind you.'],
  ['Mirror Maze',4,'Each kick throws more reflections across the room until they close in on you.'],
  ['Time Split',4,'One ear races through slices of the kick. The other slows down and plays backwards.'],
  ['Possession',4,'Frozen distortion turns with the virtual head as the dry layers escape.'],
  ['Teleport',4,'Jump between listening positions on the beat, then on faster subdivisions.'],
  ['Ricochet',4,'A kick rebounds from wall to wall. Its delayed reflections chase you from behind.'],
  ['Stir',4,'Gather the whole kick on one side, hold it there, then whip it through the centre.'],
  ['Ping Pong',2,'Throw each kick to the opposite side. The bass stays centred.'],
  ['Pinball',4,'Bounce between the edges on beats, eighths and sixteenths, then snap back.'],
  ['Alternate',2,'Keep the punch centred and throw each distorted tail to the opposite side.'],
  ['Bloom',2,'Open the stereo returns as the bass arrives on each kick.'],
  ['Pull In',2,'Start every kick wide and narrow the effects as the bass arrives.'],
  ['Fourth Hit',4,'Hold three kicks close, then sweep across the fourth. A half bar sweeps on hit two.'],
  ['Crosscut',2,'Cross Fold and Grind at the bass entry of every kick. Swap directions on the next hit.'],
  ['Rebound',2,'Throw Fold out first. Grind comes back from the other side on the offbeat.'],
  ['Hold',2,'Hold the kick on the left until release. Flip holds it on the right. The low end stays centred.']
];

// Stable movement IDs are shared by the controls, the audio clock and the reel.
const stereoPages=[
  {name:'Classic',ids:[0,1,2,3,4,5]},
  {name:'Balance',ids:[27,18,19,20]},
  {name:'Tails',ids:[21,22,23,24,25,26]}
];
const listenerPages=[
  {name:'Original',ids:[6,7,8]},
  {name:'Gravity',ids:[9,10,11]},
  {name:'Shards',ids:[12,13,14]},
  {name:'Warp',ids:[15,16,17]}
];
const isListener=mode=>listenerPages.some(page=>page.ids.includes(mode));
const isBalance=mode=>stereoPages[1].ids.includes(mode);
const widthMove=mode=>[3,4,22,23].includes(mode);
const splitMove=mode=>[5,25,26].includes(mode);
const lengths = [.5, 1, 2, 4, 8, 16];
const rates = ['Now','Beat','Bar'];
const clamp = x => Math.min(1, Math.max(0, x));
function ease(x,a,b) {
  const v=clamp((x-a)/(b-a));
  return v*v*(3-2*v);
}

// A phrase fade affects only the difference from the running kick. Both
// ears follow the same curve. The short anti-click ramps remain in place.
function fadeAt(spec,u) {
  const up=spec.fadeIn?ease(u,0,spec.fadeIn):1;
  const down=spec.fadeOut?ease(1-u,0,spec.fadeOut):1;
  return up*down;
}

// Short linear segments let an early release interrupt the curve in WebKit
// without cancelling an entire setValueCurveAtTime event.
function smoothRamp(param,start,duration,from,to) {
  param.setValueAtTime(from,start);
  for(let i=1;i<=64;i++)
    param.linearRampToValueAtTime(from+(to-from)*ease(i/64,0,1),start+duration*i/64);
}

// Position jumps happen just before a subdivision, so the transient lands
// on its new side. Gate the one-shot at both ends, including mid-hit starts.
function balance(mode,u,beats,phase,kit,route) {
  const t=u*beats, ramp=.022/(60/kit.bpm), guard=600/kit.n+1/256;
  function pan(at) {
    if(mode===27)return -ease(at,0,.125);
    if(mode===18) {
      const x=at/beats;
      return -.99*ease(x,0,.24)+1.98*ease(x,.56,.655)-.99*ease(x,.86,1);
    }
    const p=at+phase;
    // Keep an integer number of bounces in each stage, even at half a bar.
    const extra=mode===20?Math.max(0,p-beats/2)+2*Math.max(0,p-Math.ceil(.75*beats)):0;
    const clock=p+extra, i=Math.floor(clock);
    return (i%2===0?-1:1)*.98*(1-2*ease(clock-i,mode===19?.96:.91,.998));
  }
  const dry=pan(t);
  const lag=mode===18?.13*beats:mode===20?.32:.5;
  const fx=route===1?pan(t-lag)*ease(t,lag,lag+.04):route===2?-dry:dry;
  const amount=ease(t,guard,ramp)*ease(beats-t,guard,ramp);
  return {f:dry,g:fx,width:kit.trim*(1-Math.abs(fx)),amount,collapse:0,colour:Math.sin(Math.PI*u)};
}

function movement(mode, u, beats, phase, kit, route=0) {
  if(isBalance(mode))return balance(mode,u,beats,phase,kit,route);
  const t=u*beats, pos=t+phase, hit=Math.floor(pos), z=pos-hit;
  const gap=kit.gap || .42;
  const tail=ease(z,.08,.17)*(1-ease(z,.84,.95)), flip=hit%2?-1:1;
  let f=0, g=0, width=kit.trim, collapse=0;
  let amount=1, colour=Math.sin(Math.PI*u);
  switch (mode) {
    case 0: {
      f=g=flip*tail*(-.77+1.73*ease(z,gap-.14,gap+.05));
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
    case 21:
      f=g=-.94*flip*tail;
      width=.18;
      break;
    case 22:
      width=1.55*ease(z,Math.max(.12,gap-.13),gap+.21)*(1-ease(z,.80,.96));
      break;
    case 23:
      width=1.5*(1-ease(z,.15,gap+.025));
      break;
    case 24:
      if(hit%4===Math.min(4,beats)-1) {
        f=g=tail*(-.97+1.94*ease(z,.34,.79));
        width=.12;
      } else width=.39;
      break;
    case 25:
      g=flip*tail*(.96-1.92*ease(z,gap-.10,gap+.22));
      f=-g;
      width=.12;
      break;
    case 26:
      f=-flip*tail*(1-ease(z,gap,gap+.24));
      g=flip*tail*ease(z,gap-.12,gap+.06);
      width=kit.trim*(1-.88*Math.max(Math.abs(f),Math.abs(g)));
      break;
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
  const steer=isBalance(spec.mode);
  const taps=steer?['mid','dryMid']:['f','g'];
  if(spec.grit)taps.push(...(steer?['grit']:['grit','hotF','hotG']));
  for(const key of ['base','wet',...taps])
    lines[key]=new Float32Array(n);
  for(let i=0;i<n;i++) {
    const m=movement(spec.mode,i/(n-1),beats,phase,kit,spec.route);
    const v=m.amount*(1-m.collapse);
    const hot=spec.grit ? .88*v*m.colour : 0;
    const sign=spec.reverse ? 1 : -1;
    if(steer) {
      // S = -pan*M + (1-|pan|)*S0, separately for dry and wet. This
      // folds width into the near speaker as each stem reaches the edge.
      // Below the crossover none of the change reaches the speakers.
      const dryWidth=1-Math.abs(m.f);
      lines.mid[i]=sign*v*m.g;
      lines.dryMid[i]=sign*v*(m.f-m.g);
      lines.base[i]=v*(dryWidth-1);
      lines.wet[i]=(v-hot)*m.width-v*kit.trim*dryWidth;
      if(spec.grit)lines.grit[i]=hot*(.55*m.width+.45*kit.trim);
      continue;
    }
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
