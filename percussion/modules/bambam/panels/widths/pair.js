// Adapt the Fracas width drawings to the paired player's live switch and shaft state.
const fracasFace=(()=>{
  /* FRACAS DRAWING */
  const dual=(a,b)=>a.toUpperCase()+' / <tspan fill="'+MA.gold+'">'+b.toUpperCase()+'</tspan>';
  // Align the processors to the same grid as the voices.
  function staggerFracas(geom,s){
    geom.stagger=true;
    geom.sendWave=s.pattern&&s.pattern!=='pads'?93.15:67.55;
    for(const p of geom.parts){
      const {id,type}=p;
      if(type==='key')p.y=s.keyY;
      if(type==='jack')p.y+=s.keyY-88.5;
      if(type==='lever'){
        // Keep the two style bats 15 mm apart. Labels and click areas
        // face outwards. The three-way SAG switch stays beside SAG.
        if(['weave','blend'].includes(s.pattern)){
          p.x=[56.45,71.45,34.4][id];
          p.style=id===1?'right':'left';
        }else{
          p.x=[7.9,geom.w-7.9,49.45][id];
          if(id===2)p.compactLabel=true;
        }
        p.y=id===2?14.1:15.2;
      }
      if(type!=='knob')continue;
      if(id===12||id===13){
        p.x=['weave','blend'].includes(s.pattern)?(id===12?10:geom.w-10):31.65+(id-12)*2*s.pitch;
        p.y=['weave','blend'].includes(s.pattern)?14.7:15;
      }else{
        p.d=s.cap;
        p.y=id>=14?s.sendY:matrixY(1+Math.floor(id%6/3),3*p.bank+id%3,s);
      }
    }
  }
  return (hp,patch,controls,byLayer=false,keyId,proof=false)=>{
    const integrated=keyId==='matrix',connected=integrated||proof||linked;
    const pattern=keyId==='matrix'&&matrixStudy.pattern;
    const rows=pattern&&matrixStudy.effects&&matrixStudy.effects!=='columns'?matrixStudy.effects:null;
    const geom=layout(hp,byLayer);
    const fx=controls.filter(c=>c.plate===1);
    if(integrated){
      geom.integrated=true;
      const cv=geom.parts.filter(p=>p.type==='jack'&&p.id>=3&&p.id<=7);
      // One row of seven CV inputs and five audio jacks below. Place the
      // two modulation inputs beside the shared SAG controls.
      cv.splice(3,0,...[10,11].map(id=>({...cv[0],id,caption:id===10?'SAG':'TIME'})));
      geom.parts.push(cv[3],cv[4]);
      cv.forEach((p,i)=>p.x=8.5+(geom.w-17)*i/6);
      cv[2].legend=dual('Focus','Bite');
      cv[6].legend=dual('Peak','Split');
      if(matrixStudy.stagger||matrixStudy.processor)staggerFracas(geom,matrixStudy);
      if(pattern)routeFX(geom,pattern);
      if(rows)weaveFX(geom,rows);
      if(pattern==='blend'){
        geom.parts=geom.parts.filter(p=>p.type!=='key'||!p.bank);
        if(matrixStudy.voice==='mixer')mixerFX(geom,matrixStudy);
        else blendFX(geom);
      }
      for(const p of geom.parts){
        if(p.type==='jack'&&pattern!=='pads'){
          const slot=[3,4,5,10,11,6,7].indexOf(p.id);
          p.x=(slot<0?audioX(p.id<3?p.id+4:p.id+2):cvX(8+slot))-fxOrigin;
          p.y=slot<0?114.25:101.75;
        }
        if(p.type==='lever'&&p.id===2)p.band='BAND';
        if(p.type!=='knob')continue;
        if(p.id>=14&&pattern!=='blend')p.caption=banks[p.bank]+' '+letter(p.id-14);
        if(p.id>=12)continue;
        const a=labels[p.bank][p.id%6],b=labels[p.bank+2][p.id%6];
        if(a!==b)p.legend=dual(a,b);
      }
    }
    modes.splice(0,4,+patch.fonderie,+patch.splitGrind,+patch.sagRoute,+patch.stereoFX);
    plugged=patched&&!proof;
    const shafts=[
      ...(patch.fonderie?['r0','r1','r2','r3','r4']:['f0','f1','f3','f2','f4']),'f5',
      ...(patch.splitGrind?['h0','h1','h2','h3','h4']:['g0','g1','g2','g3','g4']),'g5',
      ...sagKeys,...Array.from({length:6},(_,i)=>pattern==='blend'?(i%3)+(i<3?'mix':'balance'):(i%3)+'levels.'+(i<3?1:2))
    ];
    function draw(part){
      const {id,type,x,y,d}=part;
      const c=type==='jack'?fx.filter(t=>t.type==='jack')[id]:
        type==='lever'?fx.find(t=>t.type==='switch'&&t.i===id):
        type==='key'?fx.find(t=>t.type==='key'&&t.i===id%3&&t.j===part.bank+1):
        fx.find(t=>t.key===shafts[id]);
      const n=controls.indexOf(c);
      if(integrated&&finish!=='original'){
        if(type==='key')part.ink=voiceInk(id%3);
        if(type==='knob'&&id>=14)part.ink=voiceInk((id-14)%3);
        if(type==='knob'&&id>=6&&id<12)part.ink=MA.white;
      }
      let attrs='role="button"';
      if(type==='key'){
        routes[id]=lit(c);
        attrs+=' aria-pressed="'+routes[id]+'"';
      }else if(type==='knob'){
        knobs[id]=physicalPosition(c.key);
        const info=dialState(c);
        attrs='role="slider" aria-valuemin="'+info.min+'" aria-valuemax="'+info.max+'" aria-valuenow="'+info.v+'" aria-valuetext="'+info.text+'"';
      }
      if(type==='lever'){
        attrs+=' aria-description="'+selectors[id].choices[modes[id]]+'"';
        if(id!==2)attrs+=' aria-pressed="'+(!!modes[id])+'"';
      }
      const rim=pattern&&type==='key'?MA.ring(d/2+.24,part.ink||MA.gold,.23):'';
      const content={knob:dial,key,lever,jack}[type](part,geom)+rim+(integrated&&type==='jack'?jackMark(c.label):'');
      if(!connected)return group(x,y,content);
      let hit='';
      if(type==='lever'){
        const side=part.style==='left'?-1:1;
        const full=part.style==='right'||part.style==='left';
        hit=part.title?box(-7.6,-7.3,15.2,17,'transparent'):full?box(side===1?-4.5:-15.3,-5.7,part.compactLabel?16:19.8,11.4,'transparent'):box(-4.4,-5,8.8,10,'transparent');
      }
      const target='<circle class="halo" r="'+(d/2+.63)+'" fill="transparent" stroke="#146a71" stroke-width=".52"/>';
      if(part.pinsUp)attrs+=' data-pins="up"';
      return '<g transform="translate('+x+' '+y+')" class="control" data-n="'+n+'" data-d="'+d+'" data-type="'+c.type+'" aria-label="'+(part.caption||nameOf(part))+'" tabindex="0" '+attrs+'>'+content+hit+target+'</g>';
    }
    const cords=plugged&&integrated?geom.parts.filter(p=>p.type==='jack').map(p=>
      MA.path('M'+p.x+' '+p.y+'v28',pattern==='pads'?2.5:3,p.id===8||p.id===9?'#dc8046':p.id%2?'#8cc6bf':'#b094b6')
    ).join(''):'';
    const dim=connected?'':'<rect width="100%" height="100%" fill="#132323ca"/>'+text(geom.mid,65,'LINK OPEN',6,'white');
    const bank=integrated&&matrixStudy.processor;
    const stylePair=bank?'':
      ['weave','blend'].includes(pattern)?MA.path('M40.1 9.8V20.6',.22)+MA.node(63.95,15.2):'';
    const silk=stylePair+(bank?(rows?weaveRule(bank.rows[0]+10,bank.x-fxOrigin,0,bank.stagger,bank.pitch):''):
      pattern==='blend'?blendFXArt()+(rows?weaveRule(43.9,8.23):''):rows?weaveFXArt(rows):pattern?routeArt(pattern,false):'');
    const inner=hardware(geom)+silk+(integrated?processorArt(geom):'')+'<g'+(connected?'':' inert style="pointer-events:none"')+'>'+geom.parts.map(draw).join('')+'</g><g pointer-events="none">'+cords+'</g>'+dim;
    const svg=integrated?'<g class="effects" transform="translate('+fxOrigin+' 0)">'+inner+'</g>':
      '<svg class="face fracas" viewBox="0 0 '+geom.w+' 128.5" aria-label="Fracas '+hp+' HP">'+
      inner+'</svg>';
    return svg.replace(/(id="|url\(#)(steel|knob)(\d+)/g,(_,prefix,id,num)=>prefix+id+num+'-'+keyId+(proof?'-proof':''));
  };
})();
