"""Compare stock init declarations with executable presence. No service execution."""
import hashlib
import json
from pathlib import Path
import sys

from authon import scan

NAMES = {"scs", "sbauth", "vaultkeeper", "vaultkeeper_hal", "vaultkeeper_aidl",
         "engmode_hal", "icccserv", "ucmtlc-hal-service", "tlc-ucm-hal-aidl"}
DAEMON = "7e6e08a57ce581674b8a66b59e9f26c1446106a494a2fb2f7ba1abf6957d9c13"


def parse(text, services, starts):
    current = event = None
    for raw in text.splitlines():
        parts = raw.partition("#")[0].split()
        if not parts:
            continue
        verb, *args = parts
        if verb in ("service", "on", "import"):
            current = event = None
            if verb == "service" and args[0] in NAMES:
                name, path = args[:2]
                if name in services or not path.startswith(("/system/bin/", "/vendor/bin/")) or ".." in path.split("/"):
                    raise ValueError("ambiguous service or unexpected path")
                current = services[name] = dict(path=path, disabled=False, oneshot=False, interfaces=[])
            elif verb == "on":
                event = " ".join(args)
        elif current is not None:
            if verb in ("disabled", "oneshot"):
                current[verb] = True
            elif verb == "class":
                current["classes"] = args
            elif verb == "interface":
                current["interfaces"].append(" ".join(args))
        elif event and verb in ("start", "exec_start") and args[0] in NAMES:
            starts.setdefault(args[0], []).append(dict(action=verb, trigger=event))


def inventory(system, vendor):
    services, starts = {}, {}
    for part in (system, system/"system_ext", vendor):
        for rc in sorted((part/"etc/init").glob("*.rc")):
            parse(rc.read_text(errors="replace"), services, starts)
    for name, row in services.items():
        _, partition, rel = row["path"].split("/", 2)
        path = (system if partition == "system" else vendor)/rel
        row["present"] = path.is_file() and not path.is_symlink()
        row["starts"] = starts.get(name, [])
        if row["present"]:
            data = path.read_bytes()
            if not data.startswith(b"\x7fELF"):
                raise ValueError("non-ELF service")
            row["sha256"] = hashlib.sha256(data).hexdigest()
    if services["vaultkeeper"].get("sha256") != DAEMON:
        raise ValueError("unreviewed VaultKeeper daemon")
    # Reviewed AArch64 call at 0x269c in the digest-pinned daemon only.
    daemon = (vendor/"bin/vaultkeeperd").read_bytes()
    if hashlib.sha256(daemon).hexdigest() != DAEMON or (
            daemon[0x1134:0x1157] != b"vendor.security.vaultkeeper.native\0" or
            daemon[0x15b9:0x15bb] != b"1\0"):
        raise ValueError("unexpected daemon property operands")
    if "sbauth" in services:
        if not services["sbauth"]["oneshot"] or b"/dev/AuthOn\0" not in (system/"bin/sbauth").read_bytes():
            raise ValueError("unexpected sbauth device reference")
    return services


def audit(root):
    a, b = root/"m14-tree", root/"m17-fixed"
    cases = {name: inventory(system/"system/system", vendor/"vendor")
             for name, system, vendor in (("stock14", a, a), ("stock17", b, b), ("core", b, a))}
    if "sbauth" in cases["stock14"] or not cases["core"]["sbauth"]["present"]:
        raise ValueError("unexpected sbauth inventory")
    for name, case in cases.items():
        required = {"scs", "vaultkeeper", "vaultkeeper_hal", "engmode_hal", "icccserv"}
        if name != "stock14":
            required.add("sbauth")
            if case["sbauth"]["starts"] != [dict(action="start", trigger="property:vendor.security.vaultkeeper.native=1")]*2:
                raise ValueError("unexpected sbauth trigger")
        if name == "stock17":
            required.update(("vaultkeeper_aidl", "tlc-ucm-hal-aidl"))
        else:
            required.add("ucmtlc-hal-service")
        if set(case) != required:
            raise ValueError("unexpected service declarations "+name)
        for service in ("vaultkeeper", "vaultkeeper_hal"):
            if not case[service]["disabled"] or case[service]["starts"] != [dict(action="start", trigger="late-fs")]:
                raise ValueError("unexpected VaultKeeper startup")
        missing = {k for k, row in case.items() if not row["present"]}
        expected = {"vaultkeeper_hal"} if name == "stock17" else set()
        if missing != expected:
            raise ValueError("unexpected executable coverage "+name)
    return dict(cases=cases, authon=scan(root), daemon_property_operand="vendor.security.vaultkeeper.native=1", runtime_registration_verified=False,
                scope="Selected system, system_ext and vendor etc/init RC files only")


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
