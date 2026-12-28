"""Replot and verify the experimental S7.7 + J1.1 carrier and both stencils."""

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
LABELS = {"Core": "RAS-CORE S7.7", "Panel": "RAS-CTRL S7.7", "J": "RAS-J J1.1"}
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
]
CATALOG = dict(PARTS)
for key, code, mpn, package in [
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
        assert any(row[1] == fab.sha(src)[:16] for row in fields), (
            "stale field study",
            src,
        )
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
    manual = PROFILES["low-fee"] - {"U106", "U107"}
    codes = {ids[r] for r in manual}
    assert all(tiers[code] == "Extended" for code in codes)
    assert len(codes) == 18 and len(manual) == 29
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
