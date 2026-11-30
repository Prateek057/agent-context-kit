#!/usr/bin/env python3
"""Read-only inventory of a Java/Kotlin repository for modernization planning.

Usage: python3 inventory.py --root . [--format json|md] [--out modernization/inventory.json] [--graph <dir>|none]
Standard library only. Never writes outside --out. Exit code 0 even when nothing is found.
One pass over the files and one `git log` call (hotspots), so it stays usable on large repositories.
Optional: if <root>/graphify-out/graph.json exists (or --graph <dir>), adds a "graph" section (graph_facts.py).
Without a graph the output is unchanged.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

VERSION = "0.5.0"
SKIP_DIRS = {".git", "target", "build", "out", "bin", "node_modules", ".gradle", ".idea", ".mvn", ".contextprint",
             "modernization", ".agents", ".claude", ".gemini", ".specify", "graphify-out"}
MAX_BYTES = 200_000
SRC_EXT = {".java", ".kt", ".kts", ".groovy", ".scala"}

JAVAX_AREAS = {
    "servlet": "javax.servlet", "persistence": "javax.persistence", "validation": "javax.validation",
    "ws.rs": "javax.ws.rs", "ejb": "javax.ejb", "inject": "javax.inject", "annotation": "javax.annotation",
    "xml.bind": "javax.xml.bind", "transaction": "javax.transaction", "faces": "javax.faces", "jms": "javax.jms",
    "mail": "javax.mail", "websocket": "javax.websocket", "enterprise": "javax.enterprise",
}
# javax packages that stay in the JDK and do not move to jakarta
JAVAX_JDK = ("javax.crypto", "javax.net", "javax.security.auth", "javax.sql", "javax.naming", "javax.management",
             "javax.swing", "javax.imageio", "javax.xml.parsers", "javax.xml.transform", "javax.xml.xpath",
             "javax.xml.stream", "javax.xml.namespace", "javax.xml.datatype", "javax.script", "javax.tools",
             "javax.lang.model", "javax.annotation.processing", "javax.cache")

ANNOTATIONS = {
    "spring_rest_controller": r"@RestController\b", "spring_controller": r"@Controller\b",
    "spring_service": r"@Service\b", "spring_repository": r"@Repository\b", "spring_component": r"@Component\b",
    "spring_configuration": r"@Configuration\b", "jpa_entity": r"@Entity\b", "transactional": r"@Transactional\b",
    "scheduled": r"@Scheduled\b", "kafka_listener": r"@KafkaListener\b", "jms_listener": r"@JmsListener\b",
    "rabbit_listener": r"@RabbitListener\b", "event_listener": r"@EventListener\b",
    "ejb_stateless": r"@Stateless\b", "ejb_stateful": r"@Stateful\b", "ejb_mdb": r"@MessageDriven\b",
    "ejb_singleton": r"@javax\.ejb\.Singleton\b|import javax\.ejb\.Singleton",
    "jaxrs_path": r"^\s*@Path\(", "cdi_inject": r"@Inject\b", "validation": r"@(Valid|NotNull|NotBlank|Size|Min|Max|Pattern)\b",
    "struts_action": r"extends\s+(Action|ActionSupport|DispatchAction)\b", "jsf_bean": r"@(ManagedBean|FacesConverter)\b",
}
ROUTE_RE = re.compile(r'@(Request|Get|Post|Put|Delete|Patch)Mapping\s*(\(\s*(?:value\s*=\s*|path\s*=\s*)?[\[{]?\s*"([^"]*)")?')
JAXRS_ROUTE_RE = re.compile(r'@Path\(\s*"([^"]*)"')
TEST_SIGNALS = {
    "junit4": r"import org\.junit\.Test\b", "junit5": r"import org\.junit\.jupiter", "testng": r"import org\.testng",
    "mockito": r"import (static )?org\.mockito", "kotest": r"import io\.kotest", "mockk": r"import io\.mockk",
    "spring_boot_test": r"@SpringBootTest\b", "web_mvc_test": r"@WebMvcTest\b", "data_jpa_test": r"@DataJpaTest\b",
    "testcontainers": r"org\.testcontainers", "archunit": r"com\.tngtech\.archunit", "approvaltests": r"org\.approvaltests",
    "assertj": r"import (static )?org\.assertj", "rest_assured": r"io\.restassured", "wiremock": r"wiremock",
}
NOTABLE_DEPS = {
    "spring-boot-starter-actuator": "actuator", "flyway-core": "flyway", "liquibase-core": "liquibase",
    "springdoc-openapi-ui": "springdoc-v1", "springdoc-openapi-starter-webmvc-ui": "springdoc-v2",
    "springfox-swagger2": "springfox", "springfox-boot-starter": "springfox", "lombok": "lombok",
    "log4j": "log4j-1.x", "hibernate-core": "hibernate", "spring-cloud-starter-netflix-eureka-client": "eureka",
    "spring-cloud-starter-netflix-zuul": "zuul", "spring-cloud-starter-netflix-hystrix": "hystrix",
    "spring-cloud-starter-netflix-ribbon": "ribbon", "junit": "junit4", "powermock-module-junit4": "powermock",
    "rewrite-maven-plugin": "openrewrite", "pitest-maven": "pitest", "jacoco-maven-plugin": "jacoco",
    "struts2-core": "struts2", "struts": "struts1", "javaee-api": "javaee-api", "jakarta.jakartaee-api": "jakartaee-api",
    "spring-boot-starter-web": "spring-web", "spring-boot-starter-webflux": "webflux", "micrometer-registry-prometheus": "prometheus", "spring-webmvc": "spring-webmvc",
}
# Technical-debt signals in main code. Counts are occurrences unless the name ends in _files.
IMPORT_RE = re.compile(r"(?m)^\s*import\s+(?:static\s+)?([\w.]+?)(?:\.\*)?\s*;?\s*(?:as\s+\w+\s*)?$")
DEBT_MARKER_RE = re.compile(r"(?://|/\*|^\s*\*).*?\b(TODO|FIXME|HACK)\b", re.M)
DEBT_COUNTS = {
    "deprecated": re.compile(r"@Deprecated\b"), "suppress_warnings": re.compile(r"@SuppressWarnings\b"),
    "system_out": re.compile(r"\bSystem\.(?:out|err)\.print"), "print_stack_trace": re.compile(r"\.printStackTrace\(\s*\)"),
}
FIELD_INJECTION_RE = re.compile(
    r"@Autowired(?:\s*\([^)]*\))?\s+(?:@[\w.:]+(?:\s*\([^)]*\))?\s+)*"
    r"(?:(?:(?:private|protected|public|internal|static|final|transient|volatile)\s+)*lateinit\s+var\b"
    r"|(?:(?:private|protected|public|static|final|transient|volatile)\s+)*[\w.$]+(?:\s*<[^;(){}]*>)?(?:\s*\[\])*\s+\w+\s*[;=])")
STEREOTYPE_RE = re.compile(r"@(Service|Component|Repository|Controller|RestController|Configuration)\b")
LOMBOK_CTOR_RE = re.compile(r"@(RequiredArgsConstructor|AllArgsConstructor)\b")
HOTSPOT_TOP, LARGEST_TOP, CYCLES_CAP = 20, 15, 20


def read(p):
    try:
        return p.read_bytes()[:MAX_BYTES].decode("utf-8", "replace")
    except OSError:
        return ""


def walk(root):
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = sorted(d.iterdir())
        except OSError:
            continue
        for e in entries:
            if e.is_dir():
                if e.name not in SKIP_DIRS and not e.is_symlink():
                    stack.append(e)
            elif e.is_file():
                yield e


def java_major(v):
    if not v:
        return None
    v = str(v).strip().strip("'\"")
    m = re.match(r"(?:VERSION_)?1[._](\d+)$", v) or re.match(r"(?:VERSION_|JVM_)?(\d+)", v)
    return int(m.group(1)) if m else None


def first(patterns, text, props=None):
    for pat in patterns:
        m = re.search(pat, text, re.S)
        if m:
            val = m.group(1).strip()
            ref = re.fullmatch(r"\$\{([^}]+)\}", val)
            if ref and props is not None:
                val = props.get(ref.group(1), val)
            return val
    return None


def git_commit(root):
    try:
        r = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() or "none"
    except (OSError, subprocess.SubprocessError):
        return "none"


def git_churn(root):
    """Commits per file (paths relative to root) over the last 12 months, in one `git log` call.

    Returns (Counter, history) where history = {"commits_12m": n, "shallow": bool}, or ({}, None) without git.
    """
    try:
        r = subprocess.run(["git", "-C", str(root), "log", "--since=12.months", "--no-merges", "--name-only",
                            "--relative", "--format=tformat:@@commit"], capture_output=True, text=True, timeout=120)
        sh = subprocess.run(["git", "-C", str(root), "rev-parse", "--is-shallow-repository"],
                            capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return {}, None
    if r.returncode != 0:
        return {}, None
    names = [line.strip() for line in r.stdout.splitlines() if line.strip()]
    commits = sum(1 for n in names if n == "@@commit")
    return Counter(n for n in names if n != "@@commit"), {"commits_12m": commits, "shallow": sh.stdout.strip() == "true"}


def package_cycles(graph):
    """Strongly connected components with more than one package (Tarjan, iterative). graph: {pkg: set(pkg)}."""
    index, low, on_stack, stack, sccs, counter = {}, {}, set(), [], [], [0]
    for start in sorted(graph):
        if start in index:
            continue
        work = [(start, iter(sorted(graph.get(start, ()))))]
        index[start] = low[start] = counter[0]
        counter[0] += 1
        stack.append(start)
        on_stack.add(start)
        while work:
            node, it = work[-1]
            advanced = False
            for nxt in it:
                if nxt not in index:
                    index[nxt] = low[nxt] = counter[0]
                    counter[0] += 1
                    stack.append(nxt)
                    on_stack.add(nxt)
                    work.append((nxt, iter(sorted(graph.get(nxt, ())))))
                    advanced = True
                    break
                if nxt in on_stack:
                    low[node] = min(low[node], index[nxt])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[node])
            if low[node] == index[node]:
                comp = []
                while True:
                    w = stack.pop()
                    on_stack.discard(w)
                    comp.append(w)
                    if w == node:
                        break
                if len(comp) > 1:
                    sccs.append(sorted(comp))
    return sorted(sccs, key=lambda c: (-len(c), c))


def resolve_package(name, own):
    """Longest prefix of an imported name that is one of the repo's own packages, or None."""
    parts = name.split(".")
    for i in range(len(parts), 0, -1):
        cand = ".".join(parts[:i])
        if cand in own:
            return cand
    return None


