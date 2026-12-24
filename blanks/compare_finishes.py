"""Pack the copper, exposed gold and white ink plots into an offline viewer."""

import argparse
import base64
import io
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import cairocffi as cairo

from artwork import ROOT
from boards import JLCPCB, dimensions
from build import digest
from build_jlcpcb import BLANKS, VARIANTS
from proofs import contours
from series_proofs import CATALOG
from sizes import mount_size
from verify import read_plots, require


def encode(name, face, *, back):
    """Preserve antialiasing on each material independently in R, G and B."""
    width, height, holes = dimensions(name, JLCPCB)
    scale = 23 if width < 11 else 17 if width < 42 else 11
    surface = cairo.ImageSurface(
        cairo.FORMAT_ARGB32, round(width * scale), round(height * scale)
    )
    ctx = cairo.Context(surface)
    ctx.scale(surface.get_width() / width, surface.get_height() / height)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_ADD)
    for channel, region in [
        ((1, 0, 0), face["Cu"]),
        ((0, 1, 0), face["Mask"] & face["Cu"]),
        ((0, 0, 1), face["SilkS"]),
    ]:
        ctx.set_source_rgb(*channel)
        for points in contours(region):
            ctx.move_to(*points[0])
            for point in points[1:]:
                ctx.line_to(*point)
            ctx.close_path()
        ctx.fill()
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    mw, mh = mount_size(name)
    ctx.set_line_width(mh)
    d = (mw - mh) / 2
    for x, y in holes:
        if back:
            x = width - x
        ctx.move_to(x - d, y)
        ctx.line_to(x + d, y)
    ctx.stroke()
    output = io.BytesIO()
    surface.write_to_png(output)
    return base64.b64encode(output.getvalue()).decode("ascii")


def encode_pair(args):
    folder, name, variant, fab, cache = args
    archive = folder / variant / "production" / f"{name}-rev{fab.revision_for(name)}.zip"
    report = json.loads((folder / variant / name / "checks.json").read_text())
    key = digest(archive)
    require(report["zip_sha256"] == key, name + " ZIP changed")
    path = cache / (key + ".json") if cache else None
    if path and path.is_file():
        return json.loads(path.read_text())
    with TemporaryDirectory() as tmp:
        with ZipFile(archive) as z:
            require(
                all(Path(p).name == p for p in z.namelist()), "Unexpected archive path"
            )
            z.extractall(tmp)
        faces = read_plots(Path(tmp), name, fab)
        pair = [encode(name, face, back=i == 1) for i, face in enumerate(faces)]
    if path:
        path.write_text(json.dumps(pair))
    return pair


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "jlcpcb")
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--only", nargs="+", choices=BLANKS)
    args = parser.parse_args()
    if args.cache:
        args.cache.mkdir(exist_ok=True, parents=True)
    names = sorted(args.only or BLANKS, key=lambda n: CATALOG[n][0])
    data = {
        n: {
            "hp": CATALOG[n][0],
            "front": CATALOG[n][1],
            "back": CATALOG[n][2],
            "w": dimensions(n, JLCPCB)[0],
            "variants": [],
        }
        for n in names
    }
    jobs = [
        (args.folder, n, v, fab, args.cache)
        for n in names
        for v, fab in VARIANTS.items()
    ]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for (_, name, *_), pair in zip(jobs, pool.map(encode_pair, jobs)):
            data[name]["variants"].append(pair)
    template = (ROOT / "finishes.template.html").read_text()
    (args.folder / "finishes.html").write_text(
        template.replace("/*PLATES*/", json.dumps(data))
    )


if __name__ == "__main__":
    main()
