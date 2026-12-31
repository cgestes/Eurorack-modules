// Copy oneshot.js into forge.html, which keeps its own source. --check only compares.
import {readFileSync,writeFileSync} from 'node:fs';
const page=new URL('../../voices/prototypes/forge.html',import.meta.url);
const html=readFileSync(page,'utf8'),strip=readFileSync(new URL('oneshot.js',import.meta.url),'utf8');
const [open,close]=['/* begin download strip */\n','/* end download strip */'],from=html.indexOf(open)+open.length,to=html.indexOf(close);
if(from<open.length||to<from)throw new Error('forge.html has lost its download strip markers');
const next=html.slice(0,from)+strip+html.slice(to);
if(process.argv.includes('--check')){
 if(next!==html)throw new Error('Run node percussion/shared/oneshot-embed.mjs');
}else writeFileSync(page,next);
