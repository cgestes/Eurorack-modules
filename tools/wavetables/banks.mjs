import {readFileSync,writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const file=name=>new URL(name,import.meta.url);
const read=name=>readFileSync(file(name),'utf8');
const sharedTail=['Flange Chain Damped','Riddim Growl II','Saw Teeth'];
const lists={
  bambam:['Climbing Band','Chirp Fold','Body Band Sparse','Riddim Growl','Square Phrase','Kick Steps Free','Tanh Body',...sharedTail],
  forge:['Flange Squeeze','CZ Resonance','Talk Formants','Drawbars','Sine Burst','Riddim Growl','Tanh Body',...sharedTail]
};
export function banks(player){
 const packed=JSON.parse(read('spectra.json')),data={};
 for(const name of lists[player]){
  if(!packed[name])throw Error('Missing bank '+name);
  data[name]=packed[name];
 }
 return 'const zicPacked='+JSON.stringify(data,null,1)+';\n'+read('reader.js');
}
if(process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url){
 const path='../../voices/prototypes/forge.html',html=read(path);
 const start='// BEGIN tools/wavetables/banks.mjs\n',end='// END tools/wavetables/banks.mjs';
 const i=html.indexOf(start),j=html.indexOf(end);
 if(i<0||j<i)throw Error('Missing Forge markers');
 const out=html.slice(0,i+start.length)+banks('forge')+html.slice(j);
 if(process.argv.includes('--check')){
  if(out!==html)throw Error('Refresh Forge with node tools/wavetables/banks.mjs');
 }else writeFileSync(file(path),out);
}
