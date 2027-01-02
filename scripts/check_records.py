#!/usr/bin/env python3
"""Gate: every audit, research document and RFC says its status or what it amends, and every path has a class.

RFC-0032 D1 and D2. ``sdd/records.yml`` holds the class map (rules, experience,
outside), the status vocabulary, one record per audit and research document, and
the companion folders no script can derive. This gate fails, naming the file, on:

1. an audit or research document without an entry, or an entry without its document;
2. a status outside the vocabulary, or ``superseded`` without a successor file, or
   with successors that lead back to the document itself;
3. a research folder that is neither a document nor a companion;
4. an RFC not named ``rfc-NNNN-<slug>.md`` or without an ``Amends`` row, an
   ``Amends`` target that is no other RFC or ADR, or a number two records share;
5. a tracked path no class covers;
6. a file it reads that is not UTF-8.

It reports, without failing, an ``Amended by`` note no ``Amends`` row backs and an
``Amends`` target that carries no note: on an ADR, closing the gap edits an accepted
record, which ``sdd/000-process.md`` Rule 4 forbids until RFC-0032's Phase 3.

Authority: ``sdd/records.yml`` governs a document's status and a path's class, and
the amending record governs an amendment. A failure is fixed on the other side, or
by changing the record on purpose.

Wired into ``lint`` and, as ``check-records``, into ``docs-gate``, because a diff of
``sdd/`` alone skips CI's lint job. Run with::

    python scripts/check_records.py

Definitions
-----------
* **Research document**: a top-level ``sdd/research/research-*.md``, or a subfolder
  with a ``report.md``, or with a ``README.md`` and no top-level document linking
  into it. One entry covers a folder. Any other subfolder a top-level document links
  into is that document's companion; ``companions`` names the rest.
* **Class**: a ``CLAUDE.md`` is a rule wherever it sits. A dossier is a rule while an
  open item's ``Detail:`` line links it, else experience if the done register does.
  For any other path the most specific ``classes`` entry wins: an exact path, then a
  ``*`` pattern (which does not cross a folder), then the longest folder.

Bounds
------
* That a status is true is not checked: ``current`` claims only that nobody recorded
  a successor.
* In ``sdd/audits/`` and ``sdd/research/``, a file named outside ``audit-*.md`` or
  ``research-*.md`` is not seen as a document.
* An amendment stated only in an RFC's prose is seen only if the amended record
  carries a note. A note is seen only when the ID follows ``Amended by`` directly,
  in the italic form ADRs use or at a line start as RFCs do.
* An RFC's status term is ``check_sdd_index.py`` R3's, and an ADR's ``Amends``
  targets are ``gen_adr_digest.py``'s.
* Documents are read from the working tree, new files included; classes only for
  tracked paths, so a scratch file in one checkout does not fail.
* CI runs neither job on a diff of only new root files or folders, which no pattern
  in ``ci.yml`` matches, and the pre-commit hook skips lint on it. Only a ``lint`` or
  ``docs-gate`` run by hand fails.

Drift-gate::

    kind:       pair
    compares:   the audits, research documents and tracked paths of the repo ↔ the
        records, companions and classes of sdd/records.yml; the registry governs
    domain:     process

Drift-gate::

    kind:       rule
    rule:       every RFC's Status table has an Amends row whose targets are existing
        RFCs or ADRs
    domain:     intent
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from _trace_corpus import load_trace as load_strict_yaml  # noqa: E402
from check_repo_traps import listed_files  # noqa: E402
from gen_adr_digest import split_links, status_rows  # noqa: E402
from gen_backlogid import _DETAIL_RE  # noqa: E402
from sdd_lookup import _DOSSIER_LINK_RE  # noqa: E402

REGISTRY = "sdd/records.yml"
CLASSES = ("rules", "experience", "outside")
SUPERSEDED = "superseded"

_AUDIT_RE = re.compile(r"sdd/audits/audit-[^/]+\.md")
_RESEARCH_RE = re.compile(r"sdd/research/research-[^/]+\.md")
# A link from a top-level document into a folder beside it, inline or by reference; a file's name does no harm.
_LINK_RE = re.compile(r"(?:\]\(|^\[[^\]]+\]:\s*)<?(?:\./)?([^/)\s#>]+)", re.M)
_RFC_RE = re.compile(r"sdd/rfcs/[^/]+\.md")
_RECORD_RE = re.compile(r"sdd/(?:rfcs/rfc-|adrs/)(\d{4})-[^/]+\.md")
_RECORD_ID = r"(?:RFC|ADR)-\d{4}"
# `\s+` lets the ID wrap onto the next line, as ADR-0014's note does.
_NOTE_RE = re.compile(rf"\*Amended by\s+\[?({_RECORD_ID})|^Amended by\s+\[({_RECORD_ID})", re.M)


@dataclass(frozen=True)
class Registry:
    """``sdd/records.yml``, its sections checked for shape only."""

    classes: dict[str, list[str]]
    statuses: list[str]
    companions: dict[str, str]
    records: dict[str, object]


class UnreadableError(Exception):
    """A file the gate reads is not UTF-8; the message names it."""


def _read(root: Path, rel: str) -> str:
    try:
        return (root / rel).read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise UnreadableError(f"{rel}: not UTF-8: {exc.reason} at byte {exc.start}") from exc


def _tracked(root: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    return sorted({p for p in out.decode("utf-8").split("\0") if p and (root / p).is_file()})


def load_registry(root: Path) -> tuple[Registry | None, list[str]]:
    """Return the registry, or None and one message when its shape is unusable."""
    if not (root / REGISTRY).is_file():
        return None, [f"{REGISTRY}: missing"]
    try:
        data = load_strict_yaml(_read(root, REGISTRY))
    except yaml.YAMLError as exc:
        return None, [f"{REGISTRY}: not readable: {' '.join(str(exc).split())}"]
    if not isinstance(data, dict):
        return None, [f"{REGISTRY}: must be a mapping"]
    for section, shape in (("classes", dict), ("statuses", list), ("companions", dict), ("records", dict)):
        if not isinstance(data.get(section), shape):
            return None, [f"{REGISTRY}: section '{section}' is missing or not a {shape.__name__}"]
    if not all(isinstance(s, str) for s in data["statuses"]):
        return None, [f"{REGISTRY}: 'statuses' must hold strings only"]
    classes = data["classes"]
    if set(classes) != set(CLASSES) or not all(
        isinstance(v, list) and all(isinstance(e, str) for e in v) for v in classes.values()
    ):
        return None, [f"{REGISTRY}: 'classes' must hold exactly the path lists {', '.join(CLASSES)}"]
    return Registry(classes, data["statuses"], data["companions"], data["records"]), []


# --- documents, statuses, folders ---------------------------------------------


def research_folders(root: Path, files: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Return the entry files of document folders, the linked companions, and the other folders."""
    linked = set()
    for doc in files:
        if _RESEARCH_RE.fullmatch(doc):
            linked |= set(_LINK_RE.findall(_read(root, doc)))
    documents, companions, others = [], [], []
    for folder in sorted({p.split("/")[2] for p in files if p.startswith("sdd/research/") and p.count("/") > 2}):
        report, readme = f"sdd/research/{folder}/report.md", f"sdd/research/{folder}/README.md"
        if report in files:
            documents.append(report)
        elif folder in linked:
            companions.append(folder)
        elif readme in files:
            documents.append(readme)
        else:
            others.append(folder)
    return documents, companions, others


