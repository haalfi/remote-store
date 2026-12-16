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
* ``decision_logs``: tracked ``sdd/decisions/*.jsonl`` files and bytes;
  ``decision_events``: lines by ``event``.
* ``answered_questions``: answers across ``answered`` events;
  ``free_text_answers``: answers that are not one of the question's offered
  labels, or a comma-joined list of them (a multi-select). A heuristic: a
  label that itself contains ", " reads as free text.
* ``question_bytes``: JSON bytes of every question object an event carries
  (``tool_input`` and ``tool_response``), against the bytes of the distinct
  objects among them.
* ``dialogs_by_month``: ``asked`` events by the month of their ``ts``.

The trace and decision log of the work that wrote RFC-0032 (``SELF``) are left
out of every count, so the figures describe the corpus the RFC is about and do
not move with each edit to its own records.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections import Counter
from pathlib import Path

import yaml

SELF = {
    "sdd/traces/bk-513-rules-and-experience-rfc.yml",
    "sdd/decisions/0c67f6d6-139f-5ad4-b0a3-36eba576abb8.jsonl",
}


def listed(pattern: str) -> list[str]:
    """Tracked files only (``git ls-files``): an untracked log in the checkout is not counted."""
    out = subprocess.run(["git", "ls-files", "-z", "--", pattern], capture_output=True, check=True).stdout
    paths = (p for p in out.decode("utf-8").split("\0") if p)
    return sorted(p for p in paths if p not in SELF and "/" not in p[len(os.path.dirname(pattern)) + 1 :])


def traces() -> None:
    files = listed("sdd/traces/[!_]*.yml")
    n_words = n_bytes = steps = 0
    outcomes: Counter[str] = Counter()
    fill: Counter[str] = Counter()
    reads: Counter[str] = Counter()
    for path in files:
        text = Path(path).read_text(encoding="utf-8")
        n_words += len(text.split())
        n_bytes += os.path.getsize(path)
        doc = yaml.safe_load(text) or {}
        for key in ("orient", "decisions", "review"):
            if doc.get(key):
                fill[key] += 1
        for phase in doc.get("phases") or []:
            for step in (phase or {}).get("steps") or []:
                steps += 1
                outcomes[str(step.get("outcome", "(none)"))] += 1
                target = str(step.get("file", ""))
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


def decisions() -> None:
    files = listed("sdd/decisions/*.jsonl")
    events: Counter[str] = Counter()
    months: Counter[str] = Counter()
    answered = free_text = all_bytes = unique_bytes = 0
    seen: set[str] = set()
    for path in files:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            kind = event.get("event", "?")
            events[kind] += 1
            if kind == "asked":
                months[str(event.get("ts", "?"))[:7]] += 1
            tool_input = event.get("tool_input") or {}
            questions = list(tool_input.get("questions") or [])
            questions += list((event.get("tool_response") or {}).get("questions") or [])
            for question in questions:
                blob = json.dumps(question, sort_keys=True)
                all_bytes += len(blob)
                if blob not in seen:
                    seen.add(blob)
                    unique_bytes += len(blob)
            if kind == "answered":
                labels = {opt.get("label") for q in tool_input.get("questions") or [] for opt in q.get("options") or []}
                for answer in (tool_input.get("answers") or {}).values():
                    answered += 1
                    if not all(part.strip() in labels for part in str(answer).split(", ")):
                        free_text += 1
    total_bytes = sum(os.path.getsize(p) for p in files)
    print(f"decision_logs: {len(files)} files, {total_bytes} bytes")
    print("decision_events: " + ", ".join(f"{k} {v}" for k, v in events.most_common()))
    print(f"answered_questions: {answered}")
    print(f"free_text_answers: {free_text}")
    print(f"question_bytes: {all_bytes} carried, {unique_bytes} distinct")
    print("dialogs_by_month: " + ", ".join(f"{k} {v}" for k, v in sorted(months.items())))


if __name__ == "__main__":
    traces()
    decisions()
