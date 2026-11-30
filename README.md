# Agent Context Kit

> [!NOTE]
> This repository was previously named **claude-toolkit**. It was renamed because the skills are no longer tied to one host: they run on Claude Code, Antigravity, Gemini CLI and Codex. GitHub redirects the old URL. To point an existing clone at the new name, run `git remote set-url origin git@github.com:Prateek057/agent-context-kit.git`. Then re-run `./install.sh install` from the new location, because the installed skills are symlinks to the old path.

Skills that give AI coding agents the right context in a repository, one stage of the work at a time. They run
on any agent host that reads `SKILL.md` files (Claude Code, Antigravity, Gemini CLI, Codex).

**New here?** Read [GETTING_STARTED.md](GETTING_STARTED.md). It walks through the phases and lists the
prerequisites per tool.

## Why

Agents draft code quickly. Delivery stays hard, because agents work from whatever context they are given, and
that context is usually one of three things:
- one large design document or wiki page that every session re-reads, where nobody knows which part is current;
- business rules in prose, which agents sometimes rewrite without noticing. 
- generated instruction files that summarise the repo. 

The research behind this kit (a white paper with pre-registered experiments) came to one thesis:

> **Format matters less than precision.** Put the rules that must never drift into small, standard contracts;
> keep intent as short prose; settle edge cases with examples; route each task to the documents it needs; and
> check everything against the requirements, not against the spec.

The measured results that shaped the tools:

| Finding (measured) | What the kit does about it |
|---|---|
| Minimal hybrid specs (short intent, values in a contract, 1–3 examples) had 0 of 5 rule misreads and the smallest spec | contextprint scaffolds and checks this format |
| Split docs plus an `AGENTS.md` routing table loaded about 25% fewer input tokens per session, with the same correctness | one document per stage, and one route line per tool |
| Tests generated from a spec inherit its mistakes | acceptance tests are written from the requirements |
| A fresh session applied a change from the files alone in 20 of 20 runs | decisions live in files (ADRs, contracts), not in the chat |
| Generated convention skills cost more tokens and did not improve quality (pilot, 100 sessions) | all generated output is a labelled draft; keep it only if it helps on your tasks |

## What

### The methodology: split intent by SDLC stage

Every stage of the work gets its own document and its own owner. The upper stages are mostly prose for people.
The lower stages are mostly precise formats for agents and CI. Documents that **decide** win over skills that
**describe**.

| SDLC stage | Artifact | Decides or describes | Owner | Tool |
|---|---|---|---|---|
| Requirements | `REQUIREMENTS.md` with numbered REQ-IDs | decides | product owner | contextprint |
| Architecture and design | `architecture.md` + ADRs | decides | architect | contextprint |
| Specification | `spec.md` per feature: intent, rules, examples | decides | developers + PO | contextprint |
| Contracts | `rules.yaml`, OpenAPI, JSON Schema, SQL DDL | decides | developers, checked in CI | contextprint |
| Implementation | coding conventions (`patterns`) | describes | generated, reviewed | codeprint |
| Testing | acceptance tests from REQ-IDs; test conventions (`test-patterns`) | decides / describes | QA + developers | contextprint, testprint |
| Deployment and operations | infra conventions (`infra-patterns`) | describes | platform team | infraprint |
| Maintenance and modernization | discovery, slice plan, gated migration | describes, then proposes decisions | team + architect | modernprint (Java/Kotlin for now) |
| Across all stages | `AGENTS.md`: a short table that says which file to open for which task | routes | team | contextprint checks it; every tool adds one line |

Changes flow **down** (requirement → spec → contract → test → code). Discoveries flow **up** as proposals that
the owner of that document approves. Agents may update anything downstream of their task; they never silently
change a requirement or an accepted decision.

### Established practices it builds on

The kit combines known practices. It does not invent a new process.

| Practice | Where it shows up |
|---|---|
| Requirements traceability (numbered, testable requirements) | REQ-IDs link requirements → specs → contracts → tests; contextprint and modernprint check the chain |
| Architecture Decision Records | `ADR-*.md`; superseded, never edited; modernprint proposes one per migration decision |
| Contract-first design (OpenAPI, JSON Schema, SQL DDL) | exact values live in contracts; prose links to them and never restates them |
| Specification by example / acceptance test-driven development | 1–3 examples per edge case; acceptance tests written from the requirements |
| Spec-driven development | the forward flow per feature; Spec Kit can be bridged in, and this kit covers the brownfield side |
| Docs as code | every document is in the repo, reviewed as a diff with the code, and validated in CI |
| Progressive disclosure (open `SKILL.md` format) | short skill entry points; detail in `references/` read per phase; `AGENTS.md` routes instead of summarising |
| Evidence-based reporting | generated rules carry `(observed n/m)` or `(inferred)`; results are labelled measured, published or projected |
| Legacy-code techniques: characterization tests, incremental slices, deterministic refactoring, mutation testing | modernprint: freeze behaviour first, OpenRewrite recipes for the bulk, gates on unchanged tests, coverage and mutation score |

