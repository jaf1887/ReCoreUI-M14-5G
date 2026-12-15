"""Offline client ABI comparison. Nothing is copied, renamed or loaded."""
from functools import lru_cache
import json
from pathlib import Path
import re
import sys

import native

CLIENTS = {
    "vaultkeeper": ("libvkmanager.so", "libvkmanager.so"),
    "engmode": ("lib.engmode.samsung.so", "lib.engmode.samsung.so"),
    "iccc": ("hidl_comm_iccc_client.so", "aidl_comm_iccc_client.so"),
    "ucm": ("libucm_tlc_hidl_api.so", "libucm_tlc_aidl_api.so"),
}
CONSUMERS = ("libvkjni.so", "lib.engmodejni.samsung.so", "libandroid_servers.so",
             "libucm_esecomm_adapter.so", "scs", "sbauth")
inspect = lru_cache(maxsize=None)(native.inspect)


def binding(names, service, transport):
    suffix = r"@\d+\.\d+" if transport == "hidl" else r"-V\d+-ndk"
    found = [n for n in names if re.fullmatch(
        r"vendor\.samsung\.hardware\.(?:tlc|security)\." + re.escape(service) + suffix + r"\.so", n)]
    if len(found) != 1:
        raise ValueError("ambiguous " + service + " binding")
    return found[0]


def client_closure(abi, start, selected, roots):
    nodes, missing, tables = {}, [], {}
    pending = [start]
    while pending:
        path = pending.pop()
        if path.name in nodes:
            if nodes[path.name]["origin"] != str(path.relative_to(roots["base"])):
                raise ValueError("ambiguous provider " + path.name)
            continue
        cls, needed, symbols = inspect(path)
        if abi != cls:
            raise ValueError("ELF class " + path.name)
        tables[path.name] = symbols
        edges = {}
        for name in needed:
            lib = selected.get(name)
            if lib is None:
                provider = native.resolve(name, abi, "system", roots, set())
                if not provider:
                    missing.append((path.name, name))
                    continue
                lib = provider[1]
            edges[name] = lib.name
            pending.append(lib)
        nodes[path.name] = dict(edges=edges, origin=str(path.relative_to(roots["base"])))
    unresolved, matches = native.unresolved(nodes, tables)
    return dict(libraries=len(nodes), missing=sorted(missing),
                unresolved_counts={k: len(v) for k, v in unresolved.items()},
                global_matches=sum(map(len, matches.values())))


def compare(root, abi, service):
    apex = root/"verified-core"
    target = root/"m14-tree/system/system"/abi
    system = root/"m17-fixed/system/system"
    roots = dict(base=root, system=system, system_ext=system/"system_ext",
                 runtime=apex/"com.android.runtime", art=apex/"com.android.art",
                 tethering=apex/"com.android.tethering")
    old, new = CLIENTS[service]
    source, donor = target/old, system/abi/new
    if not native.inside(source, target) or not native.inside(donor, system):
        raise ValueError("missing client")
    cls, old_needs, old_symbols = inspect(source)
    cls2, new_needs, new_symbols = inspect(donor)
    if cls != abi or cls2 != abi:
        raise ValueError("client ABI")
    hidl = binding(old_needs, service, "hidl")
    aidl = binding(new_needs, service, "aidl")
    if not native.inside(target/hidl, target) or not native.inside(system/abi/aidl, system):
        raise ValueError("missing binding")
    consumers = {}
    for name in CONSUMERS:
        path = system/(abi if name.endswith(".so") else "bin")/name
        if not native.inside(path, system):
            raise ValueError("missing " + name)
        bits, needs, symbols = inspect(path)
        if bits != abi or new not in needs:
            continue
        referenced = symbols[0] & new_symbols[1]
        consumers[name] = dict(overlap=len(referenced), absent_on_target=len(referenced-old_symbols[1]))
    return dict(target=old, donor=new, same_library_name=old == new, hidl=hidl, aidl=aidl,
                shared_exports=len(old_symbols[1] & new_symbols[1]),
                donor_only_exports=len(new_symbols[1]-old_symbols[1]), consumers=consumers,
                target_closure=client_closure(abi, source, {old: source, hidl: target/hidl}, roots))


if __name__ == "__main__":
    base = Path(sys.argv[1]).resolve()
    print(json.dumps({abi: {s: compare(base, abi, s) for s in CLIENTS}
                      for abi in ("lib", "lib64")}, indent=2))
