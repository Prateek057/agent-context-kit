#!/usr/bin/env python3
"""Toolchain check for modernprint: which vetted tools the detected goals need, which are present, how to install.

Usage:
  python3 doctor.py --root . [--goals jdk,boot3] [--target-java 21] [--format md|json]   # check only (default)
  python3 doctor.py --root . --install osv-scanner,specify                               # run install commands
Check mode never changes anything. Install mode runs only the commands for the tools named, and the agent
must have the user's consent for each one first. Optional tools (kantra, mod) are never installed by this script.
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import inventory  # noqa: E402

SPECKIT_REF = "v1.4.4"  # pin; bump deliberately after checking the release notes
MAC = platform.system() == "Darwin"

# name: (needed_for goals or "*", tier, how to detect, install commands, note)
TOOLS = {
    "git": ("*", "required", ["git"], [], "clean worktree per slice"),
    "build": ("*", "required", None, ["brew install maven" if MAC else "sdk install maven", "brew install gradle" if MAC else "sdk install gradle"],
              "project wrapper (mvnw/gradlew) preferred; system mvn/gradle only as fallback"),
    "jdk-current": ("*", "required", None, ["sdk install java <current>-tem  (see: sdk list java)"],
                    "JDK matching the project's current version, to build the baseline"),
    "jdk-target": (("jdk", "boot3", "kotlin-upgrade"), "required", None, ["sdk install java <target>-tem  (see: sdk list java)"],
                   "JDK for the target version"),
    "openrewrite": (("jdk", "boot3", "deps", "kotlin-upgrade", "framework-swap"), "adopt", None, [],
                    "runs through the build (rewrite-maven-plugin / Gradle init script); needs Maven Central access"),
    "jdeps": (("jdk", "framework-swap", "decompose"), "adopt", ["jdeps", "jdeprscan"], [], "ships with the JDK"),
    "osv-scanner": (("deps",), "adopt", ["osv-scanner"],
                    ["brew install osv-scanner" if MAC else "go install github.com/google/osv-scanner/v2/cmd/osv-scanner@latest"],
                    "CVE scan of lockfiles / dependency trees"),
    "docker": (("cloud-native",), "optional", ["docker", "podman"], [], "container builds, Testcontainers"),
    "kotlinc": (("kotlin-convert", "kotlin-upgrade"), "optional", ["kotlinc", "kotlin"], ["brew install kotlin" if MAC else "sdk install kotlin"],
                "only for scratch checks; builds use the Gradle/Maven Kotlin plugin"),
    "specify": ("*", "optional", ["specify", "uvx"], [f"uv tool install specify-cli --from git+https://github.com/github/spec-kit.git@{SPECKIT_REF}"],
                "Spec Kit, optional forward workflow per slice; uvx is enough to run it"),
    "kantra": (("framework-swap", "cloud-native"), "optional-manual", ["kantra"], [], "Konveyor analyzer; needs a container runtime; install manually"),
    "mod": ("*", "optional-manual", ["mod"], [], "Moderne CLI; proprietary licence; install manually if your org has it"),
}


def installed_jdks():
    found = set()
    home = Path(os.environ.get("SDKMAN_DIR", Path.home() / ".sdkman")) / "candidates/java"
    if home.is_dir():
        for d in home.iterdir():
            m = re.match(r"(\d+)", d.name)
            if m and d.name != "current":
                found.add(int(m.group(1)))
    if MAC and Path("/usr/libexec/java_home").exists():
        r = subprocess.run(["/usr/libexec/java_home", "-V"], capture_output=True, text=True)
        found |= {int(v) for v in re.findall(r"^\s+(?:1\.)?(\d+)[.\d]*", r.stderr, re.M)}
    java = shutil.which("java")
    if java:
        r = subprocess.run([java, "-version"], capture_output=True, text=True)
        m = re.search(r'version "(?:1\.)?(\d+)', r.stderr)
        if m:
            found.add(int(m.group(1)))
    return found


def check(root, goals, current_java, target_java):
    rows, jdks = [], installed_jdks()
    wrapper = (root / "mvnw").exists() or (root / "gradlew").exists()
    for name, (needed, tier, bins, cmds, note) in TOOLS.items():
        if needed != "*" and not set(needed) & set(goals):
            continue
        present, detail = False, ""
        if name == "build":
            present = wrapper or bool(shutil.which("mvn") or shutil.which("gradle"))
            detail = "wrapper" if wrapper else (shutil.which("mvn") or shutil.which("gradle") or "")
        elif name in ("jdk-current", "jdk-target"):
            want = current_java if name == "jdk-current" else target_java
            present = want is None or want in jdks
            detail = f"want {want or 'unknown'}, have {sorted(jdks) or 'none'}"
            cmds = [c.replace("<current>" if name == "jdk-current" else "<target>", str(want or "?")) for c in cmds]
        elif name == "openrewrite":
            present, detail = wrapper or bool(shutil.which("mvn") or shutil.which("gradle")), "via build tool"
        elif bins:
            hit = next((shutil.which(b) for b in bins if shutil.which(b)), None)
            present, detail = bool(hit), hit or ""
        rows.append({"tool": name, "tier": tier, "present": present, "detail": detail,
                     "install": [] if present or tier == "optional-manual" else cmds, "note": note})
    return rows


def to_md(rows, goals):
    out = [f"Goals: {', '.join(goals) or 'none'}", "", "| Tool | Tier | Present | Detail | Install (only with consent) |", "|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['tool']} | {r['tier']} | {'yes' if r['present'] else 'NO'} | {r['detail']} | {'; '.join(r['install']) or '-'} |")
    missing = [r["tool"] for r in rows if not r["present"] and r["tier"] in ("required", "adopt")]
    out += ["", f"Missing required/adopt tools: {', '.join(missing) or 'none'}"]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--goals", help="comma list; default: goals with applies=yes from the inventory")
    ap.add_argument("--target-java", type=int, default=21)
    ap.add_argument("--format", choices=("md", "json"), default="md")
    ap.add_argument("--install", help="comma list of tools to install (after user consent)")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    inv = inventory.build(root)
    goals = a.goals.split(",") if a.goals else [g for g, v in inv["goals"].items() if v["applies"] == "yes"]
    current = ((inv["build"].get("java") or {}).get("major"))
    rows = check(root, goals, current, a.target_java)
    if a.install:
        wanted = set(a.install.split(","))
        for r in rows:
            if r["tool"] in wanted and r["install"]:
                cmd = r["install"][0]
                if "(see:" in cmd:
                    print(f"{r['tool']}: pick an exact version first: {cmd}")
                    continue
                print(f"$ {cmd}")
                subprocess.run(cmd, shell=True, check=False)
        rows = check(root, goals, current, a.target_java)
    print(json.dumps({"goals": goals, "tools": rows}, indent=2) if a.format == "json" else to_md(rows, goals))


if __name__ == "__main__":
    main()
