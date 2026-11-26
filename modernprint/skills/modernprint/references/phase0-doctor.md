# Phase 0: doctor (always runs first)

Read this at the start of every run; Phase 0 runs before any other phase. It is read-only unless the user agrees
to installs. `SKILL_DIR` and `<out>` are as defined in SKILL.md and [arguments.md](arguments.md).

1. `python3 "$SKILL_DIR/scripts/inventory.py" --root . --out <out>/inventory.json`, then the same with
   `--format md --out <out>/00-inventory.md`. Pass `--graph <dir|none>` through; when a graph is found the
   inventory gains a `graph` block (package dependencies, cycles, hubs, freshness). Without one, nothing changes.
2. Show the goals table (yes / consider / no, with reasons). Ask the user to confirm or change the goal list.
3. `python3 "$SKILL_DIR/scripts/doctor.py" --root . --goals <list> --target-java <n>`. Show the table.
4. For each missing `required` or `adopt` tool, ask once (one question listing all of them). Install only the
   approved ones with `doctor.py --install <tool,...>`. Tools that need a version choice (JDKs) are installed
   by the user or by you after they pick the exact version from `sdk list java`.
5. Tool choices and reasons: [toolchain.md](toolchain.md). If the user asks for a tool
   marked avoid there, say why it is marked and continue only if they insist.

Scope check: if the inventory finds no Maven or Gradle build and no Java or Kotlin sources, stop here (see
"Scope" in SKILL.md).
