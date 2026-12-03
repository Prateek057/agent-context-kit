# Cheat sheet: what to use, when, and how to show it

One page. For detail: [GETTING_STARTED.md](../GETTING_STARTED.md) (by phase), [antigravity-playbook.md](antigravity-playbook.md)
(working patterns), each tool's README.

## 1. The 30-second story

Agents fail on bad context more than on bad models. The kit writes the context they need, **split by SDLC
stage** (requirements → architecture and ADRs → specs → contracts → tests), routes each task to only the docs it
needs (`AGENTS.md`), and enforces it in the build. Measured in our benchmark: prose specs misread a business rule
2/5 times, the minimal hybrid 0/5. Routing used 25% fewer input tokens at the same correctness. Everything the
tools write is a **draft with evidence labels**. People decide.

## 2. Which tool, when

| Situation | Tool | Command | You get |
|---|---|---|---|
| "What context docs is this repo missing?" | contextprint | `/contextprint-audit` | report: present, partial, missing, prioritized to-do |
| Set up the whole context layer | blueprint | `/blueprint` | runs the audit, then codeprint / testprint / infraprint where useful |
| How app code is written here (as-is and to-be) | codeprint | `/codeprint` (default `--mode with-decisions` if ADRs exist) | patterns skill: decided, observed, legacy, undecided |
| Greenfield, nothing to observe yet | contextprint, then codeprint | `/codeprint --mode from-decisions` | conventions taken from ADRs; "undecided" means ask |
| How tests / infra are written here | testprint, infraprint | `/testprint`, `/infraprint` | test and infra convention skills |
| Legacy Java/Kotlin: understand, assess, plan | modernprint | `/modernprint --phase 1` | REQs, rules.yaml, architecture, ADRs, tech debt, priorities, slices, open questions |
| See what recipes would change (no code change) | modernprint | `/modernprint --phase 2` | patches per slice, CVE/JDK reports, test and coverage baseline |
| Migrate one approved slice | modernprint | `/plan` then `/modernprint --phase 3 --slice S1` | branch with characterization tests, recipe changes, gate results |
| A graphify graph exists (optional) | modernprint, codeprint, contextprint | auto-detected from `./graphify-out`, or `--graph <dir>` | package deps, cycles, hubs, slice impact as evidence (what is, may be stale); audit reports freshness |
| Faster first look, or a deeper read | codeprint, testprint, infraprint, modernprint (blueprint passes it on) | `--sample quick`, `--sample thorough` or `--sample 10%` (default `standard`) | fewer or more files read fully; counts still search all files ([sampling.md](../_shared/sampling.md)) |

modernprint is Java/Kotlin only for now.

## 3. modernprint flags you will actually use

| Flag | Use |
|---|---|
| *(none)* | Phase 1, goals auto-detected, big-picture architecture |
| `--goal jdk,boot3,deps` | pick goals yourself |
| `--module <path>` | large repo: one module per run (one subagent each) |
| `--arch-detail overview` | add modules, layers, one main flow (still no classes) |
| `--arch-rules` | draft ArchUnit boundary rules (frozen today, target rules off until their slice) |
| `--target-java 21` | target JDK |
| `--graph <dir>` / `--graph none` | use or ignore an optional graphify graph (default: `./graphify-out` if present) |
| `--sample thorough` / `--sample 10%` | read more entry points per capability in Phase 1 (default `standard`; `quick` for a first look) |

## 4. Engagement flow (who, what, which tool)

| Step | With whom | Do | Tool / command |
|---|---|---|---|
| 0 Prep | you | data policy checked, scratch clone, `doctor` | playbook §9, `/modernprint --phase 0` |
| 1 Align | tech lead | settle goals, scope, what must not change | `/grill-me` |
| 2 Discover | you + agent | Phase 1 drafts | `/modernprint --phase 1 --arch-rules` |
| 3 Review | tech lead, domain experts | confirm REQs and rules, answer open questions | `review-session.md` agenda |
| 4 Target | architects | big-picture target, ADRs accepted or rejected | 03, 04, `adr/` |
| 5 Evidence | you + agent | dry-run patches, CVEs, baseline | `/modernprint --phase 2` |
| 6 Prioritize | team | pick pilot slices | `10-tech-debt.md`, `11-priorities.md` |
| 7 Show one slice | team | S0: characterization tests + ArchUnit + gates | `/plan`, `--phase 3 --slice S0` |
| 8 Learnings | program | what worked, what misled | `12-learnings.md`, `/learn` |

## 5. Live demo script (about 20 minutes, public sample)

Uses `spring-petclinic` at the Boot 2.7 / Java 8 commit on a scratch clone. Pre-run Phases 1–2 before the meeting
(about 10 and 25 minutes headless). Show the results, and run only one short step live.

1. **Inventory** (live, seconds): `python3 <kit>/modernprint/skills/modernprint/scripts/inventory.py --root . --format md`
   shows versions, goals, hotspots and cycles.
2. **Business intent**: open `02-requirements.md` and `contracts/rules.yaml`. Click one REQ's `file:symbol` link
   to show the source. Point at a `(needs confirmation)` item: "the agent asks instead of guessing".
3. **Architecture**: `03` (context and containers), `04` (target with changes marked, every change linked to an
   ADR, boundaries AR-01..04).
4. **Rules as code**: `architecture/ArchitectureRulesTest.java`. Today's state is frozen; a new violation fails
   the build.
5. **Evidence**: `patches/S3.patch` (Boot 3 + jakarta, 21 files), the 140 known CVEs, 96% coverage baseline.
6. **Guardrail moment**: `07-risks.md` RISK-011. The Java 21 recipe tried to rewrite 4 test assertions, and the
   gate flagged it instead of accepting it.
7. **Close**: `11-priorities.md` pilot candidates, `09-open-questions.md` for the review session.

## 6. What to say and not say

| Say | Don't say |
|---|---|
| "Drafts with evidence; your people confirm." | "The agent understands your system." |
| "Measured on our benchmark; we measure it on yours in the pilot." | Any % saving for their system. |
| "Tests from a spec inherit its mistakes, so we confirm REQs first." | "Generated tests prove correctness." |
| "Recipes do the bulk, the agent does the rest, the gates decide." | "AI rewrites it to Boot 3." |
| "Convention skills alone didn't beat no context in our pilot. Decisions plus enforcement do the work." | "More context is better." |

## 7. If something goes wrong live

- Agent drifts: Esc, `/rewind` (CLI) or Stop, Revert (App). Restate scope and constraints.
- Tool missing: `/modernprint --phase 0` lists it. Never install on the client machine without asking.
- Build linter fails on `modernization/` (for example nohttp): skip it for the run, propose a suppression in S0.

Maintaining the kit itself: `python3 tests/kit_audit.py`, the opt-in pre-commit hook and the release review prompt are described in the [README](../README.md#maintaining-the-kit).
