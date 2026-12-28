"""Generate and validate the cost options for the S7.5 68R + Controls + J1 panel."""

import argparse
import csv
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from collections import Counter
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

from assembly import DETECTORS, HERE, LABELS, LANDS, NAMES, ROOT, write
from build import OUT, fab, geometry
from fees import SNAPSHOT, snapshot
from tlv7034 import check_job, check_outputs

JOB = OUT.parent / "sets/rastouille-with-j-set"
ZIP = "UPLOAD-rastouille-with-j-set.zip"
# Start with the already-matched TLV7034 quote. No comparator saving a second time.
SWAPS = {
    "U2": ("C9409", "LM4040A30IDBZR", "C143326", "LM4040AIM3-3.0+T", 270),
    "U9": ("C2670630", "ADS8688AIDBTR", "C527390", "ADS8688IDBTR", 270),
    "U11": ("C2057327", "OPA4197IPWR", "C5214822", "OPA4191IPWR", 90),
}
# Optional extra local work. No 0603, QFN, TSSOP, JST or joystick positions.
LOCAL = {
    "C2",
    "C4",
    "C6",
    "C7",
    "C8",
    "C11",
    "C116",
    "D12",
    "D13",
    "L1",
    "R46",
    "R49",
    "R52",
    "R55",
    "R56",
    "R57",
    "R58",
    "R59",
    "U2",
    "U4",
    "U5",
    "U6",
    "U101",
    "U102",
    "U106",
    "U107",
}


# Remove only complete feeder loads. Low-fee adds four 0603 passives and a
# SOT-23-5, leaving the fine-pitch ICs and both JST connectors in reflow.
PROFILES = {
    "hybrid": LOCAL,
    "low-fee": LOCAL | {"C133", "C134", "R333", "R334", "U8"},
}


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.reader(stream))


def check_core(xml):
    root = ElementTree.parse(xml)
    comps = {
        c.get("ref"): "".join(c.findtext("value").split())
        for c in root.findall("components/comp")
    }
    nets = {n.get("name"): list(n) for n in root.findall("nets/net")}
    pins = {
        (p.get("ref"), int(p.get("pin"))): net
        for net, nodes in nets.items()
        for p in nodes
        if p.get("pin").isdigit()
    }

    def check(ref, value, *names):
        assert comps[ref] == value, ref
        assert [pins[ref, n] for n in range(1, len(names) + 1)] == list(names), ref

    check("U2", "LM4040A30IDBZR", "REF3", "GND", "GND")
    check("R1", "68R", "3V3", "REF3")
    check("R2", "10k", "VA5", "GND")
    # ADS8688 pin 35 is DNC. On the A version this is an unused alarm output.
    alarm = "unconnected-(U9-ALARM-Pad35)"
    assert len(nets[alarm]) == 1
    check(
        "U9",
        "ADS8688AIDBT",
        *(
            "SPI_TX CONV_RST_N GND GND ADC_REF GND REFCAP GND VA5 GND GND "
            "AIN7 GND AIN8 GND AIN1 GND AIN2 GND GND AIN3 GND AIN4 GND AIN5 GND AIN6 "
            "GND GND VA5 GND GND GND VIO3 " + alarm + " ADC_DO SPI_CLK ADC_CS_N"
        ).split(),
    )
    assert (
        comps["U11"] == "OPA4197"
        and pins["U11", 4] == "V15"
        and pins["U11", 11] == "-12A"
    )
    # The transfer and loading model in output_check.py applies to all four lanes.
    for i, (plus, minus, out) in enumerate(
        [(3, 2, 1), (5, 6, 7), (10, 9, 8), (12, 13, 14)]
    ):
        pos, neg, drive = (pins["U11", n] for n in (plus, minus, out))
        channel = f"OUT{i + 1}"
        check(f"R{44 + 3 * i}", "2k210.1%", f"DAC{i + 1}", pos)
        check(f"R{45 + 3 * i}", "4k7", neg, channel)
        check(f"R{46 + 3 * i}", "1k2W", drive, channel)
        check(f"C{46 + 2 * i}", "10nC0G", pos, "GND")
        check(f"C{47 + 2 * i}", "180pC0G", neg, drive)
        fb = pins[f"C{60 + i}", 1]
        check(f"R{72 + i}", "82k", neg, fb)
        check(f"C{60 + i}", "2n2C0G", fb, drive)


