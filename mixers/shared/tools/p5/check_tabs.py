"""Check the profile and perforations inside the Doseur electronics uploads."""

import re
import sys
from pathlib import Path
from zipfile import ZipFile


def features(archive, suffix):
    """KiCad 4.6-format Gerbers and metric Excellon. Compare from the lower left in nm."""
    (name,) = [name for name in archive.namelist() if name.endswith(suffix)]
    data = archive.read(name).decode()
    if suffix.endswith("drl"):
        tools = dict(re.findall(r"^(T\d+)C([.\d]+)$", data, re.M))
        for line in data.splitlines():
            if line in tools:
                tool = tools[line]
            if line.startswith("X"):
                pts = re.findall(r"X([.\d]+)Y([.\d]+)", line)
                assert len(pts) == (2 if "G85" in line else 1)
                yield tool, tuple((round(float(x) * 1e6), round(float(y) * 1e6)) for x, y in pts)
        return
    assert "%FSLAX46Y46*%" in data
    apertures = dict(re.findall(r"^%ADD(\d+)(.*)\*%$", data, re.M))
    region = False
    previous = None
    for line in data.splitlines():
        if line in ("G36*", "G37*"):
            region = line == "G36*"
        if m := re.fullmatch(r"D(\d+)\*", line):
            aperture = apertures[m[1]]
        if line.startswith("X"):
            m = re.fullmatch(r"X(-?\d+)Y(-?\d+)(.*D0[123])\*", line)
            assert m, line
            q = int(m[1]), int(m[2])
            if m[3] == "D03":
                yield aperture, (q,)
            elif not region and m[3] != "D02":
                assert previous is not None
                yield (aperture, m[3]), (previous, q)
            previous = q


def check_tabs(archive, bridges, rows):
    """Match five-hole rows to opposite 2 mm profile cuts spaced 5 mm apart.

    Shared tabs have a row on each board. A rail tab has just one row.
    Coordinates below are in nanometres from the same Gerber and drill datum.
    """
    drills = [point for tool, (point,) in features(archive, "-NPTH.drl") if tool == "0.600"]
    holes = set(drills)
    assert len(holes) == len(drills) == 5 * rows
    edges = [points for _, points in features(archive, ".gm1")]
    used, tabs = set(), set()
    for swap in (False, True):
        # Treat both orientations as vertical rows with horizontal profile cuts.
        def orient(point):
            return point[::-1] if swap else point

        cuts = set()
        for pair in edges:
            (x, y), (u, v) = sorted(map(orient, pair))
            if y == v and u - x == 2_000_000:
                cuts.add((x, y))
        for x, y in map(orient, holes):
            row = {orient((x, y + i * 900_000)) for i in range(-2, 3)}
            if not row <= holes:
                continue
            assert not (row & used)
            used.update(row)
            starts = [
                u
                for u, v in cuts
                if v == y - 2_500_000
                and (u, y + 2_500_000) in cuts
                and min(abs(x - u), abs(x - u - 2_000_000)) <= 500_000
            ]
            assert len(starts) == 1, ("missing 5 mm tab", orient((x, y)))
            tabs.add((swap, starts[0], y))
    assert used == holes and len(tabs) == bridges, (len(used), len(tabs))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled")
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root.parent / "tools"))
    import gerbers
    for folder, bridges, rows in (
        ("doseur-main-set", 7, 9),
        ("doseur-send-set", 9, 12),
        ("doseur-cv-set", 9, 10),
        ("doseur-set", 31, 31),
    ):
        path = gerbers.build(root / "production/sets" / folder)
        with ZipFile(path) as archive:
            check_tabs(archive, bridges, rows)
        print(f"{path.name}: {bridges} tabs at 5 mm, {5 * rows} holes at 0.90 mm pitch")
