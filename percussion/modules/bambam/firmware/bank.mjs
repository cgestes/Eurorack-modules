// Take patch data, oscillator cycles and Tabasseur noise directly from the editor.
// No rendered audio is embedded. Run from here or via make.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
const url = path => new URL(path, import.meta.url);

export function editor(rate = 48000, os = 4) {
  const script = readFileSync(url('../plus.html'), 'utf8')
    .split('<script id="synth">')[1].split('</script>')[0];
  const api = Function(script.replace('rate=48000, os=4', 'rate='+rate+', os='+os) +
    ';return {rate,os,patchAt,soundNames,cycles,brownBand,render,motionFields,motionDemos,applyMotionDemo,circuitExamples,processorDefaults,driveProfiles,rampParams,splitParams,fracasPots,linkFracasPots}')();
  assert.equal(api.rate, rate);
  assert.equal(api.os, os);
  // Keep the historical BAMBAM+ demos, including external-delay study 06.
  // The actual preset list and current signal paths come from the 64 HP panel.
  const panel = readFileSync(url('../../../prototypes/bambam-widths.html'),'utf8')
    .split('<script id="synth">')[1].split('</script>')[0];
  // The additional Texture programs require the browser's new C engine.
  api.strips = Function(panel.replace('rate=48000, os=4', 'rate='+rate+', os='+os)+
    ';return {rate,os,patchAt,soundNames:soundNames.slice(0,firstTextureSound),render,frenchcoreDrive}')();
  assert.equal(api.strips.rate,rate);
  assert.equal(api.strips.os,os);
  return api;
}

export function bank(api) {
  // Only the older BAMBAM+ bench has a profile selector. Its slot zero
  // is the fixed Frenchcore drive used by the 64 HP factory programs.
  const {boost,q,hz}=api.strips.frenchcoreDrive;
  assert.deepEqual(api.driveProfiles[0],['Frenchcore',boost,q,hz]);
  const patches = api.strips.soundNames.map((_, i) => ({...api.strips.patchAt(i),profile:0}));
  assert.deepEqual(api.strips.soundNames.slice(0,80),api.soundNames);
  assert.equal(patches.length, 128);
  // Same settings as check-plus.mjs. Put all three attacks together to stress the ISR.
  const p = api.patchAt(5);
  p.name = 'Stress 27';
  p.bpm = 200;
  p.b[1] = p.c[2] = 0;
  p.stereo = [100, 20];
  p.send.fill(true);
  for (const q of p.channels)
    Object.assign(q, {count:9,pan:100,cents:50,stack:100,drive:85,grind:true,fold:50,widen:100,sideDrive:100});
  return [...patches, p];
}

