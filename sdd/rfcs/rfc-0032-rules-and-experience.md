# RFC-0032: Agents read the rules exactly and the experience by search

## Status

Accepted, 2027-01-02, by the maintainer, **for Phase 0 only**: classing the
corpus into rules and experience, the `Amends` field of an ADR for every RFC and
a status record for every audit and research document. These are built.
**`.ignore` and the trace schema's move failed [§ Phase 0's test](#phase-0-test)
and are Draft again**; text below that says what `.ignore` does describes the
draft, and trying it again needs an amendment. Phases 1 to 5 are proposed here so the
design is judged whole, and bind nothing yet; each runs only after an amendment
fixes its decision rule, as [RFC-0020](rfc-0020-ship-token-interventions.md) did
for its Phase 0. Tracked as **BK-513**. Scope, the amendment model, the place of
retrieval and the evidence's home were decided in decision log
`sdd/decisions/0c67f6d6-139f-5ad4-b0a3-36eba576abb8.jsonl`.

| Field | Value |
| --- | --- |
| Amends | — |

**Amended at acceptance**, after an unprimed review of the merged draft; decision
log `sdd/decisions/ac1a29e5-148f-58a2-9c49-e1471566d702.jsonl`:

- **Phase 0's rule can fail.** `.ignore` is scored before any search is fixed,
  against thresholds set here; the draft fixed each miss first and scored it after.
- **`sdd/records.yml` is specified** (D1, D2): it holds the class map, the status
  vocabulary and the companion folders, and one lint reads it.
- **Open Questions 1, 2, 3 and 5 are answered**; 4 stays open for Phase 2.
- **Corrected:** which scripts the schema move edits, the claim that one parser
  already read both tables, the unit of two byte figures, and a reason for
  leaving audits and research out of `.ignore` that no record supports.

Every `[corpus]` and `[experience]` figure below is measured at `179e052e`, this
RFC's acceptance, or, where that commit prints another value, at `416e3d2f`,
before the draft's PR merged master; the maintainer left those as measured.
Squash merges drop both commits from master's history, so fetch them from
`refs/pull/1226/head` and `refs/pull/1219/head`. Each figure names its
derivation: `[corpus: key]` and `[experience: key]` are lines printed by
[`rfc-0032/corpus.py`](rfc-0032/corpus.py) and
[`rfc-0032/experience.py`](rfc-0032/experience.py), which leave out this RFC's
own files, traces and decision logs, Phase 0's included; `[outcomes]` is
`hatch run report-trace-outcomes`, which counts its traces; `[report § n]` is
[`research/token-usage/report.md`](../research/token-usage/report.md).

## Summary

**An agent in this repo fails less on how much it reads than on whether what
it reads is current and binding.** The rule in force must be assembled by
hand from chains of amending records, only ADRs stated what they amend in a
fixed form before Phase 0, and the experience record shares one search space
with the rules it should never override. This RFC sorts every
process record into **rules** (what binds work now: specs, accepted decisions,
process docs, skills, the open backlog) and **experience** (what work met:
traces, decision logs, research, audits, the done register). It then gives
each half the access it needs: exact, generated views for rules, and lookup and
later search for experience; a broad search would skip only traces and decision
logs. It comes in six phases, and what a phase tests runs only under a decision
rule fixed before it; acceptance approves Phase 0.

## Motivation

**The token cost of the corpus is second order; the cost of finding the
binding part of it is not.** The backlog files, the files `CLAUDE.md` links
to and those one link further are 2.22%, 2.26% and 3.09% of re-read context
(the last an upper bound), and `CLAUDE.md` itself 2.5% of units [report § 3].
The report gives no combined figure and the groups overlap (`CLAUDE.md` links
`sdd/BACKLOG.md`), so the three together are at most their sum, 7.57%, and
shrinking any one saves little. What the evidence shows
instead is rules spread over amendment chains (M2), a growing experience
record sharing one search space with the rules (M3) and process text that
only grows (M4). The routing documents' trace tags (M1) locate where readers
fail, but are mostly not failures this RFC addresses.

### M1. The routing documents fail at about the corpus rate, in two places

**`sdd/BACKLOG.md` and `sdd/CLAUDE-REFERENCE.md` carry the most negative
trace tags [outcomes] because traces cite them most, not because they fail
more.** Without this RFC's trace they have 35 of 441 and 33 of 465 citing steps tagged, 7.9% and 7.1%, against
6.4% over all 7,101 steps [experience: negative_tag_rate, routing_doc_tags];
the trace-outcome report itself calls a high count on a file every trace
opens exposure rather than failure rate [outcomes]. Where the tags fall
matters more. On `BACKLOG.md`, 27 of the 35 name an item the trace works
(its `id`, `source_items` or `co_shipped_items`) and 3 another item: a stale
claim or prescription in an item's body, not the index that routed to it,
and nothing in this RFC prevents those. On `CLAUDE-REFERENCE.md`, 31 of
the 33 sit on the ripple-check table, whose rows answer a neighbouring
question ([BK-346](../BACKLOG.md)) and can outgrow their form: the Pre-work
index promises one line per trigger, and its Supported interpreter set row
runs to a paragraph [experience: routing_doc_tags]. BK-346 owns the rows'
shape; D3 only hands a reader the rows its item names.

### M2. The rule in force is assembled by hand

**Before Phase 0, twenty records, 13 ADRs and 7 RFCs, amended another, often
clause by clause, and a reader assembles the clause in force from several files**
[corpus: amending_records]. The count reads only what was structured then, an
ADR's `Amends` row and the notes below, because prose mentions an amendment
without making one [corpus: amendment_edges]. It leaves out the `Amends` rows
Phase 0 gave the RFCs, which `check_records.py` reads (D2). It counts amendments one record
makes to another; an RFC its own work revises in place, as RFC-0018's Status
records, holds the clause in force where it stands (D4). RFC-0024 is amended by six
records and ADR-0033 by five [corpus: most_amended]. For 28 of the 30
amendments the amended record carries a hand-written note [corpus:
amendment_edges]: 23 notes at the amended clause in 12 ADRs, 10 in the Status
sections of 4 RFCs [corpus: amended_by_notes]; the other two are `Amends`
rows with no note on their target [corpus: rows_without_note]. The generated
`sdd/adrs/DIGEST.md` holds 19 occurrences of "Amended by" (a Grep count). A
note tells the reader that a clause changed and which record to open; it does
not show the clause in force, and before Phase 0 no script checked a note
against the `Amends` field it mirrors (`git grep -l "Amended by" 38fd260 --
scripts` finds only `observe_dialogs.py`, which prints the amendment lines of
observe records). `CLAUDE.md` § GitHub operations tells a
`/ship` session to read eight records and take each one's targets from its own
`Amends` field, because "the chain is not linear". Only an ADR stated what it
amends in a fixed form, its `Amends` row; its status table also reads 44
accepted and 4 superseded [corpus: adr_status]. An RFC's status term is already read and gated: the
index reads the term that opens its `## Status` section or its older
`**Status:**` header line, from the template's vocabulary, and
`check_sdd_index.py` R3 fails an RFC without one
([spec 047 DOCFRAME-010](../specs/047-docs-framework-tooling.md)); a
successor follows the `Superseded by` term. What an RFC stated only in prose
was what it tracks and amends;
none of the 25 audits has a status field [corpus: audits_without_status], and
research opens its free-text field with 19 distinct words
[corpus: research_status_values]. `CLAUDE.md` links 29
files holding 222,671 words [corpus: claude_md_fanout].

### M3. Experience shares one search space with the rules

**Traces and decision logs record work and are read mostly by scripts, yet
sit in every search an agent runs.** The traces hold 467,500 words in 462 files
[experience: traces], against 1,577,850 words of Markdown and YAML outside
`src/` and `tests/` in all [corpus: volume]. Agents seldom read them: 108 of
7,101 trace steps read another trace, 15 a decision log
[experience: trace_steps_reading_traces, trace_steps_reading_decisions]. The
decision logs hold 4,839,981 bytes [experience: decision_logs], of which
question objects carried by events are 3,728,668 and the distinct ones
1,221,094 [experience: question_bytes]: each question is stored three times.
86 of 1,323 answers are free text rather than an offered option
[experience: answered_questions, free_text_answers], and only those record the
maintainer's own words rather than a choice.

### M4. Process text accretes, and only its rises are recorded

**The always-read process set has 42 recorded raises, from 293,333 to
316,447 bytes, and the ledger has no entry for a fall** [corpus:
budget_raises]; 28 of the raises cite a review or a review round
[corpus: budget_raises_citing_review]. Falls happen unrecorded: one raise ends
at 301,224 and the next starts from 300,668 (`sdd/process-budget.json`, the
BK-464 and BK-486 entries). Of 321 prose findings in the 13 longest review
loops, 130 are checkable by a command, grep, count or link check, 171 by
listing the cases and 20 only by judgment, and 34 cite a rule [report § 5].
How many of the 130 existed before review is not measured: from round 4 on,
49 to 78% of a loop's findings were caused by an earlier fix in it
[report § Answer], and no check run before review finds those.

## Proposal

**Two classes of record, each with its own way in.** D1 draws the line, D2
makes status and amendment machine-readable, D3 and D4 give rules exact
generated views, D5 stops rules accreting as prose, and D6 and D7 make
experience reachable without letting it answer a question about rules.

### D1. Rules and experience

**A record is a rule if it binds work started today; it is experience if it
records what work met.** The class follows the path, so no file declares it,
with two exceptions a script derives: a dossier follows its item's register, and
a `CLAUDE.md` is a rule wherever it sits. The map's one copy is the `classes`
section of `sdd/records.yml`, which the lint reads (D2);
[`000-process.md` § Document types](../000-process.md#document-types) has the
two definitions and a link to it. The table below is the map as accepted; its last
column is the Draft `.ignore`.

| Class | Paths | Read how | In `.ignore` |
| --- | --- | --- | --- |
| Rules | `sdd/specs/`, `sdd/adrs/`, `sdd/rfcs/`, `sdd/observe/`, `sdd/formal/`, `sdd/*.md` except `BACKLOG-DONE.md`, the `sdd/backlog/` dossiers of open items, `sdd/templates/`, `sdd/process-budget.json`, `sdd/records.yml` (D2), every `CLAUDE.md` (D4), `CONTRIBUTING.md`, `FEATURES.md`, `CHANGELOG.md`, `.claude/`, `.github/PULL_REQUEST_TEMPLATE.md`, the trace schema | Exact: by ID, by generated view (D3, D4), by default search | — |
| Experience | `sdd/traces/` except the trace schema, `sdd/decisions/` | By lookup (D6), by explicit path, later by search (D7) | Yes |
| Experience | `sdd/research/`, `sdd/audits/`, `sdd/BACKLOG-DONE.md`, the `sdd/backlog/` dossiers of done items, `DEVELOPMENT_STORY.md` | By default search, by explicit path, later by search (D7) | — |

**A dossier is a rule while its item is open and experience once it is
done.** A dossier stays in `sdd/backlog/` when its item closes, linked from
the done register ([ADR-0041](../adrs/0041-done-register-links-dossiers.md)),
and then records what the work met. So the map reads the registers, not the
folder: a dossier an open item's `Detail:` line links is a rule, and one the
done register links instead is experience. An open item that cites a done
item's dossier in prose delegates to it, as below, and does not reclass it.
Of 110 dossiers that gives 72 rules and 38 experience, with none linked from
neither [corpus: dossier_classes]. No file moves or declares its class:
closing the item, which already moves its entry between the registers,
reclasses its dossier. Even an open dossier's prescription stays advisory
([`BACKLOG.md` § How this file works](../BACKLOG.md#how-this-file-works)).

Outside the map, and left alone here: code, tests, user documentation,
repository and tool configuration, and generated data, a `CLAUDE.md` inside
them excepted. That is `src/`,
`tests/`, `scripts/`, `docs-src/`, `examples/`, `benchmarks/`, `infra/`,
`packaging/`, `assets/`, `.githooks/`, `.github/` except its pull-request
template, `sdd/backlogid.json` (generated from the backlog), `README.md`,
`SECURITY.md`, `CODE_OF_CONDUCT.md` and the root configuration files
(`pyproject.toml`, `.pre-commit-config.yaml`, `mkdocs.yml` and the rest, which
the `classes` section lists as outside the map). The lint fails on a tracked path
outside all three lists (D2). `sdd/records.yml` is a rule because a status it
records, such as an audit superseded, binds the reader who finds it. The pull-request template
is a rule because its checklist binds every PR, and `sdd/process-budget.json`
because it holds the cap the process-budget gate enforces; its `raises` list
is history inside a rules file. `CHANGELOG.md` is rules because its
`[Unreleased]` section states the current change set
([`CLAUDE.md` principle 3](../../CLAUDE.md#principles)) and a ripple check
searches it; its released sections are history it never edits.

**The trace schema is a rule inside an experience path, so it leaves that
path when `.ignore` ships.** `sdd/traces/_schema.yml` binds every trace
written today ([`CLAUDE.md` § Trace authoring](../../CLAUDE.md#trace-authoring))
and owns the CHANGELOG-required rule (its `audience` description), yet sits in
the folder `.ignore` would hide. Re-including it by a negation was tested in a
scratch folder: a broad Grep and `rg` then found the schema, but a search given
the folder found only the schema and no trace, which breaks the explicit-path
access this class promises. So the Phase 0 PR that ships `.ignore` also moves
the schema to `sdd/templates/trace-schema.yml`, a rules path the map already
covers and the folder that holds the shape an authored record takes (decided
in this RFC's decision log). It touches 51 references in 27 tracked files
[corpus: schema_path_references], among them
[`rfc-0016-measure.py`](rfc-0016-measure.py), an RFC's evidence script that
reads the schema at the working tree by default and so is code, not an RFC
body: it reads the new path and falls back to the old one for a `--at`
revision before the move. It also edits 11 code sites in 5 files that build the
path from parts, such as `TRACES_DIR / "_schema.yml"` in
`scripts/check_traces.py`, which no text search for the path finds and which
fail first [corpus: schema_path_code_sites]. Another 40 in 17 files sit in
records the process keeps as written (research, the done register).
**A script still run on new data accepts both paths; one that reads a fixed
past keeps the old one.** In `research/token-usage/`, `tokkit.py` classifies
sessions recorded on either side of the move and `trace_corpus.py` reads the
working tree's traces, so both gain the new path beside the old. Each spells it
as an escaped regex the literal count does not see (a Grep for
`traces/_schema\.yml`). The case in `tests/scripts/test_tokkit.py` that pins the
old path, one of the 51, stays and gains a twin for the new. `surface.py` sizes
files at fixed dates and `workitems.py` reads recorded extracts, so those two
stay as written. Two lines in the kept records carry a Markdown link to it, which `scripts/docs/check_links.py` (and
`check_docs_framework.py` G-05) fails once their target is gone
[corpus: schema_path_links]. Their targets are corrected as a factual
correction, the one edit [`000-process.md` § Document types](../000-process.md#document-types)
allows a research document, and the done register's entry is treated alike;
the prose mentions keep the old path, which is the move's cost. So do the other
7, in 4 RFC bodies: each says what was read or built at that path, RFC-0020's
being a recorded `git log` derivation, and whether an RFC binds (Open Question 2)
does not turn a record of the past into a pointer. 12 traces open with a
`yaml-language-server` comment naming `_schema.yml` beside them (`git grep -l
'schema=.*_schema.yml' 38fd260 -- sdd/traces`); a trace is never rewritten, so an editor
stops validating those, and no gate reads the comment. The schema's own
`$id` moves with it. Without `.ignore` the schema stays
where it is, classed as a rule by the map's entry for it.

**Class decides authority; `.ignore` decides only what a broad search skips.**
An experience record never binds on its own. Where a rules file delegates to
one, the delegation binds and the cited section binds through it: for example,
[`/rvw-pr`](../../.claude/skills/rvw-pr/SKILL.md) Step 2 binds a prose finding
to the form [research § 9.4](../research/research-appropriate-level-of-detail.md)
gives, and the [ADR template](../templates/adr-template.md) names a research
document the source of truth for its gate. A broad search must therefore still
reach research and audits. So `.ignore` lists only `sdd/traces/` and
`sdd/decisions/`. They hold the bulk M3 measures, and the scripts that read
them open them by path rather than by `rg` [corpus: rg_in_scripts_and_ci].

A rules-class record still says whether it binds: an RFC in Draft or Rejected
binds nothing, which its status term already records (D2). A search of the rules-class files
for "records, not instructions", "historical reference", "point-in-time",
"never rewritten", "history conflict", "not contracts" and "spec governs"
found three statements classing `sdd/rfcs/` as records, and Phase 0 amended
each to say that an accepted RFC binds as far as its Status says (Open Question 2
has the precedence). They are the *Authority direction amended* trigger in both
presentations of the ripple-check table in `sdd/CLAUDE-REFERENCE.md`, which
must stay in parity: the Pre-work index row skipped `sdd/rfcs/` as "records, not
instructions", and the Detailed checklist row skipped it as point-in-time. The
third is the RFC row of
[`000-process.md` § Document types](../000-process.md#document-types), which
kept an RFC "as historical reference". The search also finds
[`CLAUDE.md` principle 5](../../CLAUDE.md#principles), "Backlog vs history
conflict: backlog is wrong", which does not conflict with D1: it ranks two
accounts of what happened, where experience is the better witness, while D1
asks what binds work started today. And it finds
[`000-process.md` § Attribution inside the intent domain](../000-process.md#attribution-inside-the-intent-domain) item 4,
"ADRs and RFCs record decisions, not contracts", where a spec governs either
on what the system must do. D1 keeps that order: class says a record may
bind, and inside the rules class a spec outranks an ADR or RFC, except where it
defers to one, as [spec 050](../specs/050-doc-graph-model.md) does to RFC-0012 on
the graph's model.

**A trace is never rewritten, so a renamed ripple-check row leaves old trace
`section:` strings as written.** The Detailed checklist's *Authority direction
amended* row already said so: a trace is "a record of what was read, never
rewritten". The preamble of the same table said the opposite in three places,
which Phase 0 amended to match that row (decided in this RFC's decision log):
the prose above the Pre-work index said to "update both presentations and any
trace `section:` strings that cite the row by name"; its next paragraph listed
trace `section:` strings among what the parity gate leaves to the renamer; and
the source comment said renaming a row "requires updating those too". A
reader of a trace takes its section string as the row's name when the trace
was written. A search of the file for "section strings" and "`section:`
strings" found those three and no fourth.

**What `.ignore` hides was probed in a scratch folder while writing this
RFC.** Claude Code's Grep skipped a folder listed in `.ignore` when searching
its parent and found it when given the folder or a file in it; Glob listed it
either way. Shell `rg` honours `.ignore` too, and `--no-ignore-dot` turns that
off; Grep has no such switch, so a Grep that must reach an ignored folder is
given it as its path. Grep is the search
[`CLAUDE-REFERENCE.md` § GitHub PR I/O split](../CLAUDE-REFERENCE.md#github-pr-io-split)
tells a session to use locally, and two queries of Phase 0's test name it.
`phase0.py` runs them as `rg --hidden`. Claude Code's own Grep agreed on the
local-machine query in a scratch folder: it missed the sentinel with `.ignore`,
and found it without and when given the folder.

### D2. Status and amendment, machine-readable

**Every audit and research document gets a status record, and every RFC the
`Amends` field an ADR has, all read by a script, without editing a record the
process freezes.** ADRs keep their status table
([`gen_adr_digest.py`](../../scripts/gen_adr_digest.py) already parses it).
RFCs, whose Status section is maintained as they are amended, keep the status
term that opens it, which DOCFRAME-010's reader and R3 already use, and gain
after the paragraph it opens a one-row table in the ADR table's form, `| Amends
| … |`. `gen_adr_digest.py` returns nothing for a table without a `Status` row
(`_table_meta`), so Phase 0 split its row reader out (`status_rows`), and the
digest and the lint share it. The cell holds record IDs, `RFC-NNNN` or
`ADR-NNNN`, or `—` when the RFC amends no record. A change to a process or
research document is not an edge between records and stays in the Status prose.

**An RFC amends a record when the text of either says that it changes, narrows,
pauses or replaces one of the record's clauses.** A change it only proposes, or
leaves to an ADR, is that ADR's amendment: RFC-0015, a Draft, leaves its change
of ADR-0035 to the ADR it would graduate to, and RFC-0017's change of ADR-0011
is in ADR-0042's row. Moving the code that implements a record amends nothing:
RFC-0025 freezes the implementation of RFC-0017, RFC-0021, ADR-0042 and ADR-0047
on a branch and says that none of these decisions is withdrawn. An amendment
stated only in an RFC's body counts: RFC-0024's pause amends RFC-0017's D3 (its
§ Alternatives Considered), and RFC-0017's Status records the pause without an
`Amended by` note, so the lint reports it.

The ADR table's other rows stay out: an RFC's successor already has a home, its
status line reading `Superseded by RFC-XXXX` in the template's vocabulary, and a
`Superseded by` cell would give the fact a second home nothing compares (R3
reads the keyword only). The item an RFC is tracked as stays in its Status
prose; no ADR field holds it. The template changes the same way, so its
vocabulary line stays the first under `## Status`, where `scripts/docs/scan.py`
reads it at import: a table there would make it raise, failing every script that
imports it, `check_sdd_index.py` included. Three RFCs, 0005 to 0007, used an
older `**Status:**` header line instead of a `## Status` section (a search of
`sdd/rfcs/` for both forms); `_rfc_status` reads either. Phase 0 converted the
three to the template form, keeping their status text, so the table has one
place and the lint reads one form.

An audit is never edited after writing and research only to correct a fact
([`000-process.md` § Document types](../000-process.md#document-types)), so
their records live in one registry, `sdd/records.yml`: a status, `current` or
`superseded`, and for the second the path of what superseded it. **An entry is
`superseded` only where the document or its successor says so in writing**;
every other entry is `current`, which claims no more than that no record
replaces it. Where a research document's own free-text `**Status:**` field says
otherwise, the registry governs: the field is frozen with the document and
cannot follow a later supersession, which is the reason the registry exists. A
research document is a top-level `sdd/research/research-*.md` file, or a
subfolder of `sdd/research/` with a `report.md`, or with a `README.md` and no
top-level document linking into it; one registry entry covers the folder. A
subfolder a top-level document links into and that has no `report.md` is that
document's companion (§ Document types) and gets no entry. That gives 71
documents, 65 files and 6 folders, and 5 companions [corpus:
research_documents]. Two subfolders have neither an entry file nor a link, so
the registry's `companions` section names what each serves, which need not be a
research document: `tla-poc` serves `research-id-147b-tla-poc.md`, which names
it in prose, and `bk-456-split` BK-456's dossier.

**One lint, `scripts/check_records.py`, reads the registry and every `Amends`
row, and the registry or the amending record is the side that governs.** It runs
in `lint` and in `docs-gate`, because a diff of these documents alone skips every test job
(`check_sdd_index.py` states why). It fails, naming the file, on:

- an audit or research document without an entry, or an entry without its document;
- a value outside the vocabulary, or a `superseded` entry whose successor is not
  a file or leads back to it;
- a research subfolder that is neither a document nor a companion;
- a misnamed RFC or one without an `Amends` row, an `Amends` target that is no
  other record, or two records with one number;
- a tracked path the map leaves unclassed. A `CLAUDE.md` under a folder `.ignore`
  lists (D4) is checked from when `.ignore` ships;
- a file it reads that is not UTF-8.

RFC status stays R3's: the lint reads an RFC's table and leaves its status term
to the check that owns it. No `Amended by` field is added: a reader that needs it
derives it from the `Amends` fields. The hand-written notes amended records
already carry (M2) stay as written, and the same lint reports each note no
`Amends` field backs and each `Amends` target that carries no note, reading a
note's record ID across a line break (ADR-0014's wraps). A report, not a failure,
because on an ADR closing the gap edits an accepted record, which Rule 4 forbids
until Phase 3 adds its exception (Open Question 1).

### D3. A brief per item

**`hatch run brief <ID>` prints, deterministically and within a word cap, what
work on an item must read before planning.** It assembles the index entry and
dossier, the open items sharing its spec IDs or named files (the Find step of
[`/ship` § Orient](../../.claude/skills/ship/SKILL.md#orient), with
[BUG-325](../BACKLOG.md)'s range fix as a prerequisite), the spec sections and
ripple rows those name, the ADRs and RFCs that name those spec IDs or files
in their text, each with its status and its `Amends` chain (D2), and
pointers into experience: earlier traces on the same spec IDs and the files
their steps tagged misleading. A rule's scope is that text, derived per
brief; no record gains a scope field, which would drift from the text it
summarises. When Phase 3 ships D4, the brief prints each chain's view in its
place. The brief replaces searching, not judging:
Orient's verdicts stay the agent's. It is the handoff input for subagents and
for the fresh review session the token research found cheaper [report §
Learnings].

### D4. Effective rules, generated

**A generator turns the `Amends` fields into one view per amended record:
each amended clause, the records that amend it, in order, with links.**
Its subject is an amendment made by another record. An RFC's own build steps,
probes and follow-ups also revise it in place and list each revision in its
Status section, as RFC-0018's lists six; that rewrites the clause where it
stands, so the clause in force needs no assembly and no view, and no `Amends`
row is possible, there being no amending record. The notes of M2 already mark
each amended ADR clause in place. What the view
adds is the whole chain in one file: a reader of the eight `/ship` records
gets the amended clauses of all of them, ordered across records, with RFC
amendments placed at the clause rather than in a Status section. A `--check`
gate fails when a view and its `Amends` fields disagree, as the one for
`sdd/adrs/DIGEST.md` does. The view edits no amended record: Rule 4's
exception (Open Question 1) allows a hand-written note at the clause, and the
amended text itself stays frozen ([`000-process.md` Rule 4](../000-process.md#rules)). The
`/ship` paragraph of `CLAUDE.md` then points at the view instead of asking
each reader to walk the chain. With the view in place, `CLAUDE.md` is cut to its invariants, and
procedure that binds one area moves into a `CLAUDE.md` in that area's
directory. D1 classes a `CLAUDE.md` as a rule wherever it sits, inside a path
the map leaves outside included (only the root one exists today, a Glob for
`**/CLAUDE.md`), and none goes under a folder `.ignore` lists, where a broad
search would skip it.

### D5. A rule found twice becomes a check, and a raise names its offset

**A review finding that cites the same prose rule a second time opens a
check, and a process-budget raise records what it removed or when it is
re-judged.** A rule registry lists each normative rule once: its home, and
its enforcement (a gate in [`GATE-INVENTORY.md`](../GATE-INVENTORY.md),
review, or none). [BK-361](../BACKLOG.md)'s typography rules are the first
instance. The offset may never come from deleting a load-bearing reason
([`CLAUDE.md` principle 8](../../CLAUDE.md#principles)).

### D6. Decision logs, looked up

**`hatch run decision-find` prints a dialog's question, its options with the
rejected ones marked, the answer and whether it was free text; the logs stay
as RFC-0018 records them.** It reads the answered event's own `tool_input`
questions first, as `scripts/observe_dialogs.py` `dialogs()` does, so an answer
whose asked line sits in another session's log or is missing (the recorder
fails open, and BK-510 found answers filed under another session) keeps its
options. The triple storage M3 measures is not compacted: dropping the
questions from new events would make the recorder interpret payloads, which
[RFC-0018](rfc-0018-decision-capture-at-dialog-time.md) D1 ("Verbatim, not
parsed") rules out, would blank `dialogs()`'s option labels, and would lose the
options for good wherever the asked line is absent; and once `.ignore` hides
the logs their bytes cost disk, not search (decided in this RFC's decision
log). Nothing in RFC-0018 is amended. Before building, the phase explains
why recorded dialogs fell from 740 in October to 57 in November
[experience: dialogs_by_month]. Two known causes account for an unmeasured
part. BK-486 (`sdd/BACKLOG-DONE.md`, merged 2026-10-23) stopped recording
dialogs tagged housekeeping, and holds a base-branch or detached session's
events in the ignored `sdd/decisions/.pending/` until it commits on a work
branch. And the count reads only the logs in the measured checkout, so a
session whose branch is not merged is missing. Only what those leave is a
candidate capture gap, which would undercut every reader of the logs.

### D7. A search pilot over experience only

**Semantic or full-text search is tried on the experience paths, returns
`path:line` citations, and never answers a question about what binds.** The
pilot compares grep, full-text ranking and embeddings on questions taken from
the trace steps that read other traces or decision logs, scored by whether the
cited section is found. It runs as an optional extra, outside every gate.

<a id="phases"></a>
## Phases

**Each phase delivers one part and can stop the RFC there; what it tests runs
only under a decision rule fixed before it starts.** In Phase 0 that is
`.ignore` and the schema move. The class map, `sdd/records.yml`, the `Amends`
rows, the lint and the amended statements are approved outright: their check is
the lint and its tests, not a measure. The other phases' rules are fixed by an
amendment to this RFC before they run.

| Phase | Delivers | Measure | Decision rule |
| --- | --- | --- | --- |
| 0 | D1 class map in `sdd/records.yml`, the statements D1 amends (three on `sdd/rfcs/`, three on renamed rows), D2 RFC `Amends` rows (RFC-0005 to 0007 first converted to the template form), the status records and their lint; `.ignore` with the trace schema moved to `sdd/templates/trace-schema.yml` and the two kept links to it corrected | [§ Phase 0's test](#phase-0-test) | `.ignore` and the schema move ship unless one of the three stop conditions in [§ Phase 0's test](#phase-0-test) holds; then the schema stays where it is and `.ignore` returns to this RFC as Draft. **Outcome: condition 1 held** ([§ Result](#phase-0-result)) |
| 1 | D3 brief, with D2's `Amends` chains until Phase 3 adds D4's views | Search-and-reread cycles per delivery by [BK-414's dossier](../backlog/bk-414-sdd-lookup.md) method; related-item findings in review that the brief did not list | Fixed after [BK-420](../BACKLOG.md) reports, since the brief builds on the tool it measures |
| 2 | D6 | Trace steps reading a decision log that `decision-find` answers (question, options and answer found); the October to November drop explained | Fixed after the drop is explained |
| 3 | D4 view, `CLAUDE.md` invariants | Negative-tag rate of the steps citing `CLAUDE.md` or an amended ADR, the files D4 changes or replaces for a reader (the method of [experience: negative_tag_rate, routing_doc_tags]), against their rate at Phase 3's start and the corpus rate, so exposure is not read as failure | Fixed at Phase 3's start |
| 4 | D5 registry and budget offsets | Process-budget trend; prose share of review findings (`ship-report`) | Fixed at Phase 4's start |
| 5 | D7 pilot | Cited-section recall per method on the fixed question set | Adopt only if it beats grep and lookup, and never cites a rules-class path |

<a id="phase-0-test"></a>
### Phase 0's test

**`.ignore` is scored on the searches the rules text prescribes, as they stand,
before any of them is fixed.** The query set is committed before `.ignore`
exists, with the command that enumerated it, and then not changed. It is every
search that `CLAUDE.md`, a process doc in `sdd/*.md`, a skill or an agent file
tells its reader to run and whose root contains `sdd/traces/` or
`sdd/decisions/`, each with its placeholders filled by one committed value.

- **Reach.** A query whose task covers one of the two folders gets a sentinel
  file seeded in that folder, of a type the query reads. It runs first without
  `.ignore`, where it must find the sentinel or is not a valid query, and then
  with it; the second run scores. A query whose task excludes the folders, such
  as the *Authority direction amended* row, gets no sentinel, and nor does a
  rename, since a trace is never rewritten (D1).
- **Benefit.** For every query in the set, the share of the files it hits that
  lie in the two folders, without `.ignore`.

**`.ignore` does not ship if any of these holds:**

1. more than one query misses its sentinel in the scoring run;
2. a query that missed still misses after the text that prescribes it gains an
   explicit path or `--no-ignore-dot`;
3. the median share is under 25%, so hiding the folders would save a search
   little.

The two thresholds are the maintainer's choice, not derived from a measurement.
A pass leaves work, not a further test: the PR enumerates by command the recorded
`rg` derivations whose root contains either folder, adds `--no-ignore-dot` to
those in text that is still edited, and has `.ignore` state in a comment how to
re-run one in a record kept as written. A Grep that a record states in prose has
no form a command can enumerate, so the same comment covers it (Grep is given the
folder as its path). What the test cannot reach is a search no text prescribes,
such as an agent's own during a ripple check; that is the risk an accepted Phase
0 takes.

<a id="phase-0-result"></a>
#### Result, 2027-01-02

**`.ignore` does not ship: where it takes effect, two prescribed searches miss,
and one is allowed (condition 1).** The query set and its scorer are
[`rfc-0032/phase0.py`](rfc-0032/phase0.py), six searches, committed at `9e3b690a`
before the first run. That run passed: the local-machine reference Grep missed its
sentinel, the close sweep of `sdd/BACKLOG.md` found its own, both are found after a
fix (condition 2), and the median share was 25.9% (condition 3).

The pass did not hold on repetition. The close sweep names several folders, and
`rg` with its default threads then applies a parent `.ignore` only sometimes. Each
row is 200 runs of the sweep per case
([`rfc-0032/close_sweep.py`](rfc-0032/close_sweep.py), on 4 CPUs):

| `rg` | `.ignore` | Threads | Sentinel found | Output empty |
| --- | --- | --- | --- | --- |
| 14.1.0 | — | default | 195 | 5 |
| 14.1.0 | — | `-j1` | 200 | 0 |
| 14.1.0 | yes | default | 193 | 7 |
| 14.1.0 | yes | `-j1` | 0 | 0 |
| 15.1.0 | — | default | 196 | 4 |
| 15.1.0 | — | `-j1` | 200 | 0 |
| 15.1.0 | yes | default | 28 | 6 |
| 15.1.0 | yes | `-j1` | 0 | 0 |

So the sweep found its sentinel only where `.ignore` was not applied, and the
maintainer counted the test as failed (decision log of the acceptance). An empty
sweep also scores a share of 0, which takes the median from 25.9% to 7.1%, under
condition 3's 25%. The empty output is a defect of the prescribed command with or
without `.ignore`, filed as [BUG-350](../BACKLOG.md).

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
- **Rewriting a record in place when another record amends it.** Rejected in
  the scope dialog for generated views (D4): it would amend ADR immutability
  and the RFC lifecycle, and lose the amended text a reader may need to see.
  This is not the revision an RFC's own work already makes to it, which D4
  leaves alone.
- **A header in every record.** Rejected for audits and research: it edits
  records the process declares frozen. D2 uses a registry there.
- **Moving experience to another branch or repository.** Rejected: it breaks
  the links that make it useful; `BACKLOG-DONE.md` alone links traces 140
  times [corpus: done_register_trace_links].
- **Nested `CLAUDE.md` files alone.** Not enough on their own: rules that cut
  across areas (CHANGELOG, traces, ripples) have no directory to live in. Used
  inside D4 for area procedure only.
- **Compacting decision logs.** Rejected (D6): new answered events without
  their questions would reverse RFC-0018 D1's verbatim rule and lose the
  options of any answer whose asked line is absent, to save bytes that cost disk,
  and search only until `.ignore` ships.
- **Waiting for BK-420.** Its result bears on D3 only, so Phase 1 waits for it
  and the rest does not.

## Impact

**No package change; the process changes phase by phase, each in its own
PR.**

- **Public API:** none; `__all__` is untouched.
- **Backwards compatibility:** non-breaking for users. For contributors, Phase
  0 adds `scripts/check_records.py` over `sdd/rfcs/`, `sdd/audits/`, `sdd/research/` and
  `sdd/records.yml`, an `Amends` row to the RFC template after its status
  line (D2), a pointer from
  [`000-process.md` § Document types](../000-process.md#document-types) to
  the registry; it amends that table's RFC row, both presentations of the
  *Authority direction amended* trigger in `sdd/CLAUDE-REFERENCE.md` and the
  ripple-check table's three rename instructions for trace `section:`
  strings, converts RFC-0005 to 0007 to the template's Status form, and, with
  `.ignore`, moves the trace schema to `sdd/templates/trace-schema.yml`,
  correcting the two links to it in kept records (D1). The
  always-read process files did not grow. Phase 2 adds a reader and amends nothing in RFC-0018; Phase 3 edits
  `CLAUDE.md`.
- **Performance:** none at runtime. A broad Grep skips `sdd/traces/` and
  `sdd/decisions/` once `.ignore` ships.
- **Testing:** tests under `tests/scripts/` for the registry lint (each of its
  failure cases), the brief (determinism and the cap), the view generator's
  `--check`, and `decision-find`'s reading of both event forms.
- **Trace authoring:** unchanged. [ID-268](../BACKLOG.md),
  [BK-384](../BACKLOG.md), [BK-363](../BACKLOG.md) and [ID-267](../BACKLOG.md)
  concern how traces are written and closed, which this RFC leaves alone.

## Open Questions

**One question stays open, for Phase 2; the other four were answered at
acceptance.**

1. **Clause addresses and Rule 4. Answered:** Rule 4 gains one exception, an
   `Amended by` note added at the amended clause of an accepted ADR, with nothing
   else changed. The notes of M2 become legal and are the addresses D4 needs.
   Phase 3 amends Rule 4; until then Phase 0's lint only reports a missing note.
2. **The body of an accepted RFC. Answered:** it binds as far as its Status says,
   and a spec, an ADR or a process doc governs where they disagree, unless it
   defers to the RFC or the RFC's `Amends` row names it. Practice already
   reads it so: RFC-0024's R1 is headed "D1 to D11 are binding", and
   `000-process.md` Rules 3 and 5 cite RFC-0024, RFC-0025 and RFC-0031 as their
   authority.
3. **`sdd/observe/`. Answered:** rules, unsplit. A frozen record governs the spec
   written from it, and an input file says in its own opening that it "binds
   nothing until the session decides it", as a Draft RFC's status does.
4. **The dialog drop. Open, for Phase 2's first step.** How much do BK-486's
   exclusions (housekeeping dialogs, events held in `.pending/`) and logs on
   unmerged branches explain, and is the rest fewer interactive sessions or a
   capture gap in some session kind? The work fell too: master took 133, 14 and 2
   commits in October, November and December 2026 (`git rev-list --count
   --since=<first> --until=<next first> 38fd260`, UTC months) against 740, 57 and
   2 dialogs, this RFC's own left out [experience: dialogs_by_month]. Two falls side by side do not show
   that no session went unrecorded.
5. **Glob. Answered:** acceptable. Glob ignores `.ignore`, so a file listing still
   names experience files, but listing reads no content, and no trace step that
   mentions Glob reports being misled by a listing (every step containing the word,
   read at `38fd260`).

## References

- Evidence: [`rfc-0032/corpus.py`](rfc-0032/corpus.py),
  [`rfc-0032/experience.py`](rfc-0032/experience.py),
  [`rfc-0032/phase0.py`](rfc-0032/phase0.py),
  [`rfc-0032/close_sweep.py`](rfc-0032/close_sweep.py),
  [`research/token-usage/report.md`](../research/token-usage/report.md),
  `scripts/report_trace_outcomes.py`
- Related RFCs: [RFC-0018](rfc-0018-decision-capture-at-dialog-time.md)
  (decision capture), [RFC-0020](rfc-0020-ship-token-interventions.md)
  (measured phases), [RFC-0016](rfc-0016-backlog-as-index.md) (backlog as
  index)
- Related ADRs: [ADR-0037](../adrs/0037-whole-file-gate-and-derived-figures.md)
  (figures name their derivation),
  [ADR-0040](../adrs/0040-backlog-as-index.md)
- Related items: BK-513, BK-397, BK-420, BUG-325, BK-361, BK-346 (the
  ripple-check rows Phase 0 amends)
- Lookup tool: [`scripts/sdd_lookup.py`](../../scripts/sdd_lookup.py)
