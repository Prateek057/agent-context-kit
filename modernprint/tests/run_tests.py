#!/usr/bin/env python3
"""modernprint tests: python3 modernprint/tests/run_tests.py (standard library only)."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "skills/modernprint/scripts"
FIX = HERE / "fixtures"
sys.path.insert(0, str(SCRIPTS))
import inventory  # noqa: E402

ok = True


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg)
    ok &= bool(cond)


legacy = inventory.build(FIX / "legacy-maven")
b, s, g = legacy["build"], legacy["sources"], legacy["goals"]
check(b["tool"] == "maven" and b["wrapper"]["mvnw"], "legacy: maven with wrapper")
check(b["java"]["major"] == 8 and b["spring_boot"] == "2.7.18", f"legacy: java 8, boot 2.7.18 ({b['java']}, {b['spring_boot']})")
check({"log4j-1.x", "springfox", "flyway", "spring-web"} <= set(b["deps"]), f"legacy: notable deps {b['deps']}")
check("crypto" not in json.dumps(s["javax_imports"]) and s["javax_imports"].get("persistence") == 2, f"legacy: JDK javax excluded {s['javax_imports']}")
check(s["route_count"] == 3 and {r["verb"] for r in s["routes"]} == {"ANY", "POST", "GET"}, "legacy: routes found")
check([e["name"] for e in s["entities"]] == ["Order"], "legacy: entity found")
check(s["test_signals"].get("junit4") == 1, "legacy: junit4 detected")
check(legacy["config"]["flyway"] and legacy["config"]["web_xml"], "legacy: flyway + web.xml detected")
check({k for k, v in g.items() if v["applies"] == "yes"} == {"jdk", "boot3", "deps", "framework-swap"}, "legacy: goals yes = jdk, boot3, deps, framework-swap")
check(g["kotlin-convert"]["applies"] == "consider" and g["decompose"]["applies"] == "no", "legacy: opt-in goals not auto-selected")

modern = inventory.build(FIX / "modern-gradle")
b, s, g = modern["build"], modern["sources"], modern["goals"]
check(b["tool"] == "gradle" and b["java"]["major"] == 21, f"modern: gradle, java 21 ({b['java']})")
check(b["spring_boot"] == "3.3.4" and b["kotlin"] == "1.9.25", "modern: boot 3.3.4, kotlin 1.9.25")
check(s["main"] == {"kt": 1}, f"modern: build scripts not counted as sources {s['main']}")
check({k for k, v in g.items() if v["applies"] == "yes"} == {"deps", "kotlin-upgrade"}, "modern: goals yes = deps, kotlin-upgrade")

empty = inventory.build(FIX)  # parent dir: still runs, no crash
check(isinstance(empty["goals"], dict), "fixtures root: runs without error")

md = subprocess.run([sys.executable, str(SCRIPTS / "inventory.py"), "--root", str(FIX / "legacy-maven"), "--format", "md"],
                    capture_output=True, text=True)
check(md.returncode == 0 and md.stdout.startswith("<!-- generated-by: modernprint-inventory") and "| boot3 | yes |" in md.stdout,
      "inventory --format md: provenance line and goals table")

dr = subprocess.run([sys.executable, str(SCRIPTS / "doctor.py"), "--root", str(FIX / "legacy-maven"), "--format", "json"],
                    capture_output=True, text=True)
try:
    d = json.loads(dr.stdout)
except ValueError:
    d = {}
tools = {r["tool"]: r for r in d.get("tools", [])}
check(dr.returncode == 0 and {"git", "build", "jdk-current", "jdk-target", "openrewrite", "osv-scanner"} <= set(tools),
      "doctor: tools for legacy goals listed")
check(tools.get("build", {}).get("present") is True, "doctor: wrapper counts as build tool")
check("kotlinc" not in tools, "doctor: kotlin tools not listed when no kotlin goal")
check(all(not r["install"] for r in tools.values() if r["tier"] == "optional-manual"), "doctor: no install command for manual tools")

skill = (HERE.parent / "skills/modernprint/SKILL.md").read_text()
refs = HERE.parent / "skills/modernprint/references"
linked = [p for p in ("goals.md", "toolchain.md", "phase1-discovery.md", "phase2-recipes.md", "phase3-migration.md",
                      "speckit-bridge.md", "generated-output.md") if f"references/{p}" in skill]
check(len(linked) == 7 and all((refs / p).exists() for p in linked), "SKILL.md links every reference and they exist")
tmpl = {p.name for p in (refs / "templates").rglob("*") if p.is_file()}
need = {"README.md", "01-capabilities.md", "02-requirements.md", "03-architecture-current.md", "04-architecture-target.md",
        "05-contracts-capture.md", "06-test-baseline.md", "07-risks.md", "08-migration-plan.md", "09-open-questions.md",
        "rules.yaml", "ADR-000-template.md"}
check(need <= tmpl, f"templates present (missing: {sorted(need - tmpl) or 'none'})")
check(len(skill.splitlines()) <= 250, f"SKILL.md length {len(skill.splitlines())} <= 250")

print("ALL PASSED" if ok else "SOME CHECKS FAILED")
sys.exit(0 if ok else 1)
