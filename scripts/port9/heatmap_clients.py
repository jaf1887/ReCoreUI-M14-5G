"""Offline inventory of direct battery heatmap references in APKs and init."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

NAMES = ("batt_ECT", "batt_heatmap", "batt_LSAC", "detailed_heatmap", "heatmap_to_cycle",
         "ect_output.json", "hmap_logging_control", "hmap_logging_data", "FactoryApp/heatmap",
         "FactoryApp/dsoh", "FactoryApp/bsoh", "FactoryApp/batt_full_status_usage")
TOKENS = {name: (name.encode(), name.encode("utf-16le")) for name in NAMES}


def scan(data):
    return [name for name, forms in TOKENS.items() if any(f in data for f in forms)]


def apk(path, counts):
    hits = {}
    with ZipFile(path) as archive:
        for entry in archive.infolist():
            kind = ("dex" if re.fullmatch(r"classes[0-9]*\.dex", entry.filename) else
                    "elf" if entry.filename.endswith(".so") else
                    "resources" if entry.filename == "resources.arsc" else None)
            if not kind:
                continue
            counts[kind] += 1
            data = archive.read(entry)
            if kind == "dex" and not data.startswith(b"dex\n"):
                raise ValueError("invalid DEX in "+path.name)
            found = scan(data)
            if found:
                hits[entry.filename] = found
    return hits


def inventory(tree):
    counts = Counter()
    hits, actions = {}, {}
    for part in ("system", "product", "vendor", "odm"):
        base = tree/part
        if not base.is_dir():
            raise ValueError("missing "+part)
        for path in sorted(base.rglob("*.apk")):
            if path.is_symlink() or not path.is_file():
                continue
            counts["apk"] += 1
            found = apk(path, counts)
            if found:
                hits[str(path.relative_to(tree))] = found
        for path in sorted(base.rglob("*.rc")):
            if path.is_symlink() or not path.is_file():
                continue
            counts["rc"] += 1
            lines = [line.partition("#")[0].strip() for line in path.read_bytes().decode(errors="replace").splitlines()]
            matched = [line for line in lines if scan(line.encode())]
            if matched:
                actions[str(path.relative_to(tree))] = matched
    return dict(counts=dict(counts), apk_references=hits, init_actions=actions)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    trees = [Path(sys.argv[1])/name for name in ("m14-tree", "m17-fixed")]
    with ProcessPoolExecutor(max_workers=2) as pool:
        result = dict(zip([p.name for p in trees], pool.map(inventory, trees)))
    print(json.dumps(result, indent=2))
