"""Read-only AVB consistency report for the binary F reference. No trust anchor."""
import hashlib
import json
import re
import sys
import types
from pathlib import Path

AOSP_SHA = "78a50c8620985709f2e131cf948dcd66ecc43f09ed735e09d75751a7e21e4eb8"


def load(path):
    code = path.read_bytes()
    if hashlib.sha256(code).hexdigest() != AOSP_SHA:
        raise ValueError("expected AOSP android-15.0.0_r1 avbtool.py")
    module = types.ModuleType("avbtool")
    exec(compile(code, str(path), "exec"), module.__dict__)
    return module


def inspect(avb, directory, name, results, expected=None):
    if not re.fullmatch("[a-zA-Z0-9_]+", name) or name in results:
        raise ValueError("ambiguous partition")
    image = avb.ImageHandler(str(directory / (name+".img")), read_only=True)
    footer, header, descriptors, _ = avb.Avb()._parse_image(image)
    image.seek(footer.vbmeta_offset if footer else 0)
    start = header.SIZE + header.authentication_data_block_size
    blob = image.read(start + header.auxiliary_data_block_size)
    at = start + header.public_key_offset
    key = blob[at:at+header.public_key_size]
    if (not key or (expected is not None and expected != key)
            or not avb.verify_vbmeta_signature(header, blob)):
        raise ValueError("AVB signature or chain key failure " + name)
    record = results[name] = dict(signature=True, flags=header.flags,
                                  rollback_index=header.rollback_index, checks={})
    for d in descriptors:
        if not isinstance(d, (avb.AvbHashDescriptor, avb.AvbHashtreeDescriptor,
                              avb.AvbChainPartitionDescriptor)):
            continue
        part = d.partition_name
        if not re.fullmatch("[a-zA-Z0-9_]+", part) or part in record["checks"]:
            raise ValueError("ambiguous descriptor")
        if isinstance(d, avb.AvbChainPartitionDescriptor):
            inspect(avb, directory, part, results, d.public_key)
            continue
        record["checks"][part] = d.verify(str(directory), ".img", {}, image, False)


if __name__ == "__main__":
    tool = load(Path(sys.argv[1]))
    report = {}
    inspect(tool, Path(sys.argv[2]), "vbmeta", report)
    print(json.dumps(report, indent=2))
    if any(r["flags"] or not r["checks"] or not all(r["checks"].values())
           for r in report.values()):
        sys.exit(1)
