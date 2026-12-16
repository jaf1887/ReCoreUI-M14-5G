"""Read-only comparison of DZI1 HIDL clients against DZK6 consumer link graphs."""
from pathlib import Path
import os
import re
import subprocess

from client_contract import CLIENTS, client_closure


def soname(path):
    text = subprocess.check_output(["readelf", "-dW", path], text=True,
                                   env={**os.environ, "LC_ALL": "C"})
    found = re.findall(r"\(SONAME\).*?\[(.*?)\]", text)
    if found != [path.name]:
        raise ValueError("unexpected SONAME for "+path.name)
    return found[0]


def route(old, new, dynamic):
    if old != new:
        return "different library name"
    if dynamic:
        return "dynamic lookup unverified"
    return "direct dependency"


def clean(result):
    return not (result["missing"] or result["unresolved_counts"] or result["global_matches"])


def compare(root, reports):
    target = root/"m14-tree/system/system"
    donor = root/"m17-fixed"
    system = donor/"system/system"
    apex = root/"verified-core"
    roots = dict(base=root, system=system, system_ext=system/"system_ext",
                 runtime=apex/"com.android.runtime", art=apex/"com.android.art",
                 tethering=apex/"com.android.tethering")
    consumers = reports["m17-fixed"]["consumers"]
    result = {}
    for abi in ("lib", "lib64"):
        for service, (old, new) in CLIENTS.items():
            hidl = reports["m14-tree"]["clients"][abi][service]["binding"]
            selected = {soname(target/abi/n): target/abi/n for n in (old, hidl)}
            soname(system/abi/new)
            rows = {}
            for rel, entry in sorted(consumers.items()):
                dynamic = new in entry["dynamic_path_candidates"]
                if entry["abi"] != abi or not (dynamic or new in entry["needed"]):
                    continue
                status = route(old, new, dynamic)
                row = dict(route=status)
                if status == "direct dependency":
                    original = client_closure(abi, donor/rel, {}, roots)
                    trial = client_closure(abi, donor/rel, selected, roots)
                    row.update(original=original, trial=trial,
                               symbols_resolved=clean(original) and clean(trial))
                rows[rel] = row
            if not rows:
                raise ValueError("no consumer found for "+abi+"/"+service)
            result[abi+"/"+service] = rows
    return dict(routes=result, runtime_verified=False, policy_verified=False,
                scope="Exact names only. No aliasing, library changes or service execution.")
