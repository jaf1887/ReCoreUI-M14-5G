"""Estimate unmodified Core image fit from two verified logical.py layouts."""
import json
import sys
from pathlib import Path


def estimate(target, donor):
    parts = target["partitions"]
    required = {"system", "product", "vendor", "odm", "vendor_dlkm", "system_dlkm"}
    if not required <= parts.keys() or "system_ext" in donor["partitions"].keys() - parts.keys():
        raise ValueError("review partition layout")
    group = parts["system"]["group"]
    if any(p["group"] != group for p in parts.values()):
        raise ValueError("multiple groups require separate budgets")
    limit, = [g["maximum"] for g in target["groups"] if g["name"] == group]
    align = target["alignment"]
    if min(limit, align) <= 0 or limit > target["capacity"]:
        raise ValueError("invalid group or alignment")
    images = {}
    for name in sorted(parts):
        use_primary = name in {"system", "system_ext", "product"}
        source = (donor if use_primary else target)["partitions"][name]
        size = source["bytes"]
        if size <= 0 or size % 512:
            raise ValueError(name)
        images[name] = dict(role="primary" if use_primary else "target", bytes=size,
                            sha256=source["sha256"], delta=size - parts[name]["bytes"])
    total = sum(i["bytes"] for i in images.values())
    reserved = sum((i["bytes"] + align - 1) // align * align for i in images.values())
    return dict(images=images, group=group, limit=limit, remaining=limit-total,
                aligned_remaining=limit-reserved, scope="size estimate only")


if __name__ == "__main__":
    result = estimate(*(json.loads(Path(p).read_text()) for p in sys.argv[1:]))
    print(json.dumps(result, indent=2))
    sys.exit(2 if result["aligned_remaining"] < 0 else 0)
