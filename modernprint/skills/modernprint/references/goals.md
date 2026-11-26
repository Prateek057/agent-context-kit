# Goals: signals, tools, recipes, risks

Recipe IDs are starting points. Before Phase 2, confirm each ID and its artifact with
`rewrite:discover` (Maven) or `rewriteDiscover` (Gradle), because recipe names change between releases.
Check each recipe module's licence. Some modules are published under the Moderne Source Available
License rather than Apache 2.0, and that licence restricts offering them as a service.

| Goal | Inventory signal | Recipes (artifact → recipe ID) | Other tools | Main risks |
|---|---|---|---|---|
| `jdk` | `build.java.major` < 17 | `rewrite-migrate-java` → `org.openrewrite.java.migrate.UpgradeToJava17`, `…UpgradeToJava21` (also rewrites test assertions, e.g. `get(0)` → `getFirst()`: gate 1) | jdeps `--jdk-internals`, jdeprscan `--for-removal` | removed JDK APIs (JAXB, JAX-WS, Nashorn, SecurityManager), illegal reflective access, build plugin versions |
| `boot3` | Boot 2.x, or javax imports (non-JDK) | `rewrite-spring` → `org.openrewrite.java.spring.boot3.UpgradeSpringBoot_3_3` (includes jakarta and Java 17). Stepwise for old apps: `…boot2.UpgradeSpringBoot_2_7` first | springdoc v2 for OpenAPI | Spring Security 6 config, property renames, Hibernate 6 query changes, third-party libs without jakarta builds, springfox (no Boot 3 support) |
| `deps` | always | `rewrite-java-dependencies` → `org.openrewrite.java.dependencies.RelocatedDependencyCheck` (CVEs come from OSV-Scanner; `DependencyVulnerabilityCheck` was not found in the current release, pilot 2026-11); `org.openrewrite.maven.UpgradeDependencyVersion` / `org.openrewrite.gradle.UpgradeDependencyVersion` | versions-maven-plugin `display-dependency-updates`, gradle-versions-plugin `dependencyUpdates`, OSV-Scanner | transitive conflicts, end-of-life libs (log4j 1.x, Netflix OSS) need replacements, not upgrades |
| `kotlin-upgrade` | `build.kotlin` < 2.0 | Mostly a build change: bump the Kotlin Gradle/Maven plugin, then fix compiler warnings. Kotlin recipes in OpenRewrite are limited, so check with `discover` | detekt, ktlint, `-Werror` once clean | K2 compiler behaviour changes, kapt → KSP, compiler plugins (allopen, noarg, spring) versions |
| `kotlin-convert` | Java sources; opt-in only | No reliable headless converter. Convert per package: an agent writes the Kotlin, the existing Java tests stay unchanged and must pass, then the tests are converted in a separate slice | detekt, ktlint, ArchUnit | nullability at the Java/Kotlin boundary, Lombok, JPA entities (need allopen/noarg), Mockito with final classes |
| `framework-swap` | EJB, Struts, JSF, plain JAX-RS, web.xml servlets | Partial only: `rewrite-migrate-java` jakarta recipes; JAX-RS → Spring and EJB → Spring are mostly hand/agent work per slice | Konveyor kantra rulesets (optional, container), jdeps for module edges | transaction semantics (EJB CMT vs `@Transactional`), session state, JNDI lookups, container-managed security |
| `decompose` | ≥ 300 main files in ≤ 2 modules; opt-in only | none; this is design work | ArchUnit (current package dependencies), jdeps `-verbose:class`, jQAssistant (optional) | data ownership and shared tables, distributed transactions, latency. Start with modules inside the monolith before services |
| `cloud-native` | no Dockerfile, no actuator, no manifests | `rewrite-spring` actuator/property recipes where they apply | Spring Boot buildpacks or Jib, actuator health/readiness, Testcontainers | local file state, sticky sessions, config in files instead of env, logging to files |

## Order of slices when several goals apply

1. Characterization tests and contract snapshots (no production change).
2. `deps` security fixes that keep the major version.
3. `jdk` to 17 (Boot 3 needs it).
4. `boot3` (with jakarta), then Spring Security and Hibernate fixes as separate slices.
5. `framework-swap` per bounded area.
6. `kotlin-upgrade` or `kotlin-convert` per package.
7. `cloud-native`, then `decompose` (modules first).

Each slice must build and pass the gates on its own. Large recipes (Boot 3) may be split by module.
