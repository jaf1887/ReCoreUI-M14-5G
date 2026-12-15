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
    return dict(sites=result, callback_dispatch_candidate=routes[factory]+[register, "LK/f;->"+hook],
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
        return summarize((p.read_text() for p in files), missing)
