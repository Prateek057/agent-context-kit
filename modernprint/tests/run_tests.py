#!/usr/bin/env python3
"""modernprint tests: python3 modernprint/tests/run_tests.py (standard library only)."""
import json
import shutil
import subprocess
import sys
import tempfile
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

# 0.2.0 code signals: package cycles, debt signals, largest files, hotspots
cyc = inventory.build(FIX / "cycle-maven")["sources"]
check(cyc["package_count"] == 5 and cyc["package_cycles"] == [["com.acme.billing", "com.acme.customer", "com.acme.invoice"]],
      f"cycle: one package cycle of 3, report/notify outside it {cyc['package_cycles']}")
check(inventory.package_cycles({"a": {"b"}, "b": {"a"}, "c": {"c"}, "d": {"e"}, "e": {"f"}, "f": {"d"}}) == [["d", "e", "f"], ["a", "b"]],
      "tarjan: cycles of size > 1, largest first, self-loops ignored")
d = cyc["debt_signals"]
want = {"todo": 1, "fixme": 1, "hack": 1, "deprecated": 1, "suppress_warnings": 1, "system_out": 1, "print_stack_trace": 1,
        "field_injection": 3, "field_injection_files": 2, "constructor_injection_files": 2}
check(d == want, f"cycle: debt signals {d}")
check(cyc["largest_files"][0] == {"file": "src/main/java/com/acme/billing/BillingService.java", "lines": 26}
      and len(cyc["largest_files"]) == 6, "cycle: largest main files by lines")
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp) / "repo"
    shutil.copytree(FIX / "cycle-maven", work)
    nogit_src = inventory.build(work)["sources"]
    nogit = nogit_src["hotspots"]
    git = lambda *a: subprocess.run(["git", "-C", str(work), "-c", "user.email=t@t", "-c", "user.name=t", *a],
                                    capture_output=True, text=True)
    git("init", "-q"); git("add", "-A"); git("commit", "-qm", "init")
    hot_file = work / "src/main/java/com/acme/invoice/Invoice.java"
    for i in range(3):
        hot_file.write_text(hot_file.read_text() + f"// change {i}\n")
        git("commit", "-qam", f"change {i}")
    (work / "pom.xml").write_text((work / "pom.xml").read_text() + "\n")
    git("commit", "-qam", "build only")
    with_git = inventory.build(work)["sources"]
    hot = with_git["hotspots"]
    check(nogit == [] and nogit_src["git_history"] is None, "hotspots: empty list outside a git repo")
    check(with_git["git_history"] == {"commits_12m": 5, "shallow": False}, f"git history summary {with_git['git_history']}")
    check(hot and hot[0] == {"file": "src/main/java/com/acme/invoice/Invoice.java", "commits": 4, "lines": 11}
          and len(hot) == 6 and all(h["file"].startswith("src/main/") for h in hot),
          f"hotspots: commits per main source file, joined with lines {hot[:2]}")
cmd = subprocess.run([sys.executable, str(SCRIPTS / "inventory.py"), "--root", str(FIX / "cycle-maven"), "--format", "md"],
                     capture_output=True, text=True)
check("## Code signals" in cmd.stdout and "com.acme.billing, com.acme.customer, com.acme.invoice" in cmd.stdout,
      "inventory --format md: code signals section with cycles")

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
                      "speckit-bridge.md", "generated-output.md", "arguments.md", "phase0-doctor.md",
                      "phase1-procedure.md") if f"references/{p}" in skill]
check(len(linked) == 10 and all((refs / p).exists() for p in linked), "SKILL.md links every reference and they exist")
tmpl = {p.name for p in (refs / "templates").rglob("*") if p.is_file()}
need = {"README.md", "01-capabilities.md", "02-requirements.md", "03-architecture-current.md", "04-architecture-target.md",
        "05-contracts-capture.md", "06-test-baseline.md", "07-risks.md", "08-migration-plan.md", "09-open-questions.md",
        "rules.yaml", "ADR-000-template.md", "10-tech-debt.md", "11-priorities.md", "12-learnings.md", "review-session.md"}
