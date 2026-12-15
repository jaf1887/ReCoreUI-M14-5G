"""Static call sites and possible startup paths for the pinned stock health APK."""
from collections import deque
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

import thermal

APP = "com.sec.android.sdhms.MainApplication"
ENTRY = "L"+APP.replace(".", "/")+";->onCreate()V"


def index(files, missing):
    sites = {key: set() for key in missing}
    graph = {}
    parents = {}
    for source in files:
        owner = caller = None
        for raw in source.splitlines():
            line = raw.strip()
            if line.startswith(".class "):
                owner = line.split()[-1]
                if owner in parents:
                    raise ValueError("duplicate smali class")
            elif line.startswith(".super "):
                parents[owner] = line.split()[-1]
            elif line.startswith(".method "):
                caller = owner+"->"+line.split()[-1]
                if caller in graph:
                    raise ValueError("duplicate smali method")
                graph[caller] = set()
            elif line == ".end method":
                caller = None
                continue
            elif line.startswith("invoke-"):
                target = line.split("}, ", 1)[-1].split()[0]
                graph[caller].add(target)
            elif not line.startswith((".field ", "iget", "iput", "sget", "sput", "new-instance ",
                                      "check-cast ", "const-class ", "instance-of ", ".implements ")):
                continue
            for key in sites:
                if key in line and ("->" not in key or line.split()[-1] == key):
                    sites[key].add((caller or owner, line.split()[0]))
    return sites, graph, parents


def paths(graph, root):
    if root not in graph:
        raise ValueError("missing entry point "+root)
    routes = {root: [root]}
    queue = deque([root])
    while queue:
        method = queue.popleft()
        for target in sorted(graph[method]):
            if target in graph and target not in routes:
                routes[target] = routes[method]+[target]
                queue.append(target)
    return routes


def summarize(files, missing):
    files = list(files)
    sites, graph, parents = index(files, missing)
    routes = paths(graph, ENTRY)
    result = {}
    for key, locations in sites.items():
        if not locations:
            raise ValueError("unmapped health reference "+key)
        result[key] = [dict(caller=caller, operation=op, startup_path=routes.get(caller))
                       for caller, op in sorted(locations)]
    # p/b.e constructs K/f and passes it to j(q/q). j dispatches q/q.i virtually.
    # Keep this reviewed edge separate from exact descriptor matches.
    factory = "Lp/b;->e()V"
    register = "Lp/b;->j(Lq/q;)V"
    init = "LK/f;-><init>(Landroid/content/Context;)V"
    hook = "i(Landroid/content/Context;)V"
    if (parents.get("LK/f;") != "Lq/q;" or init not in graph[factory]
            or register not in graph[factory] or "Lq/q;->"+hook not in graph[register]
            or "LK/f;->"+hook not in graph):
        raise ValueError("unexpected battery callback registration")
    return dict(sites=result, protection=protection(files, result), callback_dispatch_candidate=routes[factory]+[register, "LK/f;->"+hook],
                scope="Exact method descriptors from Application.onCreate, flow insensitive. "
                      "No general virtual dispatch, reflection or asynchronous edges. Null means unknown.",
                runtime_verified=False)


def check_receiver(source):
    # Confirm the actual object passed to j, not merely two calls in the same method.
    body = re.findall(r"^\.method public e\(\)V\n(.*?)^\.end method", source, re.M | re.S)
    if len(body) != 1:
        raise ValueError("unexpected health factory")
    code = [s.strip() for s in body[0].splitlines() if s.strip() and not s.strip().startswith((".", "#"))]
    i = code.index("new-instance v0, LK/f;")
    if code[i+1:i+4] != [
            "iget-object v1, p0, Lp/b;->a:Landroid/content/Context;",
            "invoke-direct {v0, v1}, LK/f;-><init>(Landroid/content/Context;)V",
            "invoke-virtual {p0, v0}, Lp/b;->j(Lq/q;)V"]:
        raise ValueError("battery registration receiver changed")


