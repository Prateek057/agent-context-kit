# modernprint

> [!NOTE]
> modernprint supports **Java and Kotlin (JVM) repositories only** for now. Support for other languages (for example .NET, Python, JavaScript/TypeScript) is planned and will be added later.

Plans and drives the modernization of Java and Kotlin repositories without losing business intent. It
covers JDK upgrades, Spring Boot 2 → 3 and jakarta, dependencies and CVEs, Java → Kotlin, Kotlin upgrades,
legacy framework swaps (EJB, Struts, JSF, plain JAX-RS), monolith decomposition and cloud-native readiness.

| Phase | What happens | Changes code? |
|---|---|---|
| 0 doctor | `inventory.py` detects versions, frameworks and the goals that apply, plus code signals: git churn hotspots, largest files, package cycles and debt markers. `doctor.py` lists the vetted tools those goals need and installs only the ones you approve | no |
| 1 discovery (default) | Writes draft documents to `modernization/`: capabilities and processes, REQ-IDs with source and test links, `contracts/rules.yaml`, current and target architecture, ADR proposals, contract capture plan, test baseline, risks, a slice plan, open questions, technical debt (TD-IDs), priorities with pilot candidates, a review-session agenda and an engagement learnings log | no |
| 2 dry run | OpenRewrite `dryRun` patches per slice, dependency/CVE/JDK reports, baseline (tests, coverage, PIT, OpenAPI, schema) | no |
| 3 migrate | Runs one approved slice: characterization tests first, then recipes, then the residue, behind gates (no test edits, coverage and mutation score not lower, contract diff clean, REQ → test traceability) | yes, on a local branch |

Phase 3 is documented and guarded since 0.1.0. It runs only on a slice that you approved by ID.

### New in 0.5.0: sample level

`--sample quick|standard|thorough|<N>%` sets how much Phase 1 reads fully per capability (default `standard`,
the earlier behaviour). Counts still come from search over all files, and the level is recorded in the
provenance line. Same option as codeprint, testprint and infraprint:
[sampling.md](skills/modernprint/references/sampling.md).

```text
/modernprint --phase 1 --sample quick
```

### New in 0.4.0: optional code knowledge graph

If a [graphify](https://github.com/safishamsi/graphify) output exists (`./graphify-out`, or `--graph <dir>`),
`inventory.py` adds a `graph` block: package dependencies, cycles from extracted edges, hub classes, coverage
gaps and freshness against the commit the graph was built at. Phase 1 uses it as evidence for the current
architecture and for slice impact (`graphify affected`). The graph says what is (and may be stale); the
modernization documents say what should be. Without a graph, nothing changes. Use `--graph none` to ignore
one. Rules: [graph-input.md](skills/modernprint/references/graph-input.md).

```text
/modernprint --phase 1 --graph graphify-out
```

### New in 0.3.0: architecture, big picture first

Phase 1 now draws architecture at the level you ask for. The default is the big picture: system context and
containers (C4 levels 1–2) as Mermaid diagrams in `03` and `04`, plus "boundaries to keep" (AR-IDs) in plain
language. Implementation detail appears only on request, and never at class level.

| Flag | Adds | Use it for |
|---|---|---|
| *(none)* = `--arch-detail big-picture` | context + container diagrams (current and target), change table, AR-IDs | first architecture talk with sponsors and tech leads |
| `--arch-detail overview` | modules and layers, package cycles, one sequence diagram of the main process, modules touched per slice | slice planning with the team |
| `--arch-rules` | `modernization/architecture/ArchitectureRulesTest.java`: ArchUnit draft, current rules frozen, target rules `@ArchIgnore`d until their slice | turning AR-IDs into build-enforced rules in slice 0 |

Sample invocations:

```text
/modernprint --phase 1                                   # big picture only (default)
/modernprint --phase 1 --arch-detail overview            # add the implementation overview
/modernprint --phase 1 --arch-rules                      # big picture + ArchUnit boundary draft
/modernprint --phase 1 --module billing --arch-detail overview --arch-rules
```

The ArchUnit draft stays under `modernization/` in Phase 1. Slice 0 copies it into `src/test` and adds the
dependency, after approval.

### New in 0.2.0

- `inventory.json` `sources` gains `hotspots` (commits per main source file in the last 12 months, with lines),
  `largest_files`, `package_count`, `package_edges`, `package_cycles` (Tarjan SCC over internal imports) and
  `debt_signals` (TODO/FIXME/HACK, `@Deprecated`, `@SuppressWarnings`, `System.out`/`printStackTrace`, field vs
  constructor injection). `00-inventory.md` has a short "Code signals" section. One `git log` call; read-only.
- Phase 1 templates `10-tech-debt.md`, `11-priorities.md` (heuristic scoring, pilot candidates), `12-learnings.md`
  (self-reported, shareable engagement log) and `review-session.md` (60–90 min agenda).
- Large repositories: Phase 1 per module with `--module`, subagents per module where the host supports them.
- Working with Antigravity on a large legacy codebase: [docs/antigravity-playbook.md](../docs/antigravity-playbook.md).

## Use

Ask your agent: "modernize this repo" or "/modernprint --phase 1 --goal auto". Run the scripts directly:

```bash
python3 skills/modernprint/scripts/inventory.py --root /path/to/repo --format md
python3 skills/modernprint/scripts/doctor.py --root /path/to/repo --target-java 21
```

Phase 3 needs `--slice <id>`, an approved slice ID from `08-migration-plan.md`; without it Phase 3 refuses.
`--out <dir>` changes the output folder (default `modernization/`). All flags, values and defaults:
[references/arguments.md](skills/modernprint/references/arguments.md).

## How it fits the kit

- Run `blueprint` first. modernprint reuses contextprint, codeprint, testprint and infraprint output and does
  not duplicate it.
- Spec Kit is optional, per slice. See [references/speckit-bridge.md](skills/modernprint/references/speckit-bridge.md).
- Tool vetting (adopt, optional, avoid): [references/toolchain.md](skills/modernprint/references/toolchain.md).

All output is a draft for review and follows [`_shared/generated-output.md`](../_shared/generated-output.md).

## Tests

```bash
python3 tests/run_tests.py
```
