"""Replot and verify the experimental S7.8 + J1.2 carrier and both stencils."""

import argparse
import json
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path

from assembly import HERE, LANDS, PARTS, ROOT, placement, write
from build import export, fab
from optimize import JOB, PROFILES, check_refs, estimate, hand_list, rows, stencil
from panel import drills, films, pack, placements
from panel_map import draw
from tlv7034 import check_outputs

H = ROOT / "modules/rastouille/hardware"
REVIEW = H / "review/eco"
BOARDS = {
    "Core": H / "Rastouille-Eco-Core/Rastouille-Core.kicad_pcb",
    "Panel": H / "Rastouille-Eco-Panel/Rastouille-Panel.kicad_pcb",
    "J": ROOT / "modules/rastouille-j/hardware/Rastouille-J-Set/Rastouille-J.kicad_pcb",
}
LABELS = {"Core": "RAS-CORE S7.8", "Panel": "RAS-CTRL S7.8", "J": "RAS-J J1.2"}
# Prices in USD and economic tiers, JLCPCB catalog, 28 December 2026.
ADDED = [
    ("C2862796", "DAC80504RTET", "Extended", 0, 0, "1=17.6915 10=16.873"),
    (
        "C2873620",
        "OPA4991IPWR",
        "Extended",
        1,
        0,
        "1=1.1962 10=1.0067 30=0.9037 100=0.7861",
    ),
    (
        "C3658293",
        "TLV9034PWR",
        "Extended",
        1,
        0,
        "1=1.6195 10=1.3253 30=1.1652 100=0.9821",
    ),
    ("C723585", "RT0603BRD0730KL", "Extended", 20, 8, "1=0.029"),
    ("C22976", "0603WAF2004T5E", "Basic", 20, 10, "1=0.0019 1000=0.0015"),
    ("C25805", "0603WAF1103T5E", "Preferred", 20, 10, "1=0.0018 1000=0.0015"),
    ("C1588", "CL10B102KB8NNNC", "Basic", 20, 10, "1=0.0055 500=0.0042"),
    ("C13585", "CL31A106KBHNNNE", "Basic", 5, 4, "1=0.0713 100=0.0597"),
    ("C1779", "CL21A475KAQNNNE", "Basic", 20, 10, "1=0.0195 200=0.0147"),
    ("C15850", "CL21A106KAYNNNE", "Basic", 20, 10, "1=0.0221 200=0.0167"),
]
CATALOG = dict(PARTS)
for key, code, mpn, package in [
    ("2M", "C22976", "0603WAF2004T5E", "0603"),
    ("110k", "C25805", "0603WAF1103T5E", "0603"),
    ("1nX7R", "C1588", "CL10B102KB8NNNC", "0603"),
    ("10u/50VX5R", "C13585", "CL31A106KBHNNNE", "1206"),
    ("4u7/25VX5R", "C1779", "CL21A475KAQNNNE", "0805"),
    ("10u/25VX5R", "C15850", "CL21A106KAYNNNE", "0805"),
    ("30k0.1%", "C723585", "RT0603BRD0730KL", "0603"),
    ("ADS8688IDBT", "C527390", "ADS8688IDBTR", "DBT38"),
    ("LM4040AIM3-3.0", "C143326", "LM4040AIM3-3.0+T", "SOT23"),
    ("DAC80504RTET", "C2862796", "DAC80504RTET", "RTE16"),
    ("OPA4991IPWR", "C2873620", "OPA4991IPWR", "TSSOP14"),
]:
    CATALOG[key] = {"JLCPCB": code, "MPN": mpn, "Package": package}
# Same numbered supplier lands. U10 has its own RTE0016D pattern.
LIBRARY = dict(LANDS)
for old, new in [
    ("C2670630", "C527390"),
    ("C9409", "C143326"),
    ("C3658293", "C2873620"),  # Identical TSSOP-14 supplier pads including pin 1.
]:
    LIBRARY[new] = LANDS[old]
LIBRARY["C2862796"] = json.loads((HERE / "dac80504-lands.json").read_text())


