#!/usr/bin/env python3
"""Derivation for RFC-0032 § Motivation: traces and decision logs as a corpus.

Run from the repo root: ``hatch run python sdd/rfcs/rfc-0032/experience.py``
(needs PyYAML). Prints one ``key: value`` line per figure the RFC cites as
``[experience: key]``.

* ``traces``: tracked files matching ``sdd/traces/[!_]*.yml``, their words
  and bytes. Every count reads the files ``git ls-files`` lists.
* ``trace_steps``: steps across every phase; ``step_outcomes``: the ``outcome``
  value of each step, ``(none)`` where absent.
* ``trace_field_fill``: traces whose ``orient``, ``decisions`` and ``review``
  keys are non-empty.
* ``trace_steps_reading_traces``: steps whose ``file`` is under
  ``sdd/traces/`` (the schema excluded); ``trace_steps_reading_decisions``
  likewise for ``sdd/decisions/``.
* ``negative_tag_rate``: steps tagged ``misleading`` or ``unclear`` over all
  steps, the baseline a per-file rate is read against (the source report:
  a high count on a file every trace opens is exposure, not failure rate).
  ``routing_doc_tags``: per routing document, its negative tags over its
  citing steps, split by what the step's ``section`` names: an item the trace
  works (an ID in its ``id``, ``source_items`` or ``co_shipped_items``),
  another item ID (on ``BACKLOG.md`` either is a tag on an item's body, not on
  the index that routed to it), else the ripple-check table ("ripple" or
  "pre-work", any case), else other.
* ``decision_logs``: tracked ``sdd/decisions/*.jsonl`` files and bytes;
  ``decision_events``: lines by ``event``.
* ``answered_questions``: answers under RFC-0018's parsing rules, as
  ``scripts/observe_dialogs.py`` ``dialogs()`` reads them: from the answered
  event's ``tool_response.answers``, a ``[User dismissed`` sentinel skipped, one
  answer per ``(tool_use_id, question)`` so an event logged twice counts once.
  ``free_text_answers``: those that are neither one of that question's own
  offered labels nor a multi-select of them (a list, or a ", "-joined string,
  every part a label). The line also prints the dismissals and duplicates
  skipped, so a rule that changes nothing shows as zero.
* ``question_bytes``: UTF-8 JSON bytes of every question object an event carries
  (``tool_input`` and ``tool_response``), against the bytes of the distinct
  objects among them; the same unit as ``decision_logs``.
* ``dialogs_by_month``: distinct ``tool_use_id`` of ``asked`` events by the
  month of the first, so a replayed ``asked`` line (``observe_dialogs``
  ``splits()``) counts once; the ``asked`` lines are printed beside it.

The traces and decision logs of the work that wrote RFC-0032 and built its
Phase 0 (``SELF``) are left out of every count, so the figures describe the corpus the RFC is about and do
not move with each edit to its own records.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

import yaml

SELF = {
    "sdd/traces/bk-513-rules-and-experience-rfc.yml",
    "sdd/decisions/0c67f6d6-139f-5ad4-b0a3-36eba576abb8.jsonl",
    "sdd/traces/bk-513-phase-0.yml",
    "sdd/decisions/ac1a29e5-148f-58a2-9c49-e1471566d702.jsonl",
}


def listed(pattern: str) -> list[str]:
    """Tracked files only (``git ls-files``): an untracked log in the checkout is not counted."""
    out = subprocess.run(["git", "ls-files", "-z", "--", pattern], capture_output=True, check=True).stdout
    paths = (p for p in out.decode("utf-8").split("\0") if p)
    return sorted(p for p in paths if p not in SELF and "/" not in p[len(os.path.dirname(pattern)) + 1 :])


NEGATIVE = ("misleading", "unclear")
ROUTING_DOCS = ("sdd/BACKLOG.md", "sdd/CLAUDE-REFERENCE.md")
ITEM_ID = re.compile(r"\b(?:BK|BUG|ID|AF|BL|UC)-\d+[a-z]?\b")  # the trace schema's id prefixes
RIPPLE = re.compile(r"(?i)ripple|pre-work")  # the table's name or its first presentation


def traces() -> None:
    files = listed("sdd/traces/[!_]*.yml")
    n_words = n_bytes = steps = 0
    outcomes: Counter[str] = Counter()
    fill: Counter[str] = Counter()
    reads: Counter[str] = Counter()
    routing = {doc: Counter() for doc in ROUTING_DOCS}
    for path in files:
        text = Path(path).read_text(encoding="utf-8")
        n_words += len(text.split())
        n_bytes += os.path.getsize(path)
        doc = yaml.safe_load(text) or {}
        for key in ("orient", "decisions", "review"):
            if doc.get(key):
                fill[key] += 1
        # The items this trace works: its id, the items it was opened for, and those it closed alongside.
        own = {str(doc.get("id", ""))} | {
            str(i) for k in ("source_items", "co_shipped_items") for i in doc.get(k) or []
        }
        for phase in doc.get("phases") or []:
            for step in (phase or {}).get("steps") or []:
                steps += 1
                outcomes[str(step.get("outcome", "(none)"))] += 1
                target = str(step.get("file", ""))
                if target in routing:
                    routing[target]["reads"] += 1
                    if step.get("outcome") in NEGATIVE:
                        section = str(step.get("section", ""))
                        ids = set(ITEM_ID.findall(section))
                        kind = (
                            ("own" if ids & own else "related")
                            if ids
                            else "ripple"
                            if RIPPLE.search(section)
                            else "other"
                        )
                        routing[target][kind] += 1
                if target.startswith("sdd/traces/") and not target.startswith("sdd/traces/_"):
                    reads["traces"] += 1
                elif target.startswith("sdd/decisions/"):
                    reads["decisions"] += 1
    print(f"traces: {len(files)} files, {n_words} words, {n_bytes} bytes")
    print(f"trace_steps: {steps}")
    print("step_outcomes: " + ", ".join(f"{k} {v}" for k, v in outcomes.most_common()))
    print("trace_field_fill: " + ", ".join(f"{k} {fill[k]} of {len(files)}" for k in ("orient", "decisions", "review")))
    print(f"trace_steps_reading_traces: {reads['traces']}")
    print(f"trace_steps_reading_decisions: {reads['decisions']}")
    negative = sum(outcomes[k] for k in NEGATIVE)
    print(f"negative_tag_rate: {negative} of {steps} steps, {negative / steps:.1%}")
    for doc, c in routing.items():
        n = c["own"] + c["related"] + c["ripple"] + c["other"]
        print(
            f"routing_doc_tags: {doc} {n} of {c['reads']} reads, {n / c['reads']:.1%}; section names "
            f"the trace's own item {c['own']}, another item {c['related']}, "
            f"the ripple-check table {c['ripple']}, other {c['other']}"
        )


DISMISSED = "[User dismissed"  # RFC-0018's dismissal sentinel, as observe_dialogs._DISMISSED


def is_free_text(answer: object, labels: set[str]) -> bool:
    """Any residue after matching labels as whole ", " segments, longest label first (RFC-0018 D3)."""
    if isinstance(answer, list):
        return not all(str(part).strip() in labels for part in answer)
    segments = str(answer).split(", ")
    ordered = sorted((label.split(", ") for label in labels), key=len, reverse=True)
    i = 0
    while i < len(segments):
        match = next((len(lab) for lab in ordered if segments[i : i + len(lab)] == lab), 0)
        if not match:
            return True
        i += match
    return False


def decisions() -> None:
    files = listed("sdd/decisions/*.jsonl")
    events: Counter[str] = Counter()
    asked_lines: Counter[str] = Counter()
    asked_first: dict[str, str] = {}
    answers: dict[tuple[str, str], bool] = {}
    dismissed = duplicates = all_bytes = unique_bytes = 0
    seen: set[str] = set()
    for path in files:
        # Split on b"\n" alone, as observe_dialogs._events: U+2028 and kin stay raw inside strings.
        for raw in Path(path).read_bytes().split(b"\n"):
            if not raw.strip():
                continue
            event = json.loads(raw.decode("utf-8"))
            kind = event.get("event", "?")
            events[kind] += 1
            tool_use_id = str(event.get("tool_use_id") or f"{path}:{event.get('ts')}")
            if kind == "asked":
                month = str(event.get("ts", "?"))[:7]
                asked_lines[month] += 1
                asked_first.setdefault(tool_use_id, month)
            tool_input = event.get("tool_input") or {}
            questions = list(tool_input.get("questions") or [])
            questions += list((event.get("tool_response") or {}).get("questions") or [])
            for question in questions:
                # As record_decision writes it, so the bytes compare with the logs' size on disk.
                blob = json.dumps(question, sort_keys=True, ensure_ascii=False)
                size = len(blob.encode("utf-8"))
                all_bytes += size
                if blob not in seen:
                    seen.add(blob)
                    unique_bytes += size
            if kind == "answered":
                labels = {
                    q.get("question"): {opt.get("label") for opt in q.get("options") or []}
                    for q in tool_input.get("questions") or []
                }
                response = event.get("tool_response")
                given = response.get("answers") if isinstance(response, dict) else None
                for question, answer in (given if isinstance(given, dict) else {}).items():
                    if str(answer).startswith(DISMISSED):
                        dismissed += 1
                    elif (tool_use_id, question) in answers:
                        duplicates += 1
                    else:
                        answers[(tool_use_id, question)] = is_free_text(answer, labels.get(question, set()))
    total_bytes = sum(os.path.getsize(p) for p in files)
    months = Counter(asked_first.values())
    print(f"decision_logs: {len(files)} files, {total_bytes} bytes")
    print("decision_events: " + ", ".join(f"{k} {v}" for k, v in events.most_common()))
    print(f"answered_questions: {len(answers)} (skipped: {dismissed} dismissed, {duplicates} duplicates)")
    print(f"free_text_answers: {sum(answers.values())}")
    print(f"question_bytes: {all_bytes} carried, {unique_bytes} distinct")
    print("dialogs_by_month: " + ", ".join(f"{k} {v}" for k, v in sorted(months.items())))
    print("asked_lines_by_month: " + ", ".join(f"{k} {v}" for k, v in sorted(asked_lines.items())))


if __name__ == "__main__":
    traces()
    decisions()
