// How many factory loops respond to moving each candidate jack's destination?
// Compare two static settings. This says nothing about patch frequency or taste.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const page=readFileSync(new URL('../../../../prototypes/bambam-widths.html',import.meta.url),'utf8');
const code=page.split('<script id="synth">')[1].split('</script>')[0];
const {patchAt,renderMix,notes}=Function(code+';return {patchAt,renderMix,notes}')();
const tests={
 'B pitch':['b.0',40,60],Gap:['b.1',10,50],'A sweep':['a.1',40,240],'B attack':['b.2',1,48],
 'A position':['channels.0.scan.start',0,1],'B position':['channels.1.scan.start',0,1],
 'B detune':['channels.1.cents',0,30],'C ring':['c.0',310,1500],Width:['stereo.0',0,100],
 'B decay':['b.3',75,260],'C decay':['c.3',20,200],
 'A pre-fold':['channels.0.fold',0,50],'B pre-fold':['channels.1.fold',0,50],
 'SAG':['sag',0,160],'SAG time':['sagUs',500,150000],
 'SAG time at +160%':['sagUs',500,150000,{sag:160}]
};
function loop(i,path,value,setup){
 const p=Object.assign(patchAt(i),setup),keys=path.split('.'),target=keys.pop();
 const parent=keys.reduce((o,k)=>o[k],p);
 assert.equal(typeof parent[target],'number');
 parent[target]=value;
 return renderMix(p,{cycle:true});
}
function responds(a,b){
 let x=0,y=0,diff=0;
 for(const ch of ['left','right']){
  const u=a[ch],v=b[ch];
  for(let n=0;n<Math.max(u.length,v.length);n++){
   const l=u[n]??0,r=v[n]??0;
   x+=l*l;y+=r*r;diff+=(l-r)**2;
  }
 }
 assert(Number.isFinite(diff));
 return diff>1e-4*Math.max(x,y);
}
console.log('Stereo difference above −40 dB relative to the louder endpoint');
for(const [name,[path,a,b,setup]] of Object.entries(tests)){
 if(process.argv[2]&&!name.startsWith(process.argv[2]))continue;
 let count=0;
 for(let i=0;i<notes.length;i++)if(responds(loop(i,path,a,setup),loop(i,path,b,setup)))count++;
 console.log(name,a,b,count+'/'+notes.length);
}
