"""Compare textual assertion pairs across strict host compilations."""
from collections import Counter
import json
from pathlib import Path
import sys


def conflicts(path):
    lines = path.read_text().splitlines()
    if not lines or lines[-1] != "Failed to build policydb":
        raise ValueError("expected completed assertion failure " + path.name)
    pairs = set()
    count = 0
    rule = None
    for line in lines:
        if line.startswith(("neverallow check failed", "neverallowx check failed")):
            rule = None
            count += 1
        elif line.strip().startswith("(neverallow"):
            rule = line.strip()
        elif line.strip().startswith("(allow"):
            if not rule:
                raise ValueError("unpaired allow")
            pairs.add((rule, line.strip()))
    if not pairs or not count:
        raise ValueError("no assertion pairs")
    return count, pairs


def delta(stock14, stock17, trial):
    a, b, c = [conflicts(p) for p in (stock14, stock17, trial)]
    extra = sorted(c[1] - a[1] - b[1])
    return dict(assertions=dict(stock14=a[0], stock17=b[0], trial=c[0]),
                trial_unique_pairs=len(c[1]), new_pair_count=len(extra),
                frequent_new_allows=Counter(v for _, v in extra).most_common(10),
                new_pairs=extra, scope="Exact text only. Attribute expansion can differ.")


if __name__ == "__main__":
    print(json.dumps(delta(*map(Path, sys.argv[1:])), indent=2))
