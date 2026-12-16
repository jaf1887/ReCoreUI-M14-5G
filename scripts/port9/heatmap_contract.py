"""Static DZK6 heatmap prerequisites. No execution of Samsung code."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

from authon import donor_ramdisk, module_entries
from module_graph import ramdisk

NODES = ("batt_battery_id", "batt_heatmap", "hmap_logging_control", "hmap_logging_data", "ect_output")


def providers(entries, expected):
    seen = set()
    result = {name: [] for name in NODES}
    for path, body in entries:
        if path in seen or not body.startswith(b"\x7fELF"):
            raise ValueError("ambiguous ramdisk module")
        seen.add(path)
        for name in NODES:
            if name.encode() in body and re.search(rb"(?<!\w)"+name.encode()+rb"\x00", body):
                result[name].append(path)
    if len(seen) != expected:
        raise ValueError("unexpected ramdisk count")
    return result


def callers(system):
    hits = []
    count = 0
    for part in (system, system/"system_ext"):
        for path in sorted((part/"framework").glob("*.jar")):
            if path.is_symlink():
                continue
            with ZipFile(path) as z:
                for item in z.infolist():
                    if re.fullmatch(r"classes[0-9]*\.dex", item.filename):
                        data = z.read(item)
                        if not data.startswith(b"dex\n"):
                            raise ValueError("invalid DEX")
                        count += 1
                        if b"heatmap" in data.lower():
                            hits.append(str(path.relative_to(system))+"!"+item.filename)
    if not count:
        raise ValueError("empty framework inventory")
    return dict(dex_entries=count, literal_hits=hits)


def model_branch(device):
    # DZK6 0xcd28..0xcedc. Return first branch destination only.
    if not re.fullmatch(r"[a-z0-9_]+", device):
        raise ValueError("unexpected device input")
    buf = device.encode()+bytes(8)
    word = int.from_bytes(buf[:4], "little")
    suffix = int.from_bytes(buf[4:6], "little")
    base = 0x71316d
    if word in (base | 0x20000, base):
        return 0xcf1c
    if word in (0x73326d, base+0x100):
        return 0xcf80
    if word == base | 0x200:
        return 0xcfec
    if word == 0x73343172 and not buf[4]:
        return 0xd044
    if word == 0x71326170 and not buf[4]:
        return 0xd05c
    if (word == 0x78373261 and suffix == 0x71) or word == 0x383161:
        return 0xd504
    if word == 0x78373261+0x20c and suffix == 0x71:
        return 0xcee0
    return 0xd0c8


def branches(text):
    rows = {}
    for line in text.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(.*)", line)
        if m:
            rows[int(m[1], 16)] = " ".join(m[2].split())
    for pc, operand in [(0xcc84, "<property_get@plt>"), (0xced8, "adrp x21, 0x19000"),
                        (0xcedc, "cbnz w15, 0xd0c8 "), (0xd0c8, "strb wzr, [x21, #0x28a]"),
                        (0xd0cc, "b 0xd14c "), (0xe050, "adrp x8, 0x19000"),
                        (0xe058, "ldrb w8, [x8, #0x28a]"), (0xe05c, "cmp w8, #0x1"),
                        (0xe060, "b.ne 0xe458 "), (0xe22c, "bl 0xb624 "), (0xe234, "mov w21, w0"),
                        (0xe24c, "cmp w21, #0x0"), (0xe250, "b.le 0xe584 "),
                        (0xe594, "b 0xe5a8 "), (0xe5a8, "<__android_log_print@plt>"),
                        (0xe5ec, "<__android_log_print@plt>"), (0xe5f0, "cbz x21, 0xe604 "),
                        (0x12440, "<open@plt>"), (0x1244c, "b.eq 0x12494 "),
                        (0x124cc, "b 0x1258c "), (0x1258c, "mov w0, #-0x1"),
                        (0xe490, "bl 0x123b4 "), (0xe498, "b.lt 0xe4ac "),
                        (0xe4a8, "str w0, [x8, #0x508]"), (0xe4c4, "bl 0x123b4 "),
                        (0xe4d0, "b.lt 0xe4e0 "), (0xe4dc, "str w0, [x21, #0x50c]"),
                        (0xe524, "ldr w5, [x21, #0x50c]"), (0xe538, "ldr w4, [x8, #0x508]"),
                        (0xf280, "<dlopen@plt>"), (0xf28c, "cbz x0, 0xf32c "),
                        (0xf32c, "<dlerror@plt>"), (0xf348, "b 0xf368 "),
                        (0xf368, "<__android_log_print@plt>")]:
        if operand not in rows.get(pc, ""):
            raise ValueError("unexpected heatmap instruction at "+hex(pc))


def efs_modes(text):
    result = []
    for line in text.splitlines():
        parts = line.partition("#")[0].split()
        if len(parts) == 3 and parts[0] == "chmod" and parts[2].startswith("/efs/"):
            if int(parts[1], 8) & 2:
                result.append(parts[2])
    return sorted(result)


def audit(root):
    a, b = root/"m14-tree/system/system", root/"m17-fixed/system/system"
    daemon = b/"bin/heatmap"
    rc = b/"etc/init/init.sec-heatmap.rc"
    data = daemon.read_bytes()
    if (hashlib.sha256(data).hexdigest() != "595cc3f7319e45751153fe846e400e62fc1bc3565537f062ebcc39f288fa8d50"
            or hashlib.sha256(rc.read_bytes()).hexdigest() != "71797a186c2c95f72a6768dcef0bcd67001f91ba0f08ebd4e962f9a2049b1bce"
            or (a/"bin/heatmap").exists() or (a/"etc/init/init.sec-heatmap.rc").exists()):
        raise ValueError("unreviewed service inventory")
    branches(subprocess.check_output(["llvm-objdump-23", "-d", "--no-show-raw-insn", daemon], text=True))
    libraries = sorted({v.decode() for v in re.findall(rb"[A-Za-z0-9_]+_G_[0-9.]+\.so(?=\0)", data)})
    if "ectcore_G_1.3.4.so" not in libraries:
        raise ValueError("unexpected algorithm names")
    target = providers(module_entries(ramdisk(root)), 296)
    donor = providers(module_entries(donor_ramdisk(root)), 293)
    models = {device: hex(model_branch(device)) for device in ("m14x", "a17x")}
    return dict(efs_other_write_requests=efs_modes(rc.read_text()),
                failed_open_skips_level_temperature_update=True,
                first_model_branch=models, framework=callers(b), target_module_literals=target, donor_module_literals=donor,
                absent_from_system_lib64=[x for x in libraries if not (b/"lib64"/x).is_file()],
                donor_only_names=[k for k in NODES if donor[k] and not target[k]],
                conditional_library_loading=True, runtime_verified=False)


if __name__ == "__main__":
    result = audit(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    if result["donor_only_names"] or result["efs_other_write_requests"]:
        sys.exit(2)
