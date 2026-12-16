"""Read-only AuthOn evidence from pinned stock images."""
import hashlib
import struct
import subprocess

from module_graph import ramdisk, BOOST


def modules(data):
    offset = 0
    hits = []
    count = 0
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
            return dict(count=count, authon_modules=sorted(hits))
        if name.endswith(b".ko\0"):
            count += 1
            if b"authon" in data[body:body+size].lower():
                hits.append(name[:-1].decode())
        offset = (body+size+3) & ~3


def scan(root):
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
    donor = subprocess.check_output(["lz4", "-dc"], input=image[4096+start:4096+total])
    boot = (root/"boot-f/boot.img").read_bytes()
    if hashlib.sha256(boot).hexdigest() != "c273ebc54038e9eb6cec23fd7d8c155dcd2579659fe6fa5ab5c5435a503ea865":
        raise ValueError("unexpected DZI1 boot")
    late = (root/"m14-tree/vendor_dlkm/lib/modules"/BOOST).read_bytes()
    return dict(dzi1=modules(ramdisk(root)), dzk6=modules(donor),
                dzi1_boot_literal=b"authon" in boot.lower(),
                dzi1_booster_literal=b"authon" in late.lower(),
                device_node_verified=False)
