# codeprint

Analyzes a repository's **application code** and generates two draft skills for any agent that reads `SKILL.md`:

| Generated skill | Role | Use when |
|---|---|---|
| `patterns` | Conventions reference: naming, structure, errors, logging, wiring per code type, with canonical files to copy from | writing, changing or reviewing application code |
| `use-patterns` | Task executor: plan → implement → wire → verify, deferring to `AGENTS.md` | building something new that should follow the conventions |

Tests → [testprint](../testprint/). Infrastructure → [infraprint](../infraprint/). Requirements, specs, contracts,
`AGENTS.md` → [contextprint](../contextprint/).

## What the output promises

- **Evidence labels.** Each convention ends with `(observed n/m)`, `(inferred)` or, when decision documents exist, `(decided: ...)`, `(proposed: ...)` or `(legacy: ...)`, so a reviewer sees what was counted, decided or guessed.
- **Conventions, not rules.** Values such as limits, error codes and timeouts are linked to the contract, spec or code file that holds them, never copied. Contradictions between code and specs become open questions.
- **Provenance.** A first-line comment records tool version, commit and sample size, so stale output can be detected.
- **Plain language.** Concise, but no telegraphic compression. Published research on generated instruction files found they can cost more tokens and lower success, so the output stays small, readable and reviewable.
- **One router.** If `AGENTS.md` exists, codeprint adds one route line under `## Conventions` and changes nothing else.

The output is a **draft**: review it before relying on it.

## Decisions over habits (2.1)

A convention is either **decided** (an ADR, `architecture.md` or enforced tooling says so) or **observed** (counted
in code). The patterns skill shows which is which. Details: [decisions.md](skills/codeprint/references/decisions.md).

| Mode | When | Source of conventions |
|---|---|---|
| `observe` | no decision documents found | code counts, as in 2.0 |
| `from-decisions` | greenfield (too little code), or on request | accepted ADRs, `architecture.md`, enforced tooling, named reference examples |
| `with-decisions` | default whenever decision documents exist | code counts, then checked against decisions (phase 4b) |

- Labels: `(decided: ADR-x)`, `(proposed: ADR-x)` for ADRs not yet accepted (never shown as decided), and
  `(legacy: TD-x, ADR-x)` for observed code that conflicts with a decision or a tech-debt item.
- When the majority in code conflicts with a decision, it goes under "Legacy, don't extend", next to the target.
- Concerns with no decision (errors, logging, DI, validation, persistence, naming, package layout) are listed under
  "Undecided", so the agent asks instead of choosing.
- If most subtypes have fewer than about 3 files, codeprint reports that and suggests `from-decisions` or
  contextprint instead of writing a thin skill.
- codeprint never writes ADRs and does not call a pattern bad unless a document says so.
- `use-patterns` picks a view per task: to-be for new code, as-is for small fixes in legacy files, ask for undecided
  concerns.

## Does it save tokens?

Not known yet. Earlier versions of this README listed savings and consistency numbers that were never measured; they
were removed. The benchmark in the research project (`bench/`) compares "no context", "hand-written conventions" and
"codeprint output" on the same tasks with hidden tests. Claims will be added only from those results.

Whether the 2.1 modes help is also not measured yet; 2.1 ships as a draft. Planned comparison on
`tests/fixtures/legacy-conflict/` (or the petclinic pilot), same tasks for each arm:
- no skill;
- observe-only patterns skill (`--mode observe`);
- with-decisions patterns skill (default).

Measured: the share of new code that follows the decided convention (here: constructor injection per ADR-003),
and token use. The result will be reported even if it does not favour with-decisions.

## Install

From the toolkit root: `./install.sh --target <claude|antigravity|gemini|codex|all|auto> --tools codeprint`.

## Use

```text
"Run codeprint on this repo"
"Refresh the patterns skill"
"Run codeprint --mode from-decisions"      (greenfield: build from ADRs and architecture.md)
"Run codeprint --mode observe"             (ignore decision documents)
"Run codeprint --graph graphify-out"       (optional: graphify graph as evidence for canonical files)
"Run codeprint --sample quick"             (fewer full reads; also standard (default), thorough or 10%)
```

`--sample` changes only how many files per subtype are read fully and how many subtypes are covered; counts
always come from search over all files. Levels: [sampling.md](skills/codeprint/references/sampling.md).

Optional in Claude Code: if the Workflow tool is available, `workflows/codeprint.js` runs the same phases with
per-phase model tiers and budget checks.

## Layout

```
codeprint/
├── skills/codeprint/
│   ├── SKILL.md                      entry point (portable)
│   └── references/                   read per phase, not upfront
│       ├── generated-output.md       shared output rules (copy of _shared/)
│       ├── sampling.md               --sample levels (copy of _shared/)
│       ├── topology.md  languages.md  subtypes.md  extraction.md
│       ├── decisions.md              modes, decision sources, phase 4b, undecided list
│       ├── output-format.md          patterns skill template
│       └── use-patterns-template.md  executor template + routing + report
├── workflows/codeprint.js            optional Claude Code workflow
├── tests/run_tests.py                static checks on skill text and templates
├── tests/fixtures/                   greenfield-adr, legacy-conflict (expected behaviour in each README)
├── plugin.json  gemini-extension.json  .claude-plugin/
└── README.md
```

## License

MIT
