"""Read-only transport audit for the four DZI1/DZK6 VINTF differences."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import client_routes
from client_contract import CLIENTS, binding, inspect


def classify(text, service):
    slots = [s for s in text.splitlines() if re.search(r"\bR_(ARM|AARCH64)_JUMP_SLOT\b", s)]
    namespace = "vendor::samsung::hardware::"+("tlc" if service in ("ucm", "iccc") else "security")
    key = namespace+"::"+service+"::"
    hidl = any(key in s and "::getService(" in s for s in slots)
    aidl = any("aidl::"+key in s and "::fromBinder(" in s for s in slots)
    lookup = sorted({match for s in slots for match in
                     re.findall(r"\bAServiceManager_(getService|checkService|waitForService)\b", s)})
    if hidl == aidl or (aidl and not lookup):
        raise ValueError("ambiguous or incomplete service lookup for "+service)
    return ("aidl", lookup) if aidl else ("hidl", ["getService"])


def dispatch(path, service, abi):
    arch, needs, symbols = inspect(path)
    if arch != abi:
        raise ValueError("unexpected client architecture")
    raw = subprocess.check_output(["readelf", "-rW", path], env={**os.environ, "LC_ALL": "C"})
    text = subprocess.check_output(["c++filt"], input=raw.decode(), text=True)
    transport, lookup = classify(text, service)
    return dict(client=path.name, transport=transport, lookup=lookup,
                binding=binding(needs, service, transport),
                dynamic_loader=has_loader(symbols[0]))


def has_loader(imports):
    return {"dlopen", "dlsym"} <= {name.partition("@")[0] for name in imports}


def consumers(tree, clients):
    names = {row[k] for row in clients.values() for k in ("client", "binding")}
    literals = {n: n.encode()+b"\0" for n in names}
    result = {}
    for part in ("system/system", "product"):
        for path in sorted((tree/part).rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            with path.open("rb") as stream:
                if stream.read(4) != b"\x7fELF":
                    continue
                data = stream.read()
            hits = {n for n, token in literals.items() if token in data and n != path.name}
            if not hits:
                continue
            abi, needed, symbols = inspect(path)
            direct = hits.intersection(needed)
            dynamic = {n for n in hits-direct if b"/system/"+abi.encode()+b"/"+literals[n] in data
                       and has_loader(symbols[0])}
            if direct or dynamic:
                result[str(path.relative_to(tree))] = dict(abi=abi, needed=sorted(direct),
                                                          dynamic_path_candidates=sorted(dynamic))
    return result


def audit(root):
    reports = {}
    for index, tree in enumerate(("m14-tree", "m17-fixed")):
        base = root/tree
        clients = {abi: {key: dispatch(base/"system/system"/abi/pair[index], key, abi)
                         for key, pair in CLIENTS.items()} for abi in ("lib", "lib64")}
        for key in CLIENTS:
            if clients["lib"][key] != clients["lib64"][key]:
                raise ValueError("ABI-specific dispatch difference for "+key)
        reports[tree] = dict(clients=clients, consumers=consumers(base, clients["lib64"]))
    old, new = [v["clients"]["lib64"] for v in reports.values()]
    overlap = {}
    for abi in ("lib", "lib64"):
        dirs = [root/tree/"system/system"/abi for tree in reports]
        candidates = set((dirs[1]/"lib.engmodejni.samsung.so").read_bytes().split(b"\0"))
        target, donor = [{n.encode() for n in inspect(d/"lib.engmode.samsung.so")[2][1]}
                         for d in dirs]
        overlap[abi] = dict(matching_donor_exports=len(candidates & donor),
                            also_on_target=len(candidates & donor & target))
    differences = sorted(k for k in CLIENTS if old[k]["transport"] != new[k]["transport"])
    return dict(client_routes=client_routes.compare(root, reports), stock_pairs=reports, transport_changes=differences, engmode_literal_counts=overlap,
                runtime_verified=False,
                scope="Loose system and product ELFs only. A path plus loader imports is a candidate.")


if __name__ == "__main__":
    report = audit(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps(report, indent=2))
    if report["transport_changes"]:
        sys.exit(2)
