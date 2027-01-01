"""Bundle pinned rack engines independently of the default prototype for each module."""
import argparse
import json
import re

from catalog import RACK, ROOT

PAGES = {
    "tapage-nocturne": "clocks/prototypes/Nocturne.html",
    "rastouille": "modulation/prototypes/Rastouille-X.html",
    "rastouille-j": "modulation/prototypes/Rastouille-J.html",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefixes", nargs="*")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, path in PAGES.items():
        if args.prefixes and not name.startswith(tuple(args.prefixes)):
            continue
        out = RACK / "vendor" / f"{name}.js"
        source = (ROOT / path).read_text()
        # The rack supplies its own transport audio. Omit the standalone monitor
        # and touchscreen layout from the embedded clock, including its CSS.
        if name == "tapage-nocturne":
            for left, right in [("/*", "*/"), ("<!--", "-->")]:
                start = re.escape(f"{left} STANDALONE {right}")
                end = re.escape(f"{left} END STANDALONE {right}")
                source = re.sub(start + ".*?" + end, "", source, flags=re.DOTALL)
        page = json.dumps(source, ensure_ascii=False)
        text = (f"/* Generated from {path} by rack/tools/vendor.py. */\n"
                f"RACK.vendor({json.dumps(name)}, {page});\n")
        if args.check:
            if not out.is_file() or out.read_text() != text:
                raise SystemExit(f"Run python3 rack/tools/vendor.py to update {name}")
        else:
            out.write_text(text)


if __name__ == "__main__":
    main()
