// Adapt the Fracas width drawings to the paired player's live switch and shaft state.
const fracasFace=(()=>{
  /* FRACAS DRAWING */
  const dual=(a,b)=>a.toUpperCase()+' / <tspan fill="'+MA.gold+'">'+b.toUpperCase()+'</tspan>';
  // Continue the stagger across the seam. The six sends and their keys
  // share Core's straight rows. Keep both jack rows at the same pitch.
  function staggerFracas(geom,s){
    geom.stagger=true;
    geom.sendWave=67.55;
    for(const p of geom.parts){
      const {id,type}=p;
      if(type==='key')p.y=s.keyY;
      if(type==='jack')p.y+=s.keyY-88.5;
      if(type==='lever'){
        // Keep the bat clear of a diagonal pinch on Focus / Motion.
        p.x=[7.9,geom.w-7.9,49.45][id];
        p.y=id===2?14.1:15.2;
        if(id===2)p.compactLabel=true;
      }
      if(type!=='knob')continue;
      if(id===12||id===13){
        p.x=31.65+(id-12)*2*s.pitch;
        p.y=15;
      }else{
        p.d=s.cap;
        p.y=id>=14?s.sendY:matrixY(1+Math.floor(id%6/3),3*p.bank+id%3,s);
      }
    }
  }
  return (hp,patch,controls,byLayer=false,keyId,proof=false)=>{
    const connected=proof||linked;
    const geom=layout(hp,byLayer);
    const fx=controls.filter(c=>c.plate===1);
    if(keyId==='matrix'){
      const cv=geom.parts.filter(p=>p.type==='jack'&&p.id>=3&&p.id<=7);
      // One row of seven CV inputs and five audio jacks below. Place the
      // two modulation inputs beside the shared SAG controls.
      cv.splice(3,0,...[10,11].map(id=>({...cv[0],id,caption:id===10?'SAG':'TIME'})));
      geom.parts.push(cv[3],cv[4]);
      cv.forEach((p,i)=>p.x=8.5+(geom.w-17)*i/6);
      cv[2].legend=dual('Focus','Bite');
      cv[6].legend=dual('Peak','Split');
      if(matrixStudy.stagger)staggerFracas(geom,matrixStudy);
      for(const p of geom.parts){
        if(p.type==='lever'&&p.id===2)p.band='BAND';
        if(p.type!=='knob')continue;
        if(p.id>=14)p.caption=banks[p.bank]+' '+letter(p.id-14);
        if(p.id>=12)continue;
        const a=labels[p.bank][p.id%6],b=labels[p.bank+2][p.id%6];
        if(a!==b)p.legend=dual(a,b);
      }
    }
    modes.splice(0,3,+patch.fonderie,+patch.splitGrind,+patch.sagRoute);
    plugged=patched&&!proof;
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
      if(!connected)return group(x,y,content);
      let hit='';
      if(type==='lever'){
        const side=part.style==='left'?-1:1;
        const full=part.style==='right'||part.style==='left';
        hit=full?box(side===1?-4.5:-15.3,-5.7,part.compactLabel?16:19.8,11.4,'transparent'):box(-4.4,-5,8.8,10,'transparent');
      }
      const target='<circle class="halo" r="'+(d/2+.63)+'" fill="transparent" stroke="#146a71" stroke-width=".52"/>';
      return '<g transform="translate('+x+' '+y+')" class="control" data-n="'+n+'" data-d="'+d+'" data-type="'+c.type+'" aria-label="'+(part.caption||nameOf(part))+'" tabindex="0" '+attrs+'>'+content+hit+target+'</g>';
    }
    const dim=connected?'':'<rect width="100%" height="100%" fill="#132323ca"/>'+text(geom.mid,65,'LINK OPEN',6,'white');
    const svg='<svg class="face fracas" viewBox="0 0 '+geom.w+' 128.5" aria-label="Fracas '+hp+' HP">'+
      hardware(geom)+'<g'+(connected?'':' inert style="pointer-events:none"')+'>'+geom.parts.map(draw).join('')+'</g>'+dim+'</svg>';
    return svg.replace(/(id="|url\(#)(steel|knob)(\d+)/g,(_,prefix,id,num)=>prefix+id+num+'-'+keyId);
  };
})();
