"""Generate stand-alone black-mask blanks for JLCPCB and a shared test coupon."""

import argparse
import json
import shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from artwork import ROOT
from boards import COUPON, JLCPCB, PANELS, RELIEF
from build import digest, one
from sizes import DESIGNS
from verify import require

VARIANTS = {"01-hatch": JLCPCB, "03-relief": RELIEF}
BLANKS = (*DESIGNS, *PANELS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "jlcpcb")
    parser.add_argument("--only", nargs="+", choices=(*BLANKS, COUPON))
    parser.add_argument("--variant", choices=VARIANTS)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Verify existing releases and refresh their indexes",
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--kicad-cli",
        default=shutil.which("kicad-cli")
        or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",
    )
    args = parser.parse_args()
    variants = [args.variant] if args.variant else list(VARIANTS)
    jobs = [
        (variant, name, VARIANTS[variant])
        for name in BLANKS
        for variant in variants
        if not args.only or name in args.only
    ]
    if not args.only or COUPON in args.only:
        jobs.insert(0, ("sample", COUPON, JLCPCB))

    if not args.check_only:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            pending = {
                pool.submit(
                    one, name, args.kicad_cli, args.output / variant, fab
                ): f"{variant}/{name}"
                for variant, name, fab in jobs
            }
            errors = []
            for result in as_completed(pending):
                if exc := result.exception():
                    errors.append(pending[result])
                    print("Failed", pending[result], exc, exc.__cause__, flush=True)
            require(not errors, "Build failed for " + ", ".join(errors))

    for variant in {v for v, _, _ in jobs}:
        release = args.output / variant
        names = [COUPON] if variant == "sample" else BLANKS
        fab = VARIANTS.get(variant, JLCPCB)
        receipts = {}
        for name in names:
            report = release / name / "checks.json"
            if not report.is_file() and args.only and name not in args.only:
                continue
            receipt = json.loads(report.read_text())
            rev = fab.revision_for(name)
            require(
                receipt["zip_sha256"]
                == digest(release / "production" / f"{name}-rev{rev}.zip"),
                name + " ZIP changed",
            )
            require(
                receipt["kicad_pcb_sha256"]
                == digest(release / name / f"{name}.kicad_pcb"),
                name + " board changed",
            )
            require(
                receipt["drc_violations"] == receipt["unconnected_items"] == 0,
                name + " failed DRC",
            )
            receipts[name] = receipt
        print(f"Verified {len(receipts)} boards and ZIPs in {variant}")
        (release / "checks.json").write_text(json.dumps(receipts, indent=2) + "\n")


if __name__ == "__main__":
    main()
