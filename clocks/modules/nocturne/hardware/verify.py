"""Audit the native KiCad netlist exports against design intent and installed pads."""
from collections import defaultdict
import csv, json, os, re, xml.etree.ElementTree as ET
from pathlib import Path
from parts import root, parts, stock

lib = Path(os.environ.get("KICAD10_FOOTPRINT_DIR",
    "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"))
manifest = json.loads((root/'checks/expected.json').read_text())
pins = {}
for board in ('Nocturne',):
    doc = ET.parse(root/f'checks/{board}.xml')
    refs = {c.get('ref'): c for c in doc.findall('./components/comp')}
    assert set(refs) == {r for r,m in manifest.items() if m['board']==board}
    intended = defaultdict(set)
    for r,comp in refs.items():
        fp = comp.findtext('footprint')
        spec = parts[manifest[r]['key']]
        assert fp == spec['footprint'] and comp.findtext('value') == spec['value'], r
        group, file = fp.split(':')
        base = root if group=='Nocturne' else lib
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

# Compare against the actual master netlist, independently of the CSV generator.
g,h,l='GND','V5','V3'
master=[g,'X0',g,'X1',g,'X2',g,'X3',g,'X4',g,'X5','+5V',g,
        'IO0','IO1','IO2','IO3','IO4','IO5',g,'+3V3','ADC0',g,'ADC1','ADC2']
tapage=root.parent.parent/'tapage/hardware'
assert (root/'EXP-26.csv').read_bytes()==(tapage/'EXP-26.csv').read_bytes()
j2={int(n.get('pin')):net.get('name') for net in ET.parse(tapage/'checks/Engine.xml').findall('./nets/net')
    for n in net.findall('node') if n.get('ref')=='J2'}
assert j2==dict(enumerate(master,1))
check('J1',*(v if i not in (5,14) else None for i,v in enumerate(master,1)))  # deliberately omitted returns
check('D1',h,'+5V')
check('D2',l,'+3V3')
for i,v in enumerate((h,l,l,h,h,l),1):
    check('C'+str(i),v,g)
    if i<=2:check('R'+str(i),v,g)
for i,v in enumerate((g,h,l,'IO0','ADC0','X0'),1):
    check('TP'+str(i),v)
for r,x,y,v in [('U1','N','P',l),('U2','X','INV',h),('U3','INV','DRV',h)]:
    check(r,x+'0',y+'0',x+'1',y+'1',x+'2',y+'2',g,y+'3',x+'3',y+'4',x+'4',y+'5',x+'5',v)
for i in range(6):
    check(f'Q{i+1}',f'B{i}',g,f'N{i}')
    check(f'D{i+3}',g,l,f'B{i}')
    check(f'R{i+10}',f'IN{i}',f'B{i}')
    check(f'R{i+16}',f'B{i}',g)
    check(f'R{i+22}',l,f'N{i}')
    check(f'R{i+28}',f'P{i}',f'IO{i}')
    check(f'R{i+50}',f'X{i}',g)
    check(f'R{i+56}',h,pin(f'D{i+21}',2))
    check(f'D{i+21}',f'INV{i}',pin(f'R{i+56}',2))
    mid=pin(f'R{62+i*2}',2)
    check(f'R{62+i*2}',f'DRV{i}',mid)
    check(f'R{63+i*2}',mid,f'OUT{i}')
    for j in (62+i*2,63+i*2): assert manifest[f'R{j}']['key']=='tip'
check('U4','F0','F0','S0',l,'S1','F1','F1','F2','F2','S2',g,g,pin('U4',14),pin('U4',13))
for i in range(3):
    check(f'R{i+40}',f'CV{i}',f'S{i}')
    check(f'R{i+43}',f'S{i}',g)
    check(f'R{i+46}',f'F{i}',f'ADC{i}')
    check(f'D{i+9}',g,l,f'S{i}')
    check(f'C{i+7}',f'S{i}',g)
for start,count,prefix in [(2,6,'IN'),(8,3,'CV'),(11,6,'OUT')]:
    for k in range(count):
        ref=f'J{start+k}'
        assert [pin(ref,n) for n in ('T','TN','S')]==[prefix+str(k),None,g]
fitted=set()
for line in csv.DictReader(open(root/'BOM.csv')):
    refs=line['Designators'].split()
    assert len(refs)==int(line['Qty'])
    for r in refs:
        assert r not in fitted
        fitted.add(r)
        part=parts[manifest[r]['key']]
        for col,key in [('JLCPCB','code'),('Value','value'),('MPN','mpn'),('Footprint','footprint')]:
            assert line[col]==part[key],(r,line[col])
assert fitted=={r for r in manifest if not r.startswith('TP')}
print(f'J2 to J1, 15 jacks, 6 lamps, both rail paths and {len(fitted)} fitted parts passed.')
qty = defaultdict(int)
for line in csv.DictReader(open(root/'BOM.csv')):
    if line['JLCPCB']:
        qty[line['JLCPCB']]+=int(line['Qty'])
assert set(qty)==set(stock)
for code,n in qty.items():
    assert 0<n<=stock[code]['canPresaleNumber'],code
print(f'{sum(qty.values())} SMD positions, {len(qty)} order codes covered by the saved JLCPCB snapshot.')
