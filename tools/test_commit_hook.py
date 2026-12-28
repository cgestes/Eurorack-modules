"""Turn on the commit hook, so a new clone needs no setup."""

import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ".githooks"


def config(*args):
    return subprocess.run(
        ["git", "config", *args], cwd=ROOT, capture_output=True, text=True
    )


class CommitHook(unittest.TestCase):
    def test_hook_can_run(self):
        # Git skips a hook that is not executable.
        self.assertTrue(os.access(ROOT / FOLDER / "pre-commit", os.X_OK))

    @unittest.skipIf(os.environ.get("CI"), "Nobody commits from CI")
    def test_hook_is_on(self):
        # Git never turns on hooks from a clone, so the first test run does it.
        # A folder the owner has already chosen is left alone.
        if config("--get", "core.hooksPath").returncode == 1:
            result = config("--local", "core.hooksPath", FOLDER)
            self.assertEqual(result.returncode, 0, result.stderr)
            print(f"Commit hook turned on: {FOLDER}/pre-commit")


if __name__ == "__main__":
    unittest.main()
