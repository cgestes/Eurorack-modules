// The player normally repeats one immutable AudioBuffer. Prepare the next
// C strike off the UI thread, then swap buffers at a sample-clock boundary.
// A slow render can repeat an old hit but can never delay the next beat.
let textureWorker,variationJob=0,variationTimer;
function varies(patch){
  return !patch.textureBypass&&patch.channels[2].vary&&patch.on[2]&&patch.c[4]&&!patch.muteTexture;
}
function variableLoop(player,master,patch,mono,show){
  const voice=player.current,job=++variationJob;
  clearTimeout(variationTimer);
  if(!voice?.source.loop||!varies(patch))return;
  const valid=()=>job===variationJob&&voice===player.current;
  let seq=patch.textureHit||0;
  function receive(next){
    if(!valid())return;
    const time=player.queue(master,mono?next.audio:next.left,mono?next.audio:next.right);
    travel.swap(next,time);
    const ready=()=>{
      if(!valid())return;
      const wait=time-master.context.currentTime;
      if(wait>0){variationTimer=setTimeout(ready,Math.max(4,wait*1000));return}
      patch.textureHit=seq;
      if(show)show(next);
      prepare();
    };
    ready();
  }
  function prepare(){
    if(!valid())return;
    seq++;
    const next={...patch,textureHit:seq};
    if(textureWorker){
      textureWorker.onmessage=e=>{if(e.data.job===job)receive(e.data.mix)};
      textureWorker.postMessage({job,patch:next});
    }else{
      variationTimer=setTimeout(()=>{if(valid())receive(renderMix(next,{cycle:true,captureLayers:true}))},0);
    }
  }
  if(textureWorker===undefined){
    const code=$('#synth').textContent+`
self.onmessage=({data:{job,patch}})=>{
 const mix=renderMix(patch,{cycle:true,captureLayers:true});
 self.postMessage({job,mix});
};`;
    const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));
    try{
      textureWorker=new Worker(url);
      textureWorker.onerror=()=>{
        textureWorker.terminate();textureWorker=null;
        if(valid())prepare();
      };
    }catch{textureWorker=null}
    finally{URL.revokeObjectURL(url)}
  }
  prepare();
}
