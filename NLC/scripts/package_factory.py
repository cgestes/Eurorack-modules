"""Pack one JLCPCB order archive per module from the checked fabrication files.

Each output/jlcpcb/<module>-JLCPCB-A0.zip holds the electronics Gerber ZIP, its
matching BOM and CPL, and the separate front-panel Gerber ZIP.
"""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import io,json
from check_collection import main as check_collection,order_archive,gerber_zip

ROOT=Path(__file__).resolve().parents[1]
INSTRUCTIONS='''# Ordering the A0 modules from JLCPCB

There is one archive per module. Extract it first, then:

1. Upload `<module>-electronics-A0-PROTOTYPE.zip` as the PCB Gerber ZIP.
   Two layers, 1.6 mm FR-4, Bottom SMT assembly.
2. Upload `<module>-BOM.csv` and `<module>-CPL.csv` for assembly. Review the
   exact part matches, stock and attrition.
3. Check IC pin 1 and diode cathodes in the final JLC engineering placement
   preview against the module's `output/pdf/assembly-B.pdf` and
   `output/pcba/placement-audit.json`. Vendor DFM and placement approval have
   not been performed.
4. Order `<module>-panel-A0-PROTOTYPE.zip` separately as a bare two-layer,
   1.6 mm panel: opaque black mask, white legend, ENIG; no front order marking.
5. Hand-fit the parts in the module's `output/pcba/manual-assembly.csv` and
   `hardware.csv` after reflow. Keep NSL-32 vactrols out of reflow and board
   cleaning. Leave DNPs empty.

All ten modules have zero JLCPCB sourcing holds. On Beat Freqs, U3
(TI CD40193BNSR, SO-16-208mil, Mouser 595-CD40193BNSR) is excluded from
factory BOM/CPL with no stencil paste for manual soldering after reflow.
Catalogue observations are dated 2026-12-22/23, not reservations. Check actual
order quantities/spares and JLCPCB Basic/Extended feeder selections.

The 2026-12-23 revision uses C4410 (1k, 1206, 0.25 W) at all 77 applicable
output resistors. See [the revision and checks](../../OUTPUT-RESISTORS-1206.md).

All ten are unbuilt engineering prototypes. CAD checks passed; physical fit,
power-up, current, timing/audio, thermals and repeatability remain unqualified.
'''

def pack(members):
    """ZIP bytes with fixed dates, so unchanged files give an unchanged archive."""
    out=io.BytesIO()
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        for name,data in members:
            info=ZipInfo(name);info.compress_type=ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,data)
    return out.getvalue()

def main():
    check_collection(archives=False)
    slugs=[m['id'] for m in json.loads((ROOT/'collection.json').read_text())['modules']]
    out=order_archive(slugs[0]).parent;out.mkdir(parents=True,exist_ok=True)
    for slug in slugs:
        output=ROOT/slug/'output';record=json.loads((ROOT/slug/'validation/fabrication-files.json').read_text())
        gerbers={k:(gerber_zip(slug,k),pack((n,(output/'fabrication'/k/n).read_bytes()) for n in sorted(record[k]['files']))) for k in ('electronics','panel')}
        tables=[(n,(output/'pcba'/n).read_bytes()) for n in (f'{slug}-BOM.csv',f'{slug}-CPL.csv')]
        order_archive(slug).write_bytes(pack([gerbers['electronics'],*tables,gerbers['panel']]))
    links='\n## Module order packages\n\nExtract each package; upload only its inner electronics or panel Gerber ZIP.\n\n'
    links+='\n'.join(f'- [{slug}]({order_archive(slug).name})' for slug in slugs)+'\n'
    (out/'README.md').write_text(INSTRUCTIONS+links)
    check_collection()
    print(out,len(slugs),'order archives; extract each one before uploading')

if __name__=='__main__':main()
