<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | status: draft, review before relying on it -->

# Review session: <repo or module> discovery

Duration: 60–90 minutes. Generated from [09-open-questions.md](09-open-questions.md), [07-risks.md](07-risks.md)
and [10-tech-debt.md](10-tech-debt.md). Bring at most the 10 questions that block the most decisions; the rest
are answered asynchronously.

## Goals

1. Confirm or correct the requirements and rules marked `(needs confirmation)` or `(inferred)`.
2. Agree on the top risks and technical debt items, and their owners.
3. Agree on the scores in 11-priorities.md and pick the pilot candidate(s).

## Attendees

| Role | Why needed | Name |
|---|---|---|
| Product owner / business expert | confirms REQs and rules | |
| Lead developer of the service | confirms behaviour, debt, effort | |
| Architect | target architecture, ADRs | |
| QA / test lead | test baseline, characterization tests | |
| Operations / platform | build, deploy, runtime constraints | |
| Facilitator (runs the agenda, captures decisions) | | |

## Pre-read (send two working days before)

- [README.md](README.md), [02-requirements.md](02-requirements.md) (only the items in the agenda),
  [10-tech-debt.md](10-tech-debt.md) summary table, [11-priorities.md](11-priorities.md) matrix.

## Agenda

| Time | Block | Input | Output |
|---|---|---|---|
| 0–10 | Context: scope of discovery, what was and was not read (observed n/m) | README.md | shared picture |
| 10–35 | Requirements and rules that need confirmation | Q-IDs from 09 | answers, corrected REQs |
| 35–55 | Top risks and technical debt | RISK-/TD-IDs | agreed impact, owner |
| 55–75 | Priorities and pilot candidates | 11-priorities.md | pilot choice, success criteria |
| 75–90 | Decisions, owners, next steps | this page | decision log |

## Questions for this session

| # | Question | Related | Asked of |
|---|---|---|---|
| Q<n> | | REQ- / RULE- / RISK- / TD- | |

## Decisions needed

- [ ] <decision>, related <ID>, options <A / B>

## Capture (fill in during the session)

| # | Question or item | Answer or decision | Owner | Follow-up document |
|---|---|---|---|---|
| | | | | 02 / rules.yaml / 07 / 10 / 11 / adr |

After the session: update the follow-up documents, mark answered questions in 09, and add one entry to
12-learnings.md if the agent was used to prepare or capture the session.
