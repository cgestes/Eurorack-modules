"""P4 analog routing constraints and independent checks of the saved KiCad copper."""

import heapq
import math
import re
from collections import Counter, defaultdict

import pcbnew as p
from layout import bypass


def route_length(path, src, dst):
    """Follow a direct copper link, snapping its ends to the router's 100 µm lattice."""

    def xy(pad):
        pt = pad.GetPosition()
        return pt.x, pt.y

    def length(a, b):
        return math.dist(a, b) / 1e6

    todo = [(0, t) for t in path if length(t, xy(src)) <= 0.071]
    heapq.heapify(todo)
    seen = set()
    while todo:
        d, node = heapq.heappop(todo)
        if node in seen:
            continue
        if length(node, xy(dst)) <= 0.071:
            return round(d, 4)
        seen.add(node)
        for q in path[node]:
            heapq.heappush(todo, (d + length(node, q), q))
    raise AssertionError(
        (
            "Missing direct link",
            src.GetParentFootprint().GetReference(),
            dst.GetParentFootprint().GetReference(),
        )
    )


def role(net):
    if net in ("Net-(U708A-−)", "Net-(U708C-−)") or re.fullmatch(
        r"Net-\((U[1-6]01[A-D]-−|U70[146][A-D]-IN|C[1-6]0[49]-Pad1)\)", net
    ):
        return "sense"
    if net in (
        "OK_L",
        "OK_R",
        "Net-(D705-A)",
        "Net-(D706-A)",
        "Net-(C705-Pad1)",
        "Net-(C706-Pad1)",
        "Net-(C710-Pad1)",
        "Net-(C711-Pad1)",
    ):
        return "meter"
    if re.fullmatch(
        r"Net-\(C[1-6]0[27]-Pad2\)|RF[1-6][LR]|CV[1-6][LR]|UP_REF|PEAK[1-6]|Net-\(J[1-6]02-PadT\)|/Channel_[1-6]/MONO|Net-\(RV701[AB]-W\)",
        net,
    ):
        return "input"
    if net.startswith(
        ("BUS_", "OUT_", "POST", "/Headphones/PH_", "THRU", "UPM", "/Main_sum/NEG_")
    ) or re.fullmatch(r"/Channel_[1-6]/N_[LR]", net):
        return "output"


def feedback():
    """Each capacitor is the local star point on both sides of the feedback pair."""
    for i in range(1, 7):
        for out, inv, cap, res in [(1, 2, 3, 2), (7, 6, 5, 6), (8, 9, 8, 8), (14, 13, 10, 12)]:
            for pin, pad in [(out, 2), (inv, 1)]:
                yield f"U{i}01.{pin}", f"C{i}{cap:02}.{pad}", f"R{i}{res:02}.{pad}"


def wide_feeds(board, pads, name):
    """Destructive only on the private, unsaved copy loaded by check_audio."""
    sources = (
        {"J709.6", "J710.32", "J710.34"} if name == "Face" else {"FB701.2", "FB702.2", "U712.3"}
    )
    # Every IC supply pin is the end of a stub except for the source of +5C,
    # whose local capacitor is the end. All other pads must stay connected.
    leaves = {f"{ic}.{pin}" if ic != "U712" or pin != "3" else "C720.1" for ic, pin in bypass()}
    for t in list(board.GetTracks()):
        if not isinstance(t, p.PCB_VIA) and t.GetWidth() == 220000:
            board.Delete(t)
    board.BuildConnectivity()
    graph = board.GetConnectivity()
    counts = {}
    for src in sorted(sources):
        net = pads[src].GetNetname()
        required = {k for k, pad in pads.items() if pad.GetNetname() == net} - leaves
        reached = {
            a.GetParentFootprint().GetReference() + "." + a.GetNumber()
            for a in graph.GetConnectedItems(pads[src])
            if isinstance(a, p.PAD)
        }
        assert required <= reached, ("Shared bypass", src, sorted(required - reached))
        counts[net] = len(required - {src})
    return counts


