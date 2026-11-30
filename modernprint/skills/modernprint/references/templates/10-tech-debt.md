<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | status: draft, review before relying on it -->

# Technical debt

Sources: [00-inventory.md](00-inventory.md) (code signals), Phase 2 reports (`jdeps`, `jdeprscan`, OSV-Scanner,
dependency updates) where they exist, and the files read for 01–06. Each item describes the code, not the people
who wrote it. Effort is a rough size (`S` days, `M` weeks, `L` months), always `(inferred)` until estimated by the team.

| Category | Items | High impact |
|---|---|---|
| Architecture | | |
| Code | | |
| Dependencies and platform | | |
| Tests | | |
| Build and operations | | |

## Architecture (cycles, layering, god classes)

### TD-001 <short title>

- Evidence: <package cycle from `inventory.json` `sources.package_cycles`, file and symbol, jdeps output> (observed n/m) | (inferred)
- Impact: <what it blocks or makes risky: a slice, a module split, a test>
- Effort: S | M | L (inferred)
- Linked: REQ-<AREA>-<NNN>, RISK-<NNN>, slice S<n>

## Code (hotspots, size, debt markers)

### TD-002 <short title>

- Evidence: <`sources.hotspots` entry (commits, lines), `sources.largest_files`, TODO/FIXME/HACK count in the file> (observed n/m)
- Impact: <change risk: high churn and size together mean many edits in code that is hard to test>
- Effort: S | M | L (inferred)
- Linked: <REQ / RISK / slice>

## Dependencies and platform (EOL, CVEs, versions)

### TD-003 <short title>

- Evidence: <build file and version; OSV-Scanner or dependency report from Phase 2, or `not checked yet`> (observed)
- Impact: <security exposure, upgrade blocker, end of support date if known (link the source)>
- Effort: S | M | L (inferred)
- Linked: <REQ / RISK / slice>

## Tests (gaps, flaky, coverage)

### TD-004 <short title>

- Evidence: <REQs without tests from 06-test-baseline.md, `@Ignore`/`@Disabled` count, flaky tests seen in CI, coverage if measured> (observed n/m)
- Impact: <which slices cannot pass gate 5 without characterization tests first>
- Effort: S | M | L (inferred)
- Linked: <REQ / RISK / slice>

## Build and operations

### TD-005 <short title>

- Evidence: <no wrapper, old plugins, manual deploy steps, no health endpoint, config in files> (observed)
- Impact: <build reproducibility, release risk, cloud-native readiness>
- Effort: S | M | L (inferred)
- Linked: <REQ / RISK / slice>

## Not assessed

<areas not read, with the reason; each also appears in 09-open-questions.md>
