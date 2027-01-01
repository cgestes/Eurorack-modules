// Bundle a separate, offline bench from the real Forge engine and factory patches.
import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const url=name=>new URL(name,import.meta.url),read=name=>readFileSync(url(name),'utf8');
const player=read('../../forge.html');
const core=player.split('<script id="core">')[1].split('</script>')[0];
const records='const recipes=['+player.split('const recipes=[')[1].split('let P=applyRecipe')[0];
const {recipes,listeningPatch,scenes,hz}=Function(core+records+';return {recipes,listeningPatch,scenes,hz}')();
const sources=[
 {name:'BAMBAM punch',type:'kick',hz:155},
 {name:'Noise tap',type:'tap',hz:155},
 ...[109,24,106,13,17,18,110,10,112,8,111].map(id=>{
  const p=listeningPatch(id-1),s=scenes[p.scene],name=recipes[id-1][0].split(' · ')[1];
  // The comparison reuses one captured excitation. No selected patch may
  // feed its processed voice back into the oscillator or choke mid-take.
  assert(!p.knobs[28]&&!p.motion.routes.some(r=>r.src&&r.dest===28)&&!p.motion.inputs.some(r=>r.src&&r.dest===28));
  assert(p.knobs[31]<2&&!p.choke&&!p.muted[2]&&p.external<4);
  return {id,name,p,hz:hz(s.key+p.knobs[8])*(2<<s.oct),bpm:s.bpm,pattern:s.name};
 })
];
for(const s of sources){
 s.initial=s.p?[12,13,14,15,32,33,40,34].map(i=>s.p.knobs[i]):[0,86,35,60,702,78,79,59];
 s.sign=s.p?.knobs[31]===1?-1:1;
 s.route=s.p?.wiring.ring??0;
}
// Observe both sides of the stock tank. Nothing in forge.html is rewritten.
const needle='   const input=distort(ring,hot*mix[MID]);';
assert.equal(core.split(needle).length,2);
const tapped=core.replace(needle,'   p.record(total,dry,send,echo,ring,freq*(2<<s.oct),k,rawA*env*.63);\n'+needle);
const code=tapped+'\n'+read('models.js')+'\n'+read('render.js');
const template=read('page.html');
const wav=core.match(/function wav\(samples\)\{[\s\S]*?\n\}/)[0];
const helpers='const SR=48000,clip=(x,l,h)=>Math.max(l,Math.min(h,x));';
const result=template.replace('/* ENGINE */',()=>code)
 .replace('/* SOURCES */',()=>JSON.stringify(sources))
 .replace('/* PLAYER */',()=>[wav,helpers,read('player.js')].join('\n'));
const file='../../forge-resonators.html';
if(process.argv.includes('--check'))assert(read(file)===result,'Rebuild the Forge resonator study.');
else writeFileSync(url(file),result);
console.log('Forge resonator lab · '+sources.length+' sources');