def inputs(tmp):
    singles = json.loads((OUT / "verified.json").read_text())
    panel = json.loads((JOB.parent / "verified.json").read_text())
    assert panel["fee_snapshot_sha256"] == fab.sha(SNAPSHOT)
    assert panel["inputs_sha256"] == fab.sha(OUT / "verified.json")
    for folder, report in [(OUT, singles), (JOB.parent, panel)]:
        for file, sha in report["files"].items():
            if file.endswith(".zip"):
                fab.gerbers.build((folder / file).parent)
            assert fab.sha(folder / file) == sha, file
    for board, job in NAMES.items():
        src = ROOT / singles[job]["source"]
        assert fab.sha(src) == singles[job]["sha256"]
        if board == "J":
            continue
        if board == "Core":
            # KiCad 10 stores the net name on each connected object. Pad 35
            # must be the sole occurrence, with no routed stub, via or zone.
            assert src.read_text().count('(net "unconnected-(U9-ALARM-Pad35)")') == 1
        xml = tmp / (board + ".xml")
        fab.run(
            fab.CLI,
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadxml",
            "-o",
            xml,
            src.with_suffix(".kicad_sch"),
        )
        (check_core if board == "Core" else check_outputs)(xml)
        fab.run(
            fab.CLI,
            "pcb",
            "drc",
            "--refill-zones",
            "--severity-all",
            "--schematic-parity",
            "--exit-code-violations",
            "-o",
            tmp / "drc.txt",
            src,
        )
    bench = ROOT / "modules/rastouille/hardware/bench"
    # Guard the common subset of both ADCs, including the two expansion inputs.
    check = tmp / "adc.cpp"
    check.write_text(
        '#include "protocol.h"\nusing namespace s7;\n'
        "static_assert(adcChannels == 8 && adcWrite(1,255) == 0x03ff);\n"
        + "".join(f"static_assert(inputRange({i}) == 0);\n" for i in range(8))
    )
    fab.run("c++", "-std=c++17", "-I", bench, "-fsyntax-only", check)
    check_job(JOB)
    fab.run(fab.KP, HERE / "carrier.py", tmp / "carrier", "full")
    plan = json.loads((tmp / "carrier/plan.json").read_text())
    assert plan["via_gap"] >= 0.15 and plan["vias"] == 830
    assert {q["net"] for q in plan["parts"]["U9"]["pads"] if q["n"] == "35"} == {
        "Core_unconnected-(U9-ALARM-Pad35)"
    }
    return plan


def check_lands():
    # Optional live recheck of supplier orientation. Compare numbered pad centres,
    # sizes and angles as well as the package IDs cached for the original CPL.
    def package(code, mpn):
        url = f"https://easyeda.com/api/products/{code}/components?version=6.5.22"
        data = json.loads(
            subprocess.check_output(["curl", "-fsSL", "--max-time", "20", url])
        )["result"]
        assert (
            data["lcsc"]["number"] == code
            and data["dataStr"]["head"]["c_para"]["Manufacturer Part"] == mpn
        )
        package = data["packageDetail"]
        pads = [
            s.split("~") for s in package["dataStr"]["shape"] if s.startswith("PAD~")
        ]
        return package["uuid"], sorted((p[8], p[1:6], p[11]) for p in pads)

    for old, before, new, after, _ in [
        *SWAPS.values(),
        ("C3658877", "TLV7044PWR", "C3658291", "TLV7034PWR", None),
    ]:
        a = package(old, before)
        template = LANDS[old if old in LANDS else new]
        assert a[0] == template["uuid"] and len(a[1]) == len(template["pads"])
        assert a == package(new, after), new
        print(new, after, a[0], len(a[1]), "identical numbered lands")


