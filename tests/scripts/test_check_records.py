"""Tests for scripts/check_records.py, the record-status and class-map gate (RFC-0032 D1, D2).

Each failure case is seeded in a small git tree and must name the offending file
(DRIFT-RULES Rule 2). CI runs the gate itself through ``docs-gate``: a diff of
only audits, research documents or RFCs skips every test job.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.os_sensitive

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import check_records as gate  # noqa: E402

REGISTRY = """\
classes:
  rules: [CLAUDE.md, sdd/adrs/, sdd/rfcs/, "sdd/*.md", sdd/records.yml, sdd/traces/_schema.yml]
  experience: [sdd/research/, sdd/audits/, sdd/traces/, sdd/BACKLOG-DONE.md]
  outside: [src/]
statuses: [current, superseded]
companions:
  loose: sdd/research/research-a.md
records:
  sdd/audits/audit-001-x.md: current
  sdd/research/research-a.md: {status: superseded, by: sdd/adrs/0001-a.md}
  sdd/research/rep/report.md: current
  sdd/research/rd/README.md: current
"""


def _record(title: str, amends: str | None, note: str = "") -> str:
    table = f"| Field | Value |\n| --- | --- |\n| Status | Accepted |\n| Amends | {amends} |\n" if amends else ""
    return f"# {title}\n\n## Status\n\nAccepted\n\n{table}\n{note}\n\n## Summary\n\nText.\n"


TREE = {
    "CLAUDE.md": "# Rules\n",
    "src/a.py": "",
    "sdd/records.yml": REGISTRY,
    "sdd/BACKLOG.md": "- [ ] **BK-001 — Open**\n  Detail: [dossier](backlog/bk-001-open.md)\n",
    "sdd/BACKLOG-DONE.md": "- [x] **BK-002 — Done**: [dossier](backlog/bk-002-done.md)\n",
    "sdd/backlog/bk-001-open.md": "# BK-001\n",
    "sdd/backlog/bk-002-done.md": "# BK-002\n",
    "sdd/traces/_schema.yml": "",
    "sdd/traces/bk-002.yml": "",
    "sdd/adrs/0001-a.md": _record("ADR-0001", "—"),
    "sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", "—"),
    "sdd/audits/audit-001-x.md": "# Audit\n",
    "sdd/research/research-a.md": "# A\n\nCode: [poc](poc/x.py)\n",
    "sdd/research/poc/x.py": "",
    "sdd/research/loose/x.py": "",
    "sdd/research/rep/report.md": "# R\n",
    "sdd/research/rd/README.md": "# R\n",
}


@pytest.fixture
def seed(tmp_path):
    """Write TREE with overrides (``None`` drops a file), track it, and return the root."""

    def build(**overrides: str | None) -> Path:
        files = {**TREE, **overrides.pop("files", {})}  # type: ignore[arg-type]
        for rel, text in files.items():
            if text is None:
                continue
            path = tmp_path / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
        subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True, capture_output=True)
        return tmp_path

    return build


def _registry(old: str, new: str) -> dict[str, str]:
    assert old in REGISTRY
    return {"sdd/records.yml": REGISTRY.replace(old, new)}


def _only_error(root: Path) -> str:
    errors, _ = gate.check(root)
    assert len(errors) == 1, errors
    return errors[0]


def test_clean_tree_passes(seed):
    assert gate.check(seed()) == ([], [])


def test_live_repo_passes():
    errors, _ = gate.check(ROOT)
    assert errors == []


# --- documents and entries ----------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "sdd/audits/audit-002-new.md",
        "sdd/research/research-new.md",
        "sdd/research/new/report.md",
        "sdd/research/new/README.md",
    ],
)
def test_document_without_an_entry_fails(seed, path):
    message = _only_error(seed(files={path: "# New\n"}))
    assert message.startswith(f"{path}:")
    assert "no entry" in message


def test_untracked_document_without_an_entry_fails(seed):
    """Caught before `git add`, not first in CI."""
    root = seed()
    (root / "sdd/audits/audit-002-new.md").write_text("# New\n", encoding="utf-8")
    assert _only_error(root).startswith("sdd/audits/audit-002-new.md:")


def test_entry_without_its_document_fails(seed):
    message = _only_error(seed(files={"sdd/audits/audit-001-x.md": None}))
    assert "sdd/audits/audit-001-x.md" in message
    assert message.startswith("sdd/records.yml:")


def test_tracked_file_deleted_from_the_working_tree_is_gone(seed):
    """Before the deletion is staged, git still lists the file and it cannot be read."""
    root = seed(files={"src/b.py": "", "sdd/new-folder/x.md": ""})
    for rel in ("sdd/rfcs/rfc-0001-x.md", "sdd/new-folder/x.md"):
        (root / rel).unlink()
    assert gate.check(root)[0] == []


def test_report_is_the_entry_when_a_folder_has_both_files(seed):
    """One entry covers the folder, so its README needs none."""
    assert gate.check(seed(files={"sdd/research/rep/README.md": "# R\n"}))[0] == []


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("retired", "'retired'"),
        ("superseded", "names no successor"),
        ("{status: superseded}", "names no successor"),
        ("{status: superseded, by: sdd/specs/999-gone.md}", "sdd/specs/999-gone.md"),
        ("{status: superseded, by: sdd/adrs/}", "sdd/adrs/ is not a file"),
        ("{status: superseded, by: sdd/audits/audit-001-x.md}", "lead back to it"),
        ("{status: current, by: sdd/adrs/0001-a.md}", "only a superseded"),
        ("{state: current}", "None"),
        ("[current]", "['current']"),
    ],
)
def test_bad_status_value_fails(seed, value, reason):
    files = _registry("audit-001-x.md: current", f"audit-001-x.md: {value}")
    message = _only_error(seed(files=files))
    assert "sdd/audits/audit-001-x.md" in message
    assert reason in message


def test_successors_that_name_each_other_fail(seed):
    files = _registry("by: sdd/adrs/0001-a.md", "by: sdd/audits/audit-001-x.md")
    text = files["sdd/records.yml"].replace(
        "audit-001-x.md: current", "audit-001-x.md: {status: superseded, by: sdd/research/research-a.md}"
    )
    errors, _ = gate.check(seed(files={"sdd/records.yml": text}))
    assert [e.split(": ")[1] for e in errors] == ["sdd/audits/audit-001-x.md", "sdd/research/research-a.md"]


def test_successor_that_is_superseded_itself_passes(seed):
    files = _registry("audit-001-x.md: current", "audit-001-x.md: {status: superseded, by: sdd/research/research-a.md}")
    assert gate.check(seed(files=files))[0] == []


def test_entry_for_a_file_of_another_kind_is_not_called_missing_or_a_companion(seed):
    files = _registry("records:\n", "records:\n  sdd/adrs/0001-a.md: current\n")
    assert _only_error(seed(files=files)).endswith("sdd/adrs/0001-a.md is no audit or research document")


# --- research folders ---------------------------------------------------------


@pytest.mark.parametrize("link", ["[c](zz)", "[c](./zz/x.py)", "[c](<zz/x.py>)", "[c][1]\n\n[1]: zz/x.py"])
def test_folder_a_top_level_document_links_is_its_companion(seed, link):
    files = {"sdd/research/zz/x.py": "", "sdd/research/research-a.md": f"[poc](poc/x.py) {link}\n"}
    assert gate.check(seed(files=files))[0] == []


def test_folder_only_a_folder_document_links_fails_and_says_whose_link_counts(seed):
    files = {"sdd/research/zz/x.py": "", "sdd/research/rep/report.md": "[c](../zz/x.py)\n"}
    message = _only_error(seed(files=files))
    assert message.startswith("sdd/research/zz/:")
    assert "sdd/research/research-*.md" in message


def test_entry_whose_folder_became_a_companion_names_the_cause(seed):
    message = _only_error(seed(files={"sdd/research/research-a.md": "[poc](poc/x.py) [rd](rd/README.md)\n"}))
    assert "sdd/research/rd/README.md" in message
    assert "companion" in message


def test_research_folder_neither_document_nor_companion_fails(seed):
    message = _only_error(seed(files={"sdd/research/stray/x.py": ""}))
    assert message.startswith("sdd/research/stray/:")


@pytest.mark.parametrize(
    ("new", "named"),
    [
        ("  gone: sdd/research/research-a.md\n  loose: sdd/research/research-a.md\n", "gone"),
        ("  loose: sdd/research/research-gone.md\n", "sdd/research/research-gone.md"),
        ("  loose: sdd/research/rep\n", "sdd/research/rep, which is not a file"),
    ],
)
def test_companion_entry_that_points_nowhere_fails(seed, new, named):
    message = _only_error(seed(files=_registry("  loose: sdd/research/research-a.md\n", new)))
    assert message.startswith("sdd/records.yml:")
    assert named in message


# --- Amends -------------------------------------------------------------------


def test_rfc_without_an_amends_row_fails(seed):
    message = _only_error(seed(files={"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", None)}))
    assert message.startswith("sdd/rfcs/rfc-0001-x.md:")
    assert "Amends" in message


def test_rfc_with_a_blank_amends_cell_fails(seed):
    message = _only_error(seed(files={"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", " ")}))
    assert message.startswith("sdd/rfcs/rfc-0001-x.md:")


@pytest.mark.parametrize("target", ["ADR-0099", "RFC-0001 D3", "[ADR-0001](../adrs/0001-a.md)"])
def test_amends_target_that_is_no_record_fails(seed, target):
    message = _only_error(seed(files={"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", target)}))
    assert message.startswith("sdd/rfcs/rfc-0001-x.md:")
    assert target in message


def test_rfc_that_amends_itself_fails(seed):
    message = _only_error(seed(files={"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", "RFC-0001")}))
    assert message.startswith("sdd/rfcs/rfc-0001-x.md:")


def test_every_amends_row_of_an_rfc_counts(seed):
    """A second row must not hide the first one's target."""
    message = _only_error(seed(files={"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", "RFC-0099 |\n| Amends | —")}))
    assert "RFC-0099" in message


