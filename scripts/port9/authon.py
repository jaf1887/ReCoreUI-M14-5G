"""Read-only AuthOn evidence from pinned stock images."""
import hashlib
import re
import struct
from zipfile import ZipFile
import subprocess

from board_trees import DTBO, nodes, table
from module_graph import ramdisk, BOOST


def module_entries(data):
    offset = 0
    while True:
        header = data[offset:offset+110]
        if len(header) != 110 or header[:6] != b"070701":
            raise ValueError("invalid newc header")
        size = int(header[54:62], 16)
        length = int(header[94:102], 16)
        start = offset+110
        name = data[start:start+length]
        body = (start+length+3) & ~3
        if not name.endswith(b"\0") or body+size > len(data):
            raise ValueError("truncated newc entry")
        if name == b"TRAILER!!!\0":
            return
        if name.endswith(b".ko\0"):
            yield name[:-1].decode(), data[body:body+size]
        offset = (body+size+3) & ~3


def modules(data):
    hits, status = [], []
    count = 0
    for name, payload in module_entries(data):
        count += 1
        if b"vk_key_status" in payload:
            status.append(name)
        if b"authon" in payload.lower():
            hits.append(name)
    return dict(count=count, authon_modules=sorted(hits), status_modules=sorted(status))


def declarations(archive, dtbo):
    load = subprocess.check_output(
        ["cpio", "-i", "--quiet", "--to-stdout", "lib/modules/modules.load"], input=archive)
    if not load.strip():
        raise ValueError("missing module load list")
    names = ("sec-auth-ds28e30", "sec-auth-sle956681")
    targets = {"samsung,"+name.replace("-", "_") for name in names}
    overlays = []
    for low, high, blob in table(dtbo):
        matches = {}
        for path, props in nodes(blob).items():
            for raw in props.get("compatible", b"").split(b"\0"):
                if raw.decode("ascii", "replace") in targets:
                    matches[path] = dict(compatible=raw.decode(),
                                         status=props.get("status", b"").rstrip(b"\0").decode())
        overlays.append(dict(low=low, high=high, nodes=matches))
    return dict(load=[name for name in names if name+".ko" in load.decode().split()],
                overlays=overlays)


def framework_paths(jar):
    paths = set()
    with ZipFile(jar) as archive:
        for item in archive.infolist():
            if re.fullmatch(r"classes[0-9]*\.dex", item.filename):
                data = archive.read(item)
                if not data.startswith(b"dex\n"):
                    raise ValueError("invalid framework dex")
                paths.update(re.findall(rb"/sys/class/power_supply/sec_auth(?:_2nd)?/[a-z0-9_]+(?=\x00)", data))
    if not paths:
        raise ValueError("missing battery service paths")
    return {path.decode() for path in paths}


def donor_ramdisk(root):
    image = subprocess.check_output(["lz4", "-dc", root/"m17-parts/AP/vendor_boot.img.lz4"])
    if hashlib.sha256(image).hexdigest() != "b9d63abbe19e7f311092ed2487c046543c0a43f3c22230acecfef3c8674797e2":
        raise ValueError("unexpected DZK6 vendor boot")
    # Pinned v4 image has two 108-byte records. DLKM is the second.
    total, = struct.unpack_from("<I", image, 24)
    dtb, = struct.unpack_from("<I", image, 2100)
    table = 4096+sum((n+4095)//4096*4096 for n in (total, dtb))
    size, start, kind = struct.unpack_from("<III", image, table+108)
    if kind != 3 or start+size != total:
        raise ValueError("unexpected DZK6 fragment")
    return subprocess.check_output(["lz4", "-dc"], input=image[4096+start:4096+total])


def scan(root):
    donor = donor_ramdisk(root)
    boot = (root/"boot-f/boot.img").read_bytes()
    if hashlib.sha256(boot).hexdigest() != "c273ebc54038e9eb6cec23fd7d8c155dcd2579659fe6fa5ab5c5435a503ea865":
        raise ValueError("unexpected DZI1 boot")
    late = (root/"m14-tree/vendor_dlkm/lib/modules"/BOOST).read_bytes()
    target = ramdisk(root)
    a = (root/"boot-f/dtbo.img").read_bytes()
    b = subprocess.check_output(["lz4", "-dc", root/"m17-parts/AP/dtbo.img.lz4"])
    if (hashlib.sha256(a).hexdigest() != DTBO or
            hashlib.sha256(b).hexdigest() != "0319495a2d3d79fe329dd1354ef8742bbe4bfccb153267258e7c1640c0aae0a9"):
        raise ValueError("unexpected stock overlay")
    old, new = (framework_paths(root/tree/"system/system/framework/services.jar")
                for tree in ("m14-tree", "m17-fixed"))
    return dict(shared_paths=len(old & new), added_paths=sorted(new-old), removed_paths=sorted(old-new),
                dzi1=modules(target), dzk6=modules(donor),
                target_declarations=declarations(target, a),
                donor_declarations=declarations(donor, b),
                dzi1_boot_literal=b"authon" in boot.lower(),
                dzi1_booster_literal=b"authon" in late.lower(),
                device_node_verified=False)
