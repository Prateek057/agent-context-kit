# Sampling: how many files to read fully (`--sample`)

Shared by codeprint, testprint, infraprint and modernprint. Source of truth: `agent-context-kit/_shared/sampling.md`
(each of these skills keeps an identical copy in `references/`; `tests/run_tests.py` checks they match).

`--sample quick | standard | thorough | <N>%`, default `standard`. `standard` is the behaviour of earlier
versions; without the flag nothing changes.

## 1. Levels

A *kind* is what the tool groups files by: a code subtype (codeprint), a test type (testprint) or an infra type
(infraprint). "Read fully" means reading enough of a file to see its structure and one complete unit.

| Value | Files read fully per kind | Kinds covered | modernprint Phase 1 |
|---|---|---|---|
| `quick` | 1 | the top 4 by file count | the entry point only, per capability |
| `standard` (default) | 2–3 | codeprint 8, testprint 4, infraprint 5 (top by file count) | entry point, the service it calls and the tests; stop when you can describe the process |
| `thorough` | 5 | ×1.5: codeprint 12, testprint 6, infraprint 8 | entry point, service and tests for every capability; none left "not analysed" |
| `<N>%` (N = 1–100) | ceil(N% of that kind's files), at least 2, at most 15 | every kind with 2 or more files | N% of the entry points per capability, at least 1 |

Never read more files than a kind has. List the kinds you skipped, as before.

## 2. Rules

1. **Counts never depend on the level.** `(observed n/m)` comes from search (grep, glob) across all files of the
   kind, whatever `--sample` says. The level only changes how many files are read fully.
2. **Stop early.** If 2 consecutive full reads in a kind add no new candidate convention, stop reading that kind
   and say so in the final message (for example "unit: stopped after 3 of 5 reads, nothing new"). With
   `standard` this rarely triggers, because the first read always adds candidates.
3. **Invalid value** (unknown word, `0%`, `150%`, `abc%`): tell the user, then continue with `standard`.
4. **Provenance.** Record the level after the file count in the provenance line of every generated file:
   `sampled: <n> files (sample: <value>)`, where `<n>` is the number of files read fully. Write the suffix for
   `standard` too. A line without the suffix (older output) means `standard`. The staleness parsers (contextprint
   `audit.py`, blueprint `plan.py`) accept both forms; blueprint reports the level so a refresh can reuse it.
5. **modernprint.** The level applies to Phase 1 reading only. Record the entry points read out of entry points
   found per capability (`observed n/m`), and list capabilities you did not read as "not analysed" in
   `09-open-questions.md`. The inventory script always scans every file.

## 3. Cost

The reading budget, and roughly the token cost of a run, scale with the level: `quick` reads the fewest files,
`thorough` and high percentages the most (inferred, not measured). Make no savings claims; a cheaper run that
misses a convention can cost more in rework. Savings are only known if measured.

## 4. When to pick which

| Situation | Level |
|---|---|
| First look, demo, or a very large repository where you will run per module anyway | `quick` |
| Normal use | `standard` |
| Conventions vary a lot inside a kind, or the first draft had many `(inferred)` items | `thorough` or a percentage |
| You want reading to grow with the size of each kind | `<N>%` (for example `10%`) |
