const textureGroups=[
  ['Filter','Voice filter',names.indexOf('Filter'),['filterType','cutoff','qRes','envAmt','envTime']],
  ['Comb','Comb resonator',names.indexOf('Sculpt'),['comb','combDamp']],
  ['Impact','Bend & burst',names.indexOf('Sculpt'),['bend','burst']],
  ['Crush','Sample crush',2,['crush']],
  ['Stereo','Stereo noise',4,['noiseSide']],
  ['Vary','Hit variation',5,['vary']]
];
define('2comb','Comb',-100,100,'%','Tuned feedback resonator pitched at Ring. Positive gives steel and strings; negative gives hollow odd-harmonic pipes. Works on noise and metal.');
define('2combDamp','Damp',0,100,'%','Low-pass damping inside the comb loop. Low values ring brightly; high values warm into woody knocks.');
define('2bend','Bend',-36,36,' st','Exponential pitch sweep into Ring at the strike. Negative sweeps up; positive snaps down for snares, toms and zaps.');
define('2burst','Burst',0,100,'%','Rapid multi-hit attack before the tail: flams at low settings, 808/909 claps mid-range and metallic ratchets at the top.');
define('2crush','Crush',0,100,'%','Sample-rate decimation before C Drive, with bit-step grit above 50%. Preserves stereo noise width.');
define('2vary','Vary',0,100,'%','New C tuning, strike level, noise colour, burst timing and decay on each hit. Zero restores the exact factory strike.');
define('2filterType','Filter',0,4,'','Apply a resonant filter to the full C voice (metal, noise and comb) before Drive.',false,['Off','LP','BP','HP','Notch']);
define('2cutoff','Cutoff',100,16000,' Hz','Resting filter frequency. Ring, Noise color and Comb act upstream.',true);
define('2qRes','Res',0,100,'%','Resonance at the filter cutoff. Notch narrows as resonance rises.');
define('2envAmt','Env',-100,100,'%','Start up to five octaves above or below Cutoff. The sweep starts at C Delay.');
define('2envTime','Env time',3,700,' ms','Exponential time constant for the filter sweep. Set a nonzero Env amount.',true);
define('2noiseSide','Air side',0,100,'%','Mix an independent noise difference into C. At full the two noise channels are uncorrelated before Drive. Also widens Comb and Burst. Use Width, and Stereo FX for wet sends.');
