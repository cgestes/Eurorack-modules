// Keep the two instruments self-contained, including the audition library.
import {readFileSync,writeFileSync} from 'node:fs';
const path=new URL('index.html',import.meta.url),read=u=>readFileSync(u,'utf8');
const panel=read(path),editor=read(new URL('../plus.html',path));
let updated=panel;
for(const [tag,id] of [['script','synth'],['script','library'],['script','motionUI'],['style','soundStyles'],['style','motionStyles']]){
  const pattern=new RegExp('<'+tag+' id="'+id+'">[\\s\\S]*?</'+tag+'>');
  const block=editor.match(pattern)?.[0];
  if(!block||!pattern.test(updated))throw new Error('Missing '+id+' block');
  updated=updated.replace(pattern,()=>block);
}
if(process.argv.includes('--check')){
 if(updated!==panel)throw new Error('Run node percussion/modules/bambam/panels/embed.mjs to update');
}else writeFileSync(path,updated);