def _successor(value: object) -> str | None:
    return str(value["by"]) if isinstance(value, dict) and value.get("by") else None


def _status_problem(path: str, registry: Registry, known: set[str]) -> str | None:
    """Say what is wrong with one ``records`` entry, or None."""
    value = registry.records[path]
    status, successor = value.get("status") if isinstance(value, dict) else value, _successor(value)
    if status not in registry.statuses:
        return f"status {status!r} is not one of {', '.join(registry.statuses)}"
    if status != SUPERSEDED:
        return f"only a {SUPERSEDED} entry takes 'by'" if successor else None
    if not successor:
        return f"{SUPERSEDED} names no successor; write {{status: {SUPERSEDED}, by: <file>}}"
    if successor not in known:
        return f"successor {successor} is not a file of this repo"
    seen = {successor}
    while (step := _successor(registry.records.get(successor))) and step not in seen:
        seen.add(successor := step)
    return f"its successors lead back to it: {', '.join(sorted(seen))}" if path in seen else None


def check_documents(root: Path, registry: Registry, files: list[str]) -> list[str]:
    """Cases 1 to 3: documents against entries, entry values, research folders."""
    known = set(files)
    folder_docs, companions, others = research_folders(root, files)
    documents = {p for p in files if _AUDIT_RE.fullmatch(p) or _RESEARCH_RE.fullmatch(p)} | set(folder_docs)
    errors = [f"{p}: no entry under 'records' in {REGISTRY}" for p in sorted(documents - set(registry.records))]
    for path in registry.records:
        if path not in documents:
            reason = "" if path in known else ": no such file"
            if any(str(path).startswith(f"sdd/research/{c}/") for c in companions):
                reason = ": its folder is a companion, because a top-level document links into it"
            errors.append(f"{REGISTRY}: entry {path} is no audit or research document{reason}")
        elif problem := _status_problem(path, registry, known):
            errors.append(f"{REGISTRY}: {path}: {problem}")
    for folder in others:
        if folder not in registry.companions:
            errors.append(
                f"sdd/research/{folder}/: neither a document (report.md or README.md) nor a companion "
                f"(linked by a sdd/research/research-*.md, or named under 'companions' in {REGISTRY})"
            )
    for folder, serves in registry.companions.items():
        if not any(p.startswith(f"sdd/research/{folder}/") for p in files):
            errors.append(f"{REGISTRY}: companion {folder} is not a folder of sdd/research/")
        elif str(serves) not in known:
            errors.append(f"{REGISTRY}: companion {folder} serves {serves}, which is not a file of this repo")
    return errors


# --- amendments -----------------------------------------------------------------


