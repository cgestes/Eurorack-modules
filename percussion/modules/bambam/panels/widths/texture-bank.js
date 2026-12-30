// Browser-only studies. Leave the 128 MIDI programs and bench bank in place.
// One new block per pair, then two patches with the complete chain.
function textureBanks(){
  return [
    ['Texture','Air & metal',[
      {name:'Guillotine',bpm:204,c:[3500,96,0,68,94,'Twin',{color:'White'}],
       tex:{filterType:2,cutoff:1850,qRes:80,envAmt:53,envTime:15},stereo:[74,0],
       tip:'A closed hat falls from the top octave into a narrow whistle. Reverse Env to make it rise.'},
      {name:'Vapeur',bpm:172,c:[1450,94,12,250,93,'Plate',{color:'Pink',widen:54}],
       mods:{attack:38,tail:115,metal:28},tex:{filterType:1,cutoff:11500,qRes:69,envAmt:-87,envTime:75},stereo:[94,0],
       tip:'A pink noise wash opens slowly. Cutoff sets where it ends. Shorten Env time for an earlier burst.'},
      {name:'Porcelaine',bpm:126,c:[936,8,0,295,91,'Bell',{widen:29}],
       tex:{material:2,inharm:50,damping:13},stereo:[63,0],
       tip:'Strike the rim of a glass. Turn Inharm down to hear the partials lock to a harmonic series.'},
      {name:'Ferraille',bpm:185,c:[480,29,0,245,88,'Spring',{voices:[3,42,26,88],g:42,sat:['Diode',13]}],
       tex:{material:7,inharm:83,damping:44},grind:[47,66,1820,42,8200,26],stereo:[84,8],
       tip:'A low sheet of loose scrap through Grind. Compare Chain with Steel, then raise Damping.'}
    ]],
    ['Texture','Cross & space',[
      {name:'Rotor',bpm:146,a:[56,212,7,82,60,'Sine'],
       b:[44,9,10,295,84,'Saw',{fold:16,sat:['Warm',22],dry:65}],sub:62,
       c:[1160,32,41,278,96,'Spring',{color:'Pink',g:46}],grind:[34,28,2320,40,6300,26],
       tex:{modSource:0,modType:2,modDepth:100},stereo:[65,6],
       tip:'The shaped B saw multiplies the metal tail. Move B Gap beyond the strike to cut a hole in it.'},
      {name:'Torsion',bpm:202,a:[57,325,15,113,91,'Triangle',{g:34}],sub:0,
       c:[1970,12,0,121,90,'Plate',{f:44,widen:23}],fx:[28,28,-5,2370,20,30],
       tex:{modSource:3,modType:3,modDepth:84,modRatio:4},stereo:[78,4],
       tip:'A pitch-tracking sine bends C through the punch. Change Ratio from 2× to ½× for a slower tearing sound.'},
      {name:'Poussiere',bpm:190,c:[2910,100,0,81,92,'Twin',{color:'White'}],
       tex:{noiseSide:100},stereo:[100,0],
       tip:'Two independent noise components make a short hat. Widen, Stack and the effects are silent. Compare with Mono.'},
      {name:'Embruns',bpm:132,c:[1640,94,0,296,87,'Plate',{color:'Tuned'}],
       mods:{attack:76,tail:124,metal:32},tex:{noiseSide:82},stereo:[96,0],
       tip:'A delayed, wide cymbal swell. Sweep Air side while the swell plays, then tune the band with Ring.'}
    ]],
    ['Texture','Movement & hybrids',[
      {name:'Cliquet',bpm:223,c:[1690,19,0,59,95,'Bell',{sat:['Warm',11]}],
       tex:{vary:80},stereo:[55,0],
       tip:'Loop the ratchet. The pitch, impact and tail change each time. Set Vary to zero to lock the strike.'},
      {name:'Braises',bpm:158,c:[2440,91,0,179,93,'Plate',{widen:41,color:'Pink'}],
       mods:{metal:21,rattle:53},tex:{vary:92},stereo:[83,0],
       tip:'A loose shaker with a new noise grain on every hit. Turn Variation off to hear the rattle repeat exactly.'},
      {name:'Forge froide',bpm:202,a:[55,354,11,101,96,'Sine',{sat:['Clip',22],g:73}],
       b:[48,43,6,155,90,'Triangle',{dry:49,f:83,fold:9}],sub:90,
       c:[1210,57,4,162,64,'Twin',{color:'White',g:56,f:24}],stereo:[89,9],
       tex:{filterType:2,cutoff:2160,envAmt:51,envTime:27,qRes:65,material:1,damping:27,inharm:74,
         modSource:1,modType:1,modDepth:78,noiseSide:78,vary:43},
       ramp:[44,9,78,980,12,-7],profile:1,fx:[0,0,0,740,0,44],split:[55,800,33,74,8600],grind:[0,0,920,0,7400,27],
       sag:82,sagUs:5100,sagRoute:2,
       tip:'Frenchcore. A shakes a steel strike above the offbeat tail. Try Stereo FX and raise SAG Link.'},
      {name:'Machinerie',bpm:145,a:[52,285,12,115,91,'Sine',{g:65}],
       b:[42,15,22,319,87,'Saw',{fold:12,f:45,g:24,dry:70}],sub:84,
       c:[705,37,78,284,82,'Spring',{color:'White',f:62,g:38}],stereo:[92,12],
       mods:{formant:72,vstart:15,vend:83,vtime:249,resonance:60},
       tex:{filterType:3,cutoff:1480,envAmt:58,envTime:81,qRes:38,material:4,damping:26,inharm:56,
         modSource:0,modType:2,modDepth:92,noiseSide:93,vary:63},
       fx:[34,64,5,1310,30,31],grind:[42,63,760,41,6600,30],sag:66,sagUs:7600,sagRoute:1,
       tip:'Brostep. The moving B vowel multiplies the springs. Compare Ring with AM and try the full chain in stereo.'}
    ]]
  ];
}
