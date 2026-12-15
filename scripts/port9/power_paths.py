"""Literal sysfs references in the M14 power stack and its resolved dependencies."""
import json
from pathlib import Path
import re
import sys

from native import inside

HAL = ("android.hardware.power.samsung-service", "android.hardware.usb@1.3-service.coral",
       "vendor.samsung.hardware.thermal@1.0-service", "vendor.samsung.hardware.health-service")
ROOTS = ["vendor:vendor/bin/hw/" + n for n in HAL] + [
    f"system:system/{abi}/lib{service}.ssrm.samsung.so"
    for abi in ("lib", "lib64") for service in ("devicehealth", "cfms")]
SYSFS = re.compile(rb"/sys/[A-Za-z0-9_./%:+-]+")


def closure(nodes, roots):
    pending = list(roots)
    seen = set()
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(nodes[name]["edges"].values())
    return sorted(seen)


def scan(target, framework, apex, graph):
    if graph["missing"] or graph["unresolved"]:
        raise ValueError("incomplete native graph")
    folders = {"system": framework/"system/system",
               "system_ext": framework/"system/system/system_ext",
               "odm": target/"odm", "vendor": target/"vendor",
               "art": apex/"com.android.art", "vndk": apex/"com.android.vndk.v33",
               "runtime": apex/"com.android.runtime", "tethering": apex/"com.android.tethering"}
    paths = {}
    for key in closure(graph["nodes"], ROOTS):
        source, rel = key.split(":", 1)[1].split("/", 1)
        base = folders[source]
        path = base / rel
        if not inside(path, base):
            raise ValueError(key)
        paths[key] = sorted({s.decode("ascii") for s in SYSFS.findall(path.read_bytes())})
    return paths


def compare(a, b):
    def refs(paths):
        return sorted(k for k, values in paths.items()
                      if any(v.startswith("/sys/bus/usb/devices") for v in values))

    return dict(scope="Literal paths only. Runtime construction and symlinks require device tracing.",
                stock_nodes=len(a), core_nodes=len(b), stock_usb=refs(a), core_usb=refs(b),
                roots={k: dict(added=sorted(set(b[k])-set(a[k])), removed=sorted(set(a[k])-set(b[k])),
                               shared=sorted(set(a[k]) & set(b[k]))) for k in ROOTS})


if __name__ == "__main__":
    root = Path(sys.argv[1])
    def read(tree, apex, name):
        return scan(root/"m14-tree", root/tree, root/apex, json.loads((root/name).read_text()))
    print(json.dumps(compare(read("m14-tree", "verified-apex-f", "elf-f.json"),
                             read("m17-fixed", "verified-core", "elf-core-v2.json")), indent=2))