def constructor_injected(text, stem):
    """A Spring stereotype class that gets its dependencies through a constructor (Java, Kotlin or Lombok)."""
    if LOMBOK_CTOR_RE.search(text) or re.search(r"@Autowired\s+(?:public\s+|protected\s+)?" + re.escape(stem) + r"\s*\(", text):
        return True
    if re.search(r"(?m)^\s*(?:public\s+|protected\s+)?" + re.escape(stem) + r"\s*\(\s*(?:final\s+)?[\w.$<>]+\s+\w+", text):
        return True
    return bool(re.search(r"\bclass\s+" + re.escape(stem) + r"\s*(?:@\w+\s*)?(?:constructor\s*)?\(\s*(?:private\s+|internal\s+)?(?:val|var)?\s*\w+\s*:", text))


def parse_build(root, files):
    poms = [f for f in files if f.name == "pom.xml"]
    gradles = [f for f in files if f.name in ("build.gradle", "build.gradle.kts")]
    extra = [f for f in files if f.name == "gradle.properties" or f.name.endswith(".versions.toml")]
    b = {"tool": "maven" if poms else "gradle" if gradles else "none",
         "wrapper": {"mvnw": (root / "mvnw").exists(), "gradlew": (root / "gradlew").exists()},
         "build_files": [str(f.relative_to(root)) for f in poms + gradles],
         "modules": len(poms) or len(gradles), "java": None, "spring_boot": None, "kotlin": None, "deps": []}
    props = {}
    pom_text = "\n".join(read(f) for f in poms)
    for k, v in re.findall(r"<([A-Za-z0-9_.\-]+)>([^<${}]+)</\1>", "\n".join(re.findall(r"<properties>(.*?)</properties>", pom_text, re.S))):
        props.setdefault(k, v.strip())
    gtext = "\n".join(read(f) for f in gradles + extra)
    for k, v in re.findall(r"(?m)^\s*([A-Za-z0-9_.\-]+)\s*=\s*['\"]?([0-9][^'\"\s]*)", "\n".join(read(f) for f in extra)):
        props.setdefault(k, v)
    java = first([r"<maven\.compiler\.release>([^<]+)<", r"<java\.version>([^<]+)<", r"<maven\.compiler\.source>([^<]+)<",
                  r"<release>([^<]+)</release>", r"<source>([^<]+)</source>"], pom_text, props)
    java = java or first([r"JavaLanguageVersion\.of\(\s*(\d+)", r"sourceCompatibility\s*=\s*(?:JavaVersion\.)?['\"]?([\w.]+)",
                          r"jvmTarget\s*(?:=|\.set\()\s*(?:JvmTarget\.)?['\"]?([\w.]+)", r"jvmToolchain\(\s*(\d+)"], gtext, props)
    boot = first([r"<artifactId>spring-boot-starter-parent</artifactId>\s*<version>([^<]+)<",
                  r"<artifactId>spring-boot-dependencies</artifactId>\s*<version>([^<]+)<", r"<spring-boot\.version>([^<]+)<"], pom_text, props)
    boot = boot or first([r"org\.springframework\.boot['\"]\)?\s*version\s*['\"]([^'\"]+)", r"spring-boot-gradle-plugin:([\w.\-]+)",
                          r"(?i)spring[-_]?boot[-_]?version\s*=\s*['\"]?([\w.\-]+)", r"(?m)^spring-?[bB]oot\s*=\s*\"([^\"]+)\""], gtext, props)
    kotlin = first([r"<kotlin\.version>([^<]+)<"], pom_text, props) or first(
        [r"kotlin\(\s*\"jvm\"\s*\)\s*version\s*\"([^\"]+)", r"org\.jetbrains\.kotlin\.jvm['\"]\)?\s*version\s*['\"]([^'\"]+)",
         r"kotlin[_-]?[vV]ersion\s*=\s*['\"]?([\w.\-]+)", r"kotlin-gradle-plugin:([\w.\-]+)", r"(?m)^kotlin\s*=\s*\"([^\"]+)\""], gtext, props)
    b["java"] = {"raw": java, "major": java_major(java)} if java else None
    b["spring_boot"] = boot
    b["kotlin"] = kotlin
    deps = set(re.findall(r"<artifactId>([^<]+)</artifactId>", pom_text))
    deps |= {m.split(":")[1] for m in re.findall(r"['\"]([\w.\-]+:[\w.\-]+)(?::[^'\"]*)?['\"]", gtext)}
    deps |= set(re.findall(r"(?m)^\s*module\s*=\s*\"[\w.\-]+:([\w.\-]+)\"", gtext))
    b["deps"] = sorted({NOTABLE_DEPS[d] for d in deps if d in NOTABLE_DEPS})
    b["dependency_count"] = len(deps)
    return b


