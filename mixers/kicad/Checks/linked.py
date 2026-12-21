"""Generate and run a two-row, four-send-bank proof using loaded 10k wipers, ideal row buffers, 100 ohm cable feeds and 1 megohm receivers."""
from pathlib import Path
import subprocess,csv,math
hop=1e6/(1e6+100)
for case in ('pattern','identity','silent','unity'):
 net=['* 12 x 12 stereo link study plus main. DC is used only to trace ideal small-signal gains.',
 '* Each bus adds its local terms at unity and carries incoming UP at unity after the link divider.',
 '* Unity input/output buffers, one inverting summer, then one inverter.',
 '.subckt accumulate up a b c d e f down params: rs=10k',
 'Rfeed up vup 100','Rrecv vup 0 1meg','Ebuf bup 0 vup 0 1',
 'Rup bup n {rs}']
 net += [f'R{i} {src} n {{rs}}' for i,src in enumerate('abcdef')]
 net+=['Rsum mix n {rs}','Esum mix 0 0 n 1e7','Rinv mix n2 10k','Rfb down n2 10k','Epol down 0 0 n2 1e7','.ends accumulate']
 src=[str(i)+s for i in range(1,13) for s in 'LR']
 dst=['main',*'abcdefghijkl']
 def gain(i,j):
  if case=='unity':return 1
  if case=='silent':return 0
  if case=='identity':return int(i==j+1)
  # 144 distinct, nonzero knob values with no row or column repeated.
  return ((71*(12*(i-1)+j))%144+1)/160
 routes={}
 for i in range(1,13):
  for j in range(12):
   routes[(i,dst[j+1])]=gain(i,j)
 for key in src:net+=[f'V{key} in{key} 0 0']
 for row in [1,2]:
  for side in 'LR':
   for col in range(4):
    for j in range(1,7):
     n=(row-1)*6+j
     inp=f'in{n}{side}' if not col else f'row{n}{side}_{col-1}'
     h=f'{n}{side}_{col}'
     net+=[f'Rf{h} {inp} port{h} 100', f'Rp{h} port{h} 0 1meg',f'Erow{h} row{h} 0 port{h} 0 1']
     for bus in dst[1+col*3:4+col*3]:
      # Electrical fraction, not mechanical angle. A milliohm approximates an end stop.
      g=routes[n,bus]; r=f'{n}{bus}{side}'
      net += [f'Rcw{r} row{h} tap{r} {max(1e-3,1e4*(1-g))}',f'Rccw{r} tap{r} 0 {max(1e-3,1e4*g)}']
   for bus in dst:
    up='0' if row==1 else f'out1{bus}{side}'
    local=' '.join((f'in{j}{side}' if bus=='main' else f'tap{j}{bus}{side}')for j in range(row*6-5,row*6+1))
    rs='10k' if bus=='main' else '47k'
    net+=[f'X{row}{bus}{side} {up} {local} out{row}{bus}{side} accumulate rs={rs}']
 out=[(r,b,s)for r in [1,2] for b in dst for s in 'LR']
 net+=['.control','set numdgt=9','echo source '+' '.join(f'out{r}{b}{s}'for r,b,s in out)+f' > grid-{case}.txt']
 def read(tag):
  return ['op',f'echo {tag} '+' '.join(f'$&v(out{r}{b}{s})'for r,b,s in out)+f' >> grid-{case}.txt','destroy all']
 for k in src:net+=[f'alter V{k}=1',*read(k),f'alter V{k}=0']
 net+=[f'alter V{k}=0.5' for k in src]
 net+=[*read('peak'),'quit','.endc','.end']
 Path(f'grid-{case}.cir').write_text('\n'.join(net)+'\n')
 subprocess.run(['ngspice','-b',f'grid-{case}.cir'],check=True,capture_output=True)
 rows=[l.split() for l in Path(f'grid-{case}.txt').read_text().splitlines()]
 assert len(rows)==26
 errs=[]
 for key,*data in rows[1:]:
  assert len(data)==len(out)
  for (r,b,s),got in zip(out,data):
   want=0
   for i in range(1,6*r+1):
    if key==str(i)+s or key=='peak':
     cable_count=(r-1-(i-1)//6)+(0 if b=='main' else 1+(dst.index(b)-1)//3)
     g=1 if b=='main' else routes[i,b]
     loaded=g*47000/(47000+10000*g*(1-g))
     want+=hop**cable_count*(0.5 if key=='peak' else 1)*loaded
   assert math.isfinite(float(got))
   errs.append(abs(want-float(got)))
 assert len(errs)==1300 and max(errs)<1e-4
 if case=='unity':
  assert abs(float(rows[-1][27])-3.0*(1+hop))<.0001
 if case=='pattern':
  assert len(set(routes.values()))==144
  with open('stereo-gains.csv','w') as stream:
   w=csv.writer(stream)
   w.writerow(['input']+[d.upper() for d in dst[1:]])
   for i in range(1,13):w.writerow([i]+[routes[(i,b)] for b in dst[1:]])
 print(case,'24 individual sources and 1 coherent test, 52 taps each. Max residual',max(errs),'V')
 print('coherent MAIN L/R',rows[-1][27:29])
 with open(f'grid-{case}.csv','w') as stream:csv.writer(stream).writerows(rows)
