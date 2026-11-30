# Phase 4: Pattern extraction

## Purpose
Turn a few representative files per subtype into conventions with evidence counts.

## Procedure (per subtype, top subtypes by file count per the sample level; note any subtypes you skipped)

How many subtypes and how many files per subtype are read fully depends on `--sample` (default `standard`, the
behaviour of earlier versions); the levels and the stop-early rule are in [sampling.md](sampling.md).

1. Pick the samples (as many as the level allows): prefer files with real logic (validation + business logic +
   logging for handlers, several methods for repositories), and recent ones (git date) over old ones.
2. Read enough of each sample to see the imports, the constructor and one complete method (usually < 150 lines).
3. Write down candidate conventions (table below).
4. **Count** each candidate across the whole subtype with search instead of more reading, e.g.
   `grep -l "return Result" handlers/ | wc -l` vs the subtype's file count. Record `n/m`. Counts cover all files
   at every sample level.
5. Keep candidates seen in most files. One-off variants are noted as variants or dropped.
6. Pick one canonical file: the clearest complete example.
7. **Optional graph** (only if a graphify output exists, see [graph-input.md](graph-input.md)): among the
   canonical candidates, prefer the one more other files use (inbound files from the graph). A hub shows coupling,
   not quality, so the clearest example still wins a tie. For one pattern per subtype, take the call chain from
   `graphify path "<entry>" "<repository>"` or `graphify explain "<class>"` instead of reading more files, and cite
   `source_file:Lnn`. Label EXTRACTED as observed, INFERRED as inferred, and add the graph provenance suffix.
   Counts (`n/m`) still come from search over the files, not from the graph.

## What to look for

| Dimension | Look for |
|---|---|
| File naming | casing, suffixes, folder grouping |
| Structure | constructor / DI style, base classes, interfaces |
| Signatures | async style, return types (`Result<T>`, `Task<T>`, errors as values?), parameter order |
| Errors | exception types vs result/error values, error-code registry, where errors are mapped |
| Validation | where it happens, which library, guard clauses |
| Logging | helper or library used, structured fields, levels |
| Wiring | where new units are registered (DI module, route table, handler registry) |
| Naming | variables, methods, constants, enums |

## Values belong to contracts

If you meet concrete values (limits, timeouts, retry counts, error codes, money rules), do not copy them. If the repo
has a contract or spec, link it. Otherwise link the code file that defines them. Differences between code and a
spec or contract go to the open questions list.

## Output per subtype (passed to phase 5)

- location (path pattern) and naming
- minimal skeleton (constructor + one method signature)
- canonical file path
- 3–5 conventions, each with `(observed n/m)` or `(inferred)`
- wiring step, if any
- open questions (contradictions, unclear intent)

In `with-decisions` mode, keep minority variants with their counts too. Phase 4b (`decisions.md`) needs them to list
legacy variants and to decide whether the majority conflicts with a decision.
