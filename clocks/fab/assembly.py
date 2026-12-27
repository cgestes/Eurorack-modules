"""One-sided JLC BOM and CPL with explicit pad-1 evidence. All positions are in mm."""
import csv,json,math
from collections import defaultdict
from plot import clocks,here

def read(f):
    with f.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))

def write(f,head,rows):
    with f.open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(head)
        w.writerows(rows)

def placement(ref,code,a,template):
    xy=complex(*a['xy'])
    pin=next(complex(x,y) for n,x,y in a['pads'] if n=='1')
    if not template:
        assert len(a['pads'])==2
        if code=='C2986063':
            assert ref.startswith('D') and a['footprint']=='LED_0603_1608Metric'
            # No supplier land model available for this LED. Keep KiCad's
            # orientation and record its actual cathode in the review sheet.
            assert abs((pin-xy)+.7875*(1j**int(a['angle']/90)))<.001
            return xy,a['angle'],None
        assert ref.startswith(('R','C')) and a['footprint'].startswith(('R_','C_'))
        return xy,a['angle']%180,None
    pads={n:complex(x,y) for n,x,y in a['pads'] if n!='MP'}
    lands={n:complex(x,y) for n,(x,y) in template['pads'].items()}
    if ref=='J103':
        # The two hold-downs have identical names in KiCad.
        mp=sorted([complex(x,y) for n,x,y in a['pads'] if n=='MP'],key=lambda z:z.imag)
        assert len(mp)==2 and a['angle']==90
        pads['14'],pads['13']=mp
    assert pads.keys()==lands.keys()
    trials=[]
    for i,turn in enumerate([1,1j,-1,-1j]):
        offsets=[pads[k]-turn*v for k,v in lands.items()]
        centre=sum(offsets)/len(offsets)
        worst=max(abs(q-centre) for q in offsets)
        trials.append((worst,i*90,centre))
    worst,angle,centre=min(trials)
    assert worst<.25 and abs(centre-xy)<.26,(ref,code,worst,centre,xy)
    return centre,angle,round(worst,5)

def make(name,folder,data,out):
    mod=name.split('-')[0]
    rows=read(clocks/'modules'/mod.lower()/'hardware/BOM.csv')
    templates=json.loads((here/'lands.json').read_text())
    stock={row['JLCPCB']:row for row in read(here/'stock-2026-12-26.csv')}
    native={r['Ref']:r for r in read(folder/'positions.csv')}
    parts=data['parts']
    groups=defaultdict(list)
    cpl,orient,manual=[],[],[]
    for row in rows:
        code=row['JLCPCB']
        refs=row['Designators'].split()
        assert len(refs)==int(row['Qty'])
        if not code:
            assert row['Assembly'] in ('Hand','Wave') and not parts.keys()&set(refs)
            manual.append(row)
            continue
        assert row['Assembly']=='JLC' and stock[code]['MPN']==row['MPN']
        assert int(stock[code]['Can presell'])>=int(stock[code]['One pair'])
        package=row['Footprint'].split(':')[1]
        groups[row['Value'],package,code].extend(refs)
        for ref in refs:
            a=parts[ref]
            b=native[ref]
            assert a['value']==row['Value'] and a['footprint']==b['Package']==package
            assert b['Side']=='top' and float(b['Rot'])%360==a['angle']
            assert math.dist(a['xy'],[float(b['PosX']),float(b['PosY'])])<.00001
            c,angle,err=placement(ref,code,a,templates.get(code))
            cpl.append([ref,f'{c.real:.6f}',f'{c.imag:.6f}','Top',int(angle)])
            if not ref.startswith(('R','C')):
                px,py=next((x,y) for n,x,y in a['pads'] if n=='1')
                orient.append([ref,code,px,py,a['angle'],angle,err if err is not None else 'Inspect LED cathode'])
    bom=out/(name+'-BOM.csv')
    pos=out/(name+'-CPL.csv')
    write(bom,['Comment','Designator','Footprint','JLCPCB Part #'],
          ([val,','.join(refs),foot,code] for (val,foot,code),refs in sorted(groups.items())))
    write(pos,['Designator','Mid X','Mid Y','Layer','Rotation'],sorted(cpl))
    write(out/(name+'-Review.csv'),['Reference','JLCPCB','Pad 1 X mm','Pad 1 Y mm','KiCad degrees',
           'CPL degrees','Max land centre error mm'],sorted(orient))
    write(out/(name+'-Manual.csv'),list(rows[0]),[list(r.values()) for r in manual])
    brefs=sorted(r for row in read(bom) for r in row['Designator'].split(','))
    assert brefs==sorted(row['Designator'] for row in read(pos))==sorted(parts)
    assert len({k[2] for k in groups})==len(groups)
    return dict(placements=len(cpl),jlc_codes=len(groups),manual_items=sum(int(row['Qty']) for row in manual))
