"""Rebuild just the self-contained voice model using the local Rastouille model snapshot."""

import base64
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else base / "model"
if not (src / "voice.h").is_file():
    sys.exit("Pass the directory containing voice.h, pitch.h, ping.h and shapes.h files.")
with tempfile.TemporaryDirectory() as work:
    wasm = Path(work) / "preview.wasm"
    subprocess.run(
        [
            os.environ.get("CXX", "clang++"),
            "--target=wasm32",
            "-std=c++17",
            "-Os",
            "-ffreestanding",
            "-nostdlib",
            "-fno-exceptions",
            "-fno-rtti",
            "-I",
            str(src),
            str(base / "preview.cpp"),
            "-Wl,--no-entry,--export=__wasm_call_ctors,--export=channel,--export=project,--export=samples,--export=peak,--export=expand,--export=gates,--export-memory,--allow-undefined",
            "-o",
            str(wasm),
        ],
        check=True,
    )
    model = base64.b64encode(wasm.read_bytes()).decode()
    page = base / "Mini-Rastouille.html"
    text, n = re.subn(r"const wasm64 = '[^']*';", f"const wasm64 = '{model}';", page.read_text())
    assert n == 1
    page.write_text(text)

subprocess.run([sys.executable, str(base / "../Mini-Rastouille-X/demo.py")], check=True)