check(need <= tmpl, f"templates present (missing: {sorted(need - tmpl) or 'none'})")
check(len(skill.splitlines()) <= 250, f"SKILL.md length {len(skill.splitlines())} <= 250")  # budget: tests/budgets.json (K5)
procedure = (refs / "phase1-procedure.md").read_text()
check("references/templates/" in skill and "[templates/](templates/)" in procedure, "SKILL.md and phase1-procedure link the templates")
for name in ("10-tech-debt.md", "11-priorities.md", "12-learnings.md", "review-session.md"):
    t = (refs / "templates" / name).read_text() if (refs / "templates" / name).exists() else ""
    check(t.startswith("<!-- generated-by: modernprint <version>") and name in procedure,
          f"template {name}: provenance line, listed in the phase1-procedure output set")
debt = (refs / "templates/10-tech-debt.md").read_text() if (refs / "templates/10-tech-debt.md").exists() else ""
check(all(k in debt for k in ("TD-001", "Architecture", "Code", "Dependencies", "Tests", "Build", "Effort")), "10-tech-debt: categories and item fields")
prio = (refs / "templates/11-priorities.md").read_text() if (refs / "templates/11-priorities.md").exists() else ""
check("heuristic" in prio and "Pilot candidates" in prio, "11-priorities: heuristic formula and pilot candidates")
learn = (refs / "templates/12-learnings.md").read_text() if (refs / "templates/12-learnings.md").exists() else ""
check("self-reported" in learn and "no client code" in learn, "12-learnings: self-reported, shareable")
phase1 = (refs / "phase1-discovery.md").read_text()
check(all(k in phase1 for k in ("## Technical debt", "## Priorities", "## Large repositories", "--module")), "phase1-discovery: debt, priorities, large repos")

# 0.3.0: big-picture architecture by default, opt-in overview and ArchUnit drafts
cur = (refs / "templates/03-architecture-current.md").read_text()
tgt = (refs / "templates/04-architecture-target.md").read_text()
check(all(k in cur for k in ("## System context", "## Containers", "```mermaid", "arch-detail: overview")),
      "03 template: context + container diagrams, overview section gated")
check(cur.index("## Containers") < cur.index("arch-detail: overview)"), "03 template: big picture comes before overview")
check(all(k in tgt for k in ("## Containers: target", "```mermaid", "## Boundaries to keep", "AR-01", "--arch-rules")),
      "04 template: target diagram and boundary rules")
for t, n in ((cur, "03"), (tgt, "04")):
    top = t.split("<!-- Section below: only with --arch-detail overview")[0]
    check(not any(k in top for k in ("classDiagram", "sequenceDiagram")), f"{n} template: big-picture part has no class or flow detail")
arch = refs / "templates/architecture/ArchitectureRulesTest.java"
au = arch.read_text() if arch.exists() else ""
check(au.startswith("// generated-by: modernprint <version>") and all(k in au for k in ("freeze(", "@ArchIgnore", "@AnalyzeClasses", "AR-0")),
      "ArchUnit template: provenance, frozen current rules, ignored target rule")
arguments = (refs / "arguments.md").read_text()
check(all(k in skill for k in ("--arch-detail", "--arch-rules")) and all(k in arguments for k in ("`--arch-detail`", "`big-picture`", "`--arch-rules`")),
      "SKILL.md names the arch flags; arguments.md documents them with the big-picture default")
check(all(k in phase1 for k in ("--arch-detail overview", "--arch-rules", "freeze(")), "phase1-discovery: arch levels and rules")
check("--arch-rules" in (refs / "phase2-recipes.md").read_text(), "phase2-recipes: slice 0 applies ArchUnit draft")
props = refs / "templates/architecture/archunit.properties"
check(props.exists() and "freeze.store.default.allowStoreCreation=true" in props.read_text()
      and "archunit.properties" in (refs / "phase2-recipes.md").read_text(),
      "archunit.properties template: freeze store creation enabled, copied in slice 0")
check(f'VERSION = "{json.loads((HERE.parent / "plugin.json").read_text())["version"]}"'
      in (HERE.parent / "skills/modernprint/scripts/inventory.py").read_text(), "inventory.py VERSION matches plugin.json")