@pytest.mark.parametrize("path", ["sdd/rfcs/rfc-0001-aaa.md", "sdd/adrs/0001-zzz.md"])
def test_two_records_with_one_number_fail(seed, path):
    message = _only_error(seed(files={path: _record("Twin", "—")}))
    assert path in message
    assert "share" in message


@pytest.mark.parametrize("name", ["rfc-0033.md", "rfc-33-x.md", "notes.md"])
def test_misnamed_rfc_fails(seed, name):
    assert _only_error(seed(files={f"sdd/rfcs/{name}": _record("RFC", "—")})).startswith(f"sdd/rfcs/{name}:")


@pytest.mark.parametrize("star", ["*", ""], ids=["italic", "plain"])
@pytest.mark.parametrize("gap", [" ", "\n"], ids=["one line", "wrapped"])
def test_matching_amends_and_note_report_nothing(seed, star, gap):
    """ADR-0014's note wraps the ID onto the next line."""
    files = {
        "sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", "ADR-0001"),
        "sdd/adrs/0001-a.md": _record("ADR-0001", "—", f"{star}Amended by{gap}[RFC-0001](../rfcs/rfc-0001-x.md){star}"),
    }
    assert gate.check(seed(files=files)) == ([], [])


def test_amends_without_a_note_is_reported_not_failed(seed):
    errors, reports = gate.check(seed(files={"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", "ADR-0001")}))
    assert errors == []
    assert reports == ["sdd/adrs/0001-a.md: no 'Amended by' note for RFC-0001, whose Amends row names it"]


