"""Static ELF dependency inventory. Never invoke target executables or ldd."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

MACHINES = {(1, 40): "lib", (2, 183): "lib64"}


def architecture(header):
    if len(header) < 20 or header[:4] != b"\x7fELF" or header[5:7] != b"\x01\x01":
        raise ValueError("expected little endian ELF")
    key = header[4], int.from_bytes(header[18:20], "little")
    if key not in MACHINES:
        raise ValueError("unsupported machine or ELF class")
    return MACHINES[key]


def symbols(text):
    imports, exports, unversioned = set(), set(), set()
    if "Symbol table '.dynsym'" not in text:
        raise ValueError("no dynamic symbol table")
    for line in text.splitlines():
        fields = line.replace("<OS specific>: 10", "IFUNC").split()
        if len(fields) < 8 or not fields[0].endswith(":") or fields[4] not in ("GLOBAL", "WEAK"):
            continue
        name = fields[7]
        if fields[6] == "UND":
            if fields[4] != "WEAK":
                imports.add(name)
        elif fields[5] in ("DEFAULT", "PROTECTED"):
            if "@" not in name:
                unversioned.add(name)
            exports.add(name.replace("@@", "@"))
            if "@@" in name:
                exports.add(name.partition("@@")[0])
    return imports, exports, unversioned, "Version definition section" in text


def unresolved(nodes, tables):
    missing, global_matches = {}, {}
    for key, row in nodes.items():
        pending = tables[key][0].copy()
        seen = {key}
        queue = list(row["edges"].values())
        while pending and queue:
            dep = queue.pop()
            if dep not in seen:
                seen.add(dep)
                pending.difference_update(tables[dep][1])
                queue.extend(nodes[dep]["edges"].values())
        for symbol in sorted(pending):
            base, sep, _ = symbol.partition("@")
            if not sep:
                continue
            # Bionic check_symbol_version accepts global definitions when
            # the provider has no version definitions. Record these separately.
            for dep in row["edges"].values():
                if not tables[dep][3] and base in tables[dep][2]:
                    global_matches.setdefault(key, {})[symbol] = dep
                    pending.remove(symbol)
                    break
        if pending:
            missing[key] = sorted(pending)
    return missing, global_matches


def inspect(path):
    with path.open("rb") as f:
        abi = architecture(f.read(20))
    text = subprocess.check_output(["readelf", "-dW", "--dyn-syms", "--version-info", str(path.resolve())],
                                   env={**os.environ, "LC_ALL": "C"}, text=True)
    names = re.findall(r"\(NEEDED\).*?\[(.*?)\]", text)
    if any(not re.fullmatch(r"[\w.+@-]+\.so", name) for name in names):
        raise ValueError("unexpected dependency in " + path.name)
    return abi, sorted(set(names)), symbols(text)


def inside(path, root):
    return not path.is_symlink() and path.is_file() and path.resolve().is_relative_to(root.resolve())


def resolve(name, abi, namespace, roots, public):
    runtime = roots["runtime"] / abi / "bionic" / name
    if (name in ("libdl.so", "libm.so", "libc.so") or (namespace == "system" and name == "libdl_android.so")) and inside(runtime, roots["runtime"]):
        return "runtime", runtime
    if namespace == "system":
        search = ["system", "system_ext", "art"]
        if name == "libcom.android.tethering.connectivity_native.so" and "tethering" in roots:
            search.append("tethering")
    else:
        search = ["odm", "vendor", "vndk"]
        if name in public:
            search.append("system")
    for source in search:
        path = roots[source] / abi / name
        if inside(path, roots[source]):
            return source, path
    if namespace == "vendor":
        for source in ("odm", "vendor"):
            path = roots[source] / abi / "hw" / name
            if inside(path, roots[source]):
                return source, path
    return None


def graph(target, framework, apex):
    roots = {"vendor": target/"vendor", "odm": target/"odm",
             "system": framework/"system/system", "system_ext": framework/"system/system/system_ext",
             "vndk": apex/"com.android.vndk.v33", "runtime": apex/"com.android.runtime",
             "art": apex/"com.android.art", "tethering": apex/"com.android.tethering"}
    lists = [roots["vndk"]/"etc/llndk.libraries.33.txt", roots["system"]/"etc/llndk.libraries.txt"]
    public = set.intersection(*(set(path.read_text().splitlines()) for path in lists))
    queue = []
    for path in sorted((roots["vendor"]/"bin/hw").glob("*")):
        if inside(path, roots["vendor"]):
            with path.open("rb") as f:
                if f.read(4) == b"\x7fELF":
                    queue.append(("vendor", "vendor", path, None))
    if not queue:
        raise ValueError("no target HAL executables")
    services = len(queue)
    for name in ("libdevicehealth.ssrm.samsung.so", "libcfms.ssrm.samsung.so"):
        for abi in ("lib64", "lib"):
            path = roots["system"]/abi/name
            if not inside(path, roots["system"]):
                raise ValueError("review missing SSRM library " + str(path))
            queue.append(("system", "system", path, abi))
    nodes, missing, cache, tables = {}, [], {}, {}

    def label(namespace, source, path):
        return namespace + ":" + source + "/" + str(path.relative_to(roots[source]))

    while queue:
        space, source, path, expected = queue.pop()
        key = label(space, source, path)
        if path not in cache:
            cache[path] = inspect(path)
        abi, needs, tables[key] = cache[path]
        if expected and abi != expected:
            raise ValueError("wrong ELF class " + key)
        if key in nodes:
            continue
        edges = {}
        for name in needs:
            provider = resolve(name, abi, space, roots, public)
            if provider is None:
                missing.append([key, name])
                continue
            scope, library = provider
            next_space = "system" if scope in ("system", "system_ext", "runtime", "art", "tethering") else "vendor"
            edges[name] = label(next_space, scope, library)
            queue.append((next_space, scope, library, abi))
        nodes[key] = dict(abi=abi, edges=edges)
    absent, global_matches = unresolved(nodes, tables)
    return dict(services=services, unique_elfs=len(cache), missing=sorted(missing), nodes=nodes,
                strong_imports=sum(len(t[0]) for t in tables.values()),
                unresolved=absent, global_matches=global_matches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("target", "framework", "apex"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = graph(args.target, args.framework, args.apex)
    print(json.dumps(result, sort_keys=True, indent=2))
    if result["missing"] or result["unresolved"]:
        raise SystemExit(1)
