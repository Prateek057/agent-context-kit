#!/usr/bin/env python3
"""Self-tests for tests/kit_audit.py on tiny temp-dir fixtures: python3 tests/test_kit_audit.py (stdlib only)."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_audit  # noqa: E402

ok = True
PARA = ("Every convention rule pitfall and anti pattern ends with one evidence label so that a reader can see how "
        "strongly the repository supports it and whether a human decided it or the agent only counted it in code.")


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg)
    ok &= bool(cond)


def fixture(tmp, files):
    base = {
        "tests/budgets.json": json.dumps({"warn_ratio": 0.9, "budgets": [{"glob": "*/skills/*/SKILL.md", "max_lines": 20}]}),
        "tests/kit_audit_allow.json": json.dumps({"allow": []}),
        "_shared/rules.md": "# Rules\n\nShort.\n",
        "tool/plugin.json": json.dumps({"name": "tool", "version": "1.0.0"}),
        "tool/skills/tool/SKILL.md": "---\nname: tool\ndescription: x\n---\n# tool\n\n| Argument | Values | Default |\n|---|---|---|\n"
                                     "| `--level` | `low` or `high` | `low` |\n\nSee [rules](references/rules.md).\n",
        "tool/skills/tool/references/rules.md": "# Rules\n\nShort.\n",
        "tool/README.md": "# tool\n\nUse `--level high` for more.\n",
        "docs/cheatsheet.md": "# Cheat\n\n| `--level high` | more detail |\n",
    }
    base.update(files)
    root = Path(tmp)
    for rel, text in base.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return [f for f in kit_audit.Audit(root).run()]


def has(found, check_id, sev, needle=""):
    return any(f["check"] == check_id and f["severity"] == sev and needle in f["path"] + f["message"] for f in found)


def case(files):
    with tempfile.TemporaryDirectory() as tmp:
        return fixture(tmp, files)


clean = case({})
check(not [f for f in clean if f["severity"] == "error"], f"clean fixture: no errors {clean}")

dup = case({"a.md": f"# A\n\n{PARA}\n", "b.md": f"# B\n\n{PARA}\n"})
check(has(dup, "K1", "warn", "a.md"), "K1: duplicate paragraph across files detected")

allow = {"tests/kit_audit_allow.json": json.dumps({"allow": [{"check": "K1", "paths": ["*.md"], "reason": "test"}]})}
check(not has(case({"a.md": f"# A\n\n{PARA}\n", "b.md": f"# B\n\n{PARA}\n", **allow}), "K1", "warn"),
      "K1: allow-listed duplicate ignored")
noreason = {"tests/kit_audit_allow.json": json.dumps({"allow": [{"check": "K1", "paths": ["*.md"]}]})}
check(has(case(noreason), "K0", "error", "no reason"), "K0: allow entry without a reason is an error")

shared = case({"_shared/rules.md": f"# Rules\n\n{PARA}\n", "tool/skills/tool/references/rules.md": f"# Rules\n\n{PARA}\n",
               "docs/x.md": f"# X\n\n{PARA}\n",
               "tests/kit_audit_allow.json": json.dumps({"allow": [{"check": "K1", "identical_to": "_shared/*.md", "reason": "copies"}]})})
check(has(shared, "K2", "error", "docs/x.md") and not has(shared, "K2", "error", "references/rules.md"),
      "K2: restating _shared is an error, byte-identical copy is not")
check(has(case({"docs/p.md": "# P\n\n1. Accepted ADRs first.\n2. architecture.md\n5. Enforced tooling config.\n"}), "K2", "error", "precedence"),
      "K2: precedence list outside _shared detected by key phrase")

check(has(case({"docs/cheatsheet.md": "# Cheat\n\n| `--level high` | more detail (default: `high`) |\n"}), "K3", "error", "defaults to 'high'"),
      "K3: flag default mismatch detected")
check(has(case({"tool/README.md": "# tool\n\nNo flags here.\n"}), "K3", "error", "--level"), "K3: table flag missing in README detected")
check(has(case({"tool/README.md": "# tool\n\n`--level high`, `--bogus`\n"}), "K3", "error", "--bogus"), "K3: unknown flag in docs detected")

check(has(case({"tool/skills/tool/scripts/run.py": 'VERSION = "0.9.0"\n', "tool/README.md": "# tool\n\n`--level`; run.py\n"}),
          "K4", "error", "0.9.0"), "K4: script VERSION mismatch detected")
check(has(case({"tool/README.md": "# tool\n\n`--level`\n\n## New in 1.1.0\n"}), "K4", "error", "New in 1.1.0"), "K4: README 'New in' ahead of plugin.json detected")

long_skill = "---\nname: tool\ndescription: x\n---\n| `--level` | `low` | `low` |\nSee references/rules.md\n" + "line\n" * 30
check(has(case({"tool/skills/tool/SKILL.md": long_skill}), "K5", "error", "budget 20"), "K5: over-budget SKILL.md detected")
warn_skill = "---\nname: tool\ndescription: x\n---\n| `--level` | `low` | `low` |\nSee references/rules.md\n" + "line\n" * 12
check(has(case({"tool/skills/tool/SKILL.md": warn_skill}), "K5", "warn", "90%"), "K5: near-budget SKILL.md warned")

dead = case({"docs/d.md": "# D\n\nSee [gone](missing.md) and [bad anchor](../tool/README.md#nope) and [ok](../tool/README.md#tool).\n"})
check(has(dead, "K6", "error", "missing.md") and has(dead, "K6", "error", "#nope") and not has(dead, "K6", "error", "#tool)"),
      "K6: dead link and dead anchor detected, valid anchor accepted")

k7 = case({"docs/a.md": "# A\n\nKeep it to about 200 lines per file.\n", "docs/b.md": "# B\n\nKeep it to about 150 lines per file.\n"})
check(has(k7, "K7", "warn", "lines per file"), "K7: conflicting number for the same noun hinted")

check(has(case({"tool/skills/tool/references/lonely.md": "# Lonely\n"}), "K8", "warn", "lonely.md"), "K8: orphan reference warned")

print("ALL PASSED" if ok else "SOME CHECKS FAILED")
sys.exit(0 if ok else 1)
