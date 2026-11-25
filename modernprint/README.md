# modernprint

> [!NOTE]
> modernprint supports **Java and Kotlin (JVM) repositories only** for now. Support for other languages (for example .NET, Python, JavaScript/TypeScript) is planned and will be added later.

Plans and drives the modernization of Java and Kotlin repositories without losing business intent. It
covers JDK upgrades, Spring Boot 2 → 3 and jakarta, dependencies and CVEs, Java → Kotlin, Kotlin upgrades,
legacy framework swaps (EJB, Struts, JSF, plain JAX-RS), monolith decomposition and cloud-native readiness.

| Phase | What happens | Changes code? |
|---|---|---|
| 0 doctor | `inventory.py` detects versions, frameworks and the goals that apply. `doctor.py` lists the vetted tools those goals need and installs only the ones you approve | no |
| 1 discovery (default) | Writes draft documents to `modernization/`: capabilities and processes, REQ-IDs with source and test links, `contracts/rules.yaml`, current and target architecture, ADR proposals, contract capture plan, test baseline, risks, a slice plan and open questions | no |
| 2 dry run | OpenRewrite `dryRun` patches per slice, dependency/CVE/JDK reports, baseline (tests, coverage, PIT, OpenAPI, schema) | no |
| 3 migrate | Runs one approved slice: characterization tests first, then recipes, then the residue, behind gates (no test edits, coverage and mutation score not lower, contract diff clean, REQ → test traceability) | yes, on a local branch |

Phase 3 is documented and guarded in 0.1.0. It runs only on a slice that you approved by ID.

## Use

Ask your agent: "modernize this repo" or "/modernprint --phase 1 --goal auto". Run the scripts directly:

```bash
python3 skills/modernprint/scripts/inventory.py --root /path/to/repo --format md
python3 skills/modernprint/scripts/doctor.py --root /path/to/repo --target-java 21
```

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
