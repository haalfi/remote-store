# RFC-0018: Capture interview decisions where they are made

## Status

Accepted, 2026-10-04. Tracked as **BK-397**. Drafted 2026-10-03. § Build order
step 0 ran on 2026-10-03 (§ Step 0 observations); D1, D3 and D4.0 are amended to
what it observed. A failure-probe follow-up the same day amends D2, D3 and D4.2,
D2 to an inference rather than an observation. On acceptance the maintainer
omitted the `failed` path until it is observed (§ Open Questions 5), which
amends the Summary, D1, D3 and D4. Built: steps 1 and 2 and D2's commit and
exclusion mechanics. Step 3 is not. Step 2's review (2026-10-09) amends D2, by
the maintainer's choice of remedy, to let a line that is not a record be
deleted, and one of two differing answers to one dialog once the maintainer
has picked the record. BK-486 (2026-10-23) amends D1, to leave a dialog tagged
housekeeping unrecorded, D2, to hold a base-branch or detached event until
the session commits on a work branch, D3, for the `promoted` line that binds
the moved events there, and D4.0, to read "next" in the log's line order
(§ Follow-up: `metadata` reaches `PreToolUse` only). Its follow-up (2026-10-24)
amends D2 to stage and promote from the git hook `.githooks/pre-commit`: the
Claude hook it replaces fired on `git commit` only, never on `git -C <path>
commit`, the form cloud sessions use.

| Field | Value |
| --- | --- |
| Amends | ADR-0037 |

## Summary

