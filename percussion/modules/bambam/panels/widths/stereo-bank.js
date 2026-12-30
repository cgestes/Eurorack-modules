// Fixed strikes for direct comparisons. FX Side feeds the processors even
// on a fully wet voice. Clean Sub can still follow B under the wet return.
function stereoBanks(){
  const sag=(amount,us,link=100)=>({sag:amount,sagUs:us,sagRoute:0,sagLink:link});
  const image=(width,a,b,c,cents=0)=>({fxSide:[a,b,c],stereo:[width,cents]});
  const ramp=(level,profile,...ramp)=>({ramp,profile,fx:[0,0,0,740,0,level]});
  const split=(level,...split)=>({split,grind:[0,0,920,0,7400,level]});
  return [
    ['Stereo','Frenchcore · Offbeats',[
      {name:'Contre jour',bpm:204,
       a:[54,322,9,108,87,'Sine',{g:75,dry:70}],b:[49,48,4,150,95,'Triangle',{dry:0,f:95,widen:100,sideDrive:91,voices:[5,65,21,96]}],sub:79,
       c:[1640,22,143,69,55,'Bell',{f:44,dry:0}],tex:{material:1,inharm:66,damping:39},
       ...sag(135,400),...image(87,0,100,66),fx:[74,-88,16,813,38,61],grind:[58,27,1780,47,6700,28],
       tip:'The punch drives Grind alone. Listen for a second, steely attack just as the offbeat triangle opens.'},
      {name:'Volet',bpm:192,
       a:[46,279,13,135,86,'Pulse',{f:82,dry:51,widen:55}],
       b:[48,25,109,225,96,'Saw',{f:84,dry:0,voices:[7,76,43,100],scan:['return',213,'Vowel',7,94],widen:84,sideDrive:88}],sub:83,
       ...sag(93,92,72),...image(91,74,100,0),...ramp(69,0,64,15,85,1100,12,-7),
       tip:'Reverse bass. Listen for the changing grain as the saw swells into a vowel and back.'},
      {name:'Foudre',bpm:221,
       a:[61,390,7,89,92,'Triangle',{g:68,dry:61}],
       b:[54,42,7,156,94,'Brown Noise',{g:91,f:84,dry:0,scan:['sweep',142,null,5,62],widen:96,sideDrive:54}],sub:74,
       c:[2680,76,0,26,70,'Twin',{color:'White',g:39,dry:0}],tex:{noiseSide:100},
       ...sag(94,20),...image(83,0,100,95,5),fx:[86,47,19,1230,22,55],...split(31,34,875,45,98,9310),
       tip:'The pitched noise feeds Fold and Split. Listen for the upper teeth moving across the bass note.'},
      {name:'Balancier',bpm:200,
       a:[56,326,10,106,82,'Sine',{f:68,dry:55}],
       b:[50,50,5,150,87,'Octave',{f:86,dry:0,voices:[3,93,34,100],widen:100,sideDrive:72}],sub:77,
       c:[880,18,150,140,68,'Bell',{f:53,dry:0,voices:[3,68,34,100]}],tex:{material:2,modSource:2,modType:2,modRatio:3,modDepth:83},
       ...sag(95,29,84),...image(88,0,100,92),fx:[53,78,-14,1360,27,62],
       tip:'A glass bell lands exactly on the bass. Listen to the ringing gap between the two attacks.'}
    ]],
    ['Stereo','Gabber · Pressure',[
      {name:'Double piston',bpm:184,
       a:[50,397,19,291,99,'Sine',{dry:26,f:94,widen:100,sideDrive:95}],
       b:[50,12,4,261,72,'Sine',{dry:0,f:35}],sub:79,
       ...sag(169,320),...image(77,100,0,0),fx:[86,-93,-28,534,51,60],
       tip:'A wide falling sine and a centred 50 Hz sine share Fold. Listen to the rasp crossing the low note as A decays.'},
      {name:'Pave',bpm:179,
       a:[53,327,16,215,95,'Triangle',{dry:34,g:84,widen:89,sideDrive:81,voices:[5,64,32,93]}],
       b:[46,14,2,280,86,'Square',{dry:0,g:48,scan:['sweep',249,'Sine',11,98],widen:84,sideDrive:64}],sub:77,
       c:[328,16,6,131,69,'Plate',{g:68,dry:0}],tex:{material:5,damping:61},
       ...sag(176,31,72),...image(88,90,100,0),grind:[70,65,675,74,5600,75],
       tip:'A concrete knock keys a short, rectified tail. Listen for the low square breaking into separate pulses.'},
      {name:'Roulement',bpm:171,
       a:[44,226,23,318,100,'Hard sync',{dry:36,f:78,widen:100,sideDrive:78,scan:['return',271,'Triangle',5,89]}],
       c:[638,26,36,205,72,'Spring',{f:44,dry:0,widen:90}],tex:{material:3,noiseSide:86,modSource:1,modType:1,modDepth:65},
       ...sag(188,109,84),...image(82,100,0,84,8),...ramp(80,1,39,13,88,1740,11,-10),
       tip:'The chain rattles against a sliding hard-sync punch. Listen for teeth coming through the falling pitch.'},
      {name:'Barrage',bpm:196,
       a:[47,290,15,127,83,'Pulse',{g:77,dry:43,widen:47}],b:[48,9,2,274,94,'Sine',{f:86,dry:0,voices:[9,98,46,96],widen:82,sideDrive:96}],sub:78,
       ...sag(-205,20),...image(81,100,96,0),fx:[98,-91,28,732,31,55],...split(23,44,920,38,75,6710),
       tip:'Negative SAG. Nine sines enter behind the pulse. Listen to the breaks in the folded buzz.'}
    ]],
    ['Stereo','Brostep · Vowels',[
      {name:'Gorge',bpm:142,
       a:[55,271,8,90,77,'Sine',{g:54,dry:62}],b:[41,10,22,373,97,'FM growl',{f:91,dry:0,voices:[5,74,22,100],scan:['return',353,'Saw',0,91],widen:87,sideDrive:89}],sub:72,
       mods:{vstart:7,vend:95,vtime:312,resonance:87,formant:89},
       ...sag(203,30),...image(85,0,100,0),fx:[63,96,-18,1560,26,50],grind:[31,26,810,50,5900,24],
       tip:'One long vowel opens across the hit. Listen for a rough second voice around the mouth of the sweep.'},
      {name:'Etau',bpm:150,
       a:[52,258,8,85,77,'Triangle',{dry:66,g:81}],b:[44,13,81,341,94,'Vowel',{g:80,dry:0,widen:87,sideDrive:44,voices:[7,54,32,86]}],sub:77,
       c:[910,45,91,251,90,'Spring',{color:'Pink',g:42,dry:0}],mods:{vstart:98,vend:12,vtime:220,resonance:75,formant:88},
       tex:{material:4,inharm:79,noiseSide:92,modSource:0,modType:2,modDepth:83},
       ...sag(241,56),...image(70,0,100,100),...split(74,16,1090,28,95,8300),
       tip:'A closing vowel and a ring-modulated spring drive the same Split circuit. Listen for gaps in the middle of the growl.'},
      {name:'Radar',bpm:137,
       b:[42,0,18,424,96,'Pulse',{f:89,dry:0,scan:['return',401,'Hard sync',4,97],widen:100,sideDrive:54}],sub:71,
       c:[721,34,36,291,79,'Plate',{color:'Brown',f:62,dry:0,voices:[3,76,43,100]}],
       tex:{material:7,modSource:2,modType:3,modDepth:66,modRatio:7,noiseSide:90},
       ...sag(94,103,72),...image(92,0,100,98,3),...ramp(67,3,68,23,73,920,9,-6),
       tip:'A pulse turns into hard sync and returns. Listen for an 8× FM scrape above the mid-sweep accent.'},
      {name:'Eventail',bpm:147,
       a:[58,261,12,127,83,'Triangle',{dry:46,f:47}],
       b:[37,18,28,329,93,'Saw',{dry:0,f:95,voices:[7,77,39,100],scan:['sweep',250,'Brown Noise',0,93],widen:86,sideDrive:22}],sub:81,
       c:[1660,66,119,242,65,'Twin',{dry:0,f:45,color:'White'}],tex:{filterType:2,cutoff:3700,qRes:68,envAmt:-77,envTime:81,noiseSide:100},
       ...sag(241,28,84),...image(86,0,100,98),fx:[98,42,10,2730,17,53],
       tip:'A rising whistle cuts through the collapsing saw. Listen for changes to the whistle as the noise takes over.'}
    ]],
    ['Stereo','Industrial · Machines',[
      {name:'Laminoir',bpm:161,
       a:[80,154,31,267,94,'Saw',{dry:14,g:78,widen:90,sideDrive:95,scan:['sweep',187,'Square',4,92]}],
       c:[492,14,43,241,88,'Plate',{g:73,dry:0,voices:[5,64,43,100]}],tex:{material:7,damping:24,inharm:84},
       ...sag(-297,24),...image(65,100,0,100),grind:[92,68,2460,88,7600,87],
       tip:'A rectified sweep catches the edge of a scrap plate. Listen for little gaps where the metal comes through.'},
      {name:'Massue',bpm:133,
       a:[35,119,53,406,99,'Sine',{dry:31,f:93,voices:[3,100,50,100],widen:99,sideDrive:100}],
       c:[212,8,2,289,72,'Twin',{f:62,dry:0,widen:72}],tex:{material:5,damping:21,inharm:69},
       ...sag(-221,390,84),...image(79,100,0,95),fx:[57,54,23,395,28,78],
       tip:'A very low impact with a long pitch fall. Listen for the folded overtones slowing down over the concrete knock.'},
      {name:'Treuil',bpm:154,
       b:[57,0,125,373,93,'Hard sync',{dry:0,f:91,scan:['sweep',314,'Octave',5,89],widen:95,sideDrive:85}],sub:56,
       c:[1330,23,6,191,85,'Spring',{f:57,dry:0,voices:[3,78,38,100]}],tex:{material:4,damping:34,modType:3,modSource:2,modRatio:5,modDepth:98},
       ...sag(173,170,84),...image(93,0,100,91),...ramp(77,1,71,9,83,2150,9,-3),
       tip:'The spring strikes first. A reversed hard-sync swell overtakes it and bends the remaining ring.'},
      {name:'Tenailles',bpm:174,
       a:[92,298,11,101,78,'Triangle',{g:81,dry:45}],
       c:[931,27,16,277,100,'Bell',{g:83,f:78,dry:0,widen:95,sideDrive:94,color:'Pink'}],
       mods:{rattle:94,tail:90,metal:113},tex:{material:3,noiseSide:100,filterType:2,cutoff:1140,qRes:80,envAmt:56,envTime:81},
       ...sag(94,44),...image(42,0,0,100),fx:[83,88,7,1280,34,65],...split(38,31,830,52,80,9600),
       tip:'The punch drives Grind first. Listen for bursts of chain noise through both effects as the filter falls.'}
    ]],
    ['Stereo','Metal · Hats & rides',[
      {name:'Laiton',bpm:177,
       c:[1860,16,0,283,99,'Plate',{dry:0,f:86,color:'White',voices:[7,76,47,100],widen:43,sideDrive:98}],
       tex:{material:6,damping:23,inharm:75,filterType:3,cutoff:4320,qRes:27,envAmt:-52,envTime:43,noiseSide:98},
       ...sag(-300,89),...image(48,0,0,100),fx:[39,91,-24,3450,32,98],
       tip:'A ride whose wash passes entirely through Fold. Listen for the bell emerging as the wide hiss falls away.'},
      {name:'Loquet',bpm:210,
       c:[880,63,0,118,100,'Twin',{dry:0,g:94,color:'White',widen:91,sideDrive:98}],
       mods:{rattle:78,tail:87,closeat:79,choke:11},tex:{material:3,filterType:2,cutoff:5650,qRes:42,envAmt:-42,envTime:13,noiseSide:59},
       ...sag(165,20),...image(46,0,0,100),grind:[82,74,3290,54,12400,100],
       tip:'A short choked hat. Loop it and listen for the last few grains just before the choke.'},
      {name:'Verriere',bpm:127,
       c:[710,14,0,296,100,'Bell',{dry:0,f:93,voices:[5,72,25,100],widen:97,sideDrive:73}],
       tex:{material:2,inharm:33,damping:12,noiseSide:72},mods:{metal:146,tail:30},
       ...sag(213,44),...image(64,0,0,100),...ramp(81,5,49,21,65,2780,9,-4),
       tip:'Five glass heads beat against each other. Listen for the thin ringing tail after the first clank.'},
      {name:'Ressort libre',bpm:155,
       c:[1180,72,0,280,99,'Spring',{dry:0,f:81,widen:100,sideDrive:87,color:'Tuned'}],
       mods:{attack:142,curve:3,tail:69,rattle:65},tex:{material:4,damping:38,filterType:4,cutoff:2330,qRes:29,envAmt:-72,envTime:85,noiseSide:100},
       ...sag(218,31,72),...image(46,0,0,100),fx:[67,-78,9,2510,39,62],
       tip:'A spring hit followed by a delayed rush of air. Listen where the first tail gives way to the swell.'}
    ]]
  ];
}

// Compare only the sends and the detector link. Keep width, detune, source
// seeds and SAG in place. Apply a single attenuation per render after decoding
// so the preview can't change the distortion, stereo balance or factory gain.
function stereoAuditions(p){
  const hits=[renderMix({...p,stereoFX:false}),renderMix({...p,sagLink:0}),renderMix(p)];
  const energy=buf=>buf.reduce((s,x)=>s+x*x,0);
  const power=hits.map(w=>energy(w.left)+energy(w.right));
  const target=Math.min(...power);
  return hits.map((w,i)=>{
    const gain=power[i]?Math.sqrt(target/power[i]):1;
    const scale=buf=>buf.map(v=>gain*v);
    return {period:w.period,audio:scale(w.audio),left:scale(w.left),right:scale(w.right)};
  });
}
