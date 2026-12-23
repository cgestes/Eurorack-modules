"""Static side-specific assembly maps. Bottom is mirrored, text remains readable."""

from html import escape

from carrier import OUT, REV, SINGLE, H, W, X, Y
from pricing import ECONOMIC


def draw(name, parts):
    panels = []
    colors = ["#d0e9ed", "#ffe0ac", "#e0dafa"]

    def caption(x, y, size, msg, weight=500, extra=""):
        return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" {extra}>{escape(str(msg))}</text>'

    for i, side in enumerate(("Top", "Bottom")):
        panel = [f'<g transform="translate({5 + i * (W + 7)} 19)">']
        counts = [0, 0, 0]

        def mx(x, i=i):
            return W - x if i else x

        panel.append(
            caption(
                0,
                -2.05,
                1.58,
                side.upper() + ("   /   REAR VIEW" if i else "   /   FRONT VIEW"),
                700,
            )
        )
        panel.append(
            f'<rect width="{W}" height="{H}" fill="white" stroke="#1d3938" stroke-width=".13"/>'
        )
        if REV == "P4":
            from layout import MOUNTS, POS

            for x, y in MOUNTS:
                panel.append(
                    f'<circle cx="{mx(x + POS[0] - X):.3f}" cy="{y + POS[1] - Y:.3f}" '
                    'r="1.1" fill="#e1e8e8" stroke="#1d3938" stroke-width=".13"/>'
                )
        for r in parts:
            if r["side"] != side:
                continue
            ref = r["ref"]
            value = r["value"]
            category = 2 if not r["auto"] else int(side != ECONOMIC[name])
            if SINGLE and not r["auto"]:
                category = 1 if r["smd"] else 2
            counts[category] += 1
            left, top, right, bottom = r["box"]
            width = right - left
            height = bottom - top
            x = mx((left + right) / 2)
            y = (top + bottom) / 2
            panel.append(f"<g><title>{ref} · {escape(value)} · {escape(r['foot'])}</title>")
            panel.append(
                f'<rect x="{x - width / 2:.4f}" y="{top}" width="{width:.4f}" height="{height:.4f}" rx=".085" fill="{colors[category]}" stroke="#3b525a" stroke-width=".041"/>'
            )
            for k, px, py, u, v, U, V in r["pads"]:
                if not k:
                    continue
                if (
                    k == "1"
                    and ref.startswith(("U", "D", "Q", "C71", "J", "RV", "SW"))
                    and (not ref.startswith("C") or ref in ["C712", "C715"])
                ):
                    rad = 0.085 if "LED" in r["foot"] else min(0.33, 0.31 * min(U - u, V - v))
                    panel.append(
                        f'<circle cx="{mx(px):.4f}" cy="{py}" r="{rad:.4f}" fill="#b62923"/>'
                    )
                elif not r["smd"] or ref.startswith("U"):
                    panel.append(
                        f'<circle cx="{mx(px):.4f}" cy="{py}" r="{min(0.19, 0.27 * min(U - u, V - v)):.4f}" fill="#91a2ae"/>'
                    )
            long = max(width, height)
            short = min(width, height)
            size = min(1.0, short * 0.44, long * 0.35)
            label = (
                value.replace(" / 0.5W", " / ½W")
                .replace(" C0G", "")
                .replace(" X7R", "")
                .replace(" Elec", "")
            )
            limit = min(long * 0.81, 12)
            if ref.startswith("U"):
                limit = min(long * 0.62, 8)
            if "LED" in r["foot"]:
                limit = long * 0.58
            panel.append(
                f'<g transform="translate({x:.5f} {y:.5f}) rotate({-90 if height > width else 0})" text-anchor="middle">'
            )
            for text, fs, dy, weight in [
                (ref, size, -0.11 * size, 700),
                (label, size * 0.83, 0.81 * size, 500),
            ]:
                length = min(limit, 0.60 * len(text) * fs)
                panel.append(
                    caption(
                        0,
                        round(dy, 4),
                        round(fs, 4),
                        text,
                        weight,
                        f'textLength="{length:.4f}" lengthAdjust="spacingAndGlyphs"',
                    )
                )
            panel.append("</g></g>")
        panel.append(caption(W, -2.12, 1.0, f"{sum(counts)} parts", 600, 'text-anchor="end"'))
        panel.append("</g>")
        panels.append("".join(panel))
    doc = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="232mm" height="280mm" viewBox="0 0 116 140" font-family="Helvetica,Arial,sans-serif" fill="#192d39">',
        '<rect width="116" height="140" fill="#f3f5f4"/>',
        caption(5, 6.6, 3.2, "Doseur   /   " + name, 700),
        caption(
            111,
            6.45,
            1.4,
            ("P4 R3" if REV == "P4" else REV) + "     /     ASSEMBLY MAP",
            700,
            'text-anchor="end"',
        ),
    ]
    for x, label, col in zip(
        [5, 36, 81],
        ["Economic SMT", "Hand-fit SMT", "Hand-fit through-hole"]
        if SINGLE
        else [
            "Both assembly tiers",
            "Standard only · hand-fit on Economic",
            "Always hand-fit",
        ],
        colors,
    ):
        doc.append(
            f'<rect x="{x}" y="10" width="2.2" height="1.6" fill="{col}" stroke="#3b525a" stroke-width=".08"/>'
        )
        doc.append(caption(x + 3.1, 11.38, 1.31, label))
    doc.extend(panels)
    doc.append('<circle cx="5.6" cy="133.6" r=".55" fill="#b62923"/>')
    doc.append(
        caption(
            7,
            134,
            1.21,
            "Pin 1, LED cathode or electrolytic positive. Inspect package markings before reflow.",
        )
    )
    doc.append(
        caption(
            5,
            137,
            1.08,
            "View from the fitted side. Rails omitted. Pad dots and body limits are schematic. Use the BOM for full ratings.",
        )
    )
    doc.append("</svg>")
    (OUT / name / (name + "-assembly.svg")).write_text("\n".join(doc))