Decisions in this repository are mostly taken mid-work in `AskUserQuestion`
dialogs ([`CLAUDE.md` § Interview mode](../../CLAUDE.md#interview-mode)). A
dialog already holds what a decision record needs: the question with its
context, the options with their consequences, the agent's recommendation and the
answer. It persists only in the session transcript, outside the repository, so
the next session re-argues the why from the code. This RFC keeps the dialog
verbatim: one hook, registered on two hook events, appends each asked and
answered event, less dialogs tagged housekeeping, to a per-session JSONL file,
`sdd/decisions/<session_id>.jsonl`, committed with the work; an event on the
base branch waits in an ignored file until the session commits on a work
branch. Logs are bound to a branch when read, not when written. Three readers keep them from being
write-only: the trace links them, `check_traces.py` validates them, and `/pr`
renders them as the PR body's Decisions section.

## Motivation

**The rationale is lost at a known point, and reconstruction is the failure
mode, not the fix.**
[Research § 2.3](../research/research-code-abundance-goals-and-values.md), as
corrected on 2026-10-03, finds most of intent debt forward-only. The code
records the behaviour that was implemented, not whether it was decided: a
deliberate choice and an accident look identical in it. That it was chosen, the
rejected alternatives and what was known at the time are all outside the
artifact. An agent asked later for the why writes the most plausible one, for an
accident as readily as for a decision, which is the fabrication mechanism the
same section describes.
[`research-decision-capture-at-dialog-time.md`](../research/research-decision-capture-at-dialog-time.md)
places this in the repository: every intent-layer control binds a decision
taken before implementation, and none binds one taken during it.

**The record already exists, at zero authoring cost.** The `AskUserQuestion`
call that put this RFC's framing to the maintainer carried four questions, each
with two to four options, a consequence per option and a marked recommendation.
That is every field an after-the-fact ADR would try to rebuild, written before
the answer was given. What is missing is persistence and a reader, not content.

**Three properties of a dialog log that a written summary lacks.**

1. **Rejected options survive.** They are in the `asked` event whether or not
   anyone thinks to mention them later.
2. **The outcome is observable, including "no decision".** A dialog that was
   denied or closed has an `asked` event and either no `answered` event or one
   whose answer is the dismissal sentinel (§ Step 0 observations, case a′). A parallel
   session on BK-396 showed the failure this guards: its dialog "recorded Q1"
   before the maintainer had answered, the choice was pushed, and the session
   noticed only afterwards and re-asked. A summary would have recorded Q1 as the
   maintainer's decision.
3. **Divergence from the recommendation is countable.** A choice is half a
   decision; the other half is the framing, and the agent wrote it: which
   options exist, what each costs, which is recommended. That is why D1 keeps
   the `asked` event and not only the answer. Whether the maintainer took the
   recommendation, another listed option, or free text is visible per question.
   This is an audit signal for research § 6 proposal 8, not a target.

## Proposal

### D1. Capture: one hook, two event registrations, no model involvement

A thin hook, `.claude/hooks/record-decision.sh`, is registered on two events
with matcher `AskUserQuestion` and runs the recorder,
`scripts/record_decision.py`:

| Event | Appends | Payload kept |
|---|---|---|
| `PreToolUse` | `asked` | `tool_input` verbatim (questions, headers, options with descriptions, `multiSelect`) |
| `PostToolUse` | `answered` | `tool_input` and `tool_response` verbatim |

`PostToolUseFailure` is not registered (§ Open Questions 5). Every event also
carries `tool_use_id` (the pairing key, documented as common to both events),
`session_id`, a UTC timestamp, `HEAD`'s SHA and the branch
name, plus the hook process's `CLAUDE_CODE_REMOTE_SESSION_ID` when set, which is
the identifier D4.0's trailer fallback matches (step 0 found the payload's
`session_id` does not). The `PreToolUse` registration sits beside the existing
notification hook under the same matcher.

**Fail-open, including when the recorder cannot start.** The hook never blocks
a dialog. A recorder that can stop the decision it records inverts its purpose.
Errors inside the recorder are caught and noted on stderr, but that alone is not
enough: a missing or renamed `.py` makes CPython exit 2 before any line runs,
and exit 2 from a `PreToolUse` hook blocks the tool. So the `.sh` wrapper runs
the recorder and then exits 0 unconditionally. The split also places the Python
under `scripts/`, inside `lint` and `format`, and puts a `.sh` path in
`settings.json`, which the existing existence check in
`tests/scripts/test_claude_hooks.py` matches (its regex accepts `.sh` only).

**Verbatim, not parsed.** The recorder stores payloads as received and does not
interpret them. Interpretation lives in the readers (D3), so a payload-shape
change in Claude Code breaks a reader's parse, which a test sees, rather than
silently losing data at capture time. For the same reason a payload from any
other event, should the hook ever be registered on one, is appended under its
raw `hook_event_name` rather than dropped, with its payload less the local
paths every payload carries (`cwd`, `transcript_path`, `scratchpad_dir`),
which a log committed to a public repository must not hold.

**Housekeeping is not recorded.** A dialog whose answer only steers the
session records no design choice, yet it was committed beside real decisions
and stripped by hand before each commit. The agent tags it `metadata: {"source": "housekeeping"}`, as
[`interview.md`](../../.claude/output-styles/interview.md) defines the class,
and the recorder skips both of its events. The tag reaches `PreToolUse` only
(§ Follow-up: `metadata` reaches `PreToolUse` only), so the recorder keeps the
tagged `tool_use_id` in the ignored `sdd/decisions/.pending/<session_id>.skip`
and drops the `answered` event by it. Bound: the tag covers the whole call, so
a decision batched with a chore is lost with it, and an untagged chore is
recorded as before.

### D2. Storage: one append-only file per session, bound to work when read

`sdd/decisions/<session_id>.jsonl`, one JSON object per line, appended and never
rewritten, with two exceptions, each deleted in a commit of its own. A line
which is not a record (one that does not decode or parse as one JSON object,
or an identical copy left by a merge) may be deleted. And when one dialog carries two `answered` lines that
differ, the maintainer picks the record and the commit deleting the other says
which and why. The remedy per fault is stated with the trace key, in
`sdd/traces/_schema.yml` `decisions`. Committed with the work, so git supplies a timestamped history and
the PR diff shows the log beside the change it explains.

- **Who commits it.** The git hook `.githooks/pre-commit`, which git runs in
  the repository of every agent commit whatever form the command took
  (`CLAUDECODE` marks an agent commit), stages `sdd/decisions/` into that
  commit, so the log travels with the work it explains. A pathspec commit runs
  hooks on a temporary index, where staging would leave the real index behind
  HEAD, so its log rides the next commit. Dialogs after the branch's last
  commit leave a tail, committed as a separate `decision log` commit pinned to
  `sdd/decisions/` by pathspec. `/pr` commits it after its last step that can
  ask and before it drafts the PR body, which covers its own questions; its
  pre-check tolerates the tail and nothing else. `/ship` runs `/pr` before its
  review loop, so its close commits its own tail after its last commit, with
  the same commands, and the branch freshness check does so before a rebase.
  Bound: a commit the maintainer makes by hand outside the agent bypasses the
  hook, and its dialogs reach the next agent commit instead. Inferred, not
  observed (a maintainer report, never probed; § Step 0 observations,
  follow-up): a commit protects the log only once it is pushed, since an
  unpushed commit would go with a reclaimed container.

- **Held off the base branch.** An event recorded on the base branch (`master`
  or `main`) or a detached HEAD goes to the ignored
  `sdd/decisions/.pending/<session_id>.jsonl`, not the log. One whose branch
  git could not read (a failure, or the recorder's time budget running out) is
  logged with a null branch, since it may be a work branch, and so is one
  during a rebase: its detached HEAD is the branch being rebased, and
  `git rebase --continue` is no commit that promotes. It moves into the
  log, lines in order and unchanged, only when `.githooks/pre-commit` runs as
  that same session commits on a work branch: the hook reads the session from
  `CLAUDE_CODE_SESSION_ID`, which equals the hook payload's `session_id`, and
  promotes that session's held records alone. A dialog
  never promotes, because the branch the recorder reads is the project
  directory's, and in a shared checkout another session may have switched it;
  promoting there would move one session's chores into a log the other
  session's commit stages. So a design question asked before the branch
  existed ships with the session's first commit on it, and a question asked
  after a session's cleanup does not, unless that session commits on a work
  branch again. The moved lines keep their recorded branch, and a `promoted`
  line follows them, naming the work branch and HEAD they moved on: that is
  the session's event on the work branch, so D4.0 binds them there although
  the commit recorded no dialog. The moved lines land after any the session
  logged on a work branch since, so the log is in line order, not `ts` order,
  and D4.0 reads it in line order. Bounds: an untagged chore held before such a
  later commit is promoted with it; a session that never commits itself leaves
  its held records behind, even when another session commits its work; and
  held records sit in the project directory, so the anchoring bound below
  applies to them too.
- **No item ID in the path.** The ID is not knowable at capture time: branch
  names need not carry one (`CLAUDE.md` § Branching lists `fix-streaming-io`),
  and dialogs are asked *before* the work, often while HEAD is still the base
  branch or detached (`/ship` Step 2 asks in plan mode, before Step 3 builds).
  This RFC's own branch, `rfc-decision-capture`, has no ID. Each event records
  branch and HEAD instead, and D4 binds logs to work when they are read.
- **Per session.** Two sessions never append to one file, so two sessions'
  logs cannot conflict on merge. **Bound: one session that spans two branches
  can.** Measured in a scratch repo (git 2.52.0.windows.1), with the log
  committed on branch A: a dialog after A's last commit blocks `git switch` to
  the base ("Your local changes … would be overwritten"); a dialog on the base
  leaves an untracked log that blocks switching back to A ("untracked working
  tree files would be overwritten"); and if the session then starts branch B
  from the base, merging A and B gives `CONFLICT (add/add)` on the log. Holding
  base-branch events (above) clears the second case, since a dialog on the base
  no longer writes the log. The remedy for the others is open (BK-397,
  pending); a per-branch file name would clear the third but not the first. The same dirty-tracked-log shape stops a rebase
  on one branch ("cannot rebase: You have unstaged changes", same scratch
  repo), and the branch freshness check's own rebase question produces it; that
  case is handled, because the check commits the tail before rebasing
  ([`CLAUDE-REFERENCE.md` § Branch freshness](../CLAUDE-REFERENCE.md#branch-freshness)).
- **Exempt from the tree-unchanged checks.** The recorder writes while a review
  round may be running. `/ship`'s main-tree `git status --porcelain` capture and
  `/orchestrate`'s porcelain and `git diff HEAD` captures exclude
  `sdd/decisions/` by pathspec (`-- . ':(exclude)sdd/decisions/'`), so a dialog
  during a round does not read as a contaminated pass. Bound: the exclusion
  also hides a reviewer's own write under `sdd/decisions/` from those captures
  (measured in a scratch repo: an overwritten tracked log and a planted file
  both vanished from the excluded captures), so reviewers are instructed not to
  write there rather than checked. `/ship`'s review-worktree check is not
  excluded and still sees such a write there.
- **Not read by reviewers.** During a `/ship` loop the log holds the fix-pass
  dialogs about earlier findings and their dispositions, so a reviewer reading
  it would read the conversation that `/rvw-pr` Step 1 refuses to fetch, and
  `/ship`'s unprimed passes would be primed. `/rvw-pr` Step 1 therefore leaves
  `sdd/decisions/` out of the diff it reads and out of its full-file reads.
  This narrows the whole-file gate of
  [ADR-0037](../adrs/0037-whole-file-gate-and-derived-figures.md) ("every
  changed file whole") to files outside `sdd/decisions/`, and `/ship`'s stop
  rule says so: a log of dialogs makes no claim about the code a whole-file
  read could find false, and reading it is what the exclusion forbids.
  D4.3's Decisions section in the PR body raises the same question for those
  passes, which read the body; it is settled with step 3.
- **Anchored at the project directory.** The hook is registered as
  `"$CLAUDE_PROJECT_DIR"/.claude/hooks/record-decision.sh`, so the log is
  written under `$CLAUDE_PROJECT_DIR`, while `.githooks/pre-commit` stages under
  the toplevel of the repository the commit lands in. Bound: a session that commits in a
  different checkout than its project directory leaves the log behind in the
  project directory, uncommitted.
- **Committed verbatim, decided by the maintainer** (§ Decided while drafting).
  The repository is public, so free-text answers become public with the PR.

### D3. Outcomes are derived by readers, never stored

A reader pairs events by `tool_use_id` and gives each question exactly one
outcome: the first row, top to bottom, whose condition holds. Its **recommended
set** is the labels marked `(Recommended)`, usually one and possibly several on a
`multiSelect` question. Its **answer set** is the one label chosen, or for
`multiSelect` every label chosen:

| Outcome | Condition (first match wins) |
|---|---|
| `prefilled` | the `asked` event's `tool_input` carries an answer for the question and the `answered` event's answer equals it |
| `unanswered` | no `answered` event, or the answer begins with `[User dismissed` (the dismissal sentinel; follow-up case a′) |
| `other` | some answer matches no label (the "Other" free-text path) |
| `followed` | the answer set equals the recommended set |
| `alternative` | otherwise: every answer is a label and the set differs from the recommended set, or nothing was recommended |

The order ranks what a reviewer must see first: an answer nobody gave outranks
what the answer was.

**Unknown event kinds are tolerated.** A reader that meets an event kind other
than `asked` and `answered` skips it for classification and never fails on it,
so a later registration (§ Open Questions 5) cannot break a reader written
before it. The recorder's own `promoted` line (D2) is a known kind, not a hook
event: it carries no `tool_use_id` and no dialog, a reader skips it for
classification, and only D4.0 reads it, to bind the lines before it.

**The sentinel is a harness string, matched by prefix, and that is a bound.**
It is undocumented and was seen once (a′), in full
`[User dismissed — do not proceed, wait for next instruction]`. A reader matches
the prefix `[User dismissed` and is tested against a fixture taken from the a′
payload. A rewording of the prefix itself keeps the payload's shape, so no parse
fails and no check detects it: the answer falls to `other`, which D4.3 does not
flag. A free-text answer that begins with the prefix is read as a dismissal.

**Parsing rules, fixed by step 0.** The answer is read from the `answered`
event's `tool_response.answers`, a map from question text to one string (its
`tool_input.answers` carried the same map in every observation). Never read
answers from the `answered` event's `tool_input` to detect prefill: the harness
writes the user's answers into it, so every answered dialog would look
prefilled. Free text carries no marker: an "Other" answer is just a string that
matches no label, and free text identical to a label is indistinguishable from
choosing it. A multi-select answer is the chosen labels and any free text joined
by `", "` into one string. A reader matches labels against it as whole
`", "`-delimited segments, longest label first, so a label that itself contains
`", "` still parses; any residue is free text and makes the question `other`.
Answers are keyed by question text, but the tool rejects identical question
texts (and duplicate option labels within a question) before `PreToolUse`, so no
log can contain the collision (follow-up case c).

`prefilled` exists because the tool's input schema accepts an `answers` field,
and the BK-396 incident is the reason to look rather than assume. Step 0 found
that an agent-supplied `answers` reaches `PreToolUse` verbatim, the dialog was
still shown, and the user's choice replaced it in the `answered` event. So a
prefill only taints the outcome when the final answer equals it: the dialog may
have been skipped or the maintainer may have chosen the same, and the payload
cannot tell which. When the final answer differs, the user overrode the prefill
and the question is classified by the rows below it.

### D4. Readers

0. **Binding rule, shared by every reader.** A *work branch* is any branch
   other than the base branch; detached HEAD is none. An event recorded on a
   work branch belongs to that branch and no other. An event recorded on the
   base branch or a detached HEAD belongs to the next work branch the same
   session records an event on, if any, "next" in the log's line order, not by
   `ts`: a `promoted` line (D2) follows the moved lines. That captures dialogs asked before the
   branch existed without a manual move, and binds each event once. Whether a
   branch name carries an item ID plays no part. A session whose events never
   name a work branch is still bound when a `Claude-Session` trailer on
   `origin/<base>..HEAD` matches its recorded `CLAUDE_CODE_REMOTE_SESSION_ID`:
   trailer `…/session_<X>` matches `cse_<X>`. The payload's `session_id` cannot
   serve: it is a UUID with no observed relation to the trailer (§ Step 0
   observations, Open Questions 4). A session where the variable is unset has
   no trailer fallback.
1. **Trace link.** `sdd/traces/_schema.yml` gains an optional `decisions:` key,
   a list of log paths. A trace for work that ran dialogs lists its logs.
2. **`check_traces.py`.** For each listed path: the file exists, every line
   parses, and no `tool_use_id` has two `answered` events. `unanswered` is
   reported, not failed. Declining a dialog is a legitimate act, and the report
   is how it stays visible. An event of unknown kind is reported, not failed
   (D3).
3. **`/pr`.** The skill renders a "Decisions" section from the committed log
   only. `/pr` commits the tail before it drafts the body (D2), after its last
   step that can ask, so the body never cites an event the PR does not contain
   and misses none of `/pr`'s own. One line per question: header → answer → outcome,
   with `unanswered` and `prefilled` flagged, and a link to each log.
   Reviewers see the why without anyone writing it.

### D5. Build order

0. **Observe the payload.** Register a probe that dumps raw payloads for the
   three events, then run one dialog that is answered, one answered with
   "Other", one multi-select, and one denied, and record each payload's shape
   in § Step 0 observations below. This settles § Open Questions 1 and 4, and 2 as far as the dialogs run reach,
   and D3's rules are adjusted to what is observed before any reader is
   written.
1. Recorder, wrapper and `settings.json` registration, with tests that feed
   recorded payloads to the recorder and assert the appended lines, and one that
   runs the wrapper with the recorder missing and asserts exit 0.
2. Schema key and `check_traces.py` rule, each with a failing fixture seen red
   first, per `sdd/TESTING.md`.
3. The `/pr` rendering.

## Alternatives Considered

- **Harvest the session transcript at `/pr` time.** Rejected: the transcript
  is outside the repo, decisions span sessions, and a harvest at the end is the
  late reconstruction this RFC exists to avoid.
- **The agent writes decisions into the trace by hand.** Rejected: it depends on
  compliance at exactly the moment attention is elsewhere, and it is a summary,
  not the record.
- **Write the log into the trace YAML from the hook.** Rejected: a hook
  rewriting structured YAML mid-session races the agent's own edits to the same
  file, and a trace may not exist yet when the first dialog runs.
- **An ADR per decision.** Rejected: most dialog decisions are too small for an
  ADR. The log is the raw record an ADR may later cite.
- **`git notes`.** Rejected: not pushed by default, absent from the PR diff, and
  read by no existing tool.

## Impact

- **Public API:** none. **Backwards compatibility:** internal process only.
- **Ripples:** `.claude/settings.json`; `.claude/hooks/record-decision.sh`;
  `scripts/record_decision.py`, inside `lint` and `format` by location;
  `tests/scripts/test_claude_hooks.py` and CI's `HOOKS_PAT`, per the
  ripple-check row for a test whose subject is outside `src/`;
  `.githooks/pre-commit`, which stages the log, and
  `.claude/hooks/install-githooks.sh`, which points git at it;
  `sdd/traces/_schema.yml`; `scripts/check_traces.py` and its tests;
  `.claude/skills/pr/SKILL.md`, both the tail commit and the
  rendering; `.claude/skills/fix-pr/SKILL.md`, whose trace update lists
  `decisions` among the fields a fix pass fills; `.github/PULL_REQUEST_TEMPLATE.md`, which `/pr` treats as the
  authoritative body shape, for the Decisions section;
  `.claude/skills/ship/SKILL.md` and
  `.claude/skills/orchestrate/SKILL.md`, whose tree-unchanged captures take
  D2's exclusion, and `/ship`'s whole-file gate, stop rule and close as well; `.claude/skills/rvw-pr/SKILL.md`, whose Step 1 does not read
  the log; `sdd/CLAUDE-REFERENCE.md` § Branch freshness check, which commits the
  tail before rebasing; `sdd/CLAUDE-REFERENCE.md` § Interview mode,
  whose wiring table gains a Record layer and whose tolerated-divergence note
  extends to the new matcher values. Two files need no change:
  `sdd/AUTHORING.md` § Directory defaults classifies `.md` files for the docs
  pipeline, and `.jsonl` never enters it (`hatch run docs-check` and
  `hatch run docs-build` pass with a log committed); `GATE-INVENTORY.md` lists
  gates, and the recorder is none (`gen_gate_inventory.py --check` passes with
  it present).
- **Cost per dialog:** two short hook invocations and two appended lines,
  `asked` then `answered`; one of each for a denied dialog, which fired no Post
  event in step 0.

**Acceptance.** Step 0 observed and its payload shapes recorded in § Step 0
observations. Then, after the next three merged deliveries that ran dialogs: each
lists its logs in its trace, each PR body carries a Decisions section rendered
from them, and `check_traces.py` passes on all three. The ADR is written once
those three are read.

## Open Questions

Questions 1 and 4 are answered by step 0. Question 2 is answered for denial and
dismissal, not for timeout or genuine tool error, and no trigger of
`PostToolUseFailure` was found. The answers are summarised in § Step 0
observations and the text below is kept as asked.

1. **Do answers reach the hook?** The hooks reference documents that
   `PostToolUse` fires and carries `tool_input` and `tool_use_id`. It does not
   document whether the user's answers appear in `tool_input`, in
   `tool_response`, or neither. The tool's result text in a session reads
   `"<question>"="<answer>"`, so a parser over `tool_response` is the fallback
   if `tool_input` carries none. Step 0 decides. The agent cannot run step 0
   alone: registering the probe edits harness configuration, which this
   session's permission mode refused, so the maintainer authorizes or registers
   it.
2. **What does a denied or closed dialog send?** Whether `PostToolUseFailure`
   fires for a denial, a dismissal or a timeout is undocumented. If none fires,
   `unanswered` is still derived from a lone `asked` event, which is why D3 does
   not depend on it.
3. **Secrets in free text.** Verbatim capture commits whatever the maintainer
   types. Whether `.githooks/pre-commit` should scan `sdd/decisions/` for credential
   shapes is open.
4. **Does the hook's `session_id` match the `Claude-Session` trailer?** The
   trailer carries a claude.ai session URL; the hook payload carries a
   `session_id` of undocumented form. If they do not correspond, D4's trailer
   fallback is dropped and binding rests on recorded branch names alone.
5. **The `failed` path, omitted until observed.** Decided by the maintainer on
   acceptance, 2026-10-04: the hook is not registered on `PostToolUseFailure`,
   and D3 has no `failed` outcome, because no trigger was found in 27 payloads
   (§ Step 0 observations, follow-up) and the hooks reference makes the event
   likely unreachable for this tool. A reader already tolerates an unknown event
   kind (D3), so adding the event later breaks no reader. **Revisit when** a
   real `PostToolUseFailure` payload for `AskUserQuestion` is seen: register the
   hook on it, then restore a `failed` outcome and decide its precedence against
   an `answered` event for the same `tool_use_id`, which the docs do not rule
   out.

**Decided by the maintainer while drafting**, in this RFC's own dialogs and
recorded as answered (hand-copied, because the recorder does not exist yet):

- Scope of "decision log": both rejected alternatives and the information
  snapshot. Answer: "Both (Recommended)".
- Visibility: "Commit verbatim (Recommended)".
- v1 readers: "Trace link + check, /pr Decisions section, Research doc update".
  The outcome report script was offered and not chosen.
- Framing: "RFC first", against the recommended "BK item + ADR".
- Research doc: "Amend Tao doc as correction", against the recommended "New
  research doc". Revised after review: "Split: correction + new doc", because
  the added material went beyond a correction.
- Log binding, after review: "Session file, bind at read (Recommended)".
- Who commits the log, after the second review: "Auto-stage + /pr tail
  (Recommended)", against "/pr commits only" and "Tail goes to the next PR".
- Review-round interference, after review: "Exempt sdd/decisions/
  (Recommended)", against gitignored staging, whose logs a reclaimed container
  would lose.
- Two dialogs did not settle what they asked. One received free-text answers
  ("Wait and let's further discuss", "Not yet"), `other` under D3; one was
  denied, `unanswered`. Both shaped the work, which is why D4 reports them
  rather than failing on them.

## Step 0 observations

Answers reach `PostToolUse` as `tool_response.answers`, one string per question
keyed by question text, with free text unmarked and multi-select joined by
`", "`. A denied dialog fires nothing after `PreToolUse`, and no
`PostToolUseFailure` was seen, including in the follow-up below. The payload's `session_id` does not match the
`Claude-Session` trailer, but the hook process's `CLAUDE_CODE_REMOTE_SESSION_ID`
does.

Run 2026-10-03 in one Claude Code on the web session (`permission_mode`
`"auto"`). A probe, `tmp/probe_hook.py`, was registered in an uncommitted
`.claude/settings.local.json` with matcher `AskUserQuestion` on `PreToolUse`,
`PostToolUse` and `PostToolUseFailure`, and wrote each hook's stdin unchanged to
one file. Seven dialogs ran: a trivial fire check, the four kinds below, one
real decision (whether to run e and an environment dump), and a prefill probe
(e) added for Open Questions 2. Enumerating the probe directory gave 13
payloads: 7 `PreToolUse`, 6 `PostToolUse`, 0 `PostToolUseFailure`. Probe and
payloads were deleted afterwards. Fragments are quoted verbatim from the dumped files; long question
texts are elided with `…`.

**Common to every payload.** Top-level keys: `session_id`, `transcript_path`,
`cwd`, `scratchpad_dir`, `prompt_id`, `permission_mode`, `effort`,
`hook_event_name`, `tool_name`, `tool_input`, `tool_use_id`; `PostToolUse` adds
`tool_response` and `duration_ms` (0 or 1 in every Post payload, so it does not
measure the wait for the user). `PreToolUse` and `PostToolUse` of one dialog
shared `tool_use_id` in every case, e.g. `"toolu_01DszzP88WbZW186LFgwMQtK"`
for dialog a. `PostToolUseFailure` never fired.

**a. Single-select, recommended option chosen.** Events: `PreToolUse`,
`PostToolUse`. Pre's `tool_input` holds `questions` only. Post carries the
answer twice, identically, in `tool_input.answers` and `tool_response.answers`:

```json
"answers": {"Dialog a (single-select, recommended): …": "Alpha (Recommended)"}
```

The value is the label string, `(Recommended)` suffix included.
`tool_response.questions` repeats the questions. D3: `followed`.

**b. Single-select, answered via "Other".** Events: `PreToolUse`,
`PostToolUse`. Same shape; the free text is the value, with no marker field:

```json
"answers": {"Dialog b (single-select, Other): …": "Other manual echo"}
```

D3: `other`, because the value matches neither `"Delta (Recommended)"` nor
`"Echo"`.

**c. multiSelect, two recommended, a different set chosen.** Events:
`PreToolUse`, `PostToolUse`. The set is one string, labels and free text joined
by `", "`; there is no list:

```json
"answers": {"Dialog c (multiSelect): …": "Golf (Recommended), India, Some more not mentioned yet"}
```

`"Golf (Recommended)"` and `"India"` are labels; `"Some more not mentioned yet"`
is free text entered through "Other". D3: `other`.

**d. Single-select, denied.** Events: `PreToolUse` only. The agent's tool
result was `Denied by user`; neither `PostToolUse` nor `PostToolUseFailure`
fired. D3: `unanswered`, from the lone `asked` event.

**e. Prefill probe.** The agent's call passed
`answers: {"Dialog e …": "Lima (Recommended)"}`, and the user was asked to pick
`"Mike"` if the dialog appeared. Pre's `tool_input` carried it verbatim:

```json
"answers": {"Dialog e (prefill probe): …": "Lima (Recommended)"}
```

The dialog was shown, and Post's `tool_input.answers` and `tool_response.answers`
both held `"Mike"`.

**Answers to the Open Questions.**

1. **Answers reach `PostToolUse`**, in both `tool_response.answers` and
   `tool_input.answers`, keyed by question text, one string per question. The
   result-text parser is not needed. `PreToolUse` carries none unless the agent
   supplied them (e).
2. **Answered for denial and dismissal; `PostToolUseFailure` never fired.** A
   denial sends nothing after `PreToolUse`. A dismissal is not one outcome: the
   app's close cross sent nothing after `PreToolUse` (twice, the agent saw
   `Denied by user`), while a dismissal accompanied by a message from another
   surface fired `PostToolUse` with the sentinel as the answer (§ Follow-up, a
   and a′). A timeout was not observed (365 s open, nothing fired). Schema
   violations never reach a hook. No tried trigger fires `PostToolUseFailure`;
   a genuine tool error after `PreToolUse` was not produced. In the normal flow
   nothing filled `answers` before the dialog, but the agent can (e), and the
   user's choice then overrides it.
3. Not in step 0's scope.
4. **No: `session_id` does not match the trailer.** It was
   `"8f551ca6-684d-5d72-b7c0-d6da1ce729ee"`, a UUID (version 5, no match by
   `uuid5` over the standard namespaces and the trailer's id forms), equal to
   the session's `CLAUDE_CODE_SESSION_ID` and to the `transcript_path` stem. The
   trailer was `https://claude.ai/code/session_01FPZRdRyQ4sj5AD4DZF1zg3`. The
   hook process's environment, dumped by the probe for e, held
   `"CLAUDE_CODE_REMOTE_SESSION_ID": "cse_01FPZRdRyQ4sj5AD4DZF1zg3"`, whose
   suffix equals the trailer's. That correspondence is observed in one session
   and is not documented.

**What changed in the RFC, and why.**

- **D3 `prefilled`** now requires the final answer to equal the prefill. As
  first written, e would read `prefilled` although the user answered `"Mike"`,
  hiding the user's real choice.
- **D3 parsing rules** replace "rules step 0 fixes": where the answer is read,
  why Post's `tool_input` must not be used for prefill detection, how free text
  and the `", "`-joined multi-select string are parsed (a, b, c).
- **D4.0 trailer fallback** matches `CLAUDE_CODE_REMOTE_SESSION_ID` instead of
  `session_id`, and **D1** records that variable, because of question 4's
  answer. Kept rather than dropped, since the observed identifier does
  correspond.
- **Not changed:** the "Post events are exclusive" assumption and D3's `failed`
  row. Neither was contradicted: no `failed` event fired at all, so both stay
  untested; D4.2 then said so. Both were removed on acceptance (§ Open
  Questions 5). D3's `unanswered` row is confirmed by d, and amended by the
  follow-up below.

### Follow-up: what fires `PostToolUseFailure` (2026-10-03)

Same method and session type as above (`permission_mode` `"auto"`, probe in an
uncommitted `.claude/settings.local.json`, matcher `AskUserQuestion` on the three
events, the hook process's `CLAUDE_CODE_SESSION_ID` and
`CLAUDE_CODE_REMOTE_SESSION_ID` dumped beside each payload; the one sidecar read
back held this session's `cse_` id, matching its `Claude-Session` trailer).
Listing the probe directory gave 14 payloads:
8 `PreToolUse`, 6 `PostToolUse`, 0 `PostToolUseFailure`. Each `PostToolUse`
shared its `tool_use_id` with exactly one `PreToolUse` (6 pairs); the 2 other
`PreToolUse` files are a and its repeat below. The 6 pairs are b, a′ and four
ordinary answered dialogs: the fire check, the wait-length question before b,
and the two questions put to the user after a′ (which control was used; whether
to run the repeat). Pairs were matched by `tool_use_id`, 6 distinct ids across 6
`PostToolUse` files. `duration_ms` was 1 or 2 in every Post payload. The user acted on the web app (the close cross is the only
dismissal control there) and had the session open in a browser as well.

- **a. Dismissal by the app's close cross.** The agent saw `Denied by user`;
  only `PreToolUse` fired. Identical to step 0's denial, so the cross on its
  own is a denial to the harness, not a distinct dismissal. Repeated once with nothing
  sent from the browser (extra call): the same.
- **a′. Dismissal accompanied by a message from the browser** (extra call, an
  interrupt attempt that the app does not offer; the user pressed the cross
  and, in the browser, sent a message). `PreToolUse` then `PostToolUse`, same
  `tool_use_id`; the agent saw
  `The user answered: "…"="[User dismissed — do not proceed, wait for next instruction]"`.
  The payload carried the sentinel as the answer, twice:

    ```json
    "tool_response": {"questions": […], "answers": {"Extra probe (turn interrupt): …": "[User dismissed — do not proceed, wait for next instruction]"}}
    ```

    `tool_input.answers` held the same map. Under D3 as first written this reads
    `other` (it matches no label), which hides a dismissal; hence the
    `unanswered` row now names the sentinel. What produces the sentinel is not
    isolated: the cross alone yielded the denial, the cross plus a browser message
    the sentinel, and a message without the cross was not run.
- **b. Timeout.** Unobserved. The dialog stayed open 365 s (Pre and Post
  timestamps 365.4 s apart) with no hook event in between; the user then
  answered with free text. Whether a timeout exists, and at what length, is
  unknown.
- **c. Duplicate question texts.** Not observed at a hook: input validation
  rejected the call (`Question texts must be unique, option labels must be
  unique within each question`) before `PreToolUse`, and nothing was written.
- **d. Schema violation (one option).** Same: rejected by validation ("the
  person never saw it", `Too small: expected array to have >=2 items`),
  before `PreToolUse`. Nothing between Pre and Post, nothing at all.
- **Extra: subagent call.** A general-purpose subagent has no `AskUserQuestion`
  tool (`No such tool available`, as the subagent reported); no hook fired.
  This is the subagent's report, confirmed by the absence of new payloads.
- **Reported by the maintainer, not observed: container restart with a dialog
  open.** A long-unanswered dialog sometimes vanishes when the hosting cloud
  container restarts, with no notice; afterwards the dialog is sometimes shown
  again and sometimes not. No probe ran across a restart, so what the agent
  receives (a denial, a lost call, a re-issued one), whether a re-shown dialog
  keeps its `tool_use_id`, and whether any hook fires are all unknown. Two
  consequences follow from the design and are inferences. A restart kills the
  recorder with the session, so a log can end on a lone `asked`, which D3 reads
  as `unanswered`, indistinguishable from a denial. And the log lives in an
  ephemeral container until it is pushed: a reopened session gets a fresh VM
  with the conversation restored, and nothing in the docs says unpushed commits
  come with it. Staging or committing the log (D2) therefore protects nothing
  until the push, and every unpushed commit's log is exposed, not only the
  tail. A re-shown dialog under a new
  `tool_use_id` would leave two `asked` events for one decision, the first
  `unanswered`.

**Result.** `PostToolUseFailure` fired in none of them, so D3's `failed` row,
D4.2's both-events report and "Post events are exclusive" are neither confirmed
nor contradicted. The follow-up amends five places (from the diff against
`origin/master`): Motivation property 2; D2, with a push bound that is an
inference; D3, the `unanswered` sentinel row and its bound, and the dropped
identical-text caveat; D4.2, what stays unobserved; and the Open Questions
summary. Still unobserved: a timeout, and any
genuine tool error after `PreToolUse`, and a container restart with a dialog
open (reported, see above). Before step 1 builds the `failed` path,
decide whether to ship it against a synthetic payload or leave it out until one
is seen. Decided 2026-10-04: left out (§ Open Questions 5).

**What the official docs say** (raw pages fetched 2026-10-03 and searched for
each quoted phrase; a search-agent summary and a page-summarising fetch each
misstated one point, hence the raw read). The hooks reference
(`code.claude.com/docs/en/hooks`, § PostToolUseFailure) defines the event as
running "when a tool that started executing fails: the tool threw an error, or
an MCP tool returned an error result", and says it "doesn't fire for tool calls
rejected before execution: an unknown tool name, input that fails schema or
tool-specific validation, or a permission denial". Validation rejections "fire
neither `PreToolUse` nor `PostToolUseFailure`"; permission denials "fire
`PreToolUse` but not this event". That matches cases a, c and d exactly. The
dialog is a permission-style prompt, so a deny, or a close by the cross alone
(case a), is a denial; a′ shows a close can instead arrive as an answer. A failed
`AskUserQuestion` would need an execution error after the user answered;
no such path is documented, which makes the `failed` row likely unreachable for
this tool (an inference). The same page documents `duration_ms` as excluding
"time spent in permission prompts", which is why every Post payload showed 1 or
2. It states no exclusivity between `PostToolUse` and `PostToolUseFailure`
(the phrase "mutually exclusive" does not occur on the page), so that
assumption stays undocumented as well as untested. Its `AskUserQuestion` input
table says Claude "doesn't set" `answers`; step 0's case e showed an
agent-supplied `answers` reaching `PreToolUse`, so the docs understate what the
tool accepts. Nothing documents the sentinel, a timeout, or a restart with a
dialog open. The cloud-sessions page
(`code.claude.com/docs/en/claude-code-on-the-web`) says only that if "Claude
asks a question and the session sits idle, you can still answer when you come
back, up to environment expiry", and that cloud sessions "stop after a period
of inactivity and the session's VM is reclaimed"; reopening "provision[s] a
fresh VM with your conversation history restored" and background work is not
restored. That confirms the restart is expiry-shaped and that the conversation
survives; whether a pending dialog is re-shown is not documented.

### Follow-up: `metadata` reaches `PreToolUse` only (2026-10-23)

For BK-486, one local session (Claude Code on Windows) asked a two-question
dialog with `metadata: {"source": "probe-bk-485"}` beside `questions`, with the
recorder registered as D1 describes. Its log
(`sdd/decisions/5fb010a8-2f05-48f0-bdc8-5982d8e390ac.jsonl`) holds the pair:
the `asked` event's `tool_input` keys were `questions` and `metadata`, the
latter `{"source": "probe-bk-485"}`; the `answered` event's `tool_input` keys
were `answers` and `questions`, with no `metadata`. One dialog, one harness
version: whether a later version also carries it into `PostToolUse` is not
known, and the skip by `tool_use_id` works either way.

## References

- Host item: BK-397 (`sdd/BACKLOG.md` § 6).
- [`research-code-abundance-goals-and-values.md`](../research/research-code-abundance-goals-and-values.md)
  § 2.3 (correction of 2026-10-03), § 6 proposal 8.
- [`research-decision-capture-at-dialog-time.md`](../research/research-decision-capture-at-dialog-time.md).
- [`CLAUDE.md` § Interview mode](../../CLAUDE.md#interview-mode);
  [`CLAUDE-REFERENCE.md` § Interview mode](../CLAUDE-REFERENCE.md#interview-mode-wiring).
- Claude Code hooks reference, `PreToolUse`, `PostToolUse` and
  `PostToolUseFailure` common input fields (code.claude.com/docs/en/hooks),
  and its § PostToolUseFailure for when the event does not fire.
- Cloud sessions, § Environment expired
  (code.claude.com/docs/en/claude-code-on-the-web).
