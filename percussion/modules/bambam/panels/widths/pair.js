// Adapt the Fracas width drawings to the paired player's live switch and shaft state.
const fracasFace=(()=>{
  /* FRACAS DRAWING */
  return (hp,patch,controls,byLayer=false,keyId)=>{
    const geom=layout(hp,byLayer);
    const fx=controls.filter(c=>c.plate===1);
    modes.splice(0,3,+patch.fonderie,+patch.splitGrind,+patch.sagRoute);
    plugged=patched;
    const shafts=[
      ...(patch.fonderie?['r0','r1','r2','r3','r4']:['f0','f1','f3','f2','f4']),'f5',
      ...(patch.splitGrind?['h0','h1','h2','h3','h4']:['g0','g1','g2','g3','g4']),'g5',
      ...sagKeys,...Array.from({length:6},(_,i)=>(i%3)+'levels.'+(i<3?1:2))
    ];
    function draw(part){
      const {id,type,x,y,d}=part;
      const c=type==='jack'?fx.filter(t=>t.type==='jack')[id]:
        type==='lever'?fx.find(t=>t.type==='switch'&&t.i===id):
        type==='key'?fx.find(t=>t.type==='key'&&t.i===id%3&&t.j===part.bank+1):
        fx.find(t=>t.key===shafts[id]);
      const n=controls.indexOf(c);
      let attrs='role="button"';
      if(type==='key'){
        routes[id]=lit(c);
        attrs+=' aria-pressed="'+routes[id]+'"';
      }else if(type==='knob'){
        knobs[id]=position(c.key);
        const info=dialState(c);
        attrs='role="slider" aria-valuemin="'+info.min+'" aria-valuemax="'+info.max+'" aria-valuenow="'+info.v+'" aria-valuetext="'+info.text+'"';
      }
      const content={knob:dial,key,lever,jack}[type](part,geom);
      if(!linked)return group(x,y,content);
      let hit='';
      if(type==='lever'){
        const side=part.style==='left'?-1:1;
        const full=part.style==='right'||part.style==='left';
        hit=full?box(side===1?-4.5:-15.3,-5.7,19.8,11.4,'transparent'):box(-4.4,-5,8.8,10,'transparent');
      }
      const target='<circle class="halo" r="'+(d/2+.63)+'" fill="transparent" stroke="#146a71" stroke-width=".52"/>';
      return '<g transform="translate('+x+' '+y+')" class="control" data-n="'+n+'" data-type="'+c.type+'" aria-label="'+nameOf(part)+'" tabindex="0" '+attrs+'>'+content+hit+target+'</g>';
    }
    const dim=linked?'':'<rect width="100%" height="100%" fill="#132323ca"/>'+text(geom.mid,65,'LINK OPEN',6,'white');
    const svg='<svg class="face fracas" viewBox="0 0 '+geom.w+' 128.5" aria-label="Fracas '+hp+' HP">'+
      hardware(geom)+'<g'+(linked?'':' inert style="pointer-events:none"')+'>'+geom.parts.map(draw).join('')+'</g>'+dim+'</svg>';
    return svg.replace(/(id="|url\(#)(steel|knob)(\d+)/g,(_,prefix,id,num)=>prefix+id+num+'-'+keyId);
  };
})();
