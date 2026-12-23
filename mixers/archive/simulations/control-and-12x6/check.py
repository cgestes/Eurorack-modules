"""Verify both one-channel ngspice sweeps against independent ideal closed-form equations."""
import csv,math
from pathlib import Path
def clamp(x): return min(5,max(0,x))
def T(x):return (x+7.5*clamp(5*x-20))/8.5
for name,count in [('control',240),('taper',420)]:
 lines=[tuple(map(float,l.split())) for l in Path(name+'.txt').read_text().splitlines()[1:]]
 assert len(set(i[:5] for i in lines))==len(lines)==count
 errors=[]
 f=T if name=='taper' else lambda x:x
 for k,b,v,m,fit,cl,cr,dl,dr in lines:
  for side,got in [(1,dl),(-1,dr)]:
   if m: pred=-5*19.6/29.7/.033
   elif not fit:pred=0
   else:
    demand=clamp(f(clamp(5-v))+f(clamp(side*(2*k+b-5))))
    pred=-demand*(100/100.1)*19.6/(29.7+0.1*100/100.1)/.033
   assert math.isfinite(got)
   errors.append((abs(pred-got),k,b,v,m,fit,pred,got))
 print(name,len(lines),'cases, peak dB error',max(errors))
 assert max(errors)[0]<.02
 with open(name+'-results.csv','w') as stream:
  w=csv.writer(stream);w.writerow(['BAL_wiper_V','BAL_CV_V','VCA_CV_V','mute','fitted','VC_L_V','VC_R_V','nominal_L_dB','nominal_R_dB']);w.writerows(lines)
