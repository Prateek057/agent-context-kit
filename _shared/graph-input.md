# Graph input (optional): using a graphify knowledge graph as evidence

Shared by codeprint, modernprint and contextprint-audit. Source of truth: `agent-context-kit/_shared/graph-input.md`
(each skill that uses it keeps an identical copy in `references/`; `tests/run_tests.py` checks they match).

[graphify](https://github.com/safishamsi/graphify) (PyPI `graphifyy`, Apache-2.0) builds a code knowledge graph in
`graphify-out/` (`graph.json`, `GRAPH_REPORT.md`). The principle:

- **The graph says what is**: structure, imports, calls, hubs. It is regenerated, so it can be stale.
- **The kit says what should be**: requirements, decisions, boundaries, conventions. People decide them.

graphify is **never required**. Without a `graphify-out/` every tool works exactly as before. Never install
graphify, and never build or update the graph unless the user asks.

## 1. When it applies

| Situation | Do |
|---|---|
| `--graph <dir>` given | use `<dir>` (it must contain `graph.json`); if it is missing, say so and continue without it |
| `--graph none` | ignore any graph |
| no flag, `./graphify-out/graph.json` exists | use it (auto-detect) and say so in the final message |
| no graph | do nothing graph-related; do not suggest installing graphify unless the user asks |

## 2. Freshness first (and in provenance)

Check freshness before using any graph fact, in this order:

1. `graph.json` has a top-level `built_at_commit` (graphify writes it when the repo is a git repo): compare it with
   `git rev-parse HEAD`. Equal = fresh. Different = count commits (`git rev-list --count <sha>..HEAD`) and code files
   changed (`git diff --name-only <sha> HEAD`). Uncommitted code changes also make it stale.
2. No commit stamp: compare file mtimes. `graphify-out/manifest.json` records an mtime per file; a file now newer
   than its recorded mtime, or missing, is changed. Without a manifest, compare source files with the mtime of
   `graph.json`. This method is weaker: label the result `(inferred)`.
3. Neither works: freshness is `unknown`.

Append to the provenance line of every document that used the graph:
`| graph: graphify-out @ <sha or build date>, <fresh | stale: n commits, m files | unknown>`.
If the graph is stale, use it only for orientation, re-check every cited fact in the code, and suggest
`graphify update .` (code-only, no LLM) to the user. Do not run it yourself unless asked.

## 3. Labels: graph facts are never decided

| graphify edge confidence | Kit label |
|---|---|
| `EXTRACTED` (found in the AST) | `(observed)`, e.g. `(observed: graph, 4 EXTRACTED edges)` |
| `INFERRED`, `AMBIGUOUS` | `(inferred)`; an `AMBIGUOUS` edge that matters becomes an open question |
| any | never `(decided)`. Only the decision sources in `generated-output.md` §4 decide |

- Cite the node location as `source_file:Lnn` (from the node's `source_file` and `source_location`), not the node id.
- A graph fact that conflicts with a decision (for example an import across an AR boundary) is an observed
  violation: record it as `legacy` or as an open question. The graph never overrides the decision.

## 4. How to ask the graph

Prefer targeted commands over the report. They return a scoped answer with file and line:

| Question | Command |
|---|---|
| What depends on X (reverse impact) | `graphify affected X` |
| How does A reach B (call chain) | `graphify path A B` |
| What is X, what does it touch | `graphify explain X` |

- `graphify query "..."` is broad and noisy; use it only when the three above do not fit.
- Read `GRAPH_REPORT.md` for the corpus check (coverage) and a first overview, not as the main source.
- No graphify CLI available: read `graph.json` directly (`nodes`, `links`; each link has `source`, `target`,
  `relation`, `confidence`, `source_file`, `source_location`). Scripts in the kit do this with the standard library.

## 5. What graph facts may and may not mean

- **God nodes / hubs** (most connected nodes) measure **coupling, not importance**. Use them to pick files to read
  and as questions for the team, never as "core architecture".
- **Communities** are `(inferred)` hints only. In the pilot they grouped by layer (all controllers together) and
  mixed in tests. Always exclude tests. Communities are **never slices**: slices stay package or domain based.
  Without an LLM, community names are placeholders (for example an annotation name).
- **Dependency counts** across packages are observed facts about the code today, useful as evidence for
  container and boundary candidates. Whether a boundary *should* exist is a decision (ADR), not a graph fact.

## 6. Coverage gap: say what the graph cannot see

`GRAPH_REPORT.md` → `## Corpus Check` lists unclassified files (for example `.properties`, `.scss`, Dockerfiles,
templates; SQL only with graphify's `[sql]` extra). Quote that line in your output. Never treat the graph as the
whole system: configuration, SQL and templates can hold business rules the graph does not show.

## 7. Data: code-only by default

- The code pass is local tree-sitter parsing with no LLM. The docs, PDF, image and labelling passes
  (`graphify label` and similar) send content to a model. **Never run the LLM passes on client code.** Code-only is
  the default; a local model is the user's decision.
- `GRAPH_REPORT.md` → `Token cost: 0 input · 0 output` confirms a code-only build. If it is not zero, say so in
  provenance and ask whether that build was allowed.

## 8. What to commit

- `graph.json` is **not committed by default**: it is large (576 KB in the petclinic pilot) and causes merge
  noise. Build it in CI (or locally) instead. If a team commits it anyway, `.gitattributes` should have the
  graphify merge driver line `graphify-out/graph.json merge=graphify` (written by `graphify hook install`).
- `GRAPH_REPORT.md` is small, reviewable text and may be committed.
- Suggest `.gitignore` entries; do not edit `.gitignore` yourself.

## 9. Routing: one line, optional

If `AGENTS.md` exists and a graph is used, a generated output may suggest **one** route line (under
`## Conventions`, like other route lines):

``- Structure / impact questions → graphify affected|path|explain (graphify-out/, built at <sha>; run `graphify update .` if older than HEAD)``

`graphify install --platform antigravity` instead writes an always-on rule `.agents/rules/graphify.md`
(about 250 tokens, loaded every session). The kit mentions it as an alternative, does not require it, and never
creates it. Use the route line or the rule, not both.

## 10. Numbers: honest only

Pilot only (petclinic, n=1, bytes into context, answer quality not scored): `graphify affected Vet` 2.6 KB, grep
plus reading the matching files 21 KB, all of `src/**/*.java` 85 KB. Build 1.9 s, 0 LLM tokens; 28% of files were
not classified. graphify's own 71.5x figure is graphify's claim, and its baseline is reading all files, not an agent
that greps. Make no savings claims; savings are only known if measured.
