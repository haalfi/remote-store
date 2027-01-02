#!/usr/bin/env python3
"""Phase 0's test of RFC-0032: does ``.ignore`` over traces and decision logs break a prescribed search?

Run from the repo root: ``python sdd/rfcs/rfc-0032/phase0.py``. It needs ``rg`` and
``git``, clones ``HEAD`` into a temporary folder and works only there, so neither a
sentinel nor an ``.ignore`` reaches this checkout. The RFC's § Phase 0's test states
the rule; this file holds the query set, committed before its first run.

Query set
---------
Every search ``CLAUDE.md``, a process doc in ``sdd/*.md``, a skill or an agent file tells
its reader to run and whose root holds ``sdd/traces/`` or ``sdd/decisions/``. Found by
reading each line of::

    git grep -n -i -w -E 'rg|grep|search|searches|searching|sweep|find' -- CLAUDE.md \\
        ':(glob)sdd/*.md' ':(exclude)sdd/BACKLOG-DONE.md' ':(exclude)sdd/GATE-INVENTORY.md' \\
        .claude/agents .claude/output-styles .claude/skills

Left out, with the reason:

* no pattern or root to run: ``CLAUDE.md`` principle 2, ``/rvw-pr`` § Search discipline, the
  sweeps of ``/fix-pr``, ``/ship`` and ``/orchestrate`` ("coverage, not a grep");
* a listing by file name, which ``.ignore`` does not reach: ``/pr``'s ``find sdd/traces``;
* a root without either folder: the greps of ``TESTING.md`` and ``TESTING-RUNBOOK.md``,
  ``/ship``'s ``backlog-find``, and every search outside the repo;
* evidence an item states about itself, not an instruction: the ``rg`` and Grep derivations
  in ``BACKLOG.md``'s items.

Each query is run with the flags its text names. Grep is run as ``rg --hidden``, which is
how Claude Code's Grep treats hidden files. A placeholder is filled by a rule, not a choice:
``<ID>`` is the first entry of ``BACKLOG-DONE.md`` § Absorbed at the commit that added this file.

Output
------
``share``: files the query hits in the two folders, of all files it hits, before any
sentinel exists (0 when it hits none). ``control`` and ``scored``: whether the sentinel is
found without and with ``.ignore``. ``fixed``: the same with ``.ignore`` after the fix the
prescribing text would get. Then the three stop conditions.

Bounds: it scores what the rules text prescribes, not what an agent searches unprompted; one
pattern per query stands for every value a reader would use.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from statistics import median

HIDDEN = ("sdd/traces/", "sdd/decisions/")
SENTINEL = "sdd/traces/zz-phase0-sentinel.yml"
CLOSED_ID = "BUG-346"
LEAK_TYPES = ("md", "py", "sh", "yml", "dfy", "tla")
LEAK_PATTERN = r"See memory |captured as `[^`]+\.md`|[A-Z]:\\[A-Za-z&&[^nrt]]|~/\.claude|\.claude/projects"
FLOOR_EXCLUDED = (
    "CHANGELOG.md", "DEVELOPMENT_STORY.md", "docs-src/reference/migration.md", "sdd/BACKLOG-DONE.md",
    "sdd/backlog/**", "sdd/research/**", "sdd/traces/**", "tests/**",
)  # fmt: skip
MAX_MISSES = 1
MIN_MEDIAN_SHARE = 0.25


@dataclass(frozen=True)
class Query:
    name: str
    source: str
    args: tuple[str, ...]
    roots: tuple[str, ...]
    sentinel: str | None = None  # text a hit must find; None when the task excludes the folders
    fix_args: tuple[str, ...] = ()
    fix_roots: tuple[str, ...] = ()


_leak_globs = tuple(a for t in LEAK_TYPES for a in ("--glob", f"*.{t}"))
_floor_globs = tuple(a for p in FLOOR_EXCLUDED for a in ("--glob", f"!{p}"))

QUERIES = (
    Query(
        "close sweep",
        "sdd/BACKLOG.md § How this file works, Completing work",
        ("-n", CLOSED_ID),
        ("sdd", ".claude", "scripts", "docs-src", "tests", "*.md"),
        sentinel=f"{CLOSED_ID} is tracked",
        fix_args=("--no-ignore-dot",),
    ),
    Query(
        "local-machine reference",
        "sdd/CLAUDE-REFERENCE.md, Local-machine reference row and gate (Grep)",
        ("--hidden", *_leak_globs, LEAK_PATTERN),
        (".",),
        sentinel="see ~/.claude/projects/x",
        fix_roots=("sdd/traces",),
    ),
    Query(
        "authority direction",
        "sdd/CLAUDE-REFERENCE.md, Authority direction amended row",
        ("--no-ignore", "--hidden", "-e", "code is wrong", "-e", "spec is source of truth"),
        ("CLAUDE.md", ".claude/", "sdd/"),
    ),
    Query(
        "interpreter floor, >=",
        "sdd/CLAUDE-REFERENCE.md, Supported interpreter set row",
        ("-n", *_floor_globs, r">=\s*3\.1[0-9]"),
        (".",),
    ),
    Query(
        "interpreter floor, +",
        "sdd/CLAUDE-REFERENCE.md, Supported interpreter set row",
        ("-n", *_floor_globs, r"3\.1[0-9]\+"),
        (".",),
    ),
    Query(
        "primary Python",
        "sdd/CLAUDE-REFERENCE.md, Primary Python row (Grep)",
        ("--hidden", r"3\.13"),
        (".",),
    ),
)


def rg(repo: Path, args: tuple[str, ...], roots: tuple[str, ...]) -> set[str]:
    """Files ``rg`` reports, repo-relative; a ``*`` root is expanded as the shell would."""
    paths = [p for r in roots for p in (sorted(x.name for x in repo.glob(r)) if "*" in r else [r])]
    done = subprocess.run(
        ["rg", "--no-config", "--files-with-matches", *args, "--", *paths], cwd=repo, capture_output=True, text=True
    )
    if done.returncode not in (0, 1):
        raise SystemExit(f"rg failed: {done.stderr}")
    return {line.removeprefix("./") for line in done.stdout.splitlines()}


def main() -> int:
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "clone"
        subprocess.run(["git", "clone", "--quiet", "--shared", ".", str(repo)], check=True)
        print(f"commit: {head}")
        shares, misses, unfixed = [], [], []
        for q in QUERIES:
            hits = rg(repo, _run_args(q), q.roots)
            inside = {h for h in hits if h.startswith(HIDDEN)}
            shares.append(len(inside) / len(hits) if hits else 0.0)
            print(f"share: {q.name}: {len(inside)} of {len(hits)} files, {shares[-1]:.0%}")
        for q in QUERIES:
            if q.sentinel is None:
                continue
            (repo / SENTINEL).write_text(f"# {q.sentinel}\n", encoding="utf-8", newline="\n")
            control = SENTINEL in rg(repo, _run_args(q), q.roots)
            (repo / ".ignore").write_text("\n".join(f"/{h}" for h in HIDDEN) + "\n", encoding="utf-8", newline="\n")
            scored = SENTINEL in rg(repo, _run_args(q), q.roots)
            fixed = SENTINEL in rg(repo, (*q.fix_args, *_run_args(q)), (*q.roots, *q.fix_roots))
            (repo / ".ignore").unlink()
            (repo / SENTINEL).unlink()
            print(f"reach: {q.name}: control {control}, scored {scored}, fixed {fixed}")
            if not control:
                raise SystemExit(f"{q.name}: not a valid query, its control run misses the sentinel")
            if not scored:
                misses.append(q.name)
                if not fixed:
                    unfixed.append(q.name)
    mid = median(shares)
    stops = (
        (len(misses) > MAX_MISSES, f"1. more than {MAX_MISSES} query misses: {len(misses)} ({', '.join(misses)})"),
        (bool(unfixed), f"2. a fixed query still misses: {', '.join(unfixed) or 'none'}"),
        (mid < MIN_MEDIAN_SHARE, f"3. median share under {MIN_MEDIAN_SHARE:.0%}: {mid:.1%}"),
    )
    for holds, text in stops:
        print(f"stop condition {text}: {'HOLDS' if holds else 'does not hold'}")
    print(f"verdict: .ignore {'does not ship' if any(h for h, _ in stops) else 'ships'}")
    return 0


def _run_args(q: Query) -> tuple[str, ...]:
    """The query's flags, its pattern passed by ``-e`` so the ``--`` before the paths is unambiguous."""
    return q.args if "-e" in q.args else (*q.args[:-1], "-e", q.args[-1])


if __name__ == "__main__":
    sys.exit(main())
