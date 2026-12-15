"""Compare a level 7 Samsung framework matrix with target IKCONFIG."""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from kernel_check import extract, parse


def rules(node):
    for cfg in node.findall("config"):
        k = cfg.findtext("key")
        v = cfg.find("value")
        if not k or not k.startswith("CONFIG_") or v is None:
            raise ValueError("bad config")
        if v.get("type") == "tristate" and v.text in ("y", "m", "n"):
            yield k, v.text
        elif v.get("type") == "string":
            yield k, json.dumps(v.text or "")
        else:
            raise ValueError("unknown rule " + k)


def compare(version, config, xml):
    root = ET.fromstring(xml)
    if root.tag != "compatibility-matrix" or root.get("type") != "framework" or root.get("level") != "7":
        raise ValueError("expected framework level 7")
    actual = parse(config)
    number = tuple(map(int, version.split(".")))
    groups = [k for k in root.findall("kernel") if k.get("level") == "7"
              and k.get("version", "").startswith("5.15.")]
    minima = {g.get("version") for g in groups}
    base = [g for g in groups if g.find("conditions") is None]
    if len(minima) != 1 or len(base) != 1 or not base[0].findall("config"):
        raise ValueError("ambiguous 5.15 requirements")
    minimum = minima.pop()
    required = list(rules(base[0]))
    count = len(required)
    for g in groups:
        cond = g.find("conditions")
        if cond is not None and all(actual.get(k, "n") == v for k, v in rules(cond)):
            required.extend(rules(g))
    return dict(version=version, minimum=minimum, version_ok=number[:2] == (5, 15)
                and number >= tuple(map(int, minimum.split("."))), base=count,
                conditional=len(required)-count,
                mismatches=[(k, v, actual.get(k, "n")) for k, v in required
                            if actual.get(k, "n") != v])


if __name__ == "__main__":
    boot, matrix = [Path(p).read_bytes() for p in sys.argv[1:]]
    result = compare(*extract(boot), matrix)
    result.update(boot_sha256=hashlib.sha256(boot).hexdigest(),
                  matrix_sha256=hashlib.sha256(matrix).hexdigest())
    print(json.dumps(result, indent=2))
    if result["mismatches"] or not result["version_ok"]:
        sys.exit(1)
