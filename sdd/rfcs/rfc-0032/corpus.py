#!/usr/bin/env python3
"""Derivation for RFC-0032 § Motivation: the shape of the repo's agent-facing corpus.

Run from the repo root: ``python sdd/rfcs/rfc-0032/corpus.py``. Prints one
``key: value`` line per figure the RFC cites as ``[corpus: key]``.

* ``volume``: Markdown and YAML files (``.md``, ``.yml``, ``.yaml``) outside
  ``src/``, ``tests/`` and untracked tool folders, counted by whitespace-split
  words. ``volume_by_area`` groups them by their first two path segments under
  ``sdd/``, ``.claude/`` and ``docs-src/``, by their first segment elsewhere.
* ``claude_md_fanout``: distinct repo files ``CLAUDE.md`` links to (Markdown
  link targets plus backticked ``sdd/`` or ``.claude/`` ``.md`` paths), and the
  words they hold.
* ``adr_status``: the first word of the ``Status`` row of each ADR's status
  table. ``audits_without_status``: audits with no status field (a
  ``## Status`` heading, a ``**Status:**`` field or a ``Status:`` line).
  ``research_status_values``: distinct first words after a ``**Status:**``
  field in research documents.
* ``amending_records``: RFCs and ADRs with a line containing "Amends" or
  "amends" that names another RFC or ADR; ``most_amended``: the records those
  lines name, by count of naming records. A heuristic over prose, stated as
  one: a record that amends without the word, or names a record on a later
  line, is missed. ``amended_by_notes``: ADRs and RFCs holding a hand-written
  note, and the notes they hold: an italic or bold ``*Amended by`` (ADRs, at
  the amended clause) or a line opening ``Amended by [`` (RFCs, in their Status
  section). A prose mention such as an "Amended by RFC-0025" line is not a note.
* ``budget_raises``: entries in ``sdd/process-budget.json`` ``raises``, the
  first ``from`` and the last ``to``; ``budget_raises_citing_review``: those
  whose ``reason`` contains the word "review" or "round".
* ``done_register_trace_links``: Markdown links into ``traces/`` in
  ``sdd/BACKLOG-DONE.md``.
* ``rg_in_scripts_and_ci``: ``.py``, ``.sh`` and YAML files under ``scripts/``
  and ``.github/`` in which ``rg`` stands as a word between quotes, brackets,
  backticks or whitespace, split by whether the line is a ``#`` comment: a
  line outside a comment is a command that would read ``.ignore``.

This RFC's own files (``sdd/rfcs/rfc-0032*``) and the trace of the work that
wrote it (``SELF_TRACE``) are left out of every count, so the figures describe
the corpus the RFC is about, not the RFC.
"""

from __future__ import annotations

import glob
import json
import os
import re
from collections import Counter
from pathlib import Path

SELF = "sdd/rfcs/rfc-0032"
SELF_TRACE = "sdd/traces/bk-513-rules-and-experience-rfc.yml"

SKIP_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    "site",
    "__pycache__",
    "tmp",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
}
SKIP_TOP = {"src", "tests"}
EXTS = {".md", ".yml", ".yaml"}


def read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def words(path: str) -> int:
    return len(read(path).split())


def area(rel: str) -> str:
    parts = rel.split("/")
    if parts[0] in ("sdd", ".claude", "docs-src") and len(parts) > 2:
        return "/".join(parts[:2])
    return parts[0] if len(parts) > 1 else rel


def volume() -> None:
    files = 0
    total = 0
    by_area: Counter[str] = Counter()
    largest: list[tuple[int, str]] = []
    for dirpath, dirnames, filenames in os.walk("."):
        rel_dir = os.path.relpath(dirpath, ".").replace(os.sep, "/")
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not (rel_dir == "." and d in SKIP_TOP)]
        for name in filenames:
            if os.path.splitext(name)[1] not in EXTS:
                continue
            rel = os.path.normpath(os.path.join(rel_dir, name)).replace(os.sep, "/")
            if rel.startswith(SELF) or rel == SELF_TRACE:
                continue
            n = words(rel)
            files += 1
            total += n
            by_area[area(rel)] += n
            largest.append((n, rel))
    print(f"volume: {files} files, {total} words")
    print("volume_by_area: " + ", ".join(f"{k} {v}" for k, v in by_area.most_common(10)))
    print("largest_files: " + ", ".join(f"{p} {n}" for n, p in sorted(largest, reverse=True)[:5]))