def stencil(tmp, plan, dest, manual, original_zip=JOB / ZIP, paste_count=1161):
    # The KiCad X2 film tags each footprint. Remove only its D03 flashes,
    # retaining aperture selections and all other Gerber state verbatim.
    with zipfile.ZipFile(original_zip) as source:
        films = {name: source.read(name) for name in source.namelist()}
    (name,) = [n for n in films if n.endswith(".gbp")]
    original = films[name]
    seen = Counter()

    def group(match):
        ref = match[1].decode()
        seen[ref] += 1
        if ref not in manual:
            return match[0]
        return re.sub(rb"^X-?\d+Y-?\d+D03\*\n", b"", match[2], flags=re.MULTILINE)

    reduced = re.sub(
        rb"%TO\.C,([^*]+)\*%\n(.*?)%TD\*%\n", group, original, flags=re.DOTALL
    )
    assert seen == Counter(
        r for r, p in plan["parts"].items() if any(q["paste"] for q in p["pads"])
    )
    films[name] = reduced
    assert len(films) == 12
    with zipfile.ZipFile(dest, "w") as archive:
        for path, data in films.items():
            archive.writestr(zipfile.ZipInfo(path), data, zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as archive:
        assert (
            archive.testzip() is None
            and {n: archive.read(n) for n in archive.namelist()} == films
        )

    def parse(data, filename):
        path = tmp / filename
        path.write_bytes(data)
        return geometry(path)

    base = parse(original, "base.gbp")
    final = parse(reduced, "local.gbp")

    def points(keep):
        return Counter(
            tuple(q["xy"])
            for r, p in plan["parts"].items()
            if keep(r)
            for q in p["pads"]
            if q["paste"]
        )

    removed = points(manual.__contains__)
    assert base.total() == paste_count and not (final - base)
    assert (
        Counter(k[1] for k in (base - final).elements() if k[0] == ("Flash", True))
        == removed
    )
    assert Counter(k[1] for k in final.elements() if k[0] == ("Flash", True)) == points(
        lambda r: r not in manual
    )
    assert final.total() + removed.total() == paste_count
    print(f"Paste {base.total()} to {final.total()}. Eleven other files identical.")
    return final.total()


def variants(tmp, plan, stage):
    header, *original = rows(JOB / "BOM.csv")
    optimized = []
    ids = {}
    for mpn, refs, foot, code in original:
        if refs in SWAPS:
            old, before, after_code, after, _ = SWAPS[refs]
            assert code == old and mpn == before
            code, mpn = after_code, after
        optimized.append([mpn, refs, foot, code])
        for r in refs.split(","):
            assert r not in ids and plan["parts"][r]["foot"] == foot
            ids[r] = code
    assert len(optimized) == len(set(ids.values())) == 74 and len(ids) == 372
    assert all(ids[r] == v[2] for r, v in SWAPS.items())
    assert all(ids[r] == "C3658291" for r in DETECTORS)
    assert ids["R1"] == "C27592" and ids["U10"] == "C5215493"
    assert all(ids[r] == "C208539" for r in ("U15", "U16"))
    assert all(ids[r] == "C2864745" for r in ("U106", "U107"))
    assert {r for r in ids if plan["refs"][r] == "J"} == {
        "J201",
        *(f"R{n}" for n in range(201, 209)),
    }
    assert len(LOCAL) == 26
    c_header, *cpl = rows(JOB / "CPL.csv")
    o_header, *orient = rows(JOB / "Orientation.csv")
    for row in orient:
        row[1] = ids[row[0]]
    for r, (*_, angle) in SWAPS.items():
        assert [int(p[-1]) for p in cpl if p[0] == r] == [angle]
        assert [int(p[5]) for p in orient if p[0] == r] == [angle]
    write(stage / "BOM-Full.csv", header, optimized)
    write(stage / "Orientation-Full.csv", o_header, orient)
    check_refs(optimized, JOB / "CPL.csv", set(ids))
    reports = {}
    boms = {"Matched": original, "Full": optimized}
    for name, manual in PROFILES.items():
        assert all(plan["refs"][r] != "J" for r in manual)
        codes = {ids[r] for r in manual}
        assert {r for r, code in ids.items() if code in codes} == manual
        assert len(codes) == (15 if name == "hybrid" else 19)
        local = stage / name
        local.mkdir()
        factory = [row for row in optimized if row[3] not in codes]
        write(local / "BOM.csv", header, factory)
        write(local / "CPL.csv", c_header, [row for row in cpl if row[0] not in manual])
        write(
            local / "Orientation.csv",
            o_header,
            [row for row in orient if row[0] not in manual],
        )
        hand_list(local, plan, optimized, codes)
        count = stencil(tmp, plan, local / f"UPLOAD-{JOB.name}-{name}.zip", manual)
        assert count == (1047 if name == "hybrid" else 1034)
        reports[name] = {
            "placements": len(ids) - len(manual),
            "paste": count,
            "extra_local": len(manual),
        }
        boms[name] = factory
        check_refs(factory, local / "CPL.csv", set(ids) - manual)
    return boms, reports


def check_refs(bom, places, expected):
    refs = Counter(r for row in bom for r in row[1].split(","))
    placed = rows(places)[1:]
    assert all(p[3] == "Bottom" for p in placed)
    assert refs == Counter(expected) == Counter(p[0] for p in placed)


def hand_list(local, plan, optimized, hand_codes, labels=LABELS):
    write(
        local / "Extra-hand-fit.csv",
        [
            "Board",
            "Refs",
            "Per set",
            "Two sets",
            "Five sets",
            "MPN",
            "Footprint",
            "JLCPCB",
        ],
        (
            [
                labels[plan["refs"][refs.split(",")[0]]],
                refs,
                n,
                2 * n,
                5 * n,
                mpn,
                foot,
                code,
            ]
            for mpn, refs, foot, code in optimized
            if code in hand_codes
            for n in [len(refs.split(","))]
        ),
    )


def estimate(stage, variants, extra=()):
    """Model the small-quantity offer. No assumption of available stock for five."""
    parts = {
        c: (int(m), int(extra), [s.split("=") for s in tiers.split()])
        for c, m, extra, tiers in rows(HERE / "prices-2026-12-27.csv")[1:]
    }

    def cost(code, placed, factory=True):
        minimum, extra, levels = parts[code]
        qty = max(minimum, placed + extra) if factory else placed
        price = next(Decimal(p) for start, p in reversed(levels) if int(start) <= qty)
        return qty, qty * price

    audit = snapshot()
    if extra:
        for code, mpn, tier, minimum, loss, levels in extra:
            audit[code] = (mpn, tier)
            parts[code] = (minimum, loss, [s.split("=") for s in levels.split()])
        active = {p[3] for bom in variants.values() for p in bom}
        audit = {c: audit[c] for c in active}
        parts = {c: parts[c] for c in active}
    assert {(c, mpn) for c, (mpn, _) in audit.items()} == {
        (p[3], p[0]) for bom in variants.values() for p in bom
    }
    tiers = {c: tier for c, (_, tier) in audit.items()}
    assert tiers.keys() == parts.keys()
    full = variants["Full"]
    paid = {code for code, tier in tiers.items() if tier == "Extended"}
    full_paid = {row[3] for row in full} & paid
    assert len(full_paid) == (42 if extra else 45)
    # Keep the PCB, placement and nitrogen lines at two-set levels for all routes.
    # Only the component prices are extrapolated to five.
    eur = Decimal("246.06") / Decimal("263.6242")
    table = []
    for sets in [2, 5]:
        for name, bom in variants.items():
            label = name.capitalize()
            codes = {row[3] for row in bom}
            counts = Counter(tiers[c] for c in codes)
            assert counts["Basic"] == (23 if extra else 24) and counts["Preferred"] == 5
            assert counts["Extended"] == len(bom) - (28 if extra else 29)
            if name in PROFILES:
                assert {row[3] for row in full} - codes <= full_paid
            items = [
                cost(code, sets * len(refs.split(","))) for _, refs, _, code in bom
            ]
            units = sum(n for n, _ in items)
            materials = sum(p for _, p in items)
            if (sets, label) == (2, "Matched"):
                assert units == 1047 and materials == Decimal("263.6242")
            eur_parts = materials * eur
            positions = sum(len(row[1].split(",")) for row in bom)
            local = (359 if extra else 372) - positions
            local_proxy = (
                sum(
                    (
                        cost(code, sets * len(refs.split(",")), False)[1]
                        for _, refs, _, code in full
                        if local and code not in codes
                    ),
                    Decimal(0),
                )
                * eur
            )
            # This is a sensitivity scenario. The quote only gives one aggregate
            # feeder line, not the paid/waived status of each Extended code.
            if sets == 2:
                total = Decimal("467.19") - Decimal("246.06") + eur_parts
                removed = 45 - counts["Extended"]
                fees = Decimal("123.52") * removed / 45
                print(
                    label,
                    "EUR incl. PCB",
                    round(total - fees, 2),
                    "at average fee, or",
                    round(total, 2),
                    "with no fee credit",
                )
            print(
                label,
                sets,
                "materials",
                units,
                materials,
                "USD",
                round(eur_parts, 2),
                "EUR",
            )
            table.append(
                [
                    label,
                    sets,
                    positions,
                    local,
                    len(bom),
                    units,
                    materials,
                    f"{eur_parts:.2f}",
                    f"{eur_parts / sets:.2f}",
                    f"{local_proxy:.2f}",
                    counts["Basic"],
                    counts["Preferred"],
                    counts["Extended"],
                ]
            )
    write(
        stage / "Parts-estimate.csv",
        [
            "Variant",
            "Sets",
            "Factory SMT per set",
            "Extra local per set",
            "Codes",
            "Purchased",
            "Factory USD",
            "Factory EUR",
            "Factory EUR per set",
            "Extra local EUR proxy for batch",
            "Basic",
            "Preferred",
            "Chargeable Extended",
        ],
        table,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument(
        "--live-lands", action="store_true", help="compare numbered EasyEDA pads online"
    )
    args = parser.parse_args()
    if args.live_lands:
        check_lands()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        stage = tmp / "export"
        stage.mkdir()
        plan = inputs(tmp)
        boms, reports = variants(tmp, plan, stage)
        estimate(stage, boms)
        report = {
            "parent": fab.sha(JOB.parent / "verified.json"),
            "source_quote_bom": fab.sha(JOB / "BOM.csv"),
            "full": {"panel": ZIP, "placements": 372, "paste": 1161},
            **reports,
            "files": {
                str(p.relative_to(stage)): fab.sha(p)
                for p in sorted(stage.rglob("*"))
                if p.is_file()
            },
        }
        (stage / "verified.json").write_text(json.dumps(report, indent=2) + "\n")
        if args.write:
            shutil.copytree(stage, JOB, dirs_exist_ok=True)
        for name in PROFILES:
            folder = JOB / name
            if args.write:
                fab.gerbers.publish(folder / f"UPLOAD-{JOB.name}-{name}.zip", folder)
            else:
                fab.gerbers.build(folder)
            assert {
                p.name
                for p in folder.iterdir()
                if p.name not in {"gerbers", "job.json"} and not p.name.startswith(".")
            } == {p.name for p in (stage / name).iterdir()}
        for file in stage.rglob("*"):
            if file.is_file():
                assert (
                    JOB / file.relative_to(stage)
                ).read_bytes() == file.read_bytes(), file
        print("Full, Hybrid and Low-fee panel variants verified.")


if __name__ == "__main__":
    main()
