#!/usr/bin/env python3
"""codeprint self-test: python3 codeprint/tests/run_tests.py (standard library only).

Static checks on the skill text and templates. The fixtures document intended behaviour (see their READMEs) and
are inputs for a later measurement; these tests only check that they exist and have the documented shape.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent
ROOT = TOOL.parent
SKILL = TOOL / "skills" / "codeprint"
REFS = SKILL / "references"
FIX = HERE / "fixtures"
ok = True


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg)
    ok &= bool(cond)


def read(p):
    return p.read_text(encoding="utf-8")


# 1. shared labels present, all copies identical
shared = read(ROOT / "_shared" / "generated-output.md")
for label in ("(decided: ", "(proposed: ", "(legacy: ", "(observed n/m)", "(inferred)"):
    check(label in shared, f"_shared/generated-output.md has label {label.strip()}")
check(re.search(r"proposed.{0,40}never.{0,20}decided", shared, re.S | re.I), "shared doc: proposed is never decided")
copies = sorted(ROOT.glob("*/skills/*/references/generated-output.md"))
check(len(copies) >= 5 and all(read(c) == shared for c in copies), f"generated-output.md copies identical ({len(copies)})")

# 2. decisions.md: sections and precedence order
dec = read(REFS / "decisions.md")
for heading in ("## Modes", "## Sources and precedence", "## Sparse-repo check", "## Phase 4b",
                "## Undecided list", "## Rules"):
    check(heading in dec, f"decisions.md has section '{heading}'")
order = ["Accepted ADRs", "`architecture.md`", "Specs and contracts", "Tech-debt items", "Enforced tooling config"]
sources = dec.split("## Sources and precedence", 1)[-1].split("\n## ", 1)[0]
check("generated-output.md#4-evidence-labels" in sources and "Accepted ADRs" not in dec,
      "decisions.md: precedence order linked to the shared doc, not restated")
shared_pos = [shared.find(s) for s in order]
check(all(p >= 0 for p in shared_pos) and shared_pos == sorted(shared_pos), "shared doc: same precedence order")
check(re.search(r"`proposed` is never decided", dec), "decisions.md: proposed ADRs never treated as decided")
check("(proposed: ADR-" in dec, "decisions.md: proposed label shown as proposed target")
for concern in ("errors", "logging", "DI", "validation", "persistence", "naming", "package layout"):
    check(re.search(rf"(?m)^- {re.escape(concern)}\b", dec), f"decisions.md: undecided concern '{concern}'")
check("never writes ADRs" in dec, "decisions.md: codeprint never writes ADRs")
check("No quality judgment without a source" in dec, "decisions.md: no quality judgment without a source")
check("fewer than about 3 files" in dec and "from-decisions" in dec and "contextprint" in dec,
      "decisions.md: sparse-repo check suggests from-decisions or contextprint")
for case in ("Matches a decision", "No decision covers it", "Conflicts with a decision", "nothing observed yet"):
    check(case in dec, f"decisions.md: phase 4b case '{case}'")
check("majority does not win" in dec, "decisions.md: majority does not win over a decision")

# 3. SKILL.md
skill = read(SKILL / "SKILL.md")
# The SKILL.md line limit (85) lives in tests/budgets.json and is checked by tests/kit_audit.py (K5).
check("references/decisions.md" in skill, "SKILL.md links references/decisions.md")
check(re.search(r"(?m)^\| 4b \|", skill), "SKILL.md has a phase 4b row")
check("--mode" in skill and all(m in skill for m in ("observe", "from-decisions", "with-decisions")),
      "SKILL.md arguments table lists the three modes")
check("fewer than about 3 files" in skill, "SKILL.md has the sparse-repo check")
check("Majority wins over a decision" in skill and "Inventing conventions in a greenfield repo" in skill,
      "SKILL.md common mistakes: majority vs decision, inventing conventions")

# 4. templates
fmt = read(REFS / "output-format.md")
check("## Legacy, don't extend" in fmt, "output-format.md has 'Legacy, don't extend'")
check("| Existing code does | New code does instead | Why |" in fmt, "output-format.md legacy table header")
check("## Undecided (agent: ask, don't choose)" in fmt, "output-format.md has 'Undecided' section")
check(re.search(r"## Avoid\n<only when no decision documents exist", fmt), "output-format.md: Avoid only without decisions")
use = read(REFS / "use-patterns-template.md")
check("| Task | View | Why |" in use and "**to-be**" in use and "**as-is**" in use and "**ask**" in use,
      "use-patterns-template.md has the view-per-task table")
check("View: as-is / to-be, and why." in use, "use-patterns-template.md checkpoint 1 has the view line")

# 5. versions and provenance strings agree
versions = set()
for f in [TOOL / "plugin.json", TOOL / "gemini-extension.json", *sorted((TOOL / ".claude-plugin").glob("*.json"))]:
    data = json.loads(read(f))
    versions |= {v for v in [data.get("version")] + [p.get("version") for p in data.get("plugins", [])] if v}
check(len(versions) == 1, f"manifest versions agree ({', '.join(sorted(versions))})")
version = next(iter(versions)) if len(versions) == 1 else "?"
wf = read(TOOL / "workflows" / "codeprint.js")
for name, text in (("output-format.md", fmt), ("use-patterns-template.md", use), ("codeprint.js", wf)):
    found = set(re.findall(r"generated-by: codeprint (\d+\.\d+\.\d+)", text))
    check(found == {version}, f"{name}: provenance string uses codeprint {version}")
check(f"version: '{version}'" in wf, f"codeprint.js meta version is {version}")

# 6. workflow: mode passed through, phase 4b step
check("phase 4b" in wf.lower() and "decisions:check" in wf, "workflow has a phase 4b step")
check(all(m in wf for m in ("'observe'", "'from-decisions'", "'with-decisions'")) and "args.mode" in wf,
      "workflow passes the mode through")
check(re.search(r"proposed.{0,40}NEVER decided", wf), "workflow: proposed ADRs never decided")

# 7. fixtures have the documented shape
g = FIX / "greenfield-adr"
adrs = sorted((g / "docs" / "adr").glob("ADR-*.md"))
status = [re.search(r"(?m)^Status: (\w+)", read(a)).group(1) for a in adrs]
check(sorted(status) == ["accepted", "accepted", "proposed"], f"greenfield-adr: 2 accepted + 1 proposed ADR ({status})")
check(len(list((g / "src").rglob("*.java"))) == 1, "greenfield-adr: one source file")
lc = FIX / "legacy-conflict"
java = list((lc / "src").rglob("*.java"))
field = [j for j in java if re.search(r"@Autowired\s+private", read(j))]
check(len(java) >= 4 and len(field) > len(java) / 2, f"legacy-conflict: field injection is the majority ({len(field)}/{len(java)})")
adr3 = lc / "modernization" / "adr" / "ADR-003-constructor-injection.md"
check(adr3.exists() and "Status: accepted" in read(adr3) and "constructor" in read(adr3), "legacy-conflict: accepted ADR-003 requires constructor injection")
td = lc / "modernization" / "10-tech-debt.md"
check(td.exists() and "TD-" in read(td), "legacy-conflict: 10-tech-debt.md has an item")
for fx in (g, lc):
    check((fx / "README.md").exists(), f"{fx.name}: README documents the expected behaviour")

print("\nALL PASSED" if ok else "\nSOME TESTS FAILED")
sys.exit(0 if ok else 1)
