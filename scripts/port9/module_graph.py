"""DZI1 kernel module graph and module-to-module version checks. Never load code."""
from hashlib import sha256
from fnmatch import fnmatchcase
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

from csc_mounts import PINS

BOOST = "input_booster_lkm.ko"


def key(name):
    return Path(name).name.removesuffix(".ko").replace("-", "_")


def schedule(order, hard, dep):
    if len(order) != len(set(order)) or set(order) != set(hard) or set(dep) != set(hard):
        raise ValueError("module inventory disagreement")
    plan = []
    seen = set()
    for name in order:
        # Android libmodprobe processes each modules.dep chain in reverse.
        for module in [*reversed(dep[name]), name]:
            if module not in hard or not hard[module] <= seen:
                raise ValueError("missing or misordered prerequisite for "+module)
            if module not in seen:
                plan.append(module)
                seen.add(module)
    return plan


def soft_dependencies(lines, known):
    missing = []
    for line in lines:
        row = line.partition("#")[0].strip()
        if not row:
            continue
        tag, owner, rest = row.split(None, 2)
        if tag != "softdep" or key(owner) not in known:
            raise ValueError("invalid soft dependency owner")
        direction = None
        for item in re.sub(r"(pre:|post:)", r" \1 ", rest).split():
            if item in ("pre:", "post:"):
                direction = item[:-1]
            elif direction is None:
                raise ValueError("unknown soft dependency direction")
            elif key(item) not in known:
                missing.append([owner, direction, item])
    return missing


def version_table(raw):
    if not raw or len(raw) % 64:
        raise ValueError("invalid arm64 modversion table")
    result = {}
    for crc, field in struct.iter_unpack("<Q56s", raw):
        text, zero, _ = field.partition(b"\0")
        if not text or not zero or text in result or crc > 0xffffffff:
            raise ValueError("invalid module version entry")
        result[text] = crc
    return result