def test_note_without_an_amends_row_is_reported_not_failed(seed):
    files = {"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", "—", "Amended by [ADR-0001](../adrs/0001-a.md).")}
    errors, reports = gate.check(seed(files=files))
    assert errors == []
    assert reports == ["sdd/rfcs/rfc-0001-x.md: notes an amendment by ADR-0001, whose Amends row does not name it"]


# --- class map ----------------------------------------------------------------


def test_unclassed_path_fails(seed):
    message = _only_error(seed(files={"sdd/new-folder/x.md": ""}))
    assert message.startswith("sdd/new-folder/x.md:")


def test_untracked_stray_file_is_not_unclassed(seed):
    """The map covers what the repo holds, not a scratch file in one checkout."""
    root = seed()
    (root / "scratch.txt").write_text("", encoding="utf-8")
    assert gate.check(root)[0] == []


def test_dossier_no_register_links_fails(seed):
    message = _only_error(seed(files={"sdd/backlog/bk-003-lost.md": ""}))
    assert message.startswith("sdd/backlog/bk-003-lost.md:")
    assert "BACKLOG" in message


def test_nested_claude_md_is_a_rule_inside_an_outside_path(seed):
    root = seed(files={"src/CLAUDE.md": "", "tools/CLAUDE.md": ""})
    registry, _ = gate.load_registry(root)
    assert gate.class_of("src/CLAUDE.md", registry.classes, {}) == "rules"
    assert gate.check(root)[0] == []


