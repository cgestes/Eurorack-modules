// Render the optional phone comparison using the player's actual audio clock.
const {chromium} = require('playwright-core');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const pages = path.resolve(__dirname, '../../../prototypes');
const name = 'media/bambam-travel-live.wav';
const files = [path.join(pages,name),path.resolve(pages,'../../rack/prototypes/percussion',name)];

(async()=>{
  const browser=await chromium.launch({channel:'chrome',args:['--disable-audio-output']});
  try {
    const page=await browser.newPage({offline:true});
    await page.goto(pathToFileURL(path.join(pages,'bambam-travel-live.html')).href);
    const result=await page.evaluate(async()=>{
      const k=data.kits.find(k=>k.i===167), n=k.n, frames=n*64;
      const ctx=new OfflineAudioContext(2,frames+data.rate,data.rate);
      const loop=transport(ctx,data,k,1,false);
      // Fire one beat ahead of bars 4, 7 and 11. Leave the loop untouched in between.
      const cues=[[4,0],[7,1],[11,5]].map(([bar,mode])=>{
        const beat=4*(bar-1);
        return ctx.suspend(loop.origin+(beat-1)*loop.period).then(()=>{
          const shot=loop.launch({mode,bars:phrases[mode][1],sync:2});
          if(shot.beat!==beat)throw Error('Missed cue at bar '+bar);
          return ctx.resume();
        });
      });
      const [audio]=await Promise.all([ctx.startRendering(),...cues]);
      const origin=Math.round(loop.origin*data.rate);
      const [l,r]=[0,1].map(i=>audio.getChannelData(i).subarray(origin,origin+frames));
      const pcm=new Int16Array(frames*2);
      for(let j=0;j<frames;j++){
        // Quantise Mid and Side separately so every mono kick remains identical.
        const m=Math.round(20000*(l[j]+r[j])), s=Math.round(20000*(l[j]-r[j]));
        if(Math.abs(m)+Math.abs(s)>32767)throw Error('Clipped preview');
        pcm[2*j]=m+s;
        pcm[2*j+1]=m-s;
      }
      const bytes=new Uint8Array(pcm.buffer);
      let str='';
      for(let i=0;i<bytes.length;i+=16384)str+=String.fromCharCode(...bytes.subarray(i,i+16384));
      return btoa(str);
    });
    const data=Buffer.from(result,'base64');
    const header=Buffer.alloc(44);
    header.write('RIFF');
    header.writeUInt32LE(36+data.length,4);
    header.write('WAVEfmt ',8);
    header.writeUInt32LE(16,16);
    header.writeUInt16LE(1,20);
    header.writeUInt16LE(2,22);
    header.writeUInt32LE(48000,24);
    header.writeUInt32LE(48000*4,28);
    header.writeUInt16LE(4,32);
    header.writeUInt16LE(16,34);
    header.write('data',36);
    header.writeUInt32LE(data.length,40);
    const wav=Buffer.concat([header,data]);
    if(process.argv.includes('--write'))for(const file of files)fs.writeFileSync(file,wav);
    const saved=fs.readFileSync(files[0]);
    assert(saved.equals(fs.readFileSync(files[1])),'Stale WAV copy');
    assert(saved.subarray(0,44).equals(header));
    // Allow browser-specific rounding in the FIR.
    for(let i=44;i<wav.length;i+=2)
      if(Math.abs(saved.readInt16LE(i)-wav.readInt16LE(i))>2)throw Error('Rebuild with reel.cjs --write');
    console.log('Foudre · 16 bars at 221 BPM · stereo WAV');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
