"""Compare boards with a KiCad XML netlist. Usage: parity.py netlist.xml board1.json board2.json ..."""
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict


def load_net(path):
    root = ET.parse(path).getroot()
    comps = {}
    for c in root.find('components'):
        ref = c.get('ref')
        comps[ref] = {'value': c.findtext('value'), 'footprint': c.findtext('footprint'),
                      'fields': {f.get('name'): (f.text or '') for f in c.findall('fields/field')},
                      'props': {p.get('name'): p.get('value') for p in c.findall('property')},
                      'sheet': c.find('sheetpath').get('names') if c.find('sheetpath') is not None else ''}
    nets = {}
    pin_net = {}
    for n in root.find('nets'):
        name = n.get('name')
        nodes = [(x.get('ref'), x.get('pin')) for x in n.findall('node')]
        nets[name] = nodes
        for r, p in nodes:
            pin_net[(r, p)] = name
    return comps, nets, pin_net


def main():
    comps, nets, pin_net = load_net(sys.argv[1])
    boards = [json.load(open(p)) for p in sys.argv[2:]]
    print('schematic: %d parts, %d nets, %d pins' % (len(comps), len(nets), len(pin_net)))
    seen = {}
    bpin = {}
    for b in boards:
        for f in b['footprints']:
            ref = f['ref']
            if ref in seen:
                print('  DUPLICATE ref on boards:', ref)
            seen[ref] = (b['file'].split('/')[-1], f)
            for p in f['pads']:
                if p['num'] == '':
                    continue
                bpin.setdefault((ref, p['num']), set()).add(p['net'])
    missing = sorted(set(comps) - set(seen))
    extra = sorted(set(seen) - set(comps))
    print('missing on boards:', missing)
    print('extra on boards (%d):' % len(extra), [(r, seen[r][1]['value'], seen[r][1]['fpid'], seen[r][0]) for r in extra])
    vdiff = fdiff = 0
    for r in sorted(set(comps) & set(seen)):
        f = seen[r][1]
        if f['value'] != comps[r]['value']:
            vdiff += 1
            print('  VALUE', r, comps[r]['value'], '!=', f['value'])
        if f['fpid'] != comps[r]['footprint']:
            fdiff += 1
            print('  FOOTPRINT', r, comps[r]['footprint'], '!=', f['fpid'])
    print('value diffs', vdiff, 'footprint diffs', fdiff)
    # net compare: build mapping board net name -> schematic net name via pins
    ndiff = 0
    mp = defaultdict(set)
    for (r, p), n in pin_net.items():
        if (r, p) not in bpin:
            if r in seen:
                print('  PIN missing on board', r, p, n)
                ndiff += 1
            continue
        bn = bpin[(r, p)]
        if len(bn) > 1:
            print('  PIN with several nets', r, p, bn)
        for x in bn:
            mp[n].add(x)
    for (r, p), bn in bpin.items():
        if r in comps and (r, p) not in pin_net:
            if any(bn - {''}):
                print('  board pad not in schematic but has net', r, p, bn)
                ndiff += 1
    rev = defaultdict(set)
    for n, bs in mp.items():
        for x in bs:
            rev[x].add(n)
    for n, bs in sorted(mp.items()):
        if len(bs) > 1:
            print('  SCH net', n, 'maps to several board nets', bs)
            ndiff += 1
    for x, ns in sorted(rev.items()):
        if len(ns) > 1:
            print('  BOARD net', repr(x), 'joins schematic nets', sorted(ns)[:6], '...' if len(ns) > 6 else '')
            ndiff += 1
    names = sum(1 for n, bs in mp.items() if bs != {n})
    print('net issues', ndiff, '; nets whose board name differs from schematic name', names)
    if names:
        ex = [(n, sorted(bs)) for n, bs in sorted(mp.items()) if bs != {n}][:15]
        print('   examples', ex)


if __name__ == '__main__':
    main()
