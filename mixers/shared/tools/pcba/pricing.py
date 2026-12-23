"""Estimate assembly service costs for separate one-design orders in USD."""

import csv
import sys
from pathlib import Path

from carrier import OUT, SINGLE

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from board.parts import JLC

PARTS = {
    row["Value"]: row
    for row in csv.DictReader(Path(__file__).with_name("parts.csv").read_text().splitlines())
}
assert JLC == {
    (value, row["Footprint"]): (row["JLCPCB Part #"], row["MPN"]) for value, row in PARTS.items()
}, "Assembly candidates differ from the A2.9 manufacturer part map"

# Preferred is the catalog shorthand for JLCPCB's Extended (Preferred).
# Only Economic orders get the waiver. Reject unknown tiers when pricing.
ECONOMIC_FEE_WAIVED = {"Basic", "Preferred", "Extended (Preferred)"}
assert {row["Tier"] for row in PARTS.values()} <= ECONOMIC_FEE_WAIVED | {"Extended"}


def has_economic_loading_fee(tier):
    if tier in ECONOMIC_FEE_WAIVED:
        return False
    if tier == "Extended":
        return True
    raise ValueError(f"Unknown JLCPCB tier: {tier}")


ECONOMIC = {"Face": "Bottom", "Engine": "Top"}
OPTIONS = [
    ("Economic", "Economic"),
    ("Economic", "Standard"),
    ("Standard", "Economic"),
    ("Standard", "Standard"),
]


def quote(boards, qty):
    """Assume one feeder per distinct SKU per board. Count numbered SMD pads."""
    for face, engine in OPTIONS[:1] if SINGLE else OPTIONS:
        setup = feeders = fixtures = joints = placed = 0
        for board, tier in [("Face", face), ("Engine", engine)]:
            std = tier == "Standard"
            selected = [part for part in boards[board] if std or part["side"] == ECONOMIC[board]]
            placed += len(selected)
            board_joints = sum(p["joints"] for p in selected)
            assert 2 <= qty <= 50 and qty * board_joints <= 50000
            joints += board_joints
            loads = {
                PARTS[p["value"]]["JLCPCB Part #"]
                for p in selected
                if std or has_economic_loading_fee(PARTS[p["value"]]["Tier"])
            }
            feeders += len(loads) * (1.53 if std else 3.07)
            setup += 51.12 + 16.42 if std else 8.18 + 1.53
            if std:
                fixtures += 16.42 if qty <= 29 else 24.63
        amt = setup + feeders + qty * 0.0016 * joints
        yield [
            qty,
            face,
            engine,
            placed,
            539 - placed,
            37,
            joints,
            *[
                round(x, 2)
                for x in (
                    setup,
                    feeders,
                    qty * 0.0016 * joints,
                    amt,
                    fixtures,
                    amt + fixtures,
                    amt / qty,
                    (amt + fixtures) / qty,
                )
            ],
        ]


def report(boards):
    with (OUT / "Cost.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "Mixers",
                "Face",
                "Engine",
                "Factory SMT per mixer",
                "Hand SMT per mixer",
                "Hand THT per mixer",
                "Factory joints per mixer",
                "Setup + stencils",
                "Feeder estimate",
                "SMT labor",
                "Batch before fixtures",
                "Potential fixtures",
                "Batch with fixtures",
                "Per mixer before fixtures",
                "Per mixer with fixtures",
            ]
        )
        for q in (2, 5, 10, 20, 50):
            writer.writerows(quote(boards, q))
    if SINGLE:
        return
    import json

    template = Path(__file__).with_name("price-template.html").read_text()
    prices = {n: list(quote(boards, n)) for n in range(2, 51)}
    (OUT / "Cost.html").write_text(
        template.replace("__DATA__", json.dumps(prices, separators=(",", ":")))
    )
