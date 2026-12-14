"""Locate differences in raw Samsung CSC images without accepting any mismatch."""
import argparse
import hashlib
import json
from pathlib import Path

import avb_audit


def differences(f, d):
    if (d.hash_algorithm != "sha256" or d.data_block_size != 4096
            or d.hash_block_size != 4096 or d.image_size % 4096 or
            not 4096 < d.image_size <= 2**31 or d.tree_offset != d.image_size):
        raise ValueError("unsupported CSC image geometry")
    blocks = d.image_size // 4096
    sizes = []
    count = blocks
    while count > 1:
        count = (count + 127) // 128
        sizes.append(count * 4096)
    if sum(sizes) != d.tree_size:
        raise ValueError("unexpected tree dimensions")
    f.seek(d.tree_offset)
    expected = d.root_digest
    for size in reversed(sizes):
        level = f.read(size)
        if len(level) != size:
            raise ValueError("short hash tree")
        for i in range(size // 4096):
            h = hashlib.sha256(d.salt + level[i*4096:(i+1)*4096]).digest()
            if h != expected[i*32:(i+1)*32]:
                raise ValueError("stored tree inconsistent with descriptor")
        expected = level
    f.seek(0)
    bad = []
    for i in range(blocks):
        data = f.read(4096)
        if len(data) != 4096:
            raise ValueError("truncated image")
        if hashlib.sha256(d.salt + data).digest() != expected[i*32:(i+1)*32]:
            bad.append(i)
    return dict(blocks=blocks, mismatches=bad)


def audit(avb, path):
    image = avb.ImageHandler(str(path), read_only=True)
    footer, header, descriptors, _ = avb.Avb()._parse_image(image)
    image.seek(footer.vbmeta_offset)
    blob = image.read(header.SIZE + header.authentication_data_block_size +
                      header.auxiliary_data_block_size)
    if not header.public_key_size or not avb.verify_vbmeta_signature(header, blob):
        raise ValueError("embedded signature failure")
    if len(descriptors) != 1 or descriptors[0].partition_name != path.stem:
        raise ValueError("unexpected partition")
    with path.open("rb") as f:
        return differences(f, descriptors[0])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("avbtool", type=Path)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    tool = avb_audit.load(args.avbtool)
    result = {part: audit(tool, args.directory / (part+".img")) for part in ("prism", "optics")}
    print(json.dumps(result, indent=2))
    if any(item["mismatches"] for item in result.values()):
        raise SystemExit(1)
