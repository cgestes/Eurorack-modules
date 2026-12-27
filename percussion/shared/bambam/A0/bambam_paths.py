"""Both bench projects use the same generator, connector map and tests."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def project(name):
    module = {"Core": "bambam", "Fracas": "fracas"}[name]
    return ROOT / "percussion/modules" / module / "hardware" / HERE.name
