"""Static panel separation guide in rear view. Draw directly from the carrier."""


def draw(plan, path, eco=False):
    w, h = plan["width"], plan["height"]
    full = "J" in plan["boards"]
    ink, sand, gold = "#152e36", "#f9f7f1", "#fbd298"
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{round((w + 16) * 8)}" height="1328" viewBox="-8 -32 {w + 16} 166" font-family="Helvetica,Arial,sans-serif" fill="{ink}">',
        "<title>Rastouille panel separation guide, viewed from the assembled side</title>",
        f'<rect x="-8" y="-32" width="{w + 16}" height="166" fill="{sand}"/>',
    ]

    def label(x, y, size, text, weight=500, anchor="start", color=ink):
        svg.append(
            f'<text x="{x:.3f}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{text}</text>'
        )

    def dot(x, y, r, fill):
        svg.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{fill}"/>')

    label(0, -22, 5.6, "Rastouille   /   Board separation", 700)
    label(w, -22, 3.2, "REAR VIEW     •     BOTTOM SMT", 700, "end")
    label(
        0,
        -16,
        3.1,
        f"{w:.2f} × {h} mm     /     4 layers     /     1.6 mm FR4     /     {359 if eco else 372 if full else 363} placements",
    )
    label(w, -16, 3.1, "Reference drawing   •   Do not scale", 500, "end")
    contour = " ".join(
        "M" + " ".join(f"{w - x:.3f},{y:g}" for x, y in pts) + "Z"
        for pts in plan["contours"]
    )
    svg.append(f'<path fill="#bac5c1" fill-rule="evenodd" d="{contour}"/>')
    for key, (x, width, height) in plan["boards"].items():
        color, head, sub = {
            "Core": ("#12665d", "Core   /   235", "S7.5   •   R1 = 68 Ω"),
            "Panel": ("#215266", "Controls   /   128", "S7.5.1   •   4 buttons"),
            "J": ("#455077", "J1   /   9", "Joystick"),
        }[key]
        if eco:
            head, sub = {
                "Core": ("Core   /   234", "RAS-CORE S7.7   •   68 Ω"),
                "Panel": ("Controls   /   116", "RAS-CTRL S7.7"),
                "J": ("J1   /   9", "RAS-J J1.1"),
            }[key]
        left = round(w - x - width, 4)
        label(left, -7, 4, head, 700, color=color)
        label(left, -2.5, 2.9, sub, 500, color=color)
        svg.append(
            f'<rect x="{left}" width="{width}" height="{height}" fill="{color}"/>'
        )
    if full:
        label(22, 82, 3.5, "Offcut", 700, "middle")
        label(22, 87, 2.7, "Remove with rails", 500, "middle")
    for group, radius in [("perforations", 0.30), ("tooling", 1)]:
        for x, y in plan[group]:
            dot(w - x, y, radius, sand)
    for x, y in plan["fiducials"]:
        dot(w - x, y, 0.5, "#fdfbf4")
    # The dashed line marks the final trim, on the finished side of the holes.
    tab = plan["tab"]
    for x, y in plan["bridges"]:
        for bx, width, _ in plan["boards"].values():
            for edge in (bx, bx + width):
                if min(abs(edge - x), abs(edge - x - plan["gap"])) < 0.001:
                    svg.append(
                        f'<path d="M{w - edge:.3f} {y - tab / 2:.3f}v{tab:g}" stroke="#fd8248" stroke-width=".58" stroke-dasharray=".84 .27"/>'
                    )
    # Component boxes are for identification only. Tool access must be checked
    # against the real populated PCB.
    for r, f in sorted(plan["parts"].items()):
        if not any(p["paste"] for p in f["pads"]):
            continue
        x, y, u, v = plan["boxes"][r]
        svg.append(
            f'<rect x="{w - u:.3f}" y="{y:.3f}" width="{u - x:.3f}" height="{v - y:.3f}" rx=".25" fill="{ink}" stroke="#91b9b6" stroke-width=".12"><title>{r}</title></rect>'
        )
        svg.append(
            '<path d="'
            + " ".join(
                f"M{w - a:.3f} {h - b:.3f}h.01"
                for p in f["pads"]
                if p["paste"]
                for a, b in [p["xy"]]
            )
            + f'" stroke="{gold}" stroke-linecap="round" stroke-width=".46"/>'
        )
        if r in ("J6", "J201"):
            a, b = next(p["xy"] for p in f["pads"] if p["n"] == "1")
            dot(w - a, h - b, 0.68, "#ff8150")
            label(w - (x + u) / 2, (y + v) / 2 + 0.66, 1.9, r, 700, "middle", "#ffffff")
    svg.append(
        '<path d="M0 117h6" stroke="#fd8248" stroke-width=".7" stroke-dasharray="1 .4"/>'
    )
    label(8, 118, 3, "Trim flush", 700)
    dot(34, 117, 0.75, "#ff8150")
    label(36, 118, 3, "REF3 pin 1", 700)
    label(
        w, 118, 3, "Grey areas are sacrificial. Keep the coloured boards.", 500, "end"
    )
    label(
        0,
        125,
        3.1,
        "Support both sides. Cut at the perforations before fitting hardware. Avoid bending near capacitors.",
        600,
    )
    label(
        0,
        130,
        2.8,
        "The placement file uses top-view coordinates. Load it unchanged. Confirm pin 1 in the assembly preview.",
    )
    path.write_text("\n".join(svg + ["</svg>", ""]))