### The tools

| Tool | What it does | Writes |
|------|--------------|--------|
| [blueprint](./blueprint/) | Orchestrator. Plans which tools apply, runs the contextprint audit and then the generators, reconciles the output (links instead of copied values, AGENTS.md routes, no overlap) and in refresh mode re-runs only the stale ones. | `.contextprint/blueprint.md` |
| [contextprint](./contextprint/) | Audits a repo's context layer: AGENTS.md router, requirements, architecture and ADRs, specs, contracts, acceptance tests, CI. Produces a report, templates and a writer agent for the missing docs. It also checks generated convention skills for conflicts. | `.contextprint/report.*` and docs you approve |
| [codeprint](./codeprint/) | Samples the code and writes a draft *coding conventions* skill with evidence counts. If ADRs or architecture docs exist, it checks the code against them and marks conflicting habits as legacy (`--mode observe\|from-decisions\|with-decisions`). | `<skills dir>/patterns/`, `use-patterns/` |
| [testprint](./testprint/) | Samples the tests and writes a draft *testing conventions* skill. It checks traceability to requirement IDs. | `<skills dir>/test-patterns/`, `use-test-patterns/` |
| [infraprint](./infraprint/) | Samples the infrastructure and deploy code and writes a draft *infra conventions* skill. It never applies changes. | `<skills dir>/infra-patterns/`, `use-infra-patterns/` |
| [modernprint](./modernprint/) | **Java/Kotlin only for now; other languages later.** Modernization in phases: tool vetting (doctor), discovery drafts that keep business intent (REQ-IDs, rules, slice plan), OpenRewrite dry runs, and a guarded slice migration behind test gates. | `modernization/` (drafts), local branch in Phase 3 |

Language support for modernprint (Java/Kotlin only for now) is stated once, in [modernprint/README.md](modernprint/README.md).

The skills dir is `.claude/skills/` on Claude Code, `.gemini/skills/` on Gemini CLI and `.agents/skills/` everywhere else.