def scan_sources(root, files):
    s = {"main": Counter(), "test": Counter(), "javax": Counter(), "jakarta": 0, "annotations": Counter(),
         "tests": Counter(), "routes": [], "entities": [], "packages": Counter(), "lines": {}, "imports": {},
         "debt": Counter()}
    for f in files:
        if f.suffix not in SRC_EXT or f.name.endswith(".gradle.kts") or f.name.endswith(".gradle"):
            continue
        rel = f.relative_to(root).as_posix()
        kind = "test" if re.search(r"(^|/)src/(test|it|integrationTest)[^/]*/", rel) or "/test/" in rel else "main"
        s[kind][f.suffix.lstrip(".")] += 1
        if kind == "test":
            text = read(f)
            for name, pat in TEST_SIGNALS.items():
                if re.search(pat, text):
                    s["tests"][name] += 1
            continue
        try:
            data = f.read_bytes()
        except OSError:
            data = b""
        s["lines"][rel] = data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
        text = data[:MAX_BYTES].decode("utf-8", "replace")
        pkg = re.search(r"(?m)^\s*package\s+([\w.]+)", text)
        if pkg:
            s["packages"][pkg.group(1)] += 1
            s["imports"].setdefault(pkg.group(1), set()).update(IMPORT_RE.findall(text))
        d = s["debt"]
        for marker in DEBT_MARKER_RE.findall(text):
            d[marker.lower()] += 1
        for name, pat in DEBT_COUNTS.items():
            d[name] += len(pat.findall(text))
        fi = len(FIELD_INJECTION_RE.findall(text))
        if fi:
            d["field_injection"] += fi
            d["field_injection_files"] += 1
        if STEREOTYPE_RE.search(text) and constructor_injected(text, f.stem):
            d["constructor_injection_files"] += 1
        for imp in re.findall(r"(?m)^\s*import\s+(?:static\s+)?(javax\.[\w.]+)", text):
            if not imp.startswith(JAVAX_JDK):
                area = next((a for a, p in JAVAX_AREAS.items() if imp.startswith(p + ".") or imp == p), "other")
                s["javax"][area] += 1
        if re.search(r"(?m)^\s*import\s+jakarta\.", text):
            s["jakarta"] += 1
        for name, pat in ANNOTATIONS.items():
            if re.search(pat, text, re.M):
                s["annotations"][name] += 1
        if "@Entity" in text:
            cls = re.search(r"\b(?:class|data class)\s+(\w+)", text)
            s["entities"].append({"name": cls.group(1) if cls else f.stem, "file": rel})
        for m in ROUTE_RE.finditer(text):
            s["routes"].append({"verb": m.group(1).upper() if m.group(1) != "Request" else "ANY", "path": m.group(3) or "", "file": rel})
        if re.search(ANNOTATIONS["jaxrs_path"], text, re.M):
            for p in JAXRS_ROUTE_RE.findall(text):
                s["routes"].append({"verb": "JAXRS", "path": p, "file": rel})
    return s


