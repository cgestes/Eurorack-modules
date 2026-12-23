"""Generate and run a two-row, two-send-bank proof using ideal control and link drivers."""
from pathlib import Path
import subprocess,csv,math
net=['* 12 x 6 stereo link study plus main. DC is used only to trace ideal small-signal gains.',
'* Each bus adds its local terms at 1/8 and carries incoming UP at unity.',
'* Unity input/output buffers, one inverting summer, then one inverter.',
'.subckt accumulate up a b c d e f down',
'Ebuf bup 0 up 0 1',
'Rup bup n 10k']
net += [f'R{i} {src} n 80k' for i,src in enumerate('abcdef')]
net+=['Rsum mix n 10k','Esum mix 0 0 n 1e7','Rinv mix n2 10k','Rfb down n2 10k','Epol down 0 0 n2 1e7','.ends accumulate']
src=[str(i)+s for i in range(1,13) for s in 'LR']
dst=['main',*'abcdef']
routes={}
for i in range(1,13):
 for j in range(6):
  routes[(i,dst[j+1])]=((i*5+j*3+(i//7)*j)%11)/10
for key in src:net+=[f'V{key} in{key} 0 0']
for row in [1,2]:
 for side in 'LR':
  for col in range(2):
   for j in range(1,7):
    n=(row-1)*6+j
    inp=f'in{n}{side}' if not col else f'row{n}{side}_0'
    net+=[f'Erow{n}{side}_{col} row{n}{side}_{col} 0 {inp} 0 1']
    for bus in dst[1+col*3:4+col*3]:
     net+=[f'Etap{n}{bus}{side} tap{n}{bus}{side} 0 row{n}{side}_{col} 0 {routes[(n,bus)]:.1f}']
  for bus in dst:
   up='0' if row==1 else f'out1{bus}{side}'
   local=' '.join((f'in{j}{side}' if bus=='main' else f'tap{j}{bus}{side}')for j in range(row*6-5,row*6+1))
   net+=[f'X{row}{bus}{side} {up} {local} out{row}{bus}{side} accumulate']
out=[(r,b,s)for r in [1,2] for b in dst for s in 'LR']
net+=['.control','set numdgt=9','echo source '+' '.join(f'out{r}{b}{s}'for r,b,s in out)+' > grid.txt']
def read(tag):
 return ['op',f'echo {tag} '+' '.join(f'$&v(out{r}{b}{s})'for r,b,s in out)+' >> grid.txt','destroy all']
for k in src:net+=[f'alter V{k}=1',*read(k),f'alter V{k}=0']
net+=[f'alter V{k}=5' for k in src]
net+=[*read('peak'),'quit','.endc','.end']
Path('grid.cir').write_text('\n'.join(net)+'\n')
subprocess.run(['ngspice','-b','grid.cir'],check=True,capture_output=True)
rows=[l.split() for l in Path('grid.txt').read_text().splitlines()]
assert len(rows)==26
errs=[]
for key,*data in rows[1:]:
 assert len(data)==len(out)
 for (r,b,s),got in zip(out,data):
  want=0
  for i in range(1,6*r+1):
   if key==str(i)+s or key=='peak':
    want+=(5 if key=='peak' else 1)*(1 if b=='main' else routes[(i,b)])/8
  assert math.isfinite(float(got))
  errs.append(abs(want-float(got)))
assert max(errs)<1e-4
print('24 individual sources and 1 coherent test, 28 taps each. Max residual',max(errs),'V')
print('coherent MAIN L/R',rows[-1][15:17])
with open('grid-results.csv','w') as stream:csv.writer(stream).writerows(rows)
