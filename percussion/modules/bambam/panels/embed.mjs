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

// Keep the panel studies portable. Embed the same drawing primitives and 1:1 mark.
const logo=read(new URL('../../../../hardware/MODUL.ARCORE.svg',path))
 .split('/>\n<g id="gold-mask-openings"')[1];
if(!logo)throw new Error('Review the family mark layers');
const art=('<g'+logo.split('</svg>')[0]).replace(/ id="[^"]+"/g,'').trim();
const style=read(new URL('../../../shared/bambam/panel.js',path)).replace('/* FAMILY MARK */',art);
for(const file of [path,new URL('../../../prototypes/fracas-widths.html',path)]){
 const source=read(file);
 const pattern=/<script id="panelStyle">[\s\S]*?<\/script>/;
 const block='<script id="panelStyle">\n'+style+'</script>';
 if(!pattern.test(source))throw new Error('Missing panelStyle block');
 const result=source.replace(pattern,()=>block);
 if(process.argv.includes('--check')){
  if(result!==source)throw new Error('Run node percussion/modules/bambam/panels/embed.mjs to update');
 }else if(result!==source)writeFileSync(file,result);
}