def scan_config(root, files):
    names = [str(f.relative_to(root)) for f in files]
    has = lambda pat: [n for n in names if re.search(pat, n)]
    return {
        "web_xml": has(r"(^|/)web\.xml$"), "struts": has(r"struts(-config)?\.xml$"), "ejb_jar": has(r"ejb-jar\.xml$"),
        "persistence_xml": has(r"persistence\.xml$"), "faces": has(r"faces-config\.xml$|\.xhtml$")[:5],
        "app_config": has(r"(^|/)(application|bootstrap)[\w\-]*\.(properties|ya?ml)$"),
        "flyway": has(r"db/migration/V\d+.*\.sql$"), "liquibase": has(r"(changelog|changeLog)[\w\-]*\.(xml|ya?ml|sql)$"),
        "sql": has(r"\.sql$")[:20], "openapi": has(r"(openapi|swagger)[\w\-]*\.(ya?ml|json)$"),
        "dockerfile": [n for n in has(r"(^|/)Dockerfile[\w.\-]*$|(^|/)Containerfile$") if ".devcontainer/" not in n], "compose": has(r"(docker-)?compose[\w\-]*\.ya?ml$"),
        "k8s": [n for n in has(r"\.ya?ml$") if re.search(r"(^|/)(k8s|kubernetes|helm|charts|deploy)/", n)][:10],
        "ci": has(r"^\.github/workflows/|^\.gitlab-ci\.yml$|^Jenkinsfile$|^azure-pipelines\.yml$"),
        "agents_md": "AGENTS.md" in names, "contextprint": (root / ".contextprint/report.json").exists(),
        "speckit": (root / ".specify").is_dir(),
    }