def audit(root, apk, digest, missing):
    raw = thermal.read(root/"m14-tree", apk)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("unexpected health APK")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)/"stock.apk"
        source.write_bytes(raw)
        manifest = subprocess.check_output(["aapt", "dump", "xmltree", source, "AndroidManifest.xml"],
                                           text=True)
        if manifest.count("E: application ") != 1:
            raise ValueError("expected one application")
        section = manifest.split("E: application ", 1)[1].split("E: ", 1)[0]
        if 'android:name(0x01010003)="'+APP+'"' not in section:
            raise ValueError("unrecognized application entry")
        cp = str(root/"dex-tools/usr/share/java/*")+":/usr/share/java/*"
        subprocess.run(["java", "-cp", cp, "org.jf.baksmali.Main", "d", "-o", tmp, source], check=True)
        files = sorted(Path(tmp).rglob("*.smali"))
        if not files:
            raise ValueError("empty health disassembly")
        check_receiver((Path(tmp)/"p/b.smali").read_text())
        return dict(summarize((p.read_text() for p in files), missing), callbacks=callbacks(Path(tmp), False))


def protected_sites(body, target, operation=None):
    """Match half-open baksmali try regions, including catch-all cleanup."""
    lines = [line.strip() for line in body.splitlines()]
    labels = {line: i for i, line in enumerate(lines) if line.startswith(":")}
    regions = []
    for line in lines:
        if not line.startswith(".catch"):
            continue
        match = re.fullmatch(r"\.catch(?:all| (L[^;]+;)) \{(:\w+) \.\. (:\w+)\} (:\w+)", line)
        if not match:
            raise ValueError("unrecognized catch directive")
        kind, start, end, handler = match.groups()
        if handler not in labels or labels[start] >= labels[end]:
            raise ValueError("invalid protected range")
        regions.append((labels[start], labels[end], kind or "catchall", handler))
    sites = []
    for i, line in enumerate(lines):
        op = line.partition(" ")[0]
        if operation is None:
            if not op.startswith("invoke-"):
                continue
        elif op != operation:
            continue
        if not (line.split()[-1] == target if "->" in target else target in line):
            continue
        handlers = [dict(type=t, label=h) for a, b, t, h in regions if a <= i < b]
        sites.append(dict(line=i+1, operation=op, handlers=handlers))
    if not sites:
        raise ValueError("missing startup edge "+target)
    return sites


def protection(files, sites):
    needed = {method for entries in sites.values() for entry in entries
              for method in entry["startup_path"] or []}
    methods = {}
    for source in files:
        owner = source.splitlines()[0].split()[-1]
        if not any(m.startswith(owner+"->") for m in needed):
            continue
        for body in re.findall(r"^\.method .*?^\.end method", source, re.M | re.S):
            key = owner+"->"+body.splitlines()[0].split()[-1]
            if key in needed:
                methods[key] = body
    result = []
    for target, entries in sorted(sites.items()):
        for entry in entries:
            route = entry["startup_path"]
            if not route:
                continue
            hops = []
            for i, method in enumerate(route):
                final = i == len(route)-1
                dest = target if final else route[i+1]
                matches = protected_sites(methods[method], dest, entry["operation"] if final else None)
                hops.append(dict(method=method, sites=matches))
            result.append(dict(target=target, hops=hops))
    return result


def callbacks(folder, donor):
    prefix = "Lcom/android/internal/app/IBatteryStats"
    pairs = [("u0/d", "u0/f", "Network", "registerBatteryStatsCallback", ")V"),
             ("p3/d", "p3/e", "Usage", "requestSemBatteryUsageStats", "J)V")] if donor else [
             ("K/e", "K/f", "", "registerBatteryStatsCallback", ")Z")]
    found = {}
    for stub, caller, kind, name, suffix in pairs:
        interface = prefix+kind+"Callback"
        superclass = interface+"$Stub;"
        method = prefix+";->"+name+"("+interface+";"+suffix
        lines = (folder/(caller+".smali")).read_text().splitlines()
        if (".super "+superclass not in (folder/(stub+".smali")).read_text().splitlines()
                or not any(s.strip().startswith("invoke-interface ") and s.endswith("}, "+method)
                           for s in lines)):
            raise ValueError("battery callback contract changed")
        found[superclass] = method
    return found