function generate() {
  const api = editor();
  const lines = ['// Generated from BAMBAM Strips and BAMBAM+ by bank.mjs.'];
  const list = a => '{' + a.join(',') + '}';
  const f = x => Math.fround(x).toExponential(8) + 'f';
  const fields=Object.entries(api.motionFields);
  // The DSP, bench pages and serial parser use the editor's ranges and defaults.
  const defaults=api.processorDefaults();
  const extra={sag:['sag',-300,300],sagUs:['sagUs',20,2000000],sagRoute:['sagRoute',0,2],reanim:['fonderie',0,1],grind:['splitGrind',0,1],profile:['profile',0,api.driveProfiles.length-1]};
  const knobNames={
    fx:['gain','motion','bias','focus','drive'],grind:['push','rectify','peak','resonance','cut'],
    ramp:['rfold','slope','motion','bite','heat','cut'],split:['push','split','body','teeth','tone']
  };
  for(const [id,names,params] of [['ramp',knobNames.ramp,[...api.rampParams,['Cut',-18,0]]],
                                 ['split',knobNames.split,api.splitParams]])
    names.forEach((name,i)=>extra[name]=[id,...params[i].slice(1,3),i]);
  const read=(p,[id,,,i])=>Number(i===undefined?p[id]:p[id][i]);
  const options=Object.entries(extra).map(([name,spec])=>[name,[name,read(defaults,spec),spec[1],spec[2]]]);
  const controls=['// Generated from BAMBAM Strips and BAMBAM+ by bank.mjs.','#pragma once','#include <string.h>','namespace bb {','struct Mods {',
    '    int sub = -1; // Legacy patches follow B Dry until Sub Level is edited.'];
  for(const [name,[,def]] of [...fields,...options])controls.push('    int '+name+' = '+def+';');
  controls.push('    static constexpr int circuitCount = '+Object.keys(api.circuitExamples).length+';');
  controls.push('    int* field(const char* key, long v) {');
  controls.push('        if (!strcmp(key, "sub") && v >= 0 && v <= 100) return &sub;');
  for(const [name,[,,min,max]] of [...fields,...options])
    controls.push('        if (!strcmp(key, "'+name+'") && v >= '+min+' && v <= '+max+') return &'+name+';');
  controls.push('        return nullptr;', '    }', '};','} // namespace bb');
  writeFileSync(url('./Bambam/mods.h'),controls.join('\n')+'\n');
  // Same physical order and tapers as Fracas. The two return levels already share storage.
  const scale=(field,[,min,max,,,log])=>list([field,min,max,!!log]);
  lines.push('void linkFracasPots(Patch& p, Mods& x, const int* edited) {');
  for(const [,bus,alt,order,base,other] of api.fracasPots){
    const effect=bus==='fx'?'fold':'grind',mode=bus==='fx'?'reanim':'grind';
    order.forEach((j,i)=>{
      const a=scale('p.'+effect+'.'+knobNames[bus][j],base[j]);
      const b=scale('x.'+knobNames[alt][i],other[i]);
      lines.push('    linkPot(edited, x.'+mode+', '+a+', '+b+');');
    });
  }
  lines.push('}');
  lines.push('static constexpr float profiles[][3] = {');
  for(const [,boost,q,hz] of api.driveProfiles) lines.push('  '+list([boost,q,hz].map(f))+',');
  lines.push('};');
  lines.push('const Patch patches[] BB_FLASH = {');
  const patches=bank(api);
  for (const p of patches) {
    assert(p.bpm >= 100 && p.bpm <= 260 && p.stereo[1] >= 0 && p.stereo[1] <= 20);
    const layers = p.channels.map((q, i) => {
      const s = q.scan;
      const mode = ['hold','sweep','return'].indexOf(s.mode);
      assert(mode >= 0 && q.shape >= 0 && q.shape <= (i===2?3:9) && s.target >= 0 && s.target < 9);
      assert([1,3,5,7,9].includes(q.count) && q.clip >= 0 && q.color >= 0 && p.on[i]);
      return list([q.shape,q.count,q.stack,q.cents,q.pan,q.fold,
        q.widen,q.sideDrive,q.clip,q.drive,+q.anchor,q.color,mode,s.target,s.time,f(s.start),f(s.end),
        q.direct?q.levels[0]:0,p.send[i]?q.levels[1]:0,q.grind?q.levels[2]:0]);
    });
    lines.push('  '+list([JSON.stringify(p.name),p.bpm,list(p.a),list(p.b),list(p.c),list(layers),list(p.fx),list(p.grind),list(p.stereo)])+',');
  }
  lines.push('};','const int patchCount = sizeof patches / sizeof *patches;');
  lines.push('Mods factoryMods(int index) {','    Mods mods{};','    switch (index) {');
  for(const [i,p] of patches.entries()){
    if(!p.mods)continue;
    lines.push('    case '+i+':');
    for(const [name,[,def]] of fields)
      if(name in p.mods && p.mods[name]!==def)lines.push('        mods.'+name+' = '+p.mods[name]+';');
    for(const [name,spec] of Object.entries(extra))
      if(read(p,spec)!==read(defaults,spec))lines.push('        mods.'+name+' = '+read(p,spec)+';');
    if(p.channels[1].subLevel!=null)lines.push('        mods.sub = '+p.channels[1].subLevel+';');
    lines.push('        break;');
  }
  lines.push('    }','    return mods;','}');
  lines.push('bool demo(int id, int& index, Patch& patch, Mods& mods) {','    switch (id) {');
  for(const [num,[title,id]] of Object.entries(api.motionDemos)){
    const p=api.patchAt(id);api.applyMotionDemo(p,+num);
    lines.push('    case '+num+':','        index = '+id+'; patch = patches[index]; mods = {};','        patch.name = "X'+num+' '+title+'";');
    for(const [name,[,def]] of fields)if(p.mods[name]!==def)lines.push('        mods.'+name+' = '+p.mods[name]+';');
    lines.push('        patch.channel[1].shape = '+p.channels[1].shape+';',
      '        patch.channel[1].mode = '+['hold','sweep','return'].indexOf(p.channels[1].scan.mode)+';',
      '        patch.channel[1].start = '+f(p.channels[1].scan.start)+';',
      '        patch.bass.level = '+p.b[4]+'; patch.texture.noise = '+p.c[1]+'; patch.texture.delay = '+p.c[2]+'; patch.texture.level = '+p.c[4]+';',
      '        return true;');
  }
  Object.values(api.circuitExamples).forEach(([title,id,params],i)=>{
    const p={...defaults,...params};
    lines.push('    case '+(21+i)+':','        index = '+id+'; patch = patches[index]; mods = {};',
      '        patch.name = "X'+(21+i)+' '+title+'";');
    for(const [name,spec] of Object.entries(extra))if(read(p,spec)!==read(defaults,spec))
      lines.push('        mods.'+name+' = '+read(p,spec)+';');
    lines.push('        return true;');
  });
  lines.push('    default: return false;', '    }','}');
  function table(decl, data, format) {
    lines.push(decl+' = {');
    for(let i=0;i<data.length;i+=16)
      lines.push('  '+Array.from(data.slice(i,i+16),format).join(',')+',');
    lines.push('};');
  }
  const ramp = (n, fn) => Array.from({length:n+1},(_,i)=>fn(i/n));
  const sin = ramp(2048,x=>Math.sin(2*Math.PI*x));
  sin[2048]=0;
  table('static const float waves[]', [sin,...api.cycles].flatMap(a=>Array.from(a)), f);
  // Q30 sine and tangent over one 1/2048-cycle interval, centered on each knot.
  const fixed = Array.from({length:2048},(_,k) => {
    const a=2*Math.PI*k/2048;
    return list([Math.round(Math.sin(a)*2**30), Math.round(Math.cos(a)*2**30*2*Math.PI/2048)]);
  });
  table('static const SineKnot sineKnots[]',fixed,String);
  // Express each tanh interval as offset + slope * x, plus flat ends.
  const soft = ramp(4096, x=>Math.fround(Math.tanh(16*x-8)));
  const segments = soft.slice(1).map((next, i) => {
    const slope = 256 * (next - soft[i]);
    return [soft[i] - slope * (i/256 - 8), slope];
  });
  segments.unshift([soft[0], 0]);
  segments.push([soft[4096], 0]);
  table('static const Segment soft[]', segments, pair=>list(pair.map(f)));
  // Keep the full bandwidth bank plus successively shorter, band-limited mip levels.
  // Max input pitch (114 + 412 + 1.16/0.0013) * 2^(50/1200) at 176.4 kHz.
  const brown=[], offsets=[];
  for(let level=0;level<=5;level++){
    offsets.push(brown.length);
    for(const frame of api.brownBand(level)){
      for(let j=0;j<=2048;j+=1<<level){
        assert(Math.abs(frame[j])<1);
        brown.push(Math.round(frame[j]*32767));
      }
    }
  }
  lines.push('static const int offsets[] = '+list(offsets)+';');
  table('static const int16_t brown[] BB_FLASH',brown,Number);
  // Evaluate the narrow 400 Hz low-pass on a 1/16 rate grid and interpolate.
  // Symmetric FIR + 6 grid steps of interpolation delay = exactly half a 25 ms window.
  const sinc=x=>x ? Math.sin(Math.PI*x)/(Math.PI*x) : 1;
  const bh=x=>.35875+.48829*Math.cos(Math.PI*x)+.14128*Math.cos(2*Math.PI*x)+.01168*Math.cos(3*Math.PI*x);
  const interp=[];
  for (let phase=0;phase<16;phase++) {
    const row=Array.from({length:12},(_,k)=>{
      const x=k-6+phase/16;
      return sinc(x)*bh(x/6);
    });
    const sum=row.reduce((a,b)=>a+b);
    interp.push(...row.map(x=>x/sum));
  }
  table('static const float interp[]',interp,f);
  for(const sampleRate of [44100,48000]){
    const radius=Math.round(.0125*sampleRate)-96;
    const kernel=ramp(radius,x=>800/sampleRate*sinc(x*radius*800/sampleRate)*bh(x));
    const sum=2*kernel.reduce((a,b)=>a+b)-kernel[0];
    lines.push('#if BB_RATE == '+sampleRate);
    table('static const float low[]',kernel.map(x=>x/sum),f);
    lines.push('#endif');
  }
  writeFileSync(url('./Bambam/generated.h'), lines.join('\n')+'\n');
}
if (fileURLToPath(import.meta.url) === process.argv[1]) generate();
