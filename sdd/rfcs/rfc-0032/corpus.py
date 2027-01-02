#!/usr/bin/env python3
"""Derivation for RFC-0032 § Motivation: the shape of the repo's agent-facing corpus.

Run from the repo root: ``python sdd/rfcs/rfc-0032/corpus.py``. Prints one
``key: value`` line per figure the RFC cites as ``[corpus: key]``. Every count
reads the files ``git ls-files`` lists, so an untracked file in the checkout
(a worktree under ``.claude/``, a build folder, a venv) never changes a figure.

* ``volume``: tracked Markdown and YAML files (``.md``, ``.yml``, ``.yaml``)
  outside ``src/`` and ``tests/``, counted by whitespace-split words.
  ``volume_by_area`` groups them by their first two path segments under
  ``sdd/``, ``.claude/`` and ``docs-src/``, by their first segment elsewhere.
* ``claude_md_fanout``: distinct tracked files ``CLAUDE.md`` links to (Markdown
  link targets plus backticked ``sdd/`` or ``.claude/`` ``.md`` paths), and the
  words they hold.
* ``adr_status``: the first word of the ``Status`` row of each ADR's status
  table. ``audits_without_status``: audits with no status field (a
  ``## Status`` heading, a ``**Status:**`` field or a ``Status:`` line).
  ``research_status_values``: distinct first words after a ``**Status:**``
  field, over the research documents D2 defines: each top-level
  ``research-*.md``, and each subfolder's ``report.md`` or else ``README.md``.
  ``research_documents`` prints the count of each kind and names the
  subfolders with neither file, which are not counted.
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
* ``rg_in_scripts_and_ci``: tracked ``.py``, ``.sh`` and YAML files under
  ``scripts/`` and ``.github/`` in which ``rg`` stands as a word between
  quotes, brackets, backticks or whitespace, split by whether the line is a
  ``#`` comment: a line outside a comment is a command that would read
  ``.ignore``.
* ``schema_path_references``: tracked files outside ``sdd/traces/`` naming
  ``traces/_schema.yml``, and the occurrences, split three ways: files a
  Phase 0 move edits; files kept as written (``KEPT``: research, audits,
  decision logs, ADRs, the done register, the development story); and RFCs,
  whose body Open Question 2 decides.
* ``unclassed_paths``: tracked top-level and ``sdd/`` entries that neither the
  D1 map (``RULES``, ``EXPERIENCE``) nor its outside list (``OUTSIDE``) names.
  ``none`` is the expected line; a path added later shows up here.

This RFC's own files (``sdd/rfcs/rfc-0032*``), and the trace and decision log
of the work that wrote it (``SELF_RECORDS``), are left out of every count, so
the figures describe the corpus the RFC is about, not the RFC.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
from collections import Counter
from functools import cache
from pathlib import Path

SELF = "sdd/rfcs/rfc-0032"
SELF_RECORDS = {
    "sdd/traces/bk-513-rules-and-experience-rfc.yml",
    "sdd/decisions/0c67f6d6-139f-5ad4-b0a3-36eba576abb8.jsonl",
}
EXTS = {".md", ".yml", ".yaml"}

# The D1 class map as path prefixes ("x/" a folder, else one file); sdd/*.md is matched in classed().
RULES = (
    "sdd/specs/", "sdd/adrs/", "sdd/rfcs/", "sdd/observe/", "sdd/formal/", "sdd/backlog/", "sdd/templates/",
    "sdd/process-budget.json", "CLAUDE.md", "CONTRIBUTING.md", "FEATURES.md", "CHANGELOG.md", ".claude/",
    ".github/PULL_REQUEST_TEMPLATE.md",
)  # fmt: skip
EXPERIENCE = ("sdd/traces/", "sdd/decisions/", "sdd/research/", "sdd/audits/", "sdd/BACKLOG-DONE.md",
              "DEVELOPMENT_STORY.md")  # fmt: skip
OUTSIDE = (
    "src/", "tests/", "scripts/", "docs-src/", "examples/", "benchmarks/", "infra/", "packaging/", "assets/",
    ".github/", ".githooks/", "sdd/backlogid.json", "README.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "LICENSE",
    "CITATION.cff", "pyproject.toml", ".pre-commit-config.yaml", "mkdocs.yml", ".readthedocs.yaml", "codecov.yml",
    "context7.json", ".python-version", ".editorconfig", ".gitattributes", ".gitignore", ".test_durations_pass1",
)  # fmt: skip
# Records the process keeps as written: a Phase 0 path change does not edit them.
KEPT = ("sdd/research/", "sdd/audits/", "sdd/decisions/", "sdd/adrs/", "sdd/BACKLOG-DONE.md", "DEVELOPMENT_STORY.md")


@cache
def tracked_files() -> tuple[str, ...]:
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout
    paths = (p for p in out.decode("utf-8").split("\0") if p)
    return tuple(p for p in paths if not p.startswith(SELF) and p not in SELF_RECORDS and os.path.isfile(p))


def under(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(path.startswith(p) if p.endswith("/") else path == p for p in prefixes)


def classed(path: str) -> bool:
    top_sdd_md = path.startswith("sdd/") and path.count("/") == 1 and path.endswith(".md")
    return top_sdd_md or under(path, RULES + EXPERIENCE + OUTSIDE)


def tracked(pattern: str) -> list[str]:
    """Tracked files matching a glob, where ``*`` does not cross a ``/``."""
    rx = re.compile(fnmatch.translate(pattern).replace(".*", "[^/]*"))
    return sorted(p for p in tracked_files() if rx.match(p))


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
    total = 0
    by_area: Counter[str] = Counter()
    largest: list[tuple[int, str]] = []
    files = [p for p in tracked_files() if os.path.splitext(p)[1] in EXTS and p.split("/")[0] not in ("src", "tests")]
    for rel in files:
        n = words(rel)
        total += n
        by_area[area(rel)] += n
        largest.append((n, rel))
    print(f"volume: {len(files)} files, {total} words")
    print("volume_by_area: " + ", ".join(f"{k} {v}" for k, v in by_area.most_common(10)))
    print("largest_files: " + ", ".join(f"{p} {n}" for n, p in sorted(largest, reverse=True)[:5]))


def claude_md_fanout() -> None:
    text = read("CLAUDE.md")
    links = set(re.findall(r"\]\(([^)#\s]+)", text))
    links |= set(re.findall(r"`((?:sdd|\.claude)/[^` ]+\.md)`", text))
    links = {link for link in links if link in tracked_files()}
    print(f"claude_md_fanout: {len(links)} files, {sum(words(p) for p in links)} words")


def research_documents() -> tuple[list[str], list[str]]:
    """Research documents, and the subfolders with no entry file."""
    docs = tracked("sdd/research/research-*.md")
    folders = sorted({p.split("/")[2] for p in tracked_files() if p.startswith("sdd/research/") and p.count("/") >= 3})
    no_entry = []
    for folder in folders:
        entries = [f"sdd/research/{folder}/{e}" for e in ("report.md", "README.md")]
        found = [p for p in entries if p in tracked_files()]
        if found:
            docs.append(found[0])
        else:
            no_entry.append(folder)
    return docs, no_entry


def status() -> None:
    adr: Counter[str] = Counter()
    for path in tracked("sdd/adrs/0*.md"):
        m = re.search(r"^\|\s*Status\s*\|\s*([A-Za-z]+)", read(path), re.M)
        adr[m.group(1).lower() if m else "(none)"] += 1
    print("adr_status: " + ", ".join(f"{k} {v}" for k, v in adr.most_common()))
    audits = tracked("sdd/audits/audit-*.md")
    field = re.compile(r"(?im)^(?:## Status|\*\*Status:?\*\*|Status:)")
    missing = sum(1 for p in audits if not field.search(read(p)))
    print(f"audits_without_status: {missing} of {len(audits)}")
    docs, no_entry = research_documents()
    top = sum(1 for p in docs if p.count("/") == 2)
    print(
        f"research_documents: {len(docs)} ({top} top-level files, {len(docs) - top} folders); no entry file: {no_entry}"
    )
    values = set()
    for path in docs:
        m = re.search(r"\*\*Status:\*\*\s*([A-Za-z-]+)", read(path)[:4000])
        if m:
            values.add(m.group(1).lower())
    print(f"research_status_values: {len(values)} distinct")


def amendments() -> None:
    targets: Counter[str] = Counter()
    amending = 0
    for path in tracked("sdd/rfcs/rfc-*.md") + tracked("sdd/adrs/0*.md"):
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
        for path in tracked(pattern):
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
    for path in tracked_files():
        if path.split("/")[0] not in ("scripts", ".github") or not path.endswith((".py", ".sh", ".yml", ".yaml")):
            continue
        for line in read(path).splitlines():
            if rg.search(line):
                (comments if line.lstrip().startswith("#") else runs).add(path)
    print(f"rg_in_scripts_and_ci: {len(runs)} files outside comments; in comments only: {sorted(comments - runs)}")
    refs = {p: read(p).count("traces/_schema.yml") for p in tracked_files() if not p.startswith("sdd/traces/")}
    refs = {p: n for p, n in refs.items() if n}
    groups = {"edited": {}, "kept as written": {}, "RFCs (Open Question 2)": {}}
    for p, n in refs.items():
        key = (
            "kept as written" if under(p, KEPT) else "RFCs (Open Question 2)" if p.startswith("sdd/rfcs/") else "edited"
        )
        groups[key][p] = n
    split = "; ".join(f"{k} {len(g)} files, {sum(g.values())}" for k, g in groups.items())
    print(f"schema_path_references: {len(refs)} files, {sum(refs.values())} occurrences: {split}")
    unclassed = sorted({"/".join(p.split("/")[:2]) for p in tracked_files() if not classed(p)})
    print(f"unclassed_paths: {', '.join(unclassed) or 'none'}")


if __name__ == "__main__":
    volume()
    claude_md_fanout()
    status()
    amendments()
    budget()
    links_and_tools()
