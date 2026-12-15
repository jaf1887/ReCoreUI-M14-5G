"""Resolve ordinary allow/neverallow intersections in strict secilc diagnostics."""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

from policy_delta import conflicts


def parse(text, kind):
    m = re.fullmatch(r"\(" + kind + r" ([\w.]+) ([\w.]+) \(([\w.]+) \(([\w ]+)\)\)\)", text)
    if not m or m[2] in ("notself", "other"):
        raise ValueError("unsupported rule " + text)
    return m[1], m[2], m[3], set(m[4].split())


def expand(pair, members):
    a, b, cls, forbidden = parse(pair[0], "neverallow")
    c, d, obj, granted = parse(pair[1], "allow")
    if cls != obj or not forbidden & granted:
        raise ValueError("unmatched classes or permissions")
    sources = members[a] & members[c]
    if b == "self" or d == "self":
        targets = sources if b == d else sources & members[d if b == "self" else b]
        endpoints = ((s, s) for s in targets)
    else:
        targets = members[b] & members[d]
        endpoints = ((s, t) for s in sources for t in targets)
    rows = {(s, t, cls, perm) for s, t in endpoints for perm in forbidden & granted}
    if not rows:
        raise ValueError("empty intersection " + repr(pair))
    return rows


def report(root, mode, log):
    pairs = conflicts(root / log)[1]
    names = sorted({name for pair in pairs for rule in pair for name in rule.split()[1:3]} - {"self"})
    script = Path(__file__).resolve().with_name("policy_check.sh")
    output = subprocess.check_output(["bash", script, root, mode, "members"],
                                     input="\n".join(names) + "\n", text=True)
    members = {"self": set()}
    for line in output.splitlines():
        name, *types = line.split()
        if name in members or not types:
            raise ValueError("invalid expansion " + name)
        members[name] = set(types)
    if set(names) != members.keys() - {"self"}:
        raise ValueError("incomplete symbol table")
    return {pair: expand(pair, members) for pair in pairs}


def compare(stock14, stock17, trial):
    rows = [set().union(*d.values()) for d in (stock14, stock17, trial)]
    new = rows[2] - rows[0] - rows[1]
    novel_text = trial.keys() - stock14.keys() - stock17.keys()
    new_text_rows = set().union(*(trial[k] for k in novel_text))
    return dict(scope="Reported ordinary AV pairs only, no extended permissions or runtime verdict",
                totals=dict(zip(("stock14", "stock17", "trial"), map(len, rows))),
                trial_only=len(new), outside_stock14=len(rows[2] - rows[0]),
                outside_stock17=len(rows[2] - rows[1]),
                new_text_rows=len(new_text_rows), from_new_text=len(new & new_text_rows),
                from_shared_text_only=len(new - new_text_rows),
                by_class=Counter(r[2] for r in new), rows=sorted(new),
                new_text=[dict(rules=list(k), expanded=sorted(trial[k])) for k in sorted(novel_text)])


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    results = [report(root, mode, log) for mode, log in zip(
        ("stock14", "stock17", "trial"), sys.argv[2:], strict=True)]
    print(json.dumps(compare(*results), indent=2))
