# Arguments: flags, values and defaults

Read this when the user passes a flag, asks what a flag does, or when you choose goals. This table is the single
source for modernprint flags and their defaults; the README and the cheat sheet link here or must agree with it
(`tests/kit_audit.py` checks K3).

| Argument | Values | Default |
|---|---|---|
| `--phase` | `0` doctor, `1` discovery, `2` dry-run, `3` migrate | `1` (runs Phase 0 checks first) |
| `--goal` | `auto` or a comma list of `jdk, boot3, deps, kotlin-convert, kotlin-upgrade, framework-swap, decompose, cloud-native` | `auto` |
| `--module` | a sub-path, for multi-module repos | repo root |
| `--slice` | an approved slice ID from `08-migration-plan.md` (Phase 3 only) | none; Phase 3 refuses without it |
| `--target-java` | 17, 21, … | 21 |
| `--arch-detail` | `big-picture` (system context + containers) or `overview` (adds modules, layers, one main flow; no classes) | `big-picture` |
| `--arch-rules` | flag: also draft ArchUnit boundary rules in `<out>/architecture/` | off |
| `--out` | output folder | `modernization/` |
| `--graph` | a graphify output dir, or `none` (optional code knowledge graph, see [graph-input.md](graph-input.md)) | auto-detect `./graphify-out` |
| `--sample` | `quick`, `standard`, `thorough` or `<N>%`: how much Phase 1 reads fully per capability; counts always search all files (see [sampling.md](sampling.md)) | `standard` |

## How `--goal auto` picks goals

`auto` selects goals the inventory marks `yes`. Goals marked `consider` are listed for the user; they never run
unless the user names them. `kotlin-convert` and `decompose` are always opt-in.

Signals, tools, recipes and risks per goal: [goals.md](goals.md).