def test_path_listed_in_two_classes_fails(seed):
    message = _only_error(seed(files=_registry("outside: [src/]", "outside: [src/, CLAUDE.md]")))
    assert "'CLAUDE.md'" in message
    assert message.endswith("rules, outside")


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("sdd/traces/_schema.yml", "rules"),
        ("sdd/traces/bk-513-phase-0.yml", "experience"),
        ("sdd/BACKLOG-DONE.md", "experience"),
        ("sdd/000-process.md", "rules"),
        (".github/PULL_REQUEST_TEMPLATE.md", "rules"),
        (".github/workflows/ci.yml", "outside"),
        ("sdd/backlogid.json", "outside"),
        ("sdd/records.yml", "rules"),
        ("sdd/research/token-usage/report.md", "experience"),
        ("unknown.txt", None),
        ("sdd/deeper/x.md", None),
    ],
)
def test_live_map_gives_rfc_0032s_classes(path, expected):
    """The most specific entry wins, and ``*`` does not cross a folder."""
    registry, errors = gate.load_registry(ROOT)
    assert errors == []
    assert gate.class_of(path, registry.classes, {}) == expected


def test_dossier_follows_its_register(seed):
    root = seed()
    assert gate.dossier_classes(root) == {
        "sdd/backlog/bk-001-open.md": "rules",
        "sdd/backlog/bk-002-done.md": "experience",
    }


def test_open_item_wins_when_both_registers_link_a_dossier(seed):
    done = "[a](backlog/bk-002-done.md) [b](backlog/bk-001-open.md)\n"
    classes = gate.dossier_classes(seed(files={"sdd/BACKLOG-DONE.md": done}))
    assert classes["sdd/backlog/bk-001-open.md"] == "rules"


# --- the registry file itself -------------------------------------------------


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (None, "missing"),
        ("classes: [", "not readable"),
        (REGISTRY + "  sdd/audits/audit-001-x.md: superseded\n", "duplicate key"),
        ("- a\n", "mapping"),
        (REGISTRY.replace("statuses:", "status:"), "statuses"),
        (REGISTRY.replace("[current, superseded]", "[current, superseded, no]"), "statuses"),
        (REGISTRY.replace("  outside: [src/]\n", ""), "outside"),
        (REGISTRY.replace("outside: [src/]", "outside: src/"), "outside"),
    ],
)
def test_malformed_registry_fails_with_one_message(seed, text, reason):
    message = _only_error(seed(files={"sdd/records.yml": text}))
    assert message.startswith("sdd/records.yml:")
    assert reason in message


@pytest.mark.parametrize("path", ["sdd/records.yml", "sdd/rfcs/rfc-0001-x.md", "sdd/research/research-a.md"])
def test_file_that_is_not_utf8_fails_by_name(seed, path):
    root = seed()
    (root / path).write_bytes(b"\xff")
    message = _only_error(root)
    assert message.startswith(f"{path}:")
    assert "UTF-8" in message


# --- output -------------------------------------------------------------------


def test_main_prints_reports_and_passes(seed, monkeypatch, capsys):
    monkeypatch.setattr(gate, "ROOT", seed(files={"sdd/rfcs/rfc-0001-x.md": _record("RFC-0001", "ADR-0001")}))
    assert gate.main() == 0
    assert "REPORT sdd/adrs/0001-a.md" in capsys.readouterr().out


def test_main_fails_in_ascii(seed, monkeypatch, capsys):
    """The gate prints to a cp1252 console on Windows."""
    files = {"sdd/new-folder/x.md": "", "sdd/research/research-b.md": "", "sdd/audits/audit-002-\u65e5.md": ""}
    monkeypatch.setattr(gate, "ROOT", seed(files=files))
    assert gate.main() == 1
    out = capsys.readouterr().out
    assert "sdd/new-folder/x.md" in out
    assert "sdd/research/research-b.md" in out
    assert "audit-002-\\u65e5.md" in out
    assert out.isascii()
