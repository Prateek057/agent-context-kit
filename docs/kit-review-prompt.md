# Kit review prompt (optional, before a release)

The pre-commit hook and CI run the deterministic checks (`tests/run_tests.py`, `tests/kit_audit.py`). They
cannot judge prose. Before tagging a release, paste the prompt below into an agent session (Antigravity, or any
host) at the repository root. It reviews only what changed since the last tag. It writes a report and proposed
diffs; it edits nothing. You decide what to apply.

Run `python3 tests/kit_audit.py` first and fix its errors, so the agent spends its time on judgement, not on
things a script finds.

## Prompt

```text
GOAL
Review the agent-context-kit changes since the last release for contradictions, rules that do not earn their
place, and single-source violations. Produce a report and proposed diffs. Do not edit any file.

CONTEXT
- Scope: the files in `git diff --name-only $(git describe --tags --abbrev=0)..HEAD`. Read each changed file
  in full. Read other files only to check a claim against them.
- The kit: skills at <tool>/skills/<skill>/SKILL.md with references/; shared rules in _shared/*.md, copied
  byte-identically into tools' references/ (do not review the copies separately).
- Checklist: contextprint/skills/contextprint-audit/references/review-checklist.md. Use Q3, Q8 and Q16 as
  written there, applied to our own references and examples.
- Already checked by script, skip these: duplicates, size budgets, dead links, flag defaults, versions
  (tests/kit_audit.py K1-K8 and tests/run_tests.py).

CONSTRAINTS
1. Contradictions: for every statement in a changed file that disagrees with another file (numbers, defaults,
   must/never, order of steps), quote both sides with path and line. Do not decide which side is right
   unless a decision document (_shared, an ADR, a SKILL.md hard rule) settles it; otherwise list it as open.
2. Pruning test, for every rule added in the diff, four questions:
   a. Failure-backed: did a real failure, pilot finding or test motivate it?
   b. Tool-enforceable: could a script or test enforce it instead of prose?
   c. Decision-encoding: does it record a decision an agent could not infer from the repo?
   d. Short enough to act on: can an agent apply it without reading more than the rule?
   A rule that fails all four is proposed for deletion. A rule that passes (b) is proposed as a check in
   tests/kit_audit.py or a tool test, and the prose shortened to a pointer.
3. Run Q3 (examples agree with the rule), Q8 (one source of truth) and Q16 (conventions describe, docs
   decide) on the changed references and templates.
4. Quote exact lines for every finding. No finding without a quote. No style-only nits.
5. Read-only: no edits, no commits, no installs.

OUTPUT
A markdown report with:
- Summary: 3-5 lines, what blocks the release and what is cosmetic.
- Table: | # | Kind (contradiction / prune / Q3 / Q8 / Q16) | File:line (quote) | Other side or reason | Proposed fix | Severity |
- Proposed diffs: one unified diff per fix, smallest change that resolves it, grouped by file.
- Open questions: contradictions you could not settle from a decision document.
```

## After the review

Apply the diffs you agree with in normal commits; the hook re-runs the checks. If the same kind of finding keeps
coming back, turn it into a kit_audit check instead of repeating the review.
