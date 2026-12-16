"""Read-only stock service lookup comparison. Requires Ubuntu python3-setools."""
import hashlib
import json
from pathlib import Path
import sys

PINS = {"m14-tree": "f3542bfd9d668ea722b4e4c14278973d2470a1e6daff89caa2e13cbf45438ff5",
        "m17-fixed": "e9ee51dbb68b63b78fab64cfadc8cf7bbe6f77e7b82f58e75439a126bdec48ba"}
SERVICES = {"security.vaultkeeper": "ISehVaultKeeper", "security.engmode": "ISehEngmode",
            "tlc.iccc": "ISehIccc", "tlc.ucm": "ISehUcm"}


def label(lines, instance):
    matches = []
    for line in lines:
        fields = line.partition("#")[0].split()
        if fields and fields[0] == instance:
            if len(fields) != 2 or not fields[1].startswith("u:object_r:") or not fields[1].endswith(":s0"):
                raise ValueError("unexpected service label")
            matches.append(fields[1].split(":")[2])
    if len(matches) != 1 or not matches[0]:
        raise ValueError("ambiguous or absent service label "+instance)
    return matches[0]


def audit(root, tree):
    import setools
    base = root/tree
    binary = base/"odm/etc/selinux/precompiled_sepolicy"
    if hashlib.sha256(binary.read_bytes()).hexdigest() != PINS[tree]:
        raise ValueError("unknown stock SELinux policy")
    policy = setools.SELinuxPolicy(str(binary))
    results = {}
    for transport, prefix in (("hidl", "hwservice"), ("aidl", "service")):
        lines = (base/f"vendor/etc/selinux/vendor_{prefix}_contexts").read_text().splitlines()
        for service, interface in SERVICES.items():
            instance = "vendor.samsung.hardware."+service+(
                "::"+interface if transport == "hidl" else "."+interface+"/default")
            target = label(lines, instance)
            for domain in (["system_server", "scs", "sbauth"] if service == "security.vaultkeeper"
                           else ["system_server"]):
                rules = setools.TERuleQuery(policy, ruletype=["allow"], source=domain,
                                            target=target, tclass=[prefix+"_manager"], perms=["find"])
                sources = set()
                for rule in rules.results():
                    try:
                        rule.conditional
                    except setools.exception.RuleNotConditional:
                        sources.add(str(rule.source))
                results["/".join([domain, service, transport])] = dict(label=target,
                                                                       unconditional_sources=sorted(sources))
    return results


if __name__ == "__main__":
    rows = {t: audit(Path(sys.argv[1]), t) for t in PINS}
    print(json.dumps(dict(stock=rows, mixed_policy_verified=False, runtime_verified=False), indent=2))
    if any(not row["unconditional_sources"] for tree in rows.values() for row in tree.values()):
        sys.exit(2)
