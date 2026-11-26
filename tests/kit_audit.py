#!/usr/bin/env python3
"""Kit self-audit: python3 tests/kit_audit.py [--staged] [--format text|json] [--root DIR]

Checks the kit's own skills, references, READMEs and manifests (standard library, no LLM, about 2 s). It only
reports; it never edits. Exit code 1 on any error; warnings never fail. Checks that tests/run_tests.py already
does (shared copies identical, frontmatter, host lock-in, manifest versions agree) are not repeated here.

  K1 near-duplicate paragraphs across *.md (word 5-gram Jaccard)                   warn
  K2 single-source definitions (evidence labels, precedence, route line,
     provenance format) restated outside _shared, by key phrase or K1 overlap     error
  K3 flags and defaults agree between skills and docs                              error
  K4 versions agree with plugin.json (script VERSION, workflow meta,
     generated-by strings, README "New in x.y.z")                                  error
  K5 size budgets from tests/budgets.json (warn at warn_ratio)                     error
  K6 dead relative links and anchors in *.md                                       error
  K7 contradiction hints: same number+noun or must/never on the same subject      warn
  K8 orphan references and scripts                                                 warn

K3 rule. Source of truth is the Arguments table of a skill: rows starting with `--flag` in SKILL.md or in
references/arguments.md (columns: flag | values | default). Every table flag must appear in the tool README.
Every --flag in a tool README, README.md, GETTING_STARTED.md or docs/cheatsheet.md must be a table flag, a
script flag (argparse in skills/*/scripts/*.py or tests/*.py), an install.sh flag, or allow-listed. The
cheatsheet is a curated subset ("flags you will actually use"), so it is checked for unknown flags and defaults,
not for completeness. A default stated next to a flag ("default: x", "default `--flag x`") must match the table.

Intentional exceptions live in tests/kit_audit_allow.json; every entry needs a "reason". Unused entries warn.
--staged limits K1/K7 to pairs that involve a staged file (paired against everything); files are read from the
working tree.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = (".git/", "/fixtures/", "graphify-out/", ".idea/", "node_modules/", "__pycache__/")
K1_JACCARD, K1_SHARED_JACCARD, K1_MIN_WORDS = 0.6, 0.5, 25
K7_STOP = {"and", "or", "but", "what", "which", "that", "it", "this", "you", "we", "they", "so", "if", "when", "then"}
FLAG = re.compile(r"(?<![\w-])--[a-z][a-z0-9-]*")
K2_DEFS = {
    "evidence label table": re.compile(r"(?m)^\|\s*`\(observed n/m\)`\s*\|"),
    "decision precedence list": re.compile(r"(?ms)^\s*1\.\s+Accepted ADRs\b.{0,1500}?Enforced tooling"),
    "route-line format": re.compile(r"`- [^`\n]*: follow the [^`\n]* skill \([^`\n]*SKILL\.md\)`"),
    "provenance format": re.compile(r"generated-by: <tool> <version>"),
}


@lru_cache(maxsize=None)
def glob_re(pat):
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pat.startswith("**", i):
            out, i = out + ".*", i + 2
        else:
            out, i = out + {"*": "[^/]*", "?": "[^/]"}.get(pat[i], re.escape(pat[i])), i + 1
    return re.compile(out + r"\Z")


def gmatch(rel, pats):
    return any(glob_re(p).match(rel) for p in pats)


def slug(heading, seen):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading.strip().lower())
    s = re.sub(r"[^\w\- ]", "", s).replace(" ", "-")
    n = seen[s]
    seen[s] += 1
    return s if n == 0 else f"{s}-{n}"


def strip_code(text):
    text = re.sub(r"(?ms)^\s*```.*?^\s*```[^\n]*$", "", text)
    return re.sub(r"`[^`\n]*`", "", text)


class Audit:
    def __init__(self, root=ROOT, budgets=None, allow=None, staged=None):
        self.root = Path(root).resolve()
        self.staged = staged
        self.findings = []
        bp = Path(budgets) if budgets else self.root / "tests/budgets.json"
        ap = Path(allow) if allow else self.root / "tests/kit_audit_allow.json"
        self.budgets = json.loads(bp.read_text()) if bp.exists() else {}
        self.allow = json.loads(ap.read_text()).get("allow", []) if ap.exists() else []
        self.used = set()
        for i, a in enumerate(self.allow):
            if not str(a.get("reason", "")).strip():
                self.add("K0", "error", self.rel(ap), f"allow entry {i} ({a.get('check')}) has no reason")
        self.files = sorted(p for p in self.root.rglob("*") if p.is_file() and not self.skipped(self.rel(p)))
        self.md = {self.rel(p): p.read_text(errors="ignore") for p in self.files if p.suffix == ".md"}
        self.tools = sorted({p.relative_to(self.root).parts[0] for p in self.root.glob("*/skills/*/SKILL.md")})
        self.copies = set()
        for i, a in enumerate(self.allow):
            if a.get("identical_to"):
                originals = {t for r, t in self.md.items() if gmatch(r, [a["identical_to"]])}
                hits = {r for r, t in self.md.items() if t in originals and not gmatch(r, [a["identical_to"]])}
                self.copies |= hits
                if hits:
                    self.used.add(i)

    def rel(self, p):
        return Path(p).resolve().relative_to(self.root).as_posix()

    def skipped(self, rel):
        return any(s in "/" + rel + ("/" if not rel.endswith("/") else "") for s in SKIP)

    def add(self, check, sev, path, msg):
        self.findings.append({"check": check, "severity": sev, "path": path, "message": msg})

    def allowed(self, check, rels, texts=(), flag=None):
        for i, a in enumerate(self.allow):
            if a.get("check") != check:
                continue
            if flag is not None:
                ok = flag in a.get("flags", [])
            else:
                ok = "paths" in a and all(gmatch(r, a["paths"]) for r in rels) and all(a.get("match", "") in t for t in texts)
            if ok:
                self.used.add(i)
                return True
        return False

    def in_scope(self, *rels):
        return self.staged is None or any(r in self.staged for r in rels)

    # K1 + K2 (overlap with _shared) ------------------------------------------------------------------------
    def k1(self):
        paras = []
        for rel, txt in self.md.items():
            if rel in self.copies:
                continue
            for i, p in enumerate(re.split(r"\n\s*\n", txt)):
                w = re.findall(r"[a-z0-9]+", p.lower())
                if len(w) >= K1_MIN_WORDS:
                    paras.append((rel, i, frozenset(" ".join(w[j:j + 5]) for j in range(len(w) - 4)), p.strip()))
        index = defaultdict(list)
        for n, p in enumerate(paras):
            for s in p[2]:
                index[s].append(n)
        for n, a in enumerate(paras):
            inter = Counter(m for s in a[2] for m in index[s] if m > n)
            for m, k in inter.items():
                b = paras[m]
                if a[0] == b[0] or not self.in_scope(a[0], b[0]):
                    continue
                j = k / (len(a[2]) + len(b[2]) - k)
                shared = [x for x in (a, b) if x[0].startswith("_shared/")]
                if j < (K1_SHARED_JACCARD if shared else K1_JACCARD):
                    continue
                if self.allowed("K1", [a[0], b[0]], [a[3], b[3]]):
                    continue
                head = a[3].splitlines()[0][:80]
                if shared and len(shared) == 1:
                    other = b if shared[0] is a else a
                    self.add("K2", "error", other[0], f"restates {shared[0][0]} (J={j:.2f}): \"{head}\"; link to it instead")
                else:
                    self.add("K1", "warn", a[0], f"near-duplicate of {b[0]} (J={j:.2f}): \"{head}\"")

    def k2(self):
        for rel, txt in self.md.items():
            if rel.startswith("_shared/") or rel in self.copies:
                continue
            for name, rx in K2_DEFS.items():
                if rx.search(txt) and not self.allowed("K2", [rel], [txt]):
                    self.add("K2", "error", rel, f"defines the {name}; only _shared may define it, link there instead")

    # K3 ------------------------------------------------------------------------------------------------------
    def flag_tables(self, tool):
        rows = {}
        for f in sorted(self.root.glob(f"{tool}/skills/*/SKILL.md")) + sorted(self.root.glob(f"{tool}/skills/*/references/arguments.md")):
            for line in f.read_text().splitlines():
                m = re.match(r"\|\s*`(--[a-z][a-z0-9-]*)`\s*\|(.*)", line)
                if m:
                    cells = [c.strip() for c in m.group(2).split("|")]
                    rows[m.group(1)] = (cells[0] if cells else "", cells[1] if len(cells) > 1 else "", self.rel(f))
        return rows

    def k3(self):
        tables = {t: self.flag_tables(t) for t in self.tools}
        known = {f for rows in tables.values() for f in rows}
        for p in list(self.root.glob("*/skills/*/scripts/*.py")) + list(self.root.glob("tests/*.py")):
            known |= set(re.findall(r"add_argument\(\s*[\"'](--[a-z][\w-]*)", p.read_text()))
        inst = self.root / "install.sh"
        if inst.exists():
            known |= set(FLAG.findall(inst.read_text()))
        docs = {f"{t}/README.md": t for t in self.tools}
        docs.update({d: None for d in ("README.md", "GETTING_STARTED.md", "docs/cheatsheet.md")})
        for t, rows in tables.items():
            readme = self.md.get(f"{t}/README.md", "")
            for flag, (_, _, src) in rows.items():
                if flag not in FLAG.findall(readme):
                    self.add("K3", "error", f"{t}/README.md", f"{flag} (Arguments table in {src}) is not documented")
        for doc, tool in docs.items():
            for n, line in enumerate(self.md.get(doc, "").splitlines(), 1):
                for flag in sorted(set(FLAG.findall(line))):
                    if flag not in known and not self.allowed("K3", [doc], flag=flag):
                        self.add("K3", "error", f"{doc}:{n}", f"{flag} is not a skill, script or installer flag")
                    if "default" not in line.lower():
                        continue
                    f = re.escape(flag)
                    m = (re.search(rf"{f}.*?defaults?(?: to| is|:)?\s*`?([\w./-]+)", line, re.I)
                         or re.search(rf"default.*?`?{f}[ =]([\w./-]+)", line, re.I))
                    cands = [tables[tool].get(flag)] if tool else [r.get(flag) for r in tables.values()]
                    cands = [c for c in cands if c]
                    if not m or not cands:
                        continue
                    v = m.group(1).lower()
                    if all(v in re.findall(r"`([^`]+)`", vals.lower()) and v not in dflt.lower() for vals, dflt, _ in cands):
                        self.add("K3", "error", f"{doc}:{n}", f"says {flag} defaults to '{v}', table says '{cands[0][1]}' ({cands[0][2]})")

    # K4 ------------------------------------------------------------------------------------------------------
    def k4(self):
        ver = lambda s: tuple(int(x) for x in s.split("."))
        for t in self.tools:
            pj = self.root / t / "plugin.json"
            if not pj.exists():
                continue
            ref = json.loads(pj.read_text()).get("version", "")
            for p in self.files:
                rel = self.rel(p)
                if not rel.startswith(t + "/") or p.suffix not in (".py", ".js", ".md", ".json"):
                    continue
                txt = p.read_text(errors="ignore")
                found = re.findall(r"(?m)^VERSION\s*=\s*[\"']([\d.]+)", txt) if p.suffix == ".py" else []
                found += re.findall(r"(?m)^\s*version:\s*'([\d.]+)'", txt) if p.suffix == ".js" else []
                found += re.findall(rf"generated-by: {re.escape(t)} (\d+\.\d+\.\d+)", txt)
                for v in sorted(set(found) - {ref}):
                    self.add("K4", "error", rel, f"version {v} != {t}/plugin.json {ref}")
            for v in re.findall(r"New in (\d+\.\d+\.\d+)", self.md.get(f"{t}/README.md", "")):
                if ref and ver(v) > ver(ref):
                    self.add("K4", "error", f"{t}/README.md", f"'New in {v}' is newer than plugin.json {ref}")

    # K5 ------------------------------------------------------------------------------------------------------
    def k5(self):
        ratio = self.budgets.get("warn_ratio", 0.9)
        overrides = {o["path"]: o for o in self.budgets.get("overrides", [])}
        for p in self.files:
            rel = self.rel(p)
            limits = {}
            for b in self.budgets.get("budgets", []):
                if gmatch(rel, [b["glob"]]):
                    limits.update({k: v for k, v in b.items() if k.startswith("max_")})
            limits.update({k: v for k, v in overrides.get(rel, {}).items() if k.startswith("max_")})
            for key, lim in limits.items():
                size = p.stat().st_size if key == "max_bytes" else len(p.read_text(errors="ignore").splitlines())
                unit = "bytes" if key == "max_bytes" else "lines"
                if size > lim:
                    self.add("K5", "error", rel, f"{size} {unit} > budget {lim}")
                elif size >= lim * ratio:
                    self.add("K5", "warn", rel, f"{size} {unit} is at {size * 100 // lim}% of budget {lim}")

    # K6 ------------------------------------------------------------------------------------------------------
    def anchors(self, rel):
        seen, txt = Counter(), re.sub(r"(?ms)^\s*```.*?^\s*```[^\n]*$", "", self.md.get(rel, ""))
        return {slug(h, seen) for h in re.findall(r"(?m)^#{1,6}\s+(.+?)\s*#*\s*$", txt)}

    def k6(self):
        for rel, txt in self.md.items():
            if self.allowed("K6", [rel]):
                continue
            for target in re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", strip_code(txt)):
                if re.match(r"[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith(("<", "/")):
                    continue
                path, _, anchor = target.partition("#")
                dest = (self.root / rel).parent / path if path else self.root / rel
                if not dest.exists():
                    self.add("K6", "error", rel, f"dead link {target}")
                elif anchor and dest.suffix == ".md":
                    drel = self.rel(dest)
                    if drel in self.md and anchor.lower() not in self.anchors(drel):
                        self.add("K6", "error", rel, f"dead anchor {target}")

    # K7 ------------------------------------------------------------------------------------------------------
    def k7(self):
        nums, modal = defaultdict(lambda: defaultdict(set)), defaultdict(lambda: defaultdict(set))
        num_rx = re.compile(r"\b(?:about|at most|up to|under|max(?:imum)?)\s+(\d+)\s+(lines|minutes|files|questions|words|KB)\b((?:\s+per\s+\w+(?:\s+\w+)?))?", re.I)
        modal_rx = re.compile(r"\b([A-Za-z][\w.-]+\s+[\w.-]+)\s+(must not|must|never|always)\s+(\w+)")
        for rel, txt in self.md.items():
            if rel in self.copies:
                continue
            body = strip_code(txt)
            for n, noun, tail in num_rx.findall(body):
                nums[(noun.lower(), " ".join(tail.lower().split()))][n].add(rel)
            for subj, mod, verb in modal_rx.findall(body):
                if subj.split()[0].lower() in K7_STOP:
                    continue
                pol = "-" if mod in ("must not", "never") else "+"
                modal[(subj.lower(), verb.lower())][pol].add(rel)
        for (noun, tail), by in nums.items():
            if len(by) > 1 and tail:
                files = sorted({r for rs in by.values() for r in rs})
                if self.in_scope(*files) and not self.allowed("K7", files):
                    vals = ", ".join(f"{v} ({', '.join(sorted(rs))})" for v, rs in sorted(by.items()))
                    self.add("K7", "warn", files[0], f"'{noun} {tail}' stated as {vals}")
        for (subj, verb), by in modal.items():
            if len(by) == 2 and by["+"] != by["-"]:
                files = sorted(by["+"] | by["-"])
                if self.in_scope(*files) and not self.allowed("K7", files):
                    self.add("K7", "warn", files[0], f"'{subj} must/always {verb}' in {sorted(by['+'])} vs never/must not in {sorted(by['-'])}")

    # K8 ------------------------------------------------------------------------------------------------------
    def k8(self):
        texts = {self.rel(p): p.read_text(errors="ignore") for p in self.files if p.suffix in (".md", ".py", ".js", ".sh", ".json")}
        all_md = "\n".join(self.md.values())
        for p in self.files:
            rel = self.rel(p)
            parts = rel.split("/")
            if len(parts) < 5 or parts[1] != "skills" or parts[3] not in ("references", "scripts", "templates"):
                continue
            if parts[3] == "scripts":
                imported = any(re.search(rf"(?m)^\s*(?:import|from)\s+{re.escape(p.stem)}\b", t)
                               for r, t in texts.items() if r.endswith(".py") and r != rel)
                if p.suffix == ".py" and p.name not in all_md and not imported and not self.allowed("K8", [rel]):
                    self.add("K8", "warn", rel, "script not mentioned in any doc nor imported by another script")
                continue
            names = [p.name] + [d + "/" for d in parts[4:-1]] + ["/".join(parts[4:])]
            pool = "\n".join(t for r, t in texts.items() if r.startswith(parts[0] + "/") and r != rel)
            if not any(n in pool for n in names) and not self.allowed("K8", [rel]):
                self.add("K8", "warn", rel, "reference not linked from any SKILL.md, README or reference of the tool")

    def run(self):
        for k in (self.k1, self.k2, self.k3, self.k4, self.k5, self.k6, self.k7, self.k8):
            k()
        if self.staged is None:
            for i, a in enumerate(self.allow):
                if i not in self.used:
                    self.add("K0", "warn", "tests/kit_audit_allow.json", f"allow entry {i} ({a.get('check')}) matched nothing; remove it?")
        return self.findings


def staged_files(root):
    r = subprocess.run(["git", "-C", str(root), "diff", "--cached", "--name-only", "--diff-filter=ACMR"], capture_output=True, text=True)
    return set(r.stdout.split())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--staged", action="store_true", help="limit K1/K7 to pairs involving staged files")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--budgets")
    ap.add_argument("--allow")
    a = ap.parse_args(argv)
    t0 = time.time()
    audit = Audit(a.root, a.budgets, a.allow, staged_files(a.root) if a.staged else None)
    found = sorted(audit.run(), key=lambda f: (f["severity"] != "error", f["check"], f["path"]))
    errors = sum(f["severity"] == "error" for f in found)
    if a.format == "json":
        print(json.dumps({"errors": errors, "warnings": len(found) - errors, "findings": found}, indent=2))
    else:
        for f in found:
            print(f"{'ERROR' if f['severity'] == 'error' else 'WARN '} {f['check']} {f['path']}: {f['message']}")
        print(f"kit_audit: {errors} errors, {len(found) - errors} warnings ({time.time() - t0:.1f} s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