def goal(applies, *reasons):
    return {"applies": applies, "reasons": [r for r in reasons if r]}


def detect_goals(b, s, c):
    jm = (b["java"] or {}).get("major")
    boot = b["spring_boot"] or ""
    boot_major = int(boot.split(".")[0]) if re.match(r"\d", boot) else None
    javax_total = sum(s["javax"].values())
    a = s["annotations"]
    main_files = sum(s["main"].values())
    g = {}
    g["jdk"] = (goal("yes", f"Java {jm} is below 17") if jm and jm < 17 else
                goal("consider", f"Java {jm}; 21 is the current LTS") if jm and jm < 21 else
                goal("unknown", "Java version not found in build files") if not jm else goal("no", f"Java {jm}"))
    g["boot3"] = (goal("yes", f"Spring Boot {boot}", javax_total and f"{javax_total} javax imports that move to jakarta")
                  if boot_major and boot_major < 3 else
                  goal("yes", f"{javax_total} javax imports (jakarta namespace)") if javax_total and boot_major is None and "spring-web" in b["deps"] else
                  goal("no", f"Spring Boot {boot}") if boot_major else goal("no", "no Spring Boot found"))
    g["deps"] = goal("yes", f"{b.get('dependency_count', 0)} declared artifacts; always check versions and CVEs",
                     "log4j-1.x" in b["deps"] and "log4j 1.x present (end of life)",
                     any(d in b["deps"] for d in ("hystrix", "zuul", "ribbon")) and "Netflix OSS modules in maintenance mode",
                     "springfox" in b["deps"] and "springfox is unmaintained (springdoc replaces it)")
    java_n, kt_n = s["main"].get("java", 0), s["main"].get("kt", 0)
    g["kotlin-convert"] = (goal("consider", f"{java_n} Java files, {kt_n} Kotlin files; only on request") if java_n else goal("no", "no Java sources"))
    kv = b["kotlin"]
    g["kotlin-upgrade"] = (goal("yes", f"Kotlin {kv} is below 2.0") if kv and re.match(r"1\.", kv) else
                           goal("no", f"Kotlin {kv}") if kv else goal("no", "no Kotlin plugin"))
    legacy = [n for n, ok in (("EJB", a["ejb_stateless"] + a["ejb_stateful"] + a["ejb_mdb"] + a["ejb_singleton"] or c["ejb_jar"]),
                               ("Struts", a["struts_action"] or c["struts"] or {"struts1", "struts2"} & set(b["deps"])),
                               ("JSF", a["jsf_bean"] or c["faces"]), ("JAX-RS without Spring", a["jaxrs_path"] and "spring-web" not in b["deps"]),
                               ("web.xml servlets", c["web_xml"] and not boot)) if ok]
    g["framework-swap"] = (goal("yes", "legacy frameworks: " + ", ".join(legacy)) if legacy else
                           goal("consider", "Spring MVC without Spring Boot") if "spring-webmvc" in b["deps"] and not boot else
                           goal("no", "no EJB/Struts/JSF/plain JAX-RS"))
    top = Counter(".".join(p.split(".")[:4]) for p in s["packages"].elements())
    g["decompose"] = (goal("consider", f"{main_files} main source files in {b['modules'] or 1} module(s)",
                           f"{len(top)} distinct package roots") if main_files >= 300 and (b["modules"] or 1) <= 2 else
                      goal("no", f"{main_files} main source files; decomposition is a business decision, not a size rule"))
    cn = [x for x in (not c["dockerfile"] and "no Dockerfile", "actuator" not in b["deps"] and boot and "no actuator (health/metrics)",
                      not c["k8s"] and not c["compose"] and "no compose/k8s manifests") if x]
    g["cloud-native"] = goal("consider", *cn) if cn else goal("no", "container and health signals present")
    return g


