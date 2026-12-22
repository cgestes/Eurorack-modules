"""Read a KiCad XML netlist: parts {ref: (value, footprint)} and nets {name: [(ref, pin)]}."""
import xml.etree.ElementTree as ET


def load(path):
    root = ET.parse(path)
    parts = {c.get('ref'): (c.findtext('value'), c.findtext('footprint')) for c in root.findall('.//components/comp')}
    nets = {n.get('name'): [(e.get('ref'), e.get('pin')) for e in n.findall('node')] for n in root.findall('.//nets/net')}
    return parts, nets


def datasheets(path):
    return {c.get('ref'): c.findtext('datasheet') or '' for c in ET.parse(path).findall('.//components/comp')}
