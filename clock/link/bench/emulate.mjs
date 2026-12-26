// Runs the real UF2 on two emulated Pico 2 boards, wired pin to pin through the delays of the circuit.
// node emulate.mjs firmware.uf2 seconds ['{"keys":[[0.8,"s","a"]],"spoil":0,"ppm":0,"ref":true,"logic":false}']
// Needs: npm i rp2350js@2.0.1 in the folder given by EMU.
import { pathToFileURL } from 'node:url'; import path from 'node:path';
import { registerHooks } from 'node:module';
// rp2350js 2.0.1 reads double-register loads, stores and moves as single ones. Add them; fail on any other double instruction.
registerHooks({load(url,c,next){ const r=next(url,c); if(!url.endsWith('cortex-m33/execute-fpu.js')) return r;
  const head='export function fpuExecute(core, hw0, hw1) {', src=String(r.source); if(!src.includes(head)) throw Error('emulator changed');
  return {...r,source:src.replace(head,head+`
    if(((hw1>>>8)&15)===11){ const R=core.regs, r=R.r, S=(R.bits??=new Uint32Array(R.s.buffer,R.s.byteOffset,32)), rn=hw0&15;
      if((hw0&0xffe0)===0xec40){ if((hw1&0xd0)!==0x10) return -1; const d=2*((hw1&15)|(hw1>>1&16)), t=hw1>>>12;
        if(hw0&16){r[t]=S[d];r[rn]=S[d+1]}else{S[d]=r[t];S[d+1]=r[rn]} return 1 }
      const d=2*(((hw0>>6&1)<<4)|(hw1>>>12)), imm=(hw1&255)*4, up=hw0&0x80, load=hw0&16;
      const move=(a,n)=>{for(let i=0;i<n;i++){const at=(a+4*i)>>>0; if(load)S[d+i]=core.chip.readUint32(at);else core.chip.writeUint32(at,S[d+i])}};
      if((hw0&0xff20)===0xed00){ const b=rn===15?(R.pc&~3)>>>0:r[rn]; move(up?b+imm:b-imm,2); return 3 }
      if((hw0&0xfe00)===0xec00){ const b=r[rn]; move(up?b:b-imm,(hw1&254)); if(hw0&32) r[rn]=up?b+imm:b-imm; return 1+(hw1&254) }
      return -1 }`)}; }});
const lib=f=>import(pathToFileURL(path.join(process.env.EMU||'.','node_modules/rp2350js/dist/esm',f)));
const {RP2350}=await lib('rp2350.js'), {USBCDC}=await lib('usb/cdc.js');
const say=console.log.bind(console); console.log=()=>{};    // the emulator is chatty
const [uf2,secs,opt]=process.argv.slice(2), o={keys:[],spoil:0,ppm:0,ref:true,logic:false,...JSON.parse(opt||'{}')};
// Delays in us, from circuit.py (TL072 driver, 1 m cable, TL072 mult, 1 m cable, LM393).
const D={clkUp:1.8,clkDown:2,dataUp:1.8,dataDown:1.8,trigUp:1.4,trigDown:1.8,...o.delays};
function board(name){
  const m=new RP2350({coreArch:'arm',loadFirmware:uf2}), b={name,m,text:''}; m.clkSys=150e6;   // it assumes 125 MHz
  m.logger={debug(){},info(){},warn(){},error(c,t){say(c,t)}};
  const cdc=new USBCDC(m.usbCtrl); cdc.onSerialData=d=>{b.text+=Buffer.from(d).toString();let i;while((i=b.text.indexOf('\n'))>=0){const l=b.text.slice(0,i).trim();b.text=b.text.slice(i+1);if(l){say(`${(m.cycles/150e6).toFixed(3)} ${name}: ${l}`)}}};
  b.key=c=>cdc.sendSerialByte(c.charCodeAt(0)); return b;
}
const S=board('sender'), R=board('receiver'), gp=(b,i)=>b.m.gpio[i];
gp(S,22).setInputValue(true); gp(R,22).setInputValue(false);
for (const i of [1,6,8]) gp(R,i).setInputValue(true);
let queue=[], clk=false, data=false, node=0, n=0, pulses=0, drove=new Set, last=-1;
const at=(us,f)=>{const t=S.m.cycles+Math.round(us*150);let i=queue.length;while(i&&queue[i-1][0]>t)--i;queue.splice(i,0,[t,f])};
const level=()=>{                                 // clock comparator and data comparator, both inverting
  const c=clk, d=clk&&data&&!o.logic;
  if(c!==level.c){level.c=c;at(c?D.clkUp:D.clkDown,()=>gp(R,6).setInputValue(!c));at(c?D.trigUp:D.trigDown,()=>gp(R,8).setInputValue(!c))}
  if(d!==level.d){level.d=d;let v=!d;if(o.spoil&&++n%o.spoil===0)v=true;at(d?D.dataUp:D.dataDown,()=>gp(R,1).setInputValue(v))}
}; level.c=level.d=false;
const edges=[];
gp(S,2).addListener(s=>{const v=s===1;gp(S,2).setInputValue(v);if(v===clk)return;clk=v;   // a real pin reads its own output
 if(v){pulses++;if(last>=0)edges.push(S.m.cycles-last);last=S.m.cycles}level()});
gp(S,0).addListener(s=>{const v=s===1;if(v===data)return;data=v;level()});
gp(S,3).addListener(s=>{if(o.ref)gp(R,7).setInputValue(s===1)});
const end=secs*150e6, wall=Date.now(); let keys=[...o.keys];
while(S.m.cycles<end){
  S.m.step(); while(queue.length&&queue[0][0]<=S.m.cycles)queue.shift()[1]();
  const t=S.m.cycles*(1+o.ppm/1e6); while(R.m.cycles<t)R.m.step();
  if(keys.length&&S.m.cycles>=keys[0][0]*150e6){const [,w,c]=keys.shift();(w==='s'?S:R).key(c)}
}
const g=[...new Set(edges)].sort((a,b)=>a-b);
say(JSON.stringify({pulses,periods:g.length>8?[g[0],g.at(-1)]:g,wall:(Date.now()-wall)/1000}));
