# Phase 2: dry runs and baseline (no source changes)

All output goes to `<out>/patches/` and `<out>/reports/`. If a command would modify files in place, do not run it.
Run with the JDK the build needs today (the doctor reports it). Commands use the wrapper when it exists.

## Order of work

For each slice in the plan: run OpenRewrite `dryRun` with the slice's recipes, save the patch to
`<out>/patches/<slice>.patch`, and record files touched and what the recipes did not cover. Also run the
dependency report, OSV-Scanner and `jdeprscan` where the goals need them. Update `08-migration-plan.md` with real
numbers and `07-risks.md` with findings. Capture the baseline: build, all tests, coverage, PIT on slice packages,
OpenAPI and schema snapshots. The sections below give the commands.

## OpenRewrite dry run

Maven (no pom change needed):

```bash
./mvnw -U org.openrewrite.maven:rewrite-maven-plugin:dryRun \
  -Drewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-spring:RELEASE \
  -Drewrite.activeRecipes=org.openrewrite.java.spring.boot3.UpgradeSpringBoot_3_3 \
  -Drewrite.exportDatatables=true
cp target/rewrite/rewrite.patch <out>/patches/<slice>.patch
```

List the recipes available: `./mvnw org.openrewrite.maven:rewrite-maven-plugin:discover -Drewrite.recipeArtifactCoordinates=<artifact>:RELEASE`.

Gradle (an init script keeps the build files unchanged). Write it to `<out>/reports/rewrite-init.gradle`:

```groovy
initscript {
  repositories { maven { url "https://plugins.gradle.org/m2" } }
  dependencies { classpath("org.openrewrite:plugin:latest.release") }
}
rootProject {
  plugins.apply(org.openrewrite.gradle.RewritePlugin)
  dependencies { rewrite("org.openrewrite.recipe:rewrite-spring:latest.release") }
  afterEvaluate { if (repositories.isEmpty()) { repositories { mavenCentral() } } }
}
```

```bash
./gradlew rewriteDryRun --init-script <out>/reports/rewrite-init.gradle -Drewrite.activeRecipe=<recipe-id>
cp build/reports/rewrite/rewrite.patch <out>/patches/<slice>.patch
```

For each patch record: files changed, lines added and removed, which recipe made each change (from the data
tables), and what still does not compile or is not covered (residue). If a dry run fails, record the error in
`07-risks.md` and continue with the next slice.

## Pitfalls seen in the pilot

- **Recipe IDs change between releases.** Check every recipe with `rewrite:discover` before the dry run. If one
  is missing, record it in `07-risks.md` and use the replacement the discover output lists.
- **Recipes can edit tests.** `UpgradeToJava21` rewrites test assertions (`get(0)` → `getFirst()`). That
  breaks gate 1. In the slice plan, either drop the `src/test/**` hunks from the patch, or name the rewrite in
  the slice ADR.
- **Maven recipes only partly update a second build file.** If the repo has both `pom.xml` and `build.gradle`,
  the Maven run may change the Gradle wrapper and `sourceCompatibility` but not Gradle dependencies. Record
  this as residue, and ask in open questions which build is maintained.
- **Whole-tree linters scan `<out>/`.** Checks such as nohttp, license headers or Spotless may fail `validate`
  on the reports and patches. Run the dry runs with those checks skipped (for example `-Dcheckstyle.skip=true`),
  and propose a suppression for `<out>/` in slice 0.

## Reports

| Report | Command | Goal |
|---|---|---|
| Dependency updates | `./mvnw versions:display-dependency-updates versions:display-plugin-updates` or `./gradlew dependencyUpdates` (needs the plugin; use an init script like above) | deps |
| Vulnerabilities | `osv-scanner scan source -r .` (or `--lockfile` per file) | deps |
| Dependency tree | `./mvnw dependency:tree -DoutputFile=<out>/reports/deps.txt` or `./gradlew dependencies > <out>/reports/deps.txt` | deps, boot3 |
| JDK internals | `jdeps --jdk-internals --multi-release <target> -cp <classpath> <jar or classes>` | jdk |
| Removed APIs | `jdeprscan --for-removal --release <target> <jar>` | jdk |
| Package edges | `jdeps -verbose:package -summary <classes>` | decompose, framework-swap |

Save raw output under `<out>/reports/` and summarise the findings in `07-risks.md` and `08-migration-plan.md`.

## Baseline (needed before Phase 3)

Record in `06-test-baseline.md`, with the commit SHA:
- build result and test counts (passed, failed, skipped). Failing tests before migration are listed, not fixed.
- line coverage (JaCoCo or Kover), if the build has it; otherwise propose adding it as slice 0.
- PIT mutation score on the packages each slice touches (`pitest-maven` / `gradle-pitest-plugin`), proposed as a
  slice 0 change if absent.
- OpenAPI snapshot (`/v3/api-docs` or `/v2/api-docs`) and schema snapshot (migrations or SchemaSpy), stored under
  `<out>/reports/baseline/`.

Adding JaCoCo, PIT, ArchUnit or ApprovalTests is a build change. Propose it as slice 0. Apply it only in
Phase 3, after approval. If Phase 1 ran with `--arch-rules`, slice 0 copies
`<out>/architecture/ArchitectureRulesTest.java` to `src/test/java/<base package>/` and
`<out>/architecture/archunit.properties` to `src/test/resources/`. Without that file, every `freeze(...)` rule
fails on its first run. Slice 0 also adds the ArchUnit test dependency and commits the first `archunit_store/`
(the frozen baseline of today's violations). After that, set `allowStoreCreation=false` for CI.
