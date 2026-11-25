# Toolchain: what was vetted and why

The vetting was done against the modernization goals: keep behaviour, migrate deterministically where possible,
and run locally. `doctor.py` checks the tools each goal needs. Install a tool only after the user agrees.

## Adopt

| Tool | Used for | Install / run |
|---|---|---|
| OpenRewrite | deterministic code and build migration (JDK, Boot 3, jakarta, JUnit 5, logging, dependencies) | through the build; no install. See phase2-recipes.md |
| jdeps, jdeprscan | JDK-internal API use, deprecated-for-removal APIs, package dependencies | ship with the JDK |
| versions-maven-plugin / gradle-versions-plugin | dependency update report | through the build |
| OSV-Scanner | known vulnerabilities in dependencies | `brew install osv-scanner` |
| ArchUnit | freeze current package rules; enforce target architecture | test dependency, added in a slice |
| ApprovalTests (or snapshot tests) | characterization tests for endpoints, reports, batch output | test dependency, added in a slice |
| PIT | mutation score, so that tests are not weakened | build plugin, added for the baseline |
| detekt, ktlint | Kotlin static checks | build plugin |
| springdoc-openapi | OpenAPI snapshot of the running app (v1 for Boot 2, v2 for Boot 3) | dependency, only if no spec exists |
| SchemaSpy, Flyway/Liquibase history | DB schema snapshot | container or jar; needs DB credentials |
| SDKMAN | several JDKs side by side (current and target) | `sdk install java <id>` |

## Optional (only on request)

| Tool | Why optional |
|---|---|
| Spec Kit (`specify`) | Good forward workflow for one slice, weak for brownfield discovery. It has no Java or Kotlin extension. Pin the version (`doctor.py` pins one). Community extensions are discovery-only and unvetted |
| Konveyor kantra | Useful rulesets for EE → Spring/Quarkus and cloud readiness. Needs a container runtime. Install manually |
| Moderne CLI (`mod`) | Runs OpenRewrite at scale and has an MCP server. Proprietary licence. Install manually |
| jQAssistant, Structurizr | graph queries and architecture diagrams for decomposition work |
| Pact | consumer contract tests between services after decomposition |
| Error Prone, Renovate, OWASP dependency-check | useful, but they overlap with the adopted tools |
| Hosted transformation services | code leaves the machine and they cost money; only with org approval |

## Avoid

| Tool | Reason |
|---|---|
| Spring Boot Migrator | no longer actively developed; OpenRewrite recipes cover it |
| Generic agent frameworks with their own spec formats | they duplicate our documents and add a second source of truth |

## Notes from the research

- Published experience reports converge on the same split: deterministic recipes for the bulk, an LLM for what
  is left, and tests as the oracle.
- Agents fail most often on tests, and weakening tests to make a migration pass is a documented failure mode.
  Hence the gates: unchanged tests, coverage, mutation score, contract diff.
- No headless IDE-grade Java-to-Kotlin converter exists. Convert per package and verify with the unchanged Java
  tests.
