import {readFileSync,writeFileSync} from 'node:fs';
const path=new URL('../../voices/prototypes/forge.html',import.meta.url);
const player=readFileSync(path,'utf8');
const lib=readFileSync(new URL('library.js',import.meta.url),'utf8');
const start='// BEGIN shared Recall (tools/recall/library.js)',end='// END shared Recall';
const i=player.indexOf(start),j=player.indexOf(end);
if(i<0||j<i)throw Error('Forge Recall markers missing');
const result=player.slice(0,i)+start+'\n'+lib+player.slice(j);
if(process.argv.includes('--check')){
 if(player!==result)throw Error('Run node tools/recall/build.mjs');
}else writeFileSync(path,result);