def check_stock(bom):
    """Check the recorded offer, including feeder losses, for two and five sets."""
    stock = rows(JOB / "eco/stock-2026-12-28.csv")[1:]
    assert len(stock) == len(bom)
    inventory = {c: (mpn, tier, int(n)) for c, mpn, tier, n in stock}
    limits = {
        c: (int(m), int(e)) for c, m, e, _ in rows(HERE / "prices-2026-12-27.csv")[1:]
    }
    limits.update({c: (m, e) for c, _, _, m, e, _ in ADDED})
    for mpn, refs, _, code in bom:
        minimum, loss = limits[code]
        item, tier, available = inventory[code]
        assert item == mpn, (code, item, mpn)
        assert tier in {"Basic", "Extended", "Preferred"}
        for n in (2, 5):
            need = max(minimum, n * len(refs.split(",")) + loss)
            assert available >= need, (code, n, need, available)
    return {c: tier for c, (_, tier, _) in inventory.items()}


def build(work, stage):
    stage.mkdir()
    flags = ["--severity-all", "--exit-code-violations"]
    checks = json.loads((REVIEW / "layout-checks.json").read_text())
    fields = rows(REVIEW / "Coupling.csv")[1:]
    references = {}
    totals = defaultdict(list)
    hashes = {}
    for key, src in BOARDS.items():
        w = work / key
        w.mkdir()
        hashes[LABELS[key]] = fab.sha(src)
        # Require the coupling screen from these exact boards, including
        # the two revised reference networks and both ends of the J cable.
        victims = {row[2] for row in fields if row[1] == fab.sha(src)[:16]}
        required = {
            "Core": {"ADC_REF", "DAC_REF", "FAST_REF", *(f"AIN{i}" for i in range(1, 9))},
            "Panel": {"ADC_A", "ADC_B", "TRIP", "XD5", "XD6"},
            "J": {"MOD1", "MOD2", "MOD3", "XD5", "XD6"},
        }[key]
        assert required <= victims, ("stale field study", src, required - victims)
        assert checks[key]["board_sha256"] == fab.sha(src)
        sheet = src.with_suffix(".kicad_sch")
        fab.run(fab.CLI, "sch", "erc", *flags, "-o", w / "erc", sheet)
        fab.run(
            fab.CLI,
            "pcb",
            "drc",
            *flags,
            "--refill-zones",
            "--schematic-parity",
            "-o",
            w / "drc",
            src,
        )
        if key == "Panel":
            fab.run(
                fab.CLI,
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadxml",
                "-o",
                w / "panel.xml",
                sheet,
            )
            check_outputs(w / "panel.xml", eco=True)
        fab.run(fab.KP, HERE / "native.py", src, w)
        data = json.loads((w / "geometry.json").read_text())
        placement(
            key, data, w, totals, set(), eco=True, catalog=CATALOG, library=LIBRARY
        )
        plots = export(w / src.name, w, 4)
        references[key] = w / "reference.zip"
        pack(plots, references[key])
        for name in ("Probes", "Hand-fit"):
            if (w / f"{name}.csv").exists():
                shutil.copyfile(w / f"{name}.csv", stage / f"{key}-{name}.csv")

    combined = work / "combined"
    fab.run(fab.KP, HERE / "carrier.py", combined, "eco")
    plan = json.loads((combined / "plan.json").read_text())
    board = combined / "Rastouille.kicad_pcb"
    for refill in ([], ["--refill-zones"]):
        fab.run(fab.CLI, "pcb", "drc", *flags, *refill, "-o", combined / "drc", board)
    plots = export(board, combined, 4)
    info = {
        "boards": hashes,
        "size_mm": [plan["width"], plan["height"]],
        "layers": 4,
        "vias": plan["vias"],
        "via_minimum_mm": plan["via_gap"],
    }
    info.update(
        placements(
            plan,
            stage,
            read=lambda key, file: rows(work / key / file),
            library=LIBRARY,
            additions={code: (mpn, tier) for code, mpn, tier, *_ in ADDED},
        )
    )
    info.update(drills(plan, plots))
    info.update(films(plan, combined, plots, references))
    draw(plan, stage / "Rear.svg", eco=True)
    name = "UPLOAD-rastouille-with-j-set-eco"
    full = stage / (name + ".zip")
    pack(plots, full)
    hdr, *bom = rows(stage / "BOM.csv")
    tiers = check_stock(bom)
    assert (
        sum(tier == "Extended" for tier in tiers.values())
        == info["chargeable_extended"]
    )
    assert sum(tier == "Preferred" for tier in tiers.values()) == info["preferred"]
    ids = {r: code for _, refs, _, code in bom for r in refs.split(",")}
    check_refs(bom, stage / "CPL.csv", set(ids))
    assert {r for r, c in ids.items() if c == "C2867845"} == {
        "U106",
        "U107",
        "U23",
        "U24",
    }
    assert ids["R1"] == "C27592" and ids["U10"] == "C2862796"
    for code, required in [
        ("C2873620", {"U11", "U15", "U16"}),
        ("C3658293", {"U17", "U18", "U103", "U104", "U105"}),
    ]:
        assert {ref for ref, part in ids.items() if part == code} == required
    assert not {"C3658291", "C5214822", "C2862599"}.intersection(ids.values())
    assert not any(f"R{i}" in ids for i in [*range(154, 164), 172, 173])

    def harness(ref):
        return {
            p["n"]: p["net"].split("_", 1)[1]
            for p in plan["parts"][ref]["pads"]
            if p["n"].isdigit()
        }

    assert len(harness("J6")) == 14 and harness("J6") == harness("J201")
    # Match the 2M pull-ups on J1.2 with the S7.8 Controls divider.
    for code, refs in [
        ("C22976", "R125 R128 R131 R134 R205 R206"),
        ("C23163", "R126 R129 R132 R135 R170 R171"),
        ("C25805", "R164"),
        ("C22807", "R165"),
        ("C1588", "C133 C134"),
        ("C13585", "C6 C7"),
        ("C1779", "C8"),
        ("C15850", "C116"),
        ("C705758", "R333 R334"),
        ("C122538", "R344"),
    ]:
        assert all(ids[r] == code for r in refs.split()), (code, refs)
    for first in range(301, 333, 4):
        assert [ids[f"R{i}"] for i in range(first, first + 4)] == [
            "C22807", "C723585", "C723585", "C23150"
        ]
    # The six capacitors are now Basic. Both reference resistors share
    # a factory load with precision CV filters. Keep those pads in paste.
    manual = PROFILES["low-fee"] - {
        "U106", "U107", "C6", "C7", "C8", "C116", "C133", "C134", "R333", "R334"
    }
    codes = {ids[r] for r in manual}
    assert all(tiers[code] == "Extended" for code in codes)
    assert len(codes) == 12 and len(manual) == 21
    assert {r for r, c in ids.items() if c in codes} == manual
    assert all(plan["refs"][r] != "J" for r in manual)
    low = stage / "low-fee"
    low.mkdir()
    factory = [row for row in bom if row[3] not in codes]
    write(low / "BOM.csv", hdr, factory)
    for file in ("CPL.csv", "Orientation.csv"):
        header, *entries = rows(stage / file)
        write(low / file, header, [row for row in entries if row[0] not in manual])
    check_refs(factory, low / "CPL.csv", set(ids) - manual)
    hand_list(low, plan, bom, codes, LABELS)
    reduced = low / (name + "-low-fee.zip")
    count = stencil(work, plan, reduced, manual, full, info["paste_flashes"])
    info["low-fee"] = {
        "placements": len(ids) - len(manual),
        "chargeable_extended": info["chargeable_extended"] - len(codes),
        "extra_local": len(manual),
        "paste_flashes": count,
    }
    estimate(stage, {"Full": bom, "low-fee": factory}, ADDED)
    for z in (full, reduced):
        fab.gerbers.publish(z, z.parent)
    (stage / "verified.json").write_text(json.dumps(info, indent=2) + "\n")
    print(info)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        stage = tmp / "eco"
        build(tmp, stage)
        if args.write:
            shutil.copytree(stage, JOB / "eco", dirs_exist_ok=True)
        for src in stage.rglob("*"):
            if src.is_file() and src.suffix != ".zip":
                dst = JOB / "eco" / src.relative_to(stage)
                assert dst.read_bytes() == src.read_bytes(), dst