**Optional code graph.** If a [graphify](https://github.com/safishamsi/graphify) graph exists (`graphify-out/`, built code-only), codeprint and modernprint can use it as evidence (`--graph`), and the contextprint audit reports whether it is fresh. The graph says what *is*; the documents above say what *should be*. Rules: [`_shared/graph-input.md`](./_shared/graph-input.md).

**Sample level.** codeprint, testprint, infraprint and modernprint share `--sample quick|standard|thorough|<N>%` (default `standard`, the earlier behaviour; blueprint passes it on): it changes how many files are read fully, never how conventions are counted. Rules: [`_shared/sampling.md`](./_shared/sampling.md).

## How

### How the tools work together

```mermaid
flowchart TD
  BP["blueprint (plans and orchestrates)"] --> CP["contextprint audit"]
  CP -->|"missing docs"| W["scaffold + writer: requirements, architecture, ADRs, specs, contracts, tests"]
  CP --> G["codeprint / testprint / infraprint: convention skills"]
  W --> AG["AGENTS.md routes to everything"]
  G --> AG
  AG --> MP["modernprint: discovery, dry run, gated slices"]
  MP -->|"ADRs, REQ-IDs, rules.yaml"| W
```

1. **Assess.** blueprint runs the contextprint audit and decides which generators apply (`run`, `refresh`,
   `review`, `ok`, `skip`). It asks before writing anything.
2. **Decide.** contextprint scaffolds or drafts the documents that decide, from real sources, with open questions
   instead of invented values. A human signs them off.
3. **Describe.** The generators sample the code, tests and infrastructure and write convention skills that link
   to contracts instead of copying values.
4. **Keep true.** blueprint refresh re-runs only the stale generators, detected from provenance lines. The audit
   runs in CI.
5. **Evolve.** modernprint reuses all of the above to plan and run a migration in slices that keep the business
   behaviour.

### Rules every generated file follows

Every generated file follows [`_shared/generated-output.md`](./_shared/generated-output.md):
- a provenance line (tool, version, commit, date, status: draft);
- `(observed n/m)` or `(inferred)` labels on each rule;
- plain sentences, about 200 lines at most;
- no restated contract values;
- one route line in `AGENTS.md`, which is never created by a generator;
- no token-saving claims.

> [!NOTE]
> AI-written context files are not automatically helpful. Published work found they can raise cost and lower task success, and our own pilot found no gain from generated convention skills. Treat generated output as a draft, review it, and measure it on your own tasks. The benchmark in the research project does this.

### Install

```bash
./install.sh status                       # what is installed where
./install.sh install                      # auto-detect hosts, link every tool
./install.sh install --target claude      # one host: claude | antigravity | gemini | codex | all
./install.sh install --tools codeprint    # selected tools only
./install.sh install --force              # replace existing copies (backed up to ~/.print-toolkit-backups)
./install.sh install --dry-run            # show what would happen
./install.sh uninstall
```

The installer creates symlinks, so a `git pull` updates every host. Restart the host app after you install.
Prerequisites per tool and phase: [GETTING_STARTED.md](GETTING_STARTED.md#0-prerequisites).

### Working with Antigravity

**In a hurry?** [docs/cheatsheet.md](docs/cheatsheet.md) is one page: which tool when, the flags, the engagement
flow and a demo script.

[docs/antigravity-playbook.md](docs/antigravity-playbook.md) has hands-on patterns for using the Antigravity
IDE, the desktop app and the `agy` CLI with this kit on a large legacy Java codebase: setup, modes, subagents
per module, headless runs, task patterns, anti-patterns, a confidentiality checklist and the learnings log.

| Host | Location |
|------|----------|
| Claude Code | `~/.claude/skills/<skill>`, `~/.claude/agents/<agent>.md` |
| Antigravity | `~/.gemini/config/plugins/<tool>` |
| Gemini CLI | `~/.gemini/skills/<skill>` |
| Codex | `~/.codex/skills/<skill>` |

### Layout

```
_shared/generated-output.md     rules for every generated file (copied into each tool's references/)
_shared/graph-input.md          optional graphify knowledge graph as evidence (codeprint, modernprint, contextprint)
install.sh                      one installer for all tools and hosts
GETTING_STARTED.md              phases, prerequisites, which path for which repo
docs/antigravity-playbook.md    working patterns for Antigravity on a large legacy codebase
docs/cheatsheet.md              one page: which tool when, flags, engagement flow, demo script
docs/kit-review-prompt.md       optional agent review of the kit before a release
.githooks/pre-commit            opt-in hook: tests + kit_audit --staged (git config core.hooksPath .githooks)
tests/kit_audit.py              kit self-audit; budgets in tests/budgets.json, exceptions in tests/kit_audit_allow.json
<tool>/
├── skills/<skill>/SKILL.md     portable skill (frontmatter: name, description only)
│   ├── references/             detail read per phase
│   └── scripts/                deterministic helpers (Python 3.8+, standard library)
├── agents/                     optional subagents
├── workflows/                  optional Claude Code workflow scripts
├── tests/                      optional tool tests (run by tests/run_tests.py)
├── plugin.json                 Antigravity manifest
├── gemini-extension.json       Gemini CLI manifest
├── .claude-plugin/             Claude Code manifests
└── README.md
```

New tools are picked up automatically when they follow `*/skills/*/SKILL.md`.

### Tests

```bash
python3 tests/run_tests.py               # toolkit consistency checks + every <tool>/tests/run_tests.py
python3 contextprint/tests/run_tests.py  # contextprint audit tests
python3 modernprint/tests/run_tests.py   # modernprint inventory and doctor tests
python3 tests/kit_audit.py               # self-audit: duplicates, single-source rules, flags, versions, budgets, links
```

### Maintaining the kit

- `tests/kit_audit.py` audits the kit's own docs (checks K1–K8 are listed at the top of the script). Errors exit 1;
  warnings never fail. Size budgets live in `tests/budgets.json`; intentional exceptions in
  `tests/kit_audit_allow.json`, each with a reason.
- Pre-commit hook: opt in once with `git config core.hooksPath .githooks`. It runs the tests and
  `kit_audit.py --staged` and blocks on errors. Bypass one commit with `git commit --no-verify`.
- CI: `.github/workflows/check.yml` runs the same two commands on push and pull request.
- Before a release: [docs/kit-review-prompt.md](docs/kit-review-prompt.md) is an optional agent review of the
  changes since the last tag (report and proposed diffs only).

## Limits

- The tools cannot judge whether a requirement is *right*. That needs the owner's sign-off and acceptance tests
  written from the requirements.
- The measured findings come from a small number of controlled tasks. They are a reason to try the approach on
  one service, not proof that it works everywhere.
- Generated skills and modernization drafts are starting points. Their value is only known if you measure it on
  your own tasks.

## License

MIT
