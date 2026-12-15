"""Verify consistency of the M17 logical descriptors. No external root of trust."""
import hashlib
import json
from pathlib import Path
import sys

from avb_audit import load

EXPECTED = {"system", "product", "vendor", "odm", "vendor_dlkm", "system_dlkm"}


def descriptors(tool, path):
    image = tool.ImageHandler(str(path), read_only=True)
    footer, header, entries, _ = tool.Avb()._parse_image(image)
    image.seek(footer.vbmeta_offset if footer else 0)
    start = header.SIZE + header.authentication_data_block_size
    data = image.read(start + header.auxiliary_data_block_size)
    pos = start + header.public_key_offset
    key = data[pos:pos + header.public_key_size]
    if not key or header.flags or not tool.verify_vbmeta_signature(header, data):
        raise ValueError("invalid vbmeta " + path.name)
    result = {}
    for d in entries:
        if isinstance(d, tool.AvbHashtreeDescriptor) and d.partition_name in EXPECTED:
            if d.partition_name in result or not d.root_digest or d.flags:
                raise ValueError("ambiguous or unsupported " + d.partition_name)
            result[d.partition_name] = d.encode()
    return hashlib.sha256(key).hexdigest(), result


def check(tool, directory):
    key, root = descriptors(tool, directory / "vbmeta.img")
    if root.keys() != EXPECTED or descriptors(tool, directory / "vbmeta_system.img") != (key, root):
        raise ValueError("inconsistent logical descriptors")
    for name, entry in root.items():
        if descriptors(tool, directory / (name + ".img")) != (key, {name: entry}):
            raise ValueError("footer mismatch " + name)
    return dict(embedded_key_sha256=key, descriptor_sha256={
        k: hashlib.sha256(v).hexdigest() for k, v in sorted(root.items())})


if __name__ == "__main__":
    print(json.dumps(check(load(Path(sys.argv[1])), Path(sys.argv[2])), indent=2))