# 0.4.0: optional graphify graph input; identical output without a graph
import graph_facts  # noqa: E402
GFIX = FIX / "graph-maven"
gf = graph_facts.facts(GFIX, GFIX / "graphify-out")
deps = {(d["from"], d["to"]): d for d in gf["package_deps"]}
ob = deps.get(("com.acme.orders", "com.acme.billing"), {})
check(ob.get("edges") == 2 and ob.get("extracted") == 1 and ob.get("inferred") == 1 and ob.get("label") == "observed",
      f"graph: orders -> billing 2 edges (1 extracted, 1 inferred) {ob}")
check(deps.get(("com.acme.billing", "com.acme.customer"), {}).get("edges") == 2
      and deps.get(("com.acme.customer", "com.acme.billing"), {}).get("edges") == 1, "graph: billing <-> customer deps (internal rolls up)")
check(gf["package_cycles"] == [["com.acme.billing", "com.acme.customer"]], f"graph: cycle from extracted edges {gf['package_cycles']}")
check(gf["test_nodes_excluded"] == 1 and "OrderServiceTest" not in json.dumps(gf["hubs"]), "graph: test nodes excluded")
check([h["name"] for h in gf["hubs"][:2]] == ["Customer", "Invoice"] and gf["hubs"][0]["inbound_files"] == 2,
      f"graph: hubs ranked by inbound files {[h['name'] for h in gf['hubs'][:3]]}")
check(gf["coverage"]["unclassified"] and gf["coverage"]["token_cost"].startswith("0 input"), "graph: corpus check coverage + token cost")
check(gf["freshness"]["method"].startswith("mtime") and gf["freshness"]["label"] == "inferred",
      "graph: no built_at_commit -> mtime freshness, inferred")
with_graph = inventory.build(GFIX)
check("graph" in with_graph and with_graph["graph"]["package_cycles"] == gf["package_cycles"], "inventory: graph block when graphify-out exists")
check("graph" not in inventory.build(GFIX, graph="none"), "inventory: --graph none skips the graph")
check("graph" not in inventory.build(FIX / "cycle-maven"), "inventory: no graph block without graphify-out (unchanged output)")
check("## Graph facts (graphify, optional)" in inventory.to_md(with_graph)
      and "## Graph facts" not in inventory.to_md(inventory.build(FIX / "cycle-maven")), "inventory md: graph section only with a graph")
check("graphify-out" not in json.dumps(inventory.build(FIX)["sources"]), "inventory: graphify-out not scanned as source")
if shutil.which("git"):
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "r"
        shutil.copytree(GFIX, repo)
        run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout.strip()
        run("init", "-q")
        run("-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
        run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init")
        gj = repo / "graphify-out/graph.json"
        data = json.loads(gj.read_text())
        data["built_at_commit"] = run("rev-parse", "HEAD")
        gj.write_text(json.dumps(data))
        run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam", "stamp graph")
        f1 = graph_facts.facts(repo, repo / "graphify-out")["freshness"]
        check(f1["method"] == "commit" and f1["status"] == "fresh" and f1["commits_behind"] == 1,
              f"graph freshness: graph-only commit after build -> fresh {f1['status']}, {f1['commits_behind']}")
        svc = repo / "src/main/java/com/acme/orders/OrderService.java"
        svc.write_text(svc.read_text() + "// changed\n")
        run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam", "code change")
        f2 = graph_facts.facts(repo, repo / "graphify-out")["freshness"]
        check(f2["status"] == "stale" and f2["commits_behind"] == 2 and f2["changed_files"] == [str(svc.relative_to(repo))],
              f"graph freshness: code commit after build -> stale {f2['status']}, {f2['changed_files']}")
skill_text = (HERE.parent / "skills/modernprint/SKILL.md").read_text()
check("--graph" in skill_text and "`--graph`" in arguments and "references/graph-input.md" in skill_text and (refs / "graph-input.md").exists(),
      "SKILL.md: --graph documented, graph-input reference present")
check("## Graph facts (optional" in phase1 and "communities" in phase1.lower(), "phase1-discovery: graph facts section")

print("ALL PASSED" if ok else "SOME CHECKS FAILED")
sys.exit(0 if ok else 1)
