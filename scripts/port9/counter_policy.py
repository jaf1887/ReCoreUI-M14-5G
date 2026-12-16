"""Offline stock and Core battery label checks. No EFS or sysfs access."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

DEVICE = "/devices/platform/samsung_mobile_device/samsung_mobile_device:battery/power_supply/battery/support_functions"
COUNTER = "/efs/FactoryApp/batt_full_status_usage"


def genfs(rows, name):
    matches = [(len(path), label) for path, label in rows if name.startswith(path)]
    if not matches:
        raise ValueError("no matching sysfs context")
    matches.sort(reverse=True)
    if len(matches) > 1 and matches[0][0] == matches[1][0]:
        raise ValueError("ambiguous sysfs context")
    return matches[0][1]


def labels(framework, hardware):
    sources = [(framework/"system/system", "plat"), (framework/"system/system/system_ext", "system_ext"),
               (framework/"product", "product"), (hardware/"vendor", "vendor"), (hardware/"odm", "odm")]
    paths = [part/"etc/selinux"/(name+"_file_contexts") for part, name in sources]
    if framework.name == "m14-tree" and not paths[2].exists():
        paths.pop(2)
    if not paths[-1].exists():
        paths.pop()
    with tempfile.NamedTemporaryFile() as tmp:
        tmp.write(b"\n".join(p.read_bytes() for p in paths))
        tmp.flush()
        def lookup(kind, *names):
            out = subprocess.check_output(["matchpathcon", "-n", "-f", tmp.name, "-m", kind, *names],
                                          text=True).splitlines()
            if len(out) != len(names) or any(not x.startswith("u:object_r:") for x in out):
                raise ValueError("missing counter label")
            return [x.split(":")[2] for x in out]
        battery, counter, mounted = lookup("file", "/sys/class/power_supply/battery/support_functions",
                                           COUNTER, "/mnt/vendor"+COUNTER)
        parent, other = lookup("dir", "/efs/FactoryApp", "/mnt/vendor/efs/FactoryApp")
        if counter != mounted or parent != other:
            raise ValueError("counter mount labels diverge")
        return battery, counter, parent


def inspect_counter(policy, framework, hardware, binary, fd=None):
    import setools
    battery, counter, parent = labels(framework, hardware)
    device = genfs([(g.path, str(g.context.type_)) for g in policy.genfscons() if g.fs == "sysfs"], DEVICE)
    checks = {}
    for label, kind, needed in [(battery, "file", "open read getattr"), (device, "file", "open read getattr"),
                                (counter, "file", "open read getattr write create setattr"),
                                (parent, "dir", "search write add_name")]:
        key = label+":"+kind
        if key in checks:
            continue
        helper = hardware.parent/"policy-tools/counter_access"
        checks[key] = sorted(subprocess.check_output(
            [helper, binary, label, kind, *needed.split()], text=True,
            pass_fds=() if fd is None else (fd,)).splitlines())
        if fd is None:
            permitted = set()
            for rule in setools.TERuleQuery(policy, ruletype=["allow"], source="system_server",
                                            target=label, tclass=[kind]).results():
                try:
                    rule.conditional
                except setools.exception.RuleNotConditional:
                    permitted.update(rule.perms)
            if checks[key] != sorted(set(needed.split()) - permitted):
                raise ValueError("policy reader disagreement "+key)
    return dict(class_label=battery, device_label=device, counter_label=counter, directory_label=parent,
                missing_unconditional=checks, runtime_verified=False)


def compare(stock, trial):
    from service_policy import PINS
    if set(stock) != set(PINS) or trial.get("strict_policy_verified") is not False:
        raise ValueError("incomplete comparison")
    row = trial["counter_probe"]
    if any(item != row for item in stock.values()):
        raise ValueError("counter policy divergence")
    if row != dict(class_label="sysfs_battery", device_label="sysfs_battery",
                   counter_label="app_efs_file", directory_label="app_efs_file",
                   missing_unconditional={"sysfs_battery:file": [], "app_efs_file:file": [],
                                          "app_efs_file:dir": []}, runtime_verified=False):
        raise ValueError("unexpected battery policy")


def heatmap_access(helper, binary, fd=None):
    result = {}
    for label, kind, needed in [("sysfs_battery", "file", "open read getattr write"),
                                ("sysfs_battery", "dir", "search"),
                                ("app_efs_file", "file", "open read write create getattr"),
                                ("app_efs_file", "dir", "search write add_name")]:
        absent = subprocess.check_output([helper, binary, "--heatmap", label, kind, *needed.split()],
                                         text=True, pass_fds=() if fd is None else (fd,))
        result[label+":"+kind] = sorted(absent.splitlines())
    return result


if __name__ == "__main__":
    import hashlib
    import setools
    from service_policy import PINS
    results = {}
    for tree, digest in PINS.items():
        base = Path(sys.argv[1])/tree
        binary = base/"odm/etc/selinux/precompiled_sepolicy"
        if hashlib.sha256(binary.read_bytes()).hexdigest() != digest:
            raise ValueError("stock policy changed")
        results[tree] = inspect_counter(setools.SELinuxPolicy(str(binary)), base, base, binary)
    if len(sys.argv) == 3:
        compare(results, json.loads(Path(sys.argv[2]).read_text()))
    print(json.dumps(results, indent=2))