def overlap(a, b):
    """Projected parallel run of two same-layer tracks with <= 0.45 mm edge gap."""
    x, y, u, v, r = a
    X, Y, U, V, R = b
    dx, dy = u - x, v - y
    if dx * (V - Y) != dy * (U - X):
        return 0
    length = math.hypot(dx, dy)
    if not length or abs((X - x) * dy - (Y - y) * dx) > (450000 + r + R) * length:
        return 0
    lo, hi = sorted(((i - x) * dx + (j - y) * dy) / length for i, j in [(X, Y), (U, V)])
    return max(0, min(length, hi) - max(0, lo)) / 1e6


def check_audio(file, *, headphone_probes=True):
    board = p.LoadBoard(str(file))
    pads = {
        f.GetReference() + "." + a.GetNumber(): a
        for f in board.GetFootprints()
        for a in f.Pads()
        if a.GetNumber()
    }
    result = {}
    by_role = defaultdict(list)
    segments = defaultdict(list)
    lengths = Counter()
    local = defaultdict(lambda: defaultdict(set))
    ground = []
    for t in board.GetTracks():
        net = t.GetNetname()
        kind = role(net)
        if isinstance(t, p.PCB_VIA):
            assert kind != "sense", ("Via on summing or VCA input", net)
            if net == "GND":
                ground.append(t.GetPosition())
            continue
        a, b = t.GetStart(), t.GetEnd()
        layer = t.GetLayer()
        segment = (a.x, a.y, b.x, b.y, t.GetWidth() // 2)
        segments[net].append((layer, segment))
        if kind:
            by_role[kind, layer].append(segment)
        if kind == "sense":
            assert layer == p.F_Cu, ("Sensitive track off front", net)
            lengths[net] += math.hypot(a.x - b.x, a.y - b.y) / 1e6
        if layer == p.F_Cu:
            local[net][a.x, a.y].add((b.x, b.y))
            local[net][b.x, b.y].add((a.x, a.y))
    for kind in ("sense", "meter"):
        longest = max(
            (
                overlap(a, b)
                for (k, layer), lines in list(by_role.items())
                if k == kind
                for a in lines
                for b in by_role.get(("output", layer), [])
            ),
            default=0,
        )
        result[kind + "_output_parallel_mm_at_gap_le_0.45"] = round(longest, 4)
        assert longest < 1.5, (file, kind, "parallel output", longest)

    if file.stem == "Engine":

        def nearby(x, y):
            assert segments[x] and segments[y], (x, y)
            return max(
                (overlap(a, b) for l, a in segments[x] for m, b in segments[y] if l == m),
                default=0,
            )

        reviewed = {
            x + " / " + y: round(nearby(x, y), 4)
            for x, y in (
                ("Net-(U501C-−)", "Net-(C502-Pad2)"),
                ("Net-(C705-Pad1)", "POST2R"),
                ("CV6L", "CV6R"),
                ("UPMR", "UP_REF"),
                ("RF6L", "RF6R"),
                ("Net-(D706-A)", "PEAK5"),
            )
        }
        reviewed["POST / same channel pre-VCA"] = round(
            max(
                nearby(f"POST{i}{side}", f"/Channel_{i}/N_{side}")
                for i in range(1, 7)
                for side in "LR"
            ),
            4,
        )
        assert max(reviewed.values()) < 1.5, reviewed
        result["reviewed_parallel_mm_at_gap_le_0.45"] = reviewed
        assert len(lengths) == 50
        for group, regex, count, limit in [
            ("compensation", "C[1-6]0[49]-Pad1", 12, 1.5),
            ("vca_inputs", "U70[146].-IN", 12, 3.6),
            ("channel_inverting", "U[1-6]01[A-D]-−", 24, 16),
            ("mix_inverting", "U708[AC]-−", 2, 20),
        ]:
            values = [v for k, v in lengths.items() if re.search(regex, k)]
            assert len(values) == count and max(values) <= limit, (group, values)
            result[group] = {
                "nets": count,
                "vias": 0,
                "layer": "F.Cu",
                "max_mm": round(max(values), 4),
                "total_mm": round(sum(values), 4),
            }
        # Verify both halves of each feedback loop even though the POST net
        # can leave the component side farther downstream.
        links = defaultdict(list)
        for ic, cap, resistor in feedback():
            net = pads[cap].GetNetname()
            side = "output" if cap.endswith(".2") else "inverting"
            for pad in (ic, resistor):
                assert pads[pad].GetNetname() == net
                path = route_length(local[net], pads[pad], pads[cap])
                assert path <= (2.2 if side == "output" else 3.6), (pad, cap, path)
                links[side].append(path)
        for side, distances in links.items():
            result[f"feedback_{side}_links"] = {"links": len(distances), "max_mm": max(distances)}
    # Verify a straight return in the actual filled copper, including the
    # SSI2164 pin 8 returns and all twelve compensation networks.
    fills = {z.GetLayer(): z.GetFilledPolysList(z.GetLayer()) for z in board.Zones()}
    result["ground_vias"] = len(ground)
    if file.stem == "Face":
        holes = ground + [
            pad.GetPosition()
            for pad in pads.values()
            if pad.GetNetname() == "GND" and pad.GetAttribute() == p.PAD_ATTRIB_PTH
        ]
        gap = max(
            min(math.hypot(a.x - h.x, a.y - h.y) for h in holes)
            for a in (pad.GetPosition() for pad in pads.values() if pad.GetNetname() == "GND")
        )
        assert gap < 4e6 and len(ground) >= 49, ("Face stitching", len(ground), gap)
        result["ground_pad_to_hole_max_mm"] = round(gap / 1e6, 4)
        for side in "LR":
            output = segments["/Headphones/PH_" + side]
            # The jack stays on B.Cu. On P5 the jack replaces the front probes.
            for layer, label, limit in [(p.B_Cu, "jack_", 10), (p.F_Cu, "probe_", 6.3)]:
                total = sum(math.hypot(x - u, y - v) for l, (x, y, u, v, _) in output if l == layer)
                if layer == p.F_Cu and not headphone_probes:
                    assert total == 0
                else:
                    assert 0 < total < limit * 1e6
                result[label + side + "_mm"] = round(total / 1e6, 4)
    else:
        # A visible annulus alone does not establish a thermal path. Verify
        # straight filled copper from both rows to the tab and the inner plane.
        tab = pads["U712.2"]
        z = tab.GetPosition()
        height = tab.GetSize().y // 2
        thermal = [
            a
            for a in ground
            if abs(a.x - z.x) <= tab.GetSize().x // 2
            and 400000 <= abs(a.y - z.y) - height <= 800000
            and all(
                fills[layer].Contains(p.VECTOR2I(a.x, a.y + (z.y - a.y) * j // 100))
                for layer in (p.F_Cu, p.In1_Cu)
                for j in range(101)
            )
        ]
        assert sum(a.y < z.y for a in thermal) >= 4 and sum(a.y > z.y for a in thermal) >= 4
        result["regulator_tab_vias"] = len(thermal)
    targets = {c + ".2" for c in bypass().values() if c + ".2" in pads}
    targets.update(k for k in pads if re.fullmatch(r"C[1-6]0[49]\.2|U70[146]\.8", k))
    assert len(targets) == (45 if file.stem == "Engine" else 6)
    distances = []
    for k in sorted(targets):
        pad = pads[k]
        assert pad.GetNetname() == "GND"
        z = fills[p.B_Cu if pad.IsOnLayer(p.B_Cu) else p.F_Cu]
        a = pad.GetPosition()
        paths = []
        for b in ground:
            length = math.hypot(a.x - b.x, a.y - b.y) / 1e6
            if length <= 1.5 and all(
                z.Contains(p.VECTOR2I(a.x + (b.x - a.x) * j // 100, a.y + (b.y - a.y) * j // 100))
                for j in range(101)
            ):
                paths.append(length)
        assert paths, ("Missing short ground return", k)
        distances.append(min(paths))
    result["ground_returns"] = {"pads": len(targets), "max_mm": round(max(distances), 4)}
    result["pads_reached_without_220um_stubs"] = wide_feeds(board, pads, file.stem)
    return result
