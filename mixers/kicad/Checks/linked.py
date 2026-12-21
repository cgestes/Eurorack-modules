"""Generate and run a two-row, four-send-bank proof (A2.3.1) with TRUE shared UP_REF wire per link, per-receiver 100R matching, loaded 10k wipers, 100R/1M row links, CMRR and crosstalk assertions."""
from pathlib import Path
import subprocess,csv,math
hop_row=1e6/(1e6+100)
hop_up_main=22000/(22000+100)
hop_up_send=47000/(47000+100)
for case in ('pattern','identity','silent','unity'):
 net=['* 12 x 12 stereo link study (A2.3.1) with shared UP_REF bus wire + per-receiver 100R matching.',
 '* Tests 50 mV inter-row ground-offset CMRR AND inter-channel crosstalk across the shared reference wire.',
 '.subckt accumulate up up_ref_bus a b c d e f down params: rs=10k rd=22k',
 'Rfeed up vup 100',
 'Rmatch up_ref_bus vref 100',
 'Rdp vup dp {rd}','Rdg dp 0 {rd}',
 'Rdm vref dm {rd}','Rdf bup dm {rd}',
 'Ediff bup 0 dp dm 1e7',
 'Rup bup n {rs}']
 net += [f'R{i} {src} n {{rs}}' for i,src in enumerate('abcdef')]
 net+=['Rsum mix n {rs}','Esum mix 0 0 n 1e7','Rinv mix n2 10k','Rfb down n2 10k','Epol down 0 0 n2 1e7','.ends accumulate']
 src=[str(i)+s for i in range(1,13) for s in 'LR']
 dst=['main',*'abcdefghijkl']
 def gain(i,j):
  if case=='unity':return 1
  if case=='silent':return 0
  if case=='identity':return int(i==j+1)
  return ((71*(12*(i-1)+j))%144+1)/160
 routes={}
 for i in range(1,13):
  for j in range(12):
   routes[(i,dst[j+1])]=gain(i,j)
 for key in src:net+=[f'V{key} in{key} 0 0']
 # Row 1 ground offset source (0 V during gain/crosstalk checks, 50 mV during CMRR check)
 net+=['Vgnd1 gnd1 0 0']
 # ONE shared UP_REF wire (0.05R ribbon conductor resistance + 100k pulldown) per vertical cable (MAIN + 4 B-SEND columns)!
 net+=['Rw_main gnd1 ref_main 0.05','Rpd_main ref_main 0 100k']
 for col in range(4):
  net+=[f'Rw_s{col} gnd1 ref_s{col} 0.05',f'Rpd_s{col} ref_s{col} 0 100k']
 for row in [1,2]:
  for side in 'LR':
   for col in range(4):
    for j in range(1,7):
     n=(row-1)*6+j
     inp=f'in{n}{side}' if not col else f'row{n}{side}_{col-1}'
     h=f'{n}{side}_{col}'
     net+=[f'Rf{h} {inp} port{h} 100', f'Rp{h} port{h} 0 1meg',f'Erow{h} row{h} 0 port{h} 0 1']
     for bus in dst[1+col*3:4+col*3]:
      g=routes[n,bus]; r=f'{n}{bus}{side}'
      net += [f'Rcw{r} row{h} tap{r} {max(1e-3,1e4*(1-g))}',f'Rccw{r} tap{r} 0 {max(1e-3,1e4*g)}']
   for bus in dst:
    if row==1:
     up='0'; upref='0'
    else:
     net+=[f'Eup_{bus}{side} up_{bus}{side} gnd1 out1{bus}{side} 0 1']
     up=f'up_{bus}{side}'
     upref='ref_main' if bus=='main' else f'ref_s{(dst.index(bus)-1)//3}'
    local=' '.join((f'in{j}{side}' if bus=='main' else f'tap{j}{bus}{side}')for j in range(row*6-5,row*6+1))
    rs='10k' if bus=='main' else '47k'
    rd='22k' if bus=='main' else '47k'
    net+=[f'X{row}{bus}{side} {up} {upref} {local} out{row}{bus}{side} accumulate rs={rs} rd={rd}']
 out=[(r,b,s)for r in [1,2] for b in dst for s in 'LR']
 net+=['.control','set numdgt=9','echo source '+' '.join(f'out{r}{b}{s}'for r,b,s in out)+f' > grid-{case}.txt']
 def read(tag):
  return ['op',f'echo {tag} '+' '.join(f'$&v(out{r}{b}{s})'for r,b,s in out)+f' >> grid-{case}.txt','destroy all']
 for k in src:net+=[f'alter V{k}=1',*read(k),f'alter V{k}=0']
 net+=[f'alter V{k}=0.5' for k in src]
 net+=[*read('peak')]
 # Ground-loop CMRR check: zero audio, 50 mV offset between Row 1 and Row 2 ground
 net+=[f'alter V{k}=0' for k in src]
 net+=['alter Vgnd1=0.05',*read('gnd_offset'),'quit','.endc','.end']
 Path(f'grid-{case}.cir').write_text('\n'.join(net)+'\n')
 subprocess.run(['ngspice','-b',f'grid-{case}.cir'],check=True,capture_output=True)
 rows=[l.split() for l in Path(f'grid-{case}.txt').read_text().splitlines()]
 assert len(rows)==27
 errs=[]; max_xtalk=0.0
 for key,*data in rows[1:-1]:
  assert len(data)==len(out)
  for (r,b,s),got in zip(out,data):
   want=0
   for i in range(1,6*r+1):
    if key==str(i)+s or key=='peak':
     row_hops=0 if b=='main' else 1+(dst.index(b)-1)//3
     up_hop=(r-1-(i-1)//6)
     up_gain=(hop_up_main if b=='main' else hop_up_send)**up_hop
     g=1 if b=='main' else routes[i,b]
     loaded=g*47000/(47000+10000*g*(1-g))
     want+=(hop_row**row_hops)*up_gain*(0.5 if key=='peak' else 1)*loaded
   gval=float(got)
   assert math.isfinite(gval)
   if key!='peak' and want==0:
    max_xtalk=max(max_xtalk,abs(gval))
   errs.append(abs(want-gval))
 gnd_leak=max(abs(float(v)) for v in rows[-1][1:])
 # Assert >105 dB crosstalk rejection across shared UP_REF wire AND >90 dB ground-offset CMRR!
 xtalk_db=20*math.log10(max(max_xtalk,1e-12))
 cmrr_db=20*math.log10(0.05/max(gnd_leak,1e-12))
 assert xtalk_db<-105,(case,xtalk_db,max_xtalk)
 assert cmrr_db>90,(case,cmrr_db,gnd_leak)
 assert len(errs)==1300 and max(errs)<1e-4,(case,max(errs))
 if case=='pattern':
  assert len(set(routes.values()))==144
  with open('stereo-gains.csv','w') as stream:
   w=csv.writer(stream)
   w.writerow(['input']+[d.upper() for d in dst[1:]])
   for i in range(1,13):w.writerow([i]+[routes[(i,b)] for b in dst[1:]])
 print(f'{case} 24 individual + 1 coherent, 52 taps each. Max residual {max(errs):.3e} V | xtalk {xtalk_db:.1f} dB | 50 mV gnd CMRR {cmrr_db:.1f} dB')
 print('coherent MAIN L/R',rows[-2][27:29])
 with open(f'grid-{case}.csv','w') as stream:csv.writer(stream).writerows(rows)