def code_signals(root, s):
    """Hotspots (git churn x size), largest files, internal package graph and cycles, debt signals."""
    lines = s["lines"]
    churn, history = git_churn(root)
    hot = [{"file": f, "commits": n, "lines": lines[f]} for f, n in churn.items() if f in lines]
    hot.sort(key=lambda h: (-h["commits"], -h["lines"], h["file"]))
    largest = [{"file": f, "lines": n} for f, n in sorted(lines.items(), key=lambda kv: (-kv[1], kv[0]))[:LARGEST_TOP]]
    own = set(s["packages"])
    graph = {}
    for pkg, imports in s["imports"].items():
        targets = {resolve_package(i, own) for i in imports}
        graph[pkg] = {t for t in targets if t and t != pkg}
    cycles = package_cycles(graph)
    debt = {k: s["debt"].get(k, 0) for k in ("todo", "fixme", "hack", "deprecated", "suppress_warnings", "system_out",
                                            "print_stack_trace", "field_injection", "field_injection_files",
                                            "constructor_injection_files")}
    return {"hotspots": hot[:HOTSPOT_TOP], "git_history": history, "largest_files": largest, "package_count": len(own),
            "package_edges": sum(len(v) for v in graph.values()), "package_cycles": cycles[:CYCLES_CAP],
            "package_cycle_count": len(cycles), "debt_signals": debt}


