"""Audit the native KiCad netlist exports against design intent and installed pads."""
from collections import defaultdict
import csv, json, os, re, xml.etree.ElementTree as ET
from pathlib import Path
from parts import root, parts, stock

lib = Path(os.environ.get("KICAD10_FOOTPRINT_DIR",
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"))
manifest = json.loads((root/'checks/expected.json').read_text())
pins = {}
for board in ('Engine', 'Face'):
    doc = ET.parse(root/f'checks/{board}.xml')
    refs = {c.get('ref'): c for c in doc.findall('./components/comp')}
    assert set(refs) == {r for r,m in manifest.items() if m['board']==board}
    intended = defaultdict(set)
    for r,comp in refs.items():
        fp = comp.findtext('footprint')
        spec = parts[manifest[r]['key']]
        assert fp == spec['footprint'] and comp.findtext('value') == spec['value'], r
        group, file = fp.split(':')
        base = root if group=='Tapage' else lib
        mod = (base/(group+'.pretty')/(file+'.kicad_mod')).read_text()
        pads = set(re.findall(r'\(pad\s+"([^"]+)"\s',mod))
        wanted = manifest[r]['pins']
        assert pads==set(wanted), (r,fp,pads.symmetric_difference(wanted))
        for pin,name in wanted.items():
            intended[name or (r,pin)].add((r,pin))
    actual = {}
    for net in doc.findall('./nets/net'):
        ns = {(n.get('ref'),n.get('pin')) for n in net.findall('node')}
        name = net.get('name')
        for p in ns:
            assert p not in pins,p
            pins[p] = None if name.startswith('unconnected-') else name
        actual[frozenset(ns)] = name
    for name,ns in intended.items():
        assert frozenset(ns) in actual,(name,ns,{n:pins.get(n) for n in ns})
        a=actual[frozenset(ns)]
        if isinstance(name,tuple):
            assert a.startswith('unconnected-'),(name,a)
        else:
            assert name==a or a.startswith('Net-('),(name,a)
    assert len(intended)==len(actual)
    print(f'{board}: {len(refs)} references, {len(actual)} nets including NC, {sum(map(len,actual))} pin connections verified')
def pin(r,i):
    return pins[r,str(i)]
def check(r,*names):
    for i,name in enumerate(names,1):
        assert pin(r,i)==name,(r,i,name,pin(r,i))
for engine,face in [('J3','J101'),('J4','J102')]:
    check(face,*(pin(engine,n) for n in range(1,17)))
g,v,l='GND','+5V','+3V3'
check('J1',None,None,*([g]*6),'RAW12','RAW12')
check('D1','VIN','RAW12')
check('D2','VSYS',v)
check('U1','VIN',g,v)
assert pin('A1',36)==l and pin('A1',39)=='VSYS' and pin('A1',40) is None
check('J2',g,'X0',g,'X1',g,'X2',g,'X3',g,'X4',g,'X5',v,g,
      'IO0','IO1','IO2','IO3','IO4','IO5',g,l,'ADC0',g,'ADC1','ADC2')
gp_pads = [1,2,4,5,6,7,9,10,11,12,14,15,16,17,19,20,21,22,24,25,26,27,29,31,32,34]
assert len({pin('A1',i) for i in gp_pads})==26
for i,idx in enumerate([15,16,17,18,19,20,23,25,26]):
    check(f'R{62+i}',pin('A1',gp_pads[i if i<6 else i+17]),pin('J2',idx))
for u,c in [(2,7),(3,8),(101,108),(102,109),(103,110),(104,111)]:
    ref=f'U{u}'
    supply=l if u==101 else v
    check(f'C{c}',supply,g)
    assert pin(ref,16)==supply and pin(ref,8)==g
    if u!=101:
        assert pin(ref,13)=='BLANK_N' and pin(ref,10)==v
labels='A B C D E F RUN RESET BAR PTN'.split()
for i,n in enumerate(labels+[f'X{k}' for k in range(6)]):
    out=pin(f'U{2+i//8}',[15,1,2,3,4,5,6,7][i%8])
    if i>=10:
        check(f'R{40+i}',out,n)
        continue
    a,b=f'R{10+2*i}',f'R{11+2*i}'
    jack=f"J{110+'A B C RUN RESET D E F BAR PTN'.split().index(n)}"
    check(a,out,pin(b,1))
    check(b,pin(a,2),'TIP_'+n)
    assert pin('J4',6+i)==pin(jack,'T')=='TIP_'+n
    assert pin(jack,'S')==g and pin(jack,'TN') is None
    assert parts[manifest[a]['key']]['code']==parts[manifest[b]['key']]['code']=='C4410'
# Display drawing page 6 numbers the tail from top to bottom. J103 faces right.
flex=[pin('J103',13-i) for i in range(1,13)]
assert flex==[g,'LCD_DC','LCD_SCK','LCD_TX',g,'LCD_CS_N','LCD_RST_N',g,pin('R101',2),l,l,g]
assert pin('R101',1)==v
# Walk the 165 and both cascades independently of the generator's symbol names.
bit_pads=[15,1,2,3,4,5,6,7]
for a,b in [('U2','U3'),('U102','U103'),('U103','U104')]:
    assert pin(a,9)==pin(b,14)
for u in ['U2','U3','U102','U103','U104']:
    timing=u in ('U2','U3')
    assert pin(u,11)==('GATE_SCK' if timing else 'UI_SCK')
    assert pin(u,12)==('GATE_LAT' if timing else 'LED_LAT')
assert pin('U2',14)=='GATE_TX' and pin('U102',14)=='UI_TX'
for i,key in enumerate('BEAT BAR PTN RAMP PLAY OUT MINUS PLUS'.split()):
    raw='K_'+key
    assert pin('U101',[11,12,13,14,3,4,5,6][i])==raw
    check(f'R{120+i}',l,raw)
    switch=f'SW{101+i}'
    check(switch,raw,None,None,g,pin(f'R{130+i}',2),g)
    assert pin(f'R{130+i}',1)==pin('U102',bit_pads[i])
for i,name in enumerate(labels):
    out=pin(f'U{103+i//8}',bit_pads[i%8])
    assert out=='L_'+name
    j='A B C RUN RESET D E F BAR PTN'.split().index(name)
    check(f'R{150+j}',out,pin(f'D{101+j}',2))
    assert pin(f'D{101+j}',1)==g
for n in [10,26]:
    fp=(root/'Tapage.pretty'/f'Wurth_6120{n}21621.kicad_mod').read_text()
    assert fp.count('(drill 1.1)')==n
with (root/'BOM.csv').open() as f:
    rows=list(csv.DictReader(f))
    assert {r for row in rows for r in row['Designators'].split()}=={r for r in manifest if not r.startswith('TP')}|{'CAP1','LCD1'}
    for code in stock:
        qty=sum(int(row['Qty']) for row in rows if row['JLCPCB']==code)
        assert 0<qty<=int(stock[code]['canPresaleNumber']), (code,qty)
    print(f"{sum(int(row['Qty']) for row in rows)} parts per set, {len(stock)} JLC codes. Stack, GPIO, power path, drivers, display and expander checks passed.")
