// The live study ships one beat of stems per kick. The browser clocks the
// movements and filters the entire Side mix, including the moving returns.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {capture, kernel, patchAt, rate, slots} = require('./stems.cjs');
const pages = path.resolve(__dirname, '../../../prototypes');
const target = path.join(pages, 'bambam-travel-live.html');
const read = file => fs.readFileSync(file, 'utf8');
const dot = (x,y) => x.reduce((sum,v,i) => sum + v*y[i], 0);
const pad = (kernel.length - 1)/2;
function smooth(x) {
  const t = Math.max(0, Math.min(1, x));
  return t*t*(3-2*t);
}
function pack(x) {
  const peak = x.reduce((m,v) => Math.max(m, Math.abs(v)), 0);
  assert(peak > 0);
  const pcm = Buffer.alloc(x.length*2);
  x.forEach((v,j) => pcm.writeInt16LE(Math.round(v*32767/peak), j*2));
  return [peak, pcm.toString('base64')];
}

// Make one beat of isolated upper-band material per source. Low-pass the
// moving copies before Doppler and grain playback. A ramp from 14 to 18 kHz
// gives a sinc kernel with another sinc for the width of the transition.
const lp = Float64Array.from({length:129}, (_,j) => {
  const x = Math.PI*(j-64)/rate;
  return x ? Math.sin(32000*x)*Math.sin(4000*x)/(4000*rate*x*x) : 32000/rate;
});
function filter(samples, coefficients) {
  const half = (coefficients.length-1)/2;
  return samples.map((_,i) => {
    let v = 0;
    for(let j=Math.max(0,half-i);j<Math.min(coefficients.length,samples.length+half-i);j++)
      v += samples[i+j-half]*coefficients[j];
    return v;
  });
}
function listenerBank(mid,side,taps,fold,grind,hotF,hotG) {
  const high = filter(mid,kernel), stereo = filter(side,kernel);
  const rms = Math.sqrt((dot(high,high)+dot(stereo,stereo))/mid.length);
  const [a,b,c] = taps;
  const pcm = {};
  for(const [key,raw] of Object.entries({high,a,b,c,fold,grind,hotF,hotG})) {
    const layer = filter(key==='high'?high:filter(raw,kernel),lp);
    const energy = Math.sqrt(dot(layer,layer)/layer.length);
    // Tenailles has no B. Never amplify leakage from a silent layer.
    if(energy>1e-6)pcm[key]=pack(layer.map(v=>v/energy));
  }
  return {rms, pcm, centre:pack(high)};
}

function kick(i) {
  const p = patchAt(i - 1);
  assert(p.stereoFX && !p.channels[2].vary);
  const {parts, wide, taps, dryMid} = capture(p);
  const [mid, side, fold, grind, dry, fs, gs] = parts;
  const n = mid.length;
  assert.equal(n, Math.round(60*rate/p.bpm));
  const trim = dot(side,wide)/dot(wide,wide);
  assert(side.every((v,j) => Math.abs(v - wide[j]*trim) < 1e-6));
  // The Grit layer is a second paired DSP render of the same patch.
  const hot = structuredClone(p);
  hot.sagLink = 0;
  hot.stereo[1] = 20;
  hot.fx[0] = 100;
  (hot.splitGrind ? hot.split : hot.grind)[0] = 100;
  const [,,hf,hg,,hs,ht] = capture(hot).parts;
  const wet = fs.map((x,j) => x + gs[j]);
  const bright = hs.map((x,j) => x + ht[j]);
  const match = Math.sqrt(dot(wet,wet)/dot(bright,bright));
  const gate = a => a.map((v,j) => v*smooth((j-pad)/240)*smooth((n-1-pad-j)/240));
  // Separating the dry centre lets Balance steer the complete wet return
  // (mid - dryMid), including its attack, independently from the dry kick.
  assert.equal(dryMid.length,n);
  const lanes = {
    mid, dryMid, base: dry.map((v,j) => (v+wet[j])*trim),
    wet, f:gate(fold), g:gate(grind), grit:bright.map(x => x*match),
    hotF:gate(hf), hotG:gate(hg)
  };
  return {i, name:p.name, bpm:p.bpm, n, gap:p.b[1]/100, trim,
    listener:listenerBank(mid,side,taps,fold,grind,hf,hg),
    pcm:Object.fromEntries(Object.entries(lanes).map(([k,x]) => [k,pack(x)]))};
}
const data = {rate, kernel:Array.from(kernel), kits:slots.map(kick)};
let html = read(path.join(__dirname,'live.html'));
for (const [hook, value] of Object.entries({
  '/* PLAYBACK */': read(path.resolve(pages,'../shared/bambam/playback.js')),
  '/* CONTROLS */': read(path.join(__dirname,'controls.js')),
  '/* ENGINE */': read(path.join(__dirname,'movement.js'))+'\n'+read(path.join(__dirname,'phrase.js')),
  '/* LISTENER */': read(path.join(__dirname,'listener.js')),
  '/* STEMS */': JSON.stringify(data)
})) {
  assert.equal(html.split(hook).length,2);
  html = html.replace(hook, () => value);
}
if (process.argv.includes('--write')) fs.writeFileSync(target, html);
else assert(read(target) === html, 'Rebuild with build-live.cjs --write');
console.log('Travel Live · 3 kicks, stereo and Grit returns at 48 kHz');
