"""Compare declared HAL endpoints. Does not merge SKU overrides or emulate libvintf."""
import json
from pathlib import Path
import re
import sys

from vintf import scan


def endpoints(report):
    result = set()
    for d in report["declarations"]:
        fmt = d["format"]
        versions = d["versions"] or (["1"] if fmt == "aidl" else [])
        prefix = (d["name"], fmt, d["override"])
        for fq in d["fqnames"]:
            if fmt == "hidl":
                m = re.fullmatch(r"@(\d+\.\d+)::(.+/.+)", fq)
                if not m:
                    raise ValueError(fq)
                result.add((*prefix, m[1], m[2]))
            elif fmt == "aidl":
                for v in versions:
                    result.add((*prefix, v, fq))
            else:
                raise ValueError(fmt)
        for interface, instances in d["interfaces"].items():
            if not versions:
                raise ValueError("missing version " + d["name"])
            for instance in instances:
                for v in versions:
                    result.add((*prefix, v, interface + "/" + instance))
        if not d["interfaces"] and not d["fqnames"]:
            if not d["override"]:
                raise ValueError("empty " + d["name"])
            result.add((*prefix, "", ""))
    return result


def delta(target, donor):
    a, b = endpoints(target), endpoints(donor)
    return dict(common=len(a & b), target_only=sorted(a-b), donor_only=sorted(b-a),
                scope="Declarations including override markers, before SKU and runtime resolution")


if __name__ == "__main__":
    print(json.dumps(delta(*(scan(Path(p)) for p in sys.argv[1:])), indent=2))