def claude_md_fanout() -> None:
    text = read("CLAUDE.md")
    links = set(re.findall(r"\]\(([^)#\s]+)", text))
    links |= set(re.findall(r"`((?:sdd|\.claude)/[^` ]+\.md)`", text))
    links = {link for link in links if not link.startswith("http") and os.path.isfile(link)}
    print(f"claude_md_fanout: {len(links)} files, {sum(words(p) for p in links)} words")


def status() -> None:
    adr: Counter[str] = Counter()
    for path in glob.glob("sdd/adrs/0*.md"):
        m = re.search(r"^\|\s*Status\s*\|\s*([A-Za-z]+)", read(path), re.M)
        adr[m.group(1).lower() if m else "(none)"] += 1
    print("adr_status: " + ", ".join(f"{k} {v}" for k, v in adr.most_common()))
    audits = glob.glob("sdd/audits/audit-*.md")
    field = re.compile(r"(?im)^(?:## Status|\*\*Status:?\*\*|Status:)")
    missing = sum(1 for p in audits if not field.search(read(p)))
    print(f"audits_without_status: {missing} of {len(audits)}")
    values = set()
    for path in glob.glob("sdd/research/*.md"):
        m = re.search(r"\*\*Status:\*\*\s*([A-Za-z-]+)", read(path)[:4000])
        if m:
            values.add(m.group(1).lower())
    print(f"research_status_values: {len(values)} distinct")


def amendments() -> None:
    targets: Counter[str] = Counter()
    amending = 0
    for path in glob.glob("sdd/rfcs/rfc-*.md") + glob.glob("sdd/adrs/0*.md"):
        if path.replace(os.sep, "/").startswith(SELF):
            continue
        text = read(path)
        lines = re.findall(r"[^\n]*\b[Aa]mends\b[^\n]*", text)
        named = set(re.findall(r"(?:RFC|ADR)-\d{4}", " ".join(lines)))
        base = os.path.basename(path)
        self_id = ("RFC-" + base[4:8]) if base.startswith("rfc-") else ("ADR-" + base[:4])
        named.discard(self_id)
        if named:
            amending += 1
            targets.update(named)
    print(f"amending_records: {amending}")
    print("most_amended: " + ", ".join(f"{k} {v}" for k, v in targets.most_common(5)))
    notes: Counter[str] = Counter()
    note = re.compile(r"\*Amended by\b|^Amended by \[", re.M)
    for kind, pattern in (("ADRs", "sdd/adrs/0*.md"), ("RFCs", "sdd/rfcs/rfc-*.md")):
        for path in glob.glob(pattern):
            if path.replace(os.sep, "/").startswith(SELF):
                continue
            n = len(note.findall(read(path)))
            if n:
                notes[kind + " files"] += 1
                notes[kind + " notes"] += n
    print("amended_by_notes: " + ", ".join(f"{k} {v}" for k, v in sorted(notes.items())))


def budget() -> None:
    data = json.loads(read("sdd/process-budget.json"))
    raises = data.get("raises", [])
    print(f"budget_raises: {len(raises)}, from {raises[0]['from']} to {raises[-1]['to']}, total now {data['total']}")
    review = sum(1 for r in raises if re.search(r"(?i)\breview\b|\bround\b", r.get("reason", "")))
    print(f"budget_raises_citing_review: {review} of {len(raises)}")


def links_and_tools() -> None:
    trace_links = re.findall(r"\]\(traces/[^)]+\.yml\)", read("sdd/BACKLOG-DONE.md"))
    print(f"done_register_trace_links: {len(trace_links)}")
    rg = re.compile(r"""(?:^|[\s"'\[(`])rg(?:[\s"',\])`]|$)""", re.M)
    runs, comments = set(), set()
    for root in ("scripts", ".github"):
        for dirpath, _dirnames, filenames in os.walk(root):
            for name in filenames:
                path = os.path.join(dirpath, name).replace(os.sep, "/")
                if not name.endswith((".py", ".sh", ".yml", ".yaml")):
                    continue
                for line in read(path).splitlines():
                    if rg.search(line):
                        (comments if line.lstrip().startswith("#") else runs).add(path)
    print(f"rg_in_scripts_and_ci: {len(runs)} files outside comments; in comments only: {sorted(comments - runs)}")


if __name__ == "__main__":
    volume()
    claude_md_fanout()
    status()
    amendments()
    budget()
    links_and_tools()
