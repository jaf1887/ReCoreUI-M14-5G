"""Read-only DZI1 first-stage, recovery and CSC chain checks."""
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

import avb_audit
import csc_check

PARTS = {"prism": 2, "optics": 3}
PINS = {
    "vendor_boot": "17e7b5ab8d5b4ec7698f680b83309ae22be4fc8bd0df4ee2f58a02bfa3aae6c2",
    "recovery": "45257eb62557e5747d983f8f0f1c61037f8017fa64d578bf75e53fa9332d5e79",
    "vbmeta": "401d743e37ea89aad7f799abf8c1e7d81a463f46f503a5bef1cf669fbe4c191a",
}


def mounts(text, recovery=False):
    result = {}
    for line in text.splitlines():
        fields = line.partition("#")[0].split()
        for name in PARTS:
            source, dest = "/dev/block/by-name/"+name, "/"+name
            if source not in fields[:1] and dest not in fields[1:2]:
                continue
            flags = ["defaults", "recoveryonly"] if recovery else ["ro,barrier=1", "nofail,avb,first_stage_mount"]
            if name in result or fields != [source, dest, "ext4", *flags]:
                raise ValueError("unexpected CSC mount "+name)
            result[name] = flags
    if result.keys() != PARTS.keys():
        raise ValueError("missing CSC mount")
    return result


def fragment(image, recovery=False):
    if recovery:
        kernel, _, size, _, _, _, _, page, version = struct.unpack_from("<9I", image, 8)
        if image[:8] != b"ANDROID!" or (page, version) != (4096, 2):
            raise ValueError("expected DZI1 recovery v2")
        start = page + ((kernel+page-1)//page)*page
    else:
        version, page, _, _, total = struct.unpack_from("<5I", image, 8)
        header, dtb, _, length, count, stride = struct.unpack_from("<IIQIII", image, 2096)
        if image[:8] != b"VNDRBOOT" or (version, page, header, length, count, stride) != (4,4096,2128,216,2,108):
            raise ValueError("expected DZI1 vendor_boot v4")
        table = page + sum((n+page-1)//page*page for n in (total, dtb))
        entries = [struct.unpack_from("<III", image, table+i*stride) for i in range(count)]
        (size, offset, kind), (second, other, other_kind) = entries
        if (offset, kind, other, other_kind, size+second) != (0, 1, size, 3, total):
            raise ValueError("unexpected platform or DLKM fragment")
        start = page
    data = image[start:start+size]
    if len(data) != size or not data.startswith(bytes.fromhex("02214c18")):
        raise ValueError("invalid LZ4 ramdisk")
    return subprocess.check_output(["lz4", "-dc"], input=data)


def member(data, name):
    listing = subprocess.check_output(["cpio", "--quiet", "-it"], input=data).decode().splitlines()
    if listing.count(name) != 1:
        raise ValueError("missing or duplicate "+name)
    return subprocess.check_output(["cpio", "--quiet", "-i", "--to-stdout", name], input=data).decode()


def audit(root):
    folder = root/"avb-raw"
    tool = avb_audit.load(root/"avbtool.py")
    for name, pin in PINS.items():
        if hashlib.sha256((folder/(name+".img")).read_bytes()).hexdigest() != pin:
            raise ValueError("unexpected binary F input "+name)
    image = tool.ImageHandler(str(folder/"vbmeta.img"), read_only=True)
    _, header, descriptors, _ = tool.Avb()._parse_image(image)
    if header.flags or not tool.verify_vbmeta_signature(header, (folder/"vbmeta.img").read_bytes()):
        raise ValueError("root signature or flags")
    checks = {}
    for name, location in PARTS.items():
        chain, = [d for d in descriptors if isinstance(d, tool.AvbChainPartitionDescriptor)
                  and d.partition_name == name]
        if chain.rollback_index_location != location or chain.flags:
            raise ValueError("unexpected chain descriptor "+name)
        path = folder/(name+".img")
        child = tool.ImageHandler(str(path), read_only=True)
        footer, ch, _, _ = tool.Avb()._parse_image(child)
        child.seek(footer.vbmeta_offset+ch.SIZE+ch.authentication_data_block_size+ch.public_key_offset)
        if ch.flags or child.read(ch.public_key_size) != chain.public_key:
            raise ValueError("CSC chain mismatch")
        checks[name] = dict(location=location, **csc_check.audit(tool, path))
    for name in ("vendor_boot", "recovery"):
        desc, = [d for d in descriptors if isinstance(d, tool.AvbHashDescriptor) and d.partition_name == name]
        if not desc.verify(str(folder), ".img", {}, image, False):
            raise ValueError("unsigned input "+name)
    vendor = fragment((folder/"vendor_boot.img").read_bytes())
    recovery = fragment((folder/"recovery.img").read_bytes(), True)
    table = "fstab.s5e8535"
    normal = mounts((root/"m14-tree/vendor/etc"/table).read_text())
    for name in (table, "first_stage_ramdisk/"+table):
        if mounts(member(vendor, name)) != normal:
            raise ValueError("vendor and first-stage fstab disagree")
    rescue = mounts(member(recovery, "system/etc/recovery.fstab"), True)
    scripts = [(root/t/"system/system/etc/init/scs.rc").read_bytes() for t in ("m14-tree", "m17-fixed")]
    if scripts[0] != scripts[1] or scripts[0].splitlines().count(b"import /prism/etc/init/init.rc") != 1:
        raise ValueError("CSC import mismatch")
    return dict(chain=checks, normal=normal, recovery=rescue, scs_sha256=hashlib.sha256(scripts[0]).hexdigest(),
                external_trust_anchor=False, rollback_approved=False)


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        report = audit(Path(sys.argv[1]).resolve(strict=True))
    print(json.dumps(report, indent=2))
    if any(item["mismatches"] for item in report["chain"].values()):
        sys.exit(2)
