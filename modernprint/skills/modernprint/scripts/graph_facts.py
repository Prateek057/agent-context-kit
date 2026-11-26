#!/usr/bin/env python3
"""Read-only facts from an optional graphify knowledge graph (graphify-out/graph.json) for modernization planning.

Usage: python3 graph_facts.py --root . [--graph graphify-out] [--format json|md]
Standard library only. Never runs graphify and never writes outside stdout. See references/graph-input.md.
Labels: EXTRACTED edges -> observed, INFERRED/AMBIGUOUS -> inferred, never decided. Main code only (tests skipped).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

DEP_RELATIONS = {"imports", "calls", "inherits", "implements", "references"}
JVM_SRC_RE = re.compile(r"(?:^|/)src/main/(?:java|kotlin|scala|groovy)/(.+)/[^/]+$")
TEST_RE = re.compile(r"(^|/)src/(test|it|integrationTest)[^/]*/|(^|/)tests?/")
CODE_EXT = {".java", ".kt", ".kts", ".groovy", ".scala", ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rb", ".rs",
            ".cs", ".php", ".swift", ".c", ".cc", ".cpp", ".h"}
SKIP_DIRS = {".git", "target", "build", "out", "node_modules", ".gradle", ".idea", "graphify-out", "modernization"}
HUBS_TOP, DEPS_TOP = 10, 30


def find_graph(root, graph_arg=None):
    """Directory holding graph.json: --graph <dir>, else <root>/graphify-out. None if absent or --graph none."""
    if graph_arg and graph_arg.lower() == "none":
        return None
    d = Path(graph_arg) if graph_arg else Path("graphify-out")
    if not d.is_absolute():
        d = Path(root) / d
    return d if (d / "graph.json").is_file() else None


def git(root, *args):
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def is_code(rel):
    return Path(rel).suffix in CODE_EXT and not rel.startswith("graphify-out/")


def freshness(root, gdir, data):
    """fresh / stale / unknown, by built_at_commit vs HEAD, else by file mtimes (weaker, inferred)."""
    gj = gdir / "graph.json"
    built = gj.stat().st_mtime
    out = {"built_at": datetime.fromtimestamp(built, timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
           "built_at_commit": data.get("built_at_commit"), "head": None, "method": "unknown", "status": "unknown",
           "commits_behind": None, "changed_files": [], "label": "inferred"}
    commit, head = data.get("built_at_commit"), git(root, "rev-parse", "HEAD")
    if commit and head:
        out.update(head=head[:12], method="commit", label="observed")
        dirty = [l[3:] for l in (git(root, "status", "--porcelain") or "").splitlines() if is_code(l[3:])]
        if head.startswith(commit) or commit.startswith(head):
            out.update(commits_behind=0, changed_files=dirty, status="stale" if dirty else "fresh")
            return out
        n = git(root, "rev-list", "--count", f"{commit}..HEAD")
        diff = git(root, "diff", "--name-only", commit, "HEAD")
        if n is None or diff is None:
            out["status"] = "unknown"  # commit not in this history (shallow clone, other repo)
            return out
        changed = sorted({f for f in diff.splitlines() if is_code(f)} | set(dirty))
        out.update(commits_behind=int(n), changed_files=changed, status="stale" if changed else "fresh")
        return out
    base, changed = gdir.parent, []
    manifest = gdir / "manifest.json"
    try:
        entries = json.loads(manifest.read_text()) if manifest.is_file() else None
    except (OSError, ValueError):
        entries = None
    if isinstance(entries, dict):
        out["method"] = "mtime (manifest)"
        for rel, meta in entries.items():
            p = base / rel
            if is_code(rel) and (not p.exists() or p.stat().st_mtime > float((meta or {}).get("mtime", 0)) + 1):
                changed.append(rel)
    else:
        out["method"] = "mtime (graph.json)"
        for dirpath, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
            for name in files:
                p = Path(dirpath, name)
                rel = p.relative_to(base).as_posix()
                if is_code(rel) and p.stat().st_mtime > built + 1:
                    changed.append(rel)
    out.update(changed_files=sorted(changed), status="stale" if changed else "fresh")
    return out


def coverage(gdir):
    """Corpus check lines from GRAPH_REPORT.md: what the graph cannot see, and whether an LLM was used."""
    rep = gdir / "GRAPH_REPORT.md"
    text = rep.read_text(errors="replace") if rep.is_file() else ""
    grab = lambda pat: (re.search(pat, text, re.M).group(1).strip() if re.search(pat, text, re.M) else None)
    return {"report": rep.is_file(), "unclassified": grab(r"^- Unclassified:\s*(.+)$"),
            "warning": grab(r"^- WARNING:\s*(.+)$"), "token_cost": grab(r"^- Token cost:\s*(.+)$")}


def is_test(path):
    return bool(TEST_RE.search(path or ""))


def package_of(node):
    jt = node.get("_java_type") or {}
    if jt.get("package"):
        return jt["package"]
    m = JVM_SRC_RE.search(node.get("source_file") or "")
    return m.group(1).replace("/", ".") if m else None


def common_base(pkgs):
    parts = [p.split(".") for p in pkgs]
    base = []
    for seg in zip(*parts):
        if len(set(seg)) != 1:
            break
        base.append(seg[0])
    if len(set(pkgs)) == 1 and base:
        base = base[:-1]
    return ".".join(base)


def group_of(pkg, base):
    """Top-level package: the base package plus one segment (deeper packages roll up)."""
    if base and pkg.startswith(base + "."):
        return base + "." + pkg[len(base) + 1:].split(".")[0]
    return pkg


def rel_to(p, root):
    try:
        return Path(p).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return str(p)


def loc(node):
    f, l = node.get("source_file") or "", (node.get("source_location") or "").lstrip("L")
    return f"{f}:L{l}" if f and l else f


def facts(root, gdir):
    root, gdir = Path(root), Path(gdir)
    data = json.loads((gdir / "graph.json").read_text())
    nodes = {n["id"]: n for n in data.get("nodes", [])}
    links = data.get("links", data.get("edges", []))
    conf = Counter(l.get("confidence", "EXTRACTED") for l in links)
    pkg = {i: package_of(n) for i, n in nodes.items() if not is_test(n.get("source_file")) and package_of(n)}
    tests = sum(1 for n in nodes.values() if is_test(n.get("source_file")))
    base = common_base(sorted(set(pkg.values()))) if pkg else ""
    owner = {l["target"]: l["source"] for l in links if l.get("relation") == "method"}
    deps = defaultdict(lambda: {"edges": 0, "extracted": 0, "inferred": 0, "relations": Counter(), "example": None})
    pkg_graph, inbound, inbound_files, degree = defaultdict(set), Counter(), defaultdict(set), Counter()
    for l in links:
        s, t = l.get("source"), l.get("target")
        if s not in nodes or t not in nodes:
            continue
        if l.get("source_file") and l["source_file"] == nodes[t].get("source_file") != nodes[s].get("source_file"):
            s, t = t, s  # orient by the file the relation was found in
        extracted = l.get("confidence", "EXTRACTED") == "EXTRACTED"
        for x in (s, t):
            degree[owner.get(x, x)] += 1
        if l.get("relation") not in DEP_RELATIONS or s not in pkg or t not in pkg:
            continue
        sf, tt = nodes[s].get("source_file"), owner.get(t, t)
        if sf != nodes[tt].get("source_file"):
            inbound[tt] += 1
            inbound_files[tt].add(sf)
        if extracted and pkg[s] != pkg[t]:
            pkg_graph[pkg[s]].add(pkg[t])
        gs, gt = group_of(pkg[s], base), group_of(pkg[t], base)
        if gs == gt:
            continue
        d = deps[(gs, gt)]
        d["edges"] += 1
        d["extracted" if extracted else "inferred"] += 1
        d["relations"][l["relation"]] += 1
        if extracted and not d["example"]:
            d["example"] = f"{l.get('source_file', '')}:{l.get('source_location', '')}".rstrip(":")
    dep_rows = [{"from": a, "to": b, "edges": d["edges"], "extracted": d["extracted"], "inferred": d["inferred"],
                 "relations": dict(d["relations"]), "label": "observed" if d["extracted"] else "inferred",
                 "example": d["example"]} for (a, b), d in deps.items()]
    dep_rows.sort(key=lambda r: (-r["edges"], r["from"], r["to"]))
    try:
        from inventory import package_cycles
    except ImportError:  # run outside the scripts folder
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from inventory import package_cycles
    cycles = package_cycles({k: set(v) for k, v in pkg_graph.items()})
    types = [i for i in pkg if nodes[i].get("_callable_class") or nodes[i].get("_java_type")]
    hubs = sorted(types, key=lambda i: (-len(inbound_files[i]), -inbound[i], -degree[i], nodes[i].get("label", i)))
    return {
        "source": rel_to(gdir / "graph.json", root), "graphify_version": (data.get("graph") or {}).get("graphify_version"),
        "nodes": len(nodes), "edges": len(links), "confidence": dict(conf), "freshness": freshness(root, gdir, data),
        "coverage": coverage(gdir), "base_package": base, "main_nodes": len(pkg), "test_nodes_excluded": tests,
        "package_deps": dep_rows[:DEPS_TOP], "package_dep_count": len(dep_rows),
        "package_cycles": cycles, "cycle_edges": "EXTRACTED only",
        "hubs": [{"name": nodes[i].get("label", i), "at": loc(nodes[i]), "inbound_files": len(inbound_files[i]),
                  "inbound_edges": inbound[i], "degree": degree[i]} for i in hubs[:HUBS_TOP]],
        "communities": len({n.get("community") for n in nodes.values() if n.get("community") is not None}),
    }


def to_md(g):
    f, c = g["freshness"], g["coverage"]
    when = f"commit {f['built_at_commit'][:12]}" if f.get("built_at_commit") else f"file date {f['built_at']}"
    state = f["status"] + (f", {f['commits_behind']} commits behind" if f.get("commits_behind") else "") + \
        (f", {len(f['changed_files'])} code files changed" if f["changed_files"] else "")
    lines = ["## Graph facts (graphify, optional)", "",
             f"Source: `{g['source']}` (graphify {g['graphify_version'] or '?'}), built at {when}. Freshness: "
             f"**{state}** ({f['label']}, by {f['method']}). Graph facts say what is, never what should be.", "",
             f"- Nodes / edges: {g['nodes']} / {g['edges']}; confidence {g['confidence']}. EXTRACTED = observed, "
             f"INFERRED/AMBIGUOUS = inferred.",
             f"- Coverage gap: {c['unclassified'] or 'not stated (no GRAPH_REPORT.md corpus check)'}",
             f"- LLM use: {c['token_cost'] or 'unknown'}",
             f"- Main-code nodes: {g['main_nodes']}; test nodes excluded: {g['test_nodes_excluded']}; base package "
             f"`{g['base_package'] or '-'}`.", ""]
    if f["status"] == "stale":
        lines += ["Stale graph: use for orientation only and re-check facts in code; `graphify update .` refreshes it.", ""]
    lines += ["Dependencies between top-level packages (edges counted from imports, calls, inheritance, references):",
              "", "| From | To | Edges | Label | Example |", "|---|---|---|---|---|"]
    lines += [f"| {r['from']} | {r['to']} | {r['edges']} ({r['extracted']} extracted, {r['inferred']} inferred) | "
              f"({r['label']}) | `{r['example'] or '-'}` |" for r in g["package_deps"]] or ["| none | | | | |"]
    cyc = g["package_cycles"]
    lines += ["", f"Package cycles from EXTRACTED edges: {len(cyc)}" + ("" if cyc else " (none)")]
    lines += [f"- {', '.join(x)} (observed)" for x in cyc[:5]]
    lines += ["", "Hubs (inbound use from other files; coupling, not importance):", "",
              "| Type | Location | Inbound files / edges | Degree |", "|---|---|---|---|"]
    lines += [f"| {h['name']} | `{h['at']}` | {h['inbound_files']} / {h['inbound_edges']} | {h['degree']} |"
              for h in g["hubs"]] or ["| none | | | |"]
    lines += ["", f"Communities: {g['communities']} (inferred hints only; not slices)."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--graph", help="directory with graph.json (default: <root>/graphify-out; 'none' to skip)")
    ap.add_argument("--format", choices=("json", "md"), default="json")
    a = ap.parse_args(argv)
    gdir = find_graph(a.root, a.graph)
    if not gdir:
        sys.stderr.write("no graph.json found; graph input is optional, nothing to report\n")
        return 0
    g = facts(Path(a.root).resolve(), gdir)
    sys.stdout.write(json.dumps(g, indent=2) + "\n" if a.format == "json" else to_md(g))
    return 0


if __name__ == "__main__":
    sys.exit(main())