def check_amends(root: Path, files: list[str]) -> tuple[list[str], list[str]]:
    """Case 4, and the reports comparing ``Amends`` rows with ``Amended by`` notes."""
    paths: dict[str, str] = {}
    errors: list[str] = []
    for p in files:
        if m := _RECORD_RE.fullmatch(p):
            record = ("RFC-" if p.startswith("sdd/rfcs/") else "ADR-") + m.group(1)
            if record in paths:
                errors.append(f"{p}: {paths[record]} and this file share the ID {record}")
            paths[record] = p
        elif _RFC_RE.fullmatch(p):
            errors.append(f"{p}: an RFC is named rfc-NNNN-<slug>.md")
    rows: set[tuple[str, str]] = set()
    notes: set[tuple[str, str]] = set()
    for record, path in sorted(paths.items()):
        text = _read(root, path)
        notes |= {(m.group(1) or m.group(2), record) for m in _NOTE_RE.finditer(text)}
        cell = status_rows(text).get("amends", "")
        rfc = record.startswith("RFC")
        if rfc and not cell:
            errors.append(f"{path}: no '| Amends | ... |' row in the ## Status section (IDs, or an em dash for none)")
        for target in split_links(cell):
            if target in paths and target != record:
                rows.add((record, target))
            elif rfc:
                errors.append(f"{path}: Amends target '{target}' is not the ID of another existing RFC or ADR")
    reports = [f"{paths[t]}: no 'Amended by' note for {a}, whose Amends row names it" for a, t in sorted(rows - notes)]
    reports += [
        f"{paths[t]}: notes an amendment by {a}, whose Amends row does not name it" for a, t in sorted(notes - rows)
    ]
    return errors, reports


# --- class map --------------------------------------------------------------------


def dossier_classes(root: Path) -> dict[str, str]:
    """Class of each dossier a register links: an open item's wins over the done register's."""
    done = _DOSSIER_LINK_RE.findall(_read(root, "sdd/BACKLOG-DONE.md"))
    opened = [m.group(1) for line in _read(root, "sdd/BACKLOG.md").splitlines() if (m := _DETAIL_RE.match(line))]
    return {f"sdd/{p}": "experience" for p in done} | {f"sdd/{p}": "rules" for p in opened}


def _rank(entry: str, path: str) -> tuple[int, int] | None:
    """How specifically a ``classes`` entry covers *path*; None when it does not."""
    if entry == path:
        return 2, 0
    if "*" in entry:
        pattern = "[^/]*".join(re.escape(part) for part in entry.split("*"))
        return (1, len(entry)) if re.fullmatch(pattern, path) else None
    return (0, len(entry)) if entry.endswith("/") and path.startswith(entry) else None


def class_of(path: str, classes: dict[str, list[str]], dossiers: dict[str, str]) -> str | None:
    """The class of one repo-relative path, or None when the map leaves it out."""
    if path.rsplit("/", 1)[-1] == "CLAUDE.md":
        return "rules"
    if path.startswith("sdd/backlog/"):
        return dossiers.get(path)
    ranked = [(rank, name) for name, entries in classes.items() for e in entries if (rank := _rank(e, path))]
    return max(ranked)[1] if ranked else None


def check_classes(root: Path, registry: Registry) -> list[str]:
    """Case 5, and an entry two classes claim, which would make the winner arbitrary."""
    homes: dict[str, list[str]] = {}
    for name, entries in registry.classes.items():
        for entry in entries:
            homes.setdefault(entry, []).append(name)
    errors = [
        f"{REGISTRY}: '{entry}' is listed more than once under 'classes': {', '.join(names)}"
        for entry, names in homes.items()
        if len(names) > 1
    ]
    dossiers = dossier_classes(root)
    for path in _tracked(root):
        if class_of(path, registry.classes, dossiers) is None:
            fix = (
                "no Detail: line in sdd/BACKLOG.md and no link in sdd/BACKLOG-DONE.md names it"
                if path.startswith("sdd/backlog/")
                else f"no entry under 'classes' in {REGISTRY} covers it"
            )
            errors.append(f"{path}: has no class: {fix}")
    return errors


def check(root: Path) -> tuple[list[str], list[str]]:
    """Return (errors, reports) for the repo at *root*."""
    try:
        registry, errors = load_registry(root)
        if registry is None:
            return errors, []
        files = [p for p in listed_files(root) if (root / p).is_file()]
        amend_errors, reports = check_amends(root, files)
        return check_documents(root, registry, files) + amend_errors + check_classes(root, registry), reports
    except UnreadableError as exc:
        return [str(exc)], []


def main() -> int:
    """Print reports and errors, escaped to ASCII for a cp1252 console; return 1 when there is an error."""
    errors, reports = check(ROOT)
    for line in [f"REPORT {r}" for r in reports] + [f"ERROR {e}" for e in errors]:
        print(line.encode("ascii", "backslashreplace").decode())
    if errors:
        print(f"\ncheck_records: {len(errors)} error(s).")
        return 1
    print(f"check_records: every document, RFC and tracked path has its record; {len(reports)} report(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
