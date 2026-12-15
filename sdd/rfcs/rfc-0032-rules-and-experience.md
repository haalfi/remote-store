# RFC-0032: Agents read the rules exactly and the experience by search

## Status

Draft. **This RFC seeks approval for Phase 0 only**: classing the corpus into
rules and experience, a status record for every RFC, audit and research
document, and an `.ignore` file under the decision rule in
[§ Phases](#phases). Phases 1 to 5 are proposed here so the design is judged
whole; each runs only after an amendment fixes its decision rule, as
[RFC-0020](rfc-0020-ship-token-interventions.md) did for its Phase 0. Tracked
as **BK-513**. Scope, the amendment model, the place of retrieval and the
evidence's home were decided in decision log
`sdd/decisions/0c67f6d6-139f-5ad4-b0a3-36eba576abb8.jsonl`. Every figure
below is measured at the commit that adds this RFC and names its derivation:
`[corpus: key]` and `[experience: key]` are lines printed by [`rfc-0032/corpus.py`](rfc-0032/corpus.py) and
[`rfc-0032/experience.py`](rfc-0032/experience.py); `[outcomes]` is
`hatch run report-trace-outcomes`; `[report § n]` is
[`research/token-usage/report.md`](../research/token-usage/report.md).

## Summary

**An agent in this repo fails less on how much it reads than on whether what
it reads is current and binding.** The documents that route agents are the
ones traces most often tag as misleading, and the rule in force must be
assembled by hand from chains of amending records. This RFC sorts every
record into **rules** (what binds work now: specs, accepted decisions,
process docs, skills, the open backlog) and **experience** (what work met:
traces, decision logs, research, audits, the done register). It then gives
each half the access it needs: exact, generated views for rules, and lookup and
later search for experience. Six phases, each with a measure and a decision
rule fixed before it runs; acceptance approves Phase 0.

## Motivation

**The token cost of the corpus is second order; the cost of finding the
binding part of it is not.** Instruction files are about 2 to 3% of re-read
context [report § 3], so shrinking them saves little. What the evidence shows
instead is readers misled by navigation documents, rules spread over
amendment chains, and a growing experience record sharing one search space
with the rules.

### M1. The routing documents mislead most

**The files whose job is to send an agent to the right place carry the most
negative trace tags.** Over 462 traces and 452 negative tags, `sdd/BACKLOG.md`
has 35 over 443 citing steps and `sdd/CLAUDE-REFERENCE.md` 33 over 462, the
two highest totals; `CONTRIBUTING.md` has 15 over 67, the highest rate among
the four references with 15 tags or more [outcomes]. An index cell can outgrow
its form: the Pre-work index promises one line per trigger, and its Supported
interpreter set row (`CLAUDE-REFERENCE.md`, Code surface) runs to a full
paragraph.

### M2. The rule in force is assembled by hand

**Twenty RFCs and ADRs amend another record, often clause by clause, and
nothing shows a reader the result** [corpus: amending_records]. ADR-0033 is named by six
amending records, ADR-0025 and ADR-0035 by three each [corpus: most_amended].
`CLAUDE.md` § GitHub operations tells a `/ship` session to read eight records
and take each one's targets from its own `Amends` field, because "the chain is
not linear". Status has a fixed form only in ADRs, whose status table reads
44 accepted and 4 superseded [corpus: adr_status]; RFCs state it in prose,
none of the 25 audits has a status field [corpus: audits_without_status], and
research opens its free-text field with 19 distinct words
[corpus: research_status_values]. `CLAUDE.md` links 29
files holding 222,577 words [corpus: claude_md_fanout].

### M3. Experience shares one search space with the rules

**Traces and decision logs record work and are read mostly by scripts, yet
sit in every search an agent runs.** The traces hold 467,624 words in 462 files
[experience: traces], against 1,577,780 words of Markdown and YAML outside
`src/` and `tests/` in all [corpus: volume]. Agents seldom read them: 108 of
7,103 trace steps read another trace, 15 a decision log
[experience: trace_steps_reading_traces, trace_steps_reading_decisions]. The
decision logs hold 4,834,440 bytes [experience: decision_logs], of which
question objects carried by events are 3,733,856 and the distinct ones
1,224,396 [experience: question_bytes]: each question is stored three times.
Their most valuable content is the hardest to reach: 456 of 1,326 answers are
free text rather than an offered option [experience: answered_questions,
free_text_answers], and those carry the maintainer's own reasoning.

### M4. Process text accretes, and only its rises are recorded

**The always-read process set has 41 recorded raises, from 293,333 to
316,420 bytes, and the ledger has no entry for a fall** [corpus:
budget_raises]; 28 of the raises cite a review or a review round
[corpus: budget_raises_citing_review]. Falls happen unrecorded: one raise ends
at 301,224 and the next starts from 300,668 (`sdd/process-budget.json`, the
BK-464 and BK-486 entries). Of 321 prose findings in the 13 longest review loops, 94%
were checkable by a command [report § Answer], so a rule written as prose is
often a check not yet built.

## Proposal

**Two classes of record, each with its own way in.** D1 draws the line, D2
makes status and amendment machine-readable, D3 and D4 give rules exact
generated views, D5 stops rules accreting as prose, and D6 and D7 make
experience reachable without letting it answer a question about rules.

### D1. Rules and experience

**A record is a rule if it binds work started today; it is experience if it
records what work met.** The class follows the path, so no file declares it.

| Class | Paths | Read how |
| --- | --- | --- |
| Rules | `sdd/specs/`, `sdd/adrs/`, `sdd/rfcs/`, `sdd/observe/`, `sdd/*.md` except `BACKLOG-DONE.md`, `sdd/backlog/`, `sdd/templates/`, `CLAUDE.md`, `CONTRIBUTING.md`, `.claude/` | Exact: by ID, by generated view (D3, D4), by default search |
| Experience | `sdd/traces/`, `sdd/decisions/`, `sdd/research/`, `sdd/audits/`, `sdd/BACKLOG-DONE.md`, `CHANGELOG.md`, `DEVELOPMENT_STORY.md` | By lookup (D6), by explicit path, later by search (D7) |

A rules-class record still says whether it binds: an RFC in Draft or Rejected
binds nothing, which D2's status records. An `.ignore` file at the root lists
the experience paths, so a broad search answers from rules and a search given
an experience path still reaches it. Probed in a scratch folder while writing
this RFC: Claude Code's Grep skipped a folder listed in `.ignore` when searching
its parent and found it when given the folder or a file in it; Glob listed it
either way. Shell `rg` honours `.ignore` too, and `--no-ignore-dot` turns that
off. No script or workflow runs `rg` outside a comment
[corpus: rg_in_scripts_and_ci], but derivations written into records do,
which Phase 0's rule handles.

### D2. Status and amendment, machine-readable

**Every RFC, audit and research document gets a status record a script can
read, without editing a record the process freezes.** ADRs keep their status
table ([`gen_adr_digest.py`](../../scripts/gen_adr_digest.py) already parses
it). RFCs, whose Status section is maintained as they are amended, gain the
same table form: `Status`, `Tracked as`, `Amends`, `Superseded by`. Audits and
research are never edited after writing
([`000-process.md` § Document types](../000-process.md#document-types)), so
their records live in one registry, `sdd/records.yml`: status from a fixed
vocabulary, what superseded it, and optional scope (spec IDs and paths). A
lint fails on a record without an entry, an entry without a record, a value
outside the vocabulary, or an `Amends` target that does not exist. `Amended
by` is never written: it is derived from the `Amends` fields, so it cannot
drift from them.

### D3. A brief per item

**`hatch run brief <ID>` prints, deterministically and within a word cap, what
work on an item must read before planning.** It assembles the index entry and
dossier, the open items sharing its spec IDs or named files (the Find step of
[`/ship` § Orient](../../.claude/skills/ship/SKILL.md#orient), with
[BUG-325](../BACKLOG.md)'s range fix as a prerequisite), the spec sections and
ripple rows those name, the effective rules (D4) whose scope covers them, and
pointers into experience: earlier traces on the same spec IDs and the files
their steps tagged misleading. The brief replaces searching, not judging:
Orient's verdicts stay the agent's. It is the handoff input for subagents and
for the fresh review session the token research found cheaper [report §
Learnings].

### D4. Effective rules, generated

**A generator turns the `Amends` fields into one view per amended record:
each amended clause, the records that amend it, in order, with links.**
Amended records stay as written (ADR immutability,
[`000-process.md` Rule 4](../000-process.md#rules)); the view is generated
with a `--check` gate, as `sdd/adrs/DIGEST.md` is. The `/ship` paragraph of
`CLAUDE.md` then points at the view instead of asking each reader to walk the
chain. With the view in place, `CLAUDE.md` is cut to its invariants, and
procedure that binds one area moves into a `CLAUDE.md` in that area's
directory.

### D5. A rule found twice becomes a check, and a raise names its offset

**A review finding that cites the same prose rule a second time opens a
check, and a process-budget raise records what it removed or when it is
re-judged.** A rule registry lists each normative rule once: its home, and
its enforcement (a gate in [`GATE-INVENTORY.md`](../GATE-INVENTORY.md),
review, or none). [BK-361](../BACKLOG.md)'s typography rules are the first
instance. The offset may never come from deleting a load-bearing reason
([`CLAUDE.md` principle 8](../../CLAUDE.md#principles)).

### D6. Decision logs, compact and looked up

**New answered events stop repeating the question, and `hatch run
decision-find` prints a dialog's question, its options with the rejected ones
marked, the answer and whether it was free text.** The answered event keeps
`tool_use_id`, answers and annotations; readers take the question from the
asked event. This amends
[RFC-0018](rfc-0018-decision-capture-at-dialog-time.md) D2 for new events only:
a log is never edited to match a reader. Before building, the phase explains
why recorded dialogs fell from 818 in October to 79 in November
[experience: dialogs_by_month], since a capture gap would undercut every
reader of the logs.

### D7. A search pilot over experience only

**Semantic or full-text search is tried on the experience paths, returns
`path:line` citations, and never answers a question about what binds.** The
pilot compares grep, full-text ranking and embeddings on questions taken from
the trace steps that read other traces or decision logs, scored by whether the
cited section is found. It runs as an optional extra, outside every gate.

<a id="phases"></a>
## Phases

**Each phase delivers one part, runs only under a decision rule fixed before
it starts, and can stop the RFC there.** Phase 0's rule is fixed here; the
others are fixed by an amendment to this RFC before they run.

| Phase | Delivers | Measure | Decision rule |
| --- | --- | --- | --- |
| 0 | D1 class map, D2 RFC tables and `sdd/records.yml` with its lint, `.ignore` | (a) Grep, with and without `.ignore`, over a query set fixed in the Phase 0 PR's first commit, before `.ignore` exists; (b) every `rg` derivation in a rules-class file whose search root contains an experience path (no path named means the repo root), enumerated by command in the PR | `.ignore` ships if (a) every query's rules-path hits are identical both ways and (b) each enumerated derivation gains `--no-ignore-dot` or an explicit path in the same PR; otherwise D1 and D2 ship and `.ignore` returns to this RFC as Draft |
| 1 | D3 brief | Search-and-reread cycles per delivery by [BK-414's dossier](../backlog/bk-414-sdd-lookup.md) method; related-item findings in review that the brief did not list | Fixed after [BK-420](../BACKLOG.md) reports, since the brief builds on the tool it measures |
| 2 | D6 | Bytes per answered event in new logs; the October to November drop explained | Fixed after the drop is explained |
| 3 | D4 view, `CLAUDE.md` invariants | Negative-tag rate of `CLAUDE.md`, `CLAUDE-REFERENCE.md` and amended ADRs [outcomes], against the rate at Phase 3's start | Fixed at Phase 3's start |
| 4 | D5 registry and budget offsets | Process-budget trend; prose share of review findings (`ship-report`) | Fixed at Phase 4's start |
| 5 | D7 pilot | Cited-section recall per method on the fixed question set | Adopt only if it beats grep and lookup, and never cites a rules-class path |

## Alternatives Considered

**Each alternative was weighed against the same two failures: an agent
missing a binding rule, and an agent citing one no longer in force.**

- **Semantic search over the whole corpus.** Rejected as the main path.
  Similarity is not authority: a superseded clause can rank first and be
  cited as binding. The joins here are exact IDs, which embeddings match
  poorly and lookups match perfectly. An index built on one branch answers
  wrongly on another, and a similarity result is harder to re-run than a
  command ([`CLAUDE.md` principle 9](../../CLAUDE.md#principles)). Kept for
  experience only, as D7.
- **Tiers by recency (hot, warm, cold).** Rejected: age does not decide
  whether a record binds. The oldest spec still in force binds; last week's
  trace does not.
- **Amending records in place.** Rejected in the scope dialog for generated
  views (D4): it would amend ADR immutability and the RFC lifecycle, and lose
  the amended text a reader may need to see.
- **A header in every record.** Rejected for audits and research: it edits
  records the process declares frozen. D2 uses a registry there.
- **Moving experience to another branch or repository.** Rejected: it breaks
  the links that make it useful; `BACKLOG-DONE.md` alone links traces 139
  times [corpus: done_register_trace_links].
- **Nested `CLAUDE.md` files alone.** Not enough on their own: rules that cut
  across areas (CHANGELOG, traces, ripples) have no directory to live in. Used
  inside D4 for area procedure only.
- **Waiting for BK-420.** Its result bears on D3 only, so Phase 1 waits for it
  and the rest does not.

## Impact

**No package change; the process changes phase by phase, each in its own
PR.**

- **Public API:** none; `__all__` is untouched.
- **Backwards compatibility:** non-breaking for users. For contributors, Phase
  0 adds a lint over `sdd/rfcs/`, `sdd/audits/`, `sdd/research/` and
  `sdd/records.yml`, a table to the RFC template, and a pointer from
  [`000-process.md` § Document types](../000-process.md#document-types) to
  the registry. Phase 2 amends RFC-0018 D2; Phase 3 edits `CLAUDE.md`.
- **Performance:** none at runtime. A broad Grep returns fewer files once
  `.ignore` ships.
- **Testing:** tests under `tests/scripts/` for the registry lint (each of its
  failure cases), the brief (determinism and the cap), the view generator's
  `--check`, and `decision-find`'s reading of both event forms.
- **Trace authoring:** unchanged. [ID-268](../BACKLOG.md),
  [BK-384](../BACKLOG.md), [BK-363](../BACKLOG.md) and [ID-267](../BACKLOG.md)
  concern how traces are written and closed, which this RFC leaves alone.

## Open Questions

**Five questions stay open; each names the phase that must answer it.**

1. **Clause addresses.** D4 needs `Amends` to name a clause, and ADRs have no
   stable clause anchors. Anchors added to accepted ADRs would be an edit Rule
   4 forbids, so the address may have to be a heading path. Phase 3.
2. **The body of an accepted RFC.** Is it a rule in itself, or only through
   the specs and ADRs it produced and D4's view? Phase 3.
3. **`sdd/observe/`.** Classed as rules here, because records feed specs and
   the ground register binds. Its records also read as experience; Phase 0
   confirms or splits the path.
4. **The dialog drop.** Fewer interactive sessions, or a capture gap in some
   session kind? Phase 2, first step.
5. **Glob.** Glob ignores `.ignore`, so a file listing still names experience
   files. Acceptable, since listing reads no content; Phase 0 records whether a
   trace shows otherwise.

## References

- Evidence: [`rfc-0032/corpus.py`](rfc-0032/corpus.py),
  [`rfc-0032/experience.py`](rfc-0032/experience.py),
  [`research/token-usage/report.md`](../research/token-usage/report.md),
  `scripts/report_trace_outcomes.py`
- Related RFCs: [RFC-0018](rfc-0018-decision-capture-at-dialog-time.md)
  (decision capture), [RFC-0020](rfc-0020-ship-token-interventions.md)
  (measured phases), [RFC-0016](rfc-0016-backlog-as-index.md) (backlog as
  index)
- Related ADRs: [ADR-0037](../adrs/0037-whole-file-gate-and-derived-figures.md)
  (figures name their derivation),
  [ADR-0040](../adrs/0040-backlog-as-index.md)
- Related items: BK-513, BK-397, BK-420, BUG-325, BK-361
- Lookup tool: [`scripts/sdd_lookup.py`](../../scripts/sdd_lookup.py)