def build(root, graph=None):
    files = list(walk(root))
    b, s, c = parse_build(root, files), scan_sources(root, files), scan_config(root, files)
    inv = {"tool": "modernprint-inventory", "version": VERSION, "root": str(root), "commit": git_commit(root),
           "date": date.today().isoformat(), "files_scanned": len(files), "build": b,
           "sources": {"main": dict(s["main"]), "test": dict(s["test"]), "javax_imports": dict(s["javax"]),
                       "jakarta_files": s["jakarta"], "annotations": dict(s["annotations"]), "test_signals": dict(s["tests"]),
                       "routes": s["routes"][:200], "route_count": len(s["routes"]), "entities": s["entities"][:200],
                       "top_packages": s["packages"].most_common(15)},
           "config": c}
    inv["sources"].update(code_signals(root, s))
    inv["goals"] = detect_goals(b, s, c)
    import graph_facts  # optional graph input; see references/graph-input.md
    gdir = graph_facts.find_graph(root, graph)
    if gdir:
        inv["graph"] = graph_facts.facts(root, gdir)
    elif graph and graph.lower() != "none":
        sys.stderr.write(f"--graph {graph}: no graph.json found; continuing without graph input\n")
    return inv


def to_md(inv):
    b, s, c = inv["build"], inv["sources"], inv["config"]
    lines = [f"<!-- generated-by: modernprint-inventory {inv['version']} | commit: {inv['commit']} | date: {inv['date']} | "
             f"sampled: {inv['files_scanned']} files | status: draft, review before relying on it -->", "", "# Inventory", "",
             "| Item | Value |", "|---|---|",
             f"| Build | {b['tool']} ({b['modules']} build file(s)); wrapper: {', '.join(k for k, v in b['wrapper'].items() if v) or 'none'} |",
             f"| Java | {(b['java'] or {}).get('raw') or 'not found'} |", f"| Spring Boot | {b['spring_boot'] or 'none'} |",
             f"| Kotlin | {b['kotlin'] or 'none'} |", f"| Main sources | {s['main']} |", f"| Test sources | {s['test']} |",
             f"| javax imports (non-JDK) | {s['javax_imports'] or 'none'} |", f"| Routes / entities | {s['route_count']} / {len(s['entities'])} |",
             f"| Notable deps | {', '.join(b['deps']) or 'none'} |", f"| Test signals | {s['test_signals'] or 'none'} |",
             f"| DB migrations | flyway {len(c['flyway'])}, liquibase {len(c['liquibase'])} |",
             f"| Container / CI | Dockerfile {len(c['dockerfile'])}, k8s {len(c['k8s'])}, CI {len(c['ci'])} |", "", "## Goals", "",
             "| Goal | Applies | Reasons |", "|---|---|---|"]
    lines += [f"| {k} | {v['applies']} | {'; '.join(v['reasons'])} |" for k, v in inv["goals"].items()]
    d = s.get("debt_signals", {})
    cyc = s.get("package_cycles", [])
    lines += ["", "## Code signals", "",
              "Counts from a text scan of main sources; churn from git (last 12 months). Signals to check, not findings.", "",
              "| Signal | Value |", "|---|---|",
              f"| Packages / internal import edges | {s.get('package_count', 0)} / {s.get('package_edges', 0)} |",
              f"| Package cycles (size > 1) | {s.get('package_cycle_count', 0)} |",
              f"| TODO / FIXME / HACK | {d.get('todo', 0)} / {d.get('fixme', 0)} / {d.get('hack', 0)} |",
              f"| @Deprecated / @SuppressWarnings | {d.get('deprecated', 0)} / {d.get('suppress_warnings', 0)} |",
              f"| System.out/err / printStackTrace | {d.get('system_out', 0)} / {d.get('print_stack_trace', 0)} |",
              f"| Field injection (fields in files) / constructor-injected classes | {d.get('field_injection', 0)} in "
              f"{d.get('field_injection_files', 0)} / {d.get('constructor_injection_files', 0)} |"]
    if cyc:
        lines += ["", "Package cycles (each line is a group of packages that import each other, largest first):", ""]
        lines += [f"- {', '.join(c_)}" for c_ in cyc[:5]]
    gh = s.get("git_history")
    if not gh:
        lines += ["", "Hotspots: not available (not a git repository)."]
    elif gh["shallow"] or gh["commits_12m"] < 10:
        lines += ["", f"Hotspots: {gh['commits_12m']} commits in the last 12 months"
                      f"{', shallow clone' if gh['shallow'] else ''}; too little history to rank change frequency."]
    if s.get("hotspots"):
        lines += ["", "Hotspots (commits in 12 months, lines):", ""]
        lines += [f"- `{h['file']}`: {h['commits']} commits, {h['lines']} lines" for h in s["hotspots"][:10]]
    if s.get("largest_files"):
        lines += ["", "Largest main files:", ""]
        lines += [f"- `{x['file']}`: {x['lines']} lines" for x in s["largest_files"][:10]]
    if inv.get("graph"):
        import graph_facts
        lines += ["", graph_facts.to_md(inv["graph"]).rstrip("\n")]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--format", choices=("json", "md"), default="json")
    ap.add_argument("--out", help="write to this file instead of stdout")
    ap.add_argument("--graph", help="graphify-out dir with graph.json (default: auto-detect <root>/graphify-out; 'none' to skip)")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if not root.is_dir():
        sys.exit(f"not a directory: {root}")
    inv = build(root, a.graph)
    text = json.dumps(inv, indent=2) + "\n" if a.format == "json" else to_md(inv)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
