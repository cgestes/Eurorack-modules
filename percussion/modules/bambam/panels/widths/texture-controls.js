const textureGroups=[
  ['Filter','Noise filter',names.indexOf('Filter'),['filterType','cutoff','qRes','envAmt','envTime']],
  ['Material','Modal resonator',names.indexOf('Material'),['material','damping','inharm']],
  ['Modulation','Cross-modulation',names.indexOf('Modulation'),['modSource','modType','modDepth','modRatio']],
  ['Noise','Stereo noise',4,['noiseSide']],
  ['Variation','Hit variation',5,['vary']]
];
define('2material','Material',0,7,'','Classic uses the Voice source. Each other material replaces it with eight struck, damped modes per head. Turn Noise below 100% to hear them.',false,materials.map(row=>row[0]));
define('2damping','Damping',0,100,'%','Shorten the upper modes first. C Decay still sets the overall length.');
define('2inharm','Inharm',0,100,'%','From harmonic partials through the material’s own ratios at 50% to exaggerated spacing at 100%.');
define('2vary','Vary',0,100,'%','New C tuning, strike level, noise colour, mode spacing and decay on each hit. Zero restores the exact factory strike.');
define('2filterType','Filter',0,4,'','Apply a resonant filter to the noise before the exciter and Drive. Select a noise mix above zero.',false,['Off','LP','BP','HP','Notch']);
define('2cutoff','Cutoff',100,16000,' Hz','Resting filter frequency. Noise colour and Ring still act upstream.',true);
define('2qRes','Res',0,100,'%','Resonance at the filter cutoff. Notch narrows as resonance rises.');
define('2envAmt','Env',-100,100,'%','Start up to five octaves above or below Cutoff. The sweep starts at C Delay.');
define('2envTime','Env time',3,700,' ms','Exponential time constant for the filter sweep. Set a nonzero Env amount.',true);
define('2modSource','Mod src',0,3,'','B or A uses the actual voice after local shaping, B before Clean Sub. The sine options follow that voice’s pitch and amplitude at the selected Ratio.',false,['B audio','A audio','B sine','A sine']);
define('2modType','Mod',0,3,'','AM moves C gain. Ring multiplies C by the source. FM moves the pitched component up to two octaves. Full Ring needs overlapping voices.',false,['Off','AM','Ring','FM']);
define('2modDepth','Depth',0,100,'%','Apply the modulator before C Drive and both effect sends. Zero leaves the strike untouched.');
define('2modRatio','Ratio',0,7,'','Pitch ratio for B sine and A sine. The two audio taps always follow their own pitch.',false,textureRatios.map(r=>r+'×'));
define('2noiseSide','Air side',0,100,'%','Mix an independent noise difference into C. At full the two noise channels are uncorrelated before Drive. Use Width, and Stereo FX for wet sends.');
