# Getting started

> One-page version: [docs/cheatsheet.md](docs/cheatsheet.md).

This guide is ordered by phase. Start at the phase that matches your repository, check its prerequisites, and
run its steps. You do not need every tool. Why the kit is built this way is explained in the [README](README.md#why).

## 0. Prerequisites

### Common to every tool

| Need | Version | Why | Check |
|---|---|---|---|
| An agent host that reads `SKILL.md` | Antigravity, Claude Code, Gemini CLI or Codex | runs the skills | `agy --version`, `claude --version`, … |
| Python | 3.8 or later, standard library only | the deterministic scripts (audit, scaffold, plan, inventory, doctor) | `python3 --version` |
| git | any recent | provenance lines, staleness checks, slice branches | `git --version` |
| bash | macOS or Linux shell | `install.sh` | |
| Node.js | optional | only for the Claude Code workflow accelerators in `*/workflows/` | `node --version` |

### Per tool

| Tool | Extra prerequisites | Installed by the tool? |
|---|---|---|
| blueprint | the other tools installed next to it | no |
| contextprint | none | no |
| codeprint | none (any language) | no |
| testprint | none (any test framework) | no |
| infraprint | none; it reads IaC, Docker and CI files and never applies them | no |
| modernprint, Phase 0–1 | a Java or Kotlin repository, a JDK | `doctor.py` lists what is missing |
| modernprint, Phase 2–3 | the project's build wrapper (`mvnw`/`gradlew`) or Maven/Gradle, the JDK the build needs today and the target JDK (SDKMAN recommended), network access to Maven Central for OpenRewrite, `osv-scanner` for the `deps` goal | yes, but only the tools you approve (`doctor.py --install …`) |
| Spec Kit bridge | `uv`/`uvx` | optional, pinned version, only on request |

## 1. Install

```bash
git clone git@github.com:Prateek057/agent-context-kit.git
cd agent-context-kit
./install.sh install --dry-run     # see what would be linked, per host
./install.sh install               # link every tool into every detected host
./install.sh status
python3 tests/run_tests.py         # optional: the kit checks itself
```

Restart the host app afterwards. Use `--target antigravity` (or `claude`, `gemini`, `codex`) for one host, and
`--tools contextprint,blueprint` to install a subset.

## 2. Phases

```mermaid
flowchart LR
  A["1 Assess<br/>contextprint audit"] --> B["2 Decide<br/>requirements, architecture,<br/>specs, contracts"]
  B --> C["3 Describe<br/>code, test, infra conventions"]
  C --> D["4 Build and keep true<br/>route, review, CI"]
  D --> E["5 Evolve<br/>modernize Java/Kotlin"]
  D -->|"code changed"| C
  E -->|"new decisions"| B
```

| Phase | SDLC stage | Question it answers | Tool | Output |
|---|---|---|---|---|
| 1 Assess | any | What context does this repo have, and what is missing? | contextprint audit, or blueprint plan | `.contextprint/report.md` |
| 2 Decide | requirements, design, specification | What must be true? | contextprint scaffold and writer | `REQUIREMENTS.md`, `architecture.md`, ADRs, `spec.md`, contracts, acceptance tests, `AGENTS.md` |
| 3 Describe | implementation, testing, deployment | How is it done here today? | codeprint, testprint, infraprint (through blueprint) | convention skills under the host's skills dir |
| 4 Build and keep true | development, review, CI | Is everything still consistent? | blueprint refresh, contextprint audit in CI | refreshed skills, audit gate |
| 5 Evolve | maintenance, modernization | How do we change the platform without changing the business? | modernprint (Java/Kotlin only for now) | `modernization/` drafts, patches, slice branches |

### Phase 1: Assess

Prerequisites: common only.

```text
Ask your agent:   "Run blueprint on this repo"            (plans everything, asks before writing)
or just audit:    "Audit this repo for context-layer readiness"
Without an agent: python3 contextprint/skills/contextprint-audit/scripts/audit.py --root <repo> --out .contextprint/report.md
```

You get a report: which artifacts are required, present, partial or missing, and a prioritised to-do list. The
score tracks progress; it is not a quality measurement.

### Phase 2: Decide (the documents that decide)

Prerequisites: common only, plus someone who owns the requirements and can answer questions.

```text
"Scaffold the missing artifacts"                            -> templates; dry run first, never overwrites
"Have the contextprint-writer agent write the missing docs" -> drafts from real sources + open questions
```

Order: `REQUIREMENTS.md` (numbered REQ-IDs), then `architecture.md` and ADRs, then one minimal-hybrid
`spec.md` per feature (intent, rules in a contract, 1–3 examples), then contracts (`rules.yaml`, OpenAPI, SQL
DDL), then acceptance tests written from the requirements, and finally a short `AGENTS.md` that routes tasks
to these files. A human signs off every upstream document; agents draft.

### Phase 3: Describe (the skills that describe)

Prerequisites: common only. Works best after Phase 2, so the skills can link to contracts instead of copying values.

```text
"Run blueprint"   (or individually: "run codeprint", "run testprint", "run infraprint")
```

Each tool samples the repo and writes a draft convention skill with `(observed n/m)` labels. It adds one route
line to `AGENTS.md` if the file exists. Review the drafts. In our own benchmark, generated convention skills did
not beat no skill at all, so keep only what helps on your tasks.

codeprint reads decision documents too. With accepted ADRs or `architecture.md` it labels conventions as decided,
observed or legacy, and lists undecided concerns. In a greenfield repo, run `codeprint --mode from-decisions` after
Phase 2.

### Phase 4: Build and keep true

Prerequisites: common only; a CI system for the gate.

- Every change: docs and code go into the same review. Changes flow down (requirement → spec → contract →
  test → code); discoveries flow up as proposals.
- After code changes: `"blueprint refresh"` re-runs only the stale generators (detected from provenance lines).
- In CI: `python3 contextprint/skills/contextprint-audit/scripts/audit.py --root . --fail-on missing`.

### Phase 5: Evolve (Java/Kotlin modernization)

> [!NOTE]
> modernprint supports **Java and Kotlin (JVM) repositories only** for now. Support for other languages (for example .NET, Python, JavaScript/TypeScript) is planned and will be added later.


Prerequisites: see the modernprint row above. Run Phase 0 first; it tells you exactly what is missing.

```text
"/modernprint --phase 0"                 doctor: inventory, goals, toolchain check, installs only with consent
"/modernprint"                           Phase 1 (default): discovery drafts in modernization/, no code changes
"/modernprint --phase 2"                 OpenRewrite dry-run patches, CVE/JDK reports, test baseline
"/modernprint --phase 3 --slice S2"      one approved slice on a local branch, behind test gates
```

Scripts without an agent:

```bash
python3 modernprint/skills/modernprint/scripts/inventory.py --root <repo> --format md
python3 modernprint/skills/modernprint/scripts/doctor.py --root <repo> --target-java 21
```

Review `02-requirements.md`, `contracts/rules.yaml`, `08-migration-plan.md` and `09-open-questions.md` before
approving Phase 1. Phase 3 runs only on a slice you approved by ID.

Phase 1 also writes `10-tech-debt.md`, `11-priorities.md` (pilot candidates), a `review-session.md` agenda and a
`12-learnings.md` log. On a large repository, run Phase 1 per module with `--module`. If you use Antigravity, read
[docs/antigravity-playbook.md](docs/antigravity-playbook.md) first: modes, subagents per module, headless runs
and the confidentiality checklist.

## 3. Which path for which repo

| Situation | Start with |
|---|---|
| New repo or greenfield service | Phase 2 (scaffold), then Phase 3 once there is code |
| Existing repo, agents keep misreading rules | Phase 1, then Phase 2 for the rule that is misread most (one requirement, one contract, one example) |
| Existing repo with good docs | Phase 1, then Phase 3, then Phase 4 in CI |
| Legacy Java/Kotlin service to upgrade | Phase 1 (blueprint), then Phase 5 |
| Legacy service in another language | Phases 1–4 work today; modernprint does not support it yet |

Start with one service and one rule that keeps getting misread.