def versions(path):
    raw = path.read_bytes()
    if raw[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<HH", raw, 16) != (1, 183):
        raise ValueError("expected AArch64 relocatable ELF")
    offset = struct.unpack_from("<Q", raw, 40)[0]
    stride, count, strings = struct.unpack_from("<HHH", raw, 58)
    if stride != 64 or strings >= count or offset+stride*count > len(raw):
        raise ValueError("invalid module section table")
    def section(i):
        start, length = struct.unpack_from("<QQ", raw, offset+stride*i+24)
        if start+length > len(raw):
            raise ValueError("truncated section")
        return raw[start:start+length]
    names = section(strings)
    rows = [section(i) for i in range(count) if names.startswith(
        b"__versions\0", struct.unpack_from("<I", raw, offset+stride*i)[0])]
    if len(rows) != 1:
        raise ValueError("missing or ambiguous __versions in "+path.name)
    return version_table(rows[0])


def kernel_versions(image):
    # DZI1 only. Offsets relative to the arm64 Image inside the pinned v4 boot.
    # Two contiguous sorted PREL32 symbol arrays followed by 32-bit CRCs.
    raw = image[4096:4096+struct.unpack_from("<I", image, 8)[0]]
    start, end = 0x1b64038, 0x1b7bbdc
    names = []
    for entry in range(start, end, 12):
        address = entry+4+struct.unpack_from("<i", raw, entry+4)[0]
        if not end < address < len(raw):
            raise ValueError("kernel export name outside table")
        name, zero, _ = raw[address:address+256].partition(b"\0")
        if not zero or not re.fullmatch(rb"[a-zA-Z0-9_]+", name):
            raise ValueError("malformed kernel symbol")
        names.append(name)
    boundaries = [b for a, b in zip(names, names[1:]) if a >= b]
    if len(set(names)) != 8099 or boundaries != [b"___update_load_avg"]:
        raise ValueError("unexpected DZI1 export layout")
    return dict(zip(names, struct.unpack_from(f"<{len(names)}I", raw, end)))


def crc_edges(paths, hard, kernel):
    exported = {}
    table = subprocess.check_output(["nm", "-A", "--defined-only", *paths])
    for line in table.splitlines():
        match = re.fullmatch(rb"(.+?):([0-9a-fA-F]+) A __crc_(\S+)", line)
        if match:
            owner, value, symbol = match.groups()
            if symbol in exported:
                raise ValueError("ambiguous module export")
            exported[symbol] = key(owner.decode()), int(value, 16)
    counts = {}
    external = {}
    kernel_imports = 0
    strong = {str(p).encode(): set() for p in paths}
    for row in subprocess.check_output(["nm", "-A", "-u", *paths]).splitlines():
        filename, info = row.rsplit(b":", 1)
        kind, name = info.split()
        if kind == b"U":
            strong[filename].add(name)
    for path in paths:
        owner = key(path.name)
        entries = versions(path)
        if not strong[str(path).encode()] or strong[str(path).encode()] - entries.keys():
            raise ValueError("unversioned or missing strong imports for "+owner)
        for symbol, value in entries.items():
            if symbol not in exported:
                if kernel.get(symbol) != value:
                    raise ValueError("missing kernel export or CRC mismatch for "+owner)
                external[symbol] = value
                kernel_imports += 1
                continue
            provider, expected = exported[symbol]
            if expected != value or provider not in hard[owner]:
                raise ValueError("unexpected module provider or CRC for "+owner)
            counts[owner, provider] = counts.get((owner, provider), 0)+1
    return dict(imports_checked=sum(counts.values()), provider_edges=len(counts),
                strong_imports=sum(map(len, strong.values())),
                kernel_imports_checked=kernel_imports, distinct_kernel_symbols=len(external),
                edges_without_version_match=sorted([a, b] for a in hard for b in hard[a] if (a,b) not in counts))


def ramdisk(root):
    image = (root/"boot-f/vendor_boot.img").read_bytes()
    if sha256(image).hexdigest() != PINS["vendor_boot"]:
        raise ValueError("unexpected vendor_boot")
    total = struct.unpack_from("<I", image, 24)[0]
    dtb = struct.unpack_from("<I", image, 2100)[0]
    table = 4096+sum((n+4095)//4096*4096 for n in (total, dtb))
    size, start, kind = struct.unpack_from("<III", image, table+108)
    if kind != 3 or size+start != total:
        raise ValueError("unexpected DLKM fragment")
    archive = subprocess.check_output(["lz4", "-dc"], input=image[4096+start:4096+total])
    if sha256(archive).hexdigest() != "4231fd4572b41520d3b616cf713b7bbd55cded321888d77d095a250f9624b7f7":
        raise ValueError("unexpected DLKM content")
    return archive


def audit(root, tmp):
    archive = ramdisk(root)
    subprocess.run(["cpio", "-id", "--quiet", "--no-absolute-filenames", "--no-preserve-owner",
                    "lib/modules/*.ko", "lib/modules/modules.*"], input=archive, cwd=tmp, check=True)
    base = tmp/"lib/modules"
    order = (base/"modules.load").read_text().split()
    if len(order) != 296 or sorted(order) != sorted(p.name for p in base.glob("*.ko")):
        raise ValueError("unexpected DZI1 inventory")
    dep = {}
    for row in (base/"modules.dep").read_text().splitlines():
        name, requires = row.split(":")
        if key(name) in dep:
            raise ValueError("duplicate modules.dep row")
        dep[key(name)] = list(map(key, requires.split()))
    late = root/"m14-tree/vendor_dlkm/lib/modules"
    if (late/"modules.load").read_text().split() != [BOOST] or sha256((late/BOOST).read_bytes()).hexdigest() != (
            "87daa0addea9a7cb935d5fd24ee88c0e83e96d6d88fccf36b6aa7e5ed868ce6b"):
        raise ValueError("unexpected vendor_dlkm")
    rc = (root/"m14-tree/vendor/etc/init/init.s5e8535.rc").read_text()
    if not re.search(r"^on early-init\n(?:[ \t]+.*\n)*?[ \t]+exec u:r:vendor_modprobe:s0 -- "
                     r"/vendor/bin/modprobe -a -d /vendor_dlkm/lib/modules input_booster_lkm\.ko$", rc, re.M):
        raise ValueError("missing early input booster")
    paths = [base/n for n in order]+[late/BOOST]
    def fields(field):
        rows = subprocess.check_output(["modinfo", "-F", field, *paths], text=True).splitlines()
        if len(rows) != len(paths):
            raise ValueError("ambiguous module metadata")
        return rows
    names = fields("name")
    if names != [key(p.name) for p in paths]:
        raise ValueError("module name mismatch")
    kernel = (root/"boot-f/boot.img").read_bytes()
    if sha256(kernel).hexdigest() != "c273ebc54038e9eb6cec23fd7d8c155dcd2579659fe6fa5ab5c5435a503ea865":
        raise ValueError("unexpected kernel")
    magic, = set(fields("vermagic"))
    if b"Linux version "+magic.split()[0].encode()+b" " not in kernel or "modversions" not in magic:
        raise ValueError("kernel release mismatch")
    hard = {n: {key(x) for x in line.split(",") if x} for n,line in zip(names, fields("depends"))}
    plan = schedule(names, hard, dict(dep, input_booster_lkm=[]))
    soft = soft_dependencies((base/"modules.softdep").read_text().splitlines(), set(dep))
    aliases = [line.removeprefix("alias ").rsplit(None, 1) for line in (base/"modules.alias").read_text().splitlines()
               if line.startswith("alias ")]
    matches = {n: [provider for pattern, provider in aliases if fnmatchcase(n, pattern)]
               for _, _, n in soft}
    return dict(vermagic=magic, module_count=len(plan), hard_edges=sum(map(len, hard.values())),
                soft_alias_matches=matches,
                later_providers=sum(names.index(d) > names.index(n) for n in hard for d in hard[n]),
                hard_dependency_plan=plan, soft_names_outside_load_list=soft,
                crc=crc_edges(paths, hard, kernel_versions(kernel)),
                physical_load_verified=False, kernel_export_crc_verified=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        result = audit(Path(sys.argv[1]).resolve(), Path(scratch))
    print(json.dumps(result, indent=2))
    if result["soft_names_outside_load_list"] or result["crc"]["edges_without_version_match"]:
        sys.exit(2)
