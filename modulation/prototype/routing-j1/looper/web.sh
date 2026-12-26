#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p build
"${WASM_CXX:-/opt/homebrew/opt/llvm/bin/clang++}" --target=wasm32 -std=c++17 -Oz -fno-exceptions -fno-rtti -ffreestanding -nostdlib -Wl,--no-entry,--export-all,--export-memory,--strip-all web.cpp -o build/gesture.wasm
python3 embed.py
