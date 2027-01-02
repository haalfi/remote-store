#!/usr/bin/env python3
"""How stable is the first query of ``phase0.py``, the close sweep of ``sdd/BACKLOG.md``?

Run from the repo root: ``python sdd/rfcs/rfc-0032/close_sweep.py [<rg binary> ...]``
(default ``rg``). One ``phase0.py`` run scores each query once; this repeats the close
sweep 200 times per case, with and without ``.ignore`` and with and without ``-j1``, in a
temporary clone. Every run should find the sentinel without ``.ignore`` and miss it with
it, and none should be empty: the sweep has other hits either way.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from phase0 import HIDDEN, QUERIES, SENTINEL  # noqa: E402

RUNS = 200


def main(binaries: list[str]) -> int:
    sweep = QUERIES[0]
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "clone"
        subprocess.run(["git", "clone", "--quiet", "--shared", ".", str(repo)], check=True)
        (repo / SENTINEL).write_text(f"# {sweep.sentinel}\n", encoding="utf-8", newline="\n")
        paths = [p for r in sweep.roots for p in (sorted(x.name for x in repo.glob(r)) if "*" in r else [r])]
        ignore = repo / ".ignore"
        for rg in binaries:
            version = subprocess.run([rg, "--version"], capture_output=True, text=True, check=True).stdout.split()[1]
            for hide in (False, True):
                if hide:
                    ignore.write_text("\n".join(f"/{h}" for h in HIDDEN) + "\n", encoding="utf-8", newline="\n")
                for threads in ((), ("-j1",)):
                    command = [rg, "--no-config", "--files-with-matches", *threads, "-e", sweep.args[-1], "--", *paths]
                    found = empty = 0
                    for _ in range(RUNS):
                        hits = subprocess.run(command, cwd=repo, capture_output=True, text=True).stdout.splitlines()
                        found += SENTINEL in hits
                        empty += not hits
                    case = f"{'with' if hide else 'without'} .ignore, {'-j1' if threads else 'default threads'}"
                    print(
                        f"rg {version}, {case}: "
                        f"sentinel found in {found}, output empty in {empty}, of {RUNS} runs"
                    )
            ignore.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["rg"]))
