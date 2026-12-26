// Refresh just the offline DSP from the editable BAMBAM+ prototype.
import {readFileSync,writeFileSync} from 'node:fs';
const path=new URL('index.html',import.meta.url),read=u=>readFileSync(u,'utf8');
const engine=/<script id="synth">[\s\S]*?<\/script>/;
const panel=read(path);
const [synth]=read(new URL('../plus.html',path)).match(engine);
if(!engine.test(panel)||!synth.includes('function render('))throw new Error('Missing DSP block');
const updated=panel.replace(engine,()=>synth);
if(process.argv.includes('--check')){
 if(updated!==panel)throw new Error('Run node reanimator/panels/embed.mjs to update');
}else writeFileSync(path,updated);
