"""Read image signatures and normalise sparse logical images without mounting."""
import argparse
import json
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path


def identify(path):
    with path.open("rb") as f:
        b = f.read(8192)
    for offset, sig, kind in [(0, b"\x04\x22\x4d\x18", "lz4"),
                              (0, b"\x3a\xff\x26\xed", "sparse"),
                              (0, b"ANDROID!", "boot"), (0, b"VNDRBOOT", "vendor_boot"),
                              (0, b"AVB0", "vbmeta"), (4096, b"gDla", "super"),
                              (1024, b"\xe2\xe1\xf5\xe0", "erofs"),
                              (1080, b"\x53\xef", "ext4-family")]:
        if b.startswith(sig, offset):
            return kind
    return "unknown"


def normalise(src, dest, limit):
    if dest.exists():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        tmp = Path(td)
        if identify(src) == "lz4":
            compressed = src
            src = tmp / "uncompressed"
            with src.open("xb") as out, subprocess.Popen(
                    ["lz4", "-dc", str(compressed.resolve())], stdout=subprocess.PIPE) as p:
                total = 0
                for block in iter(lambda: p.stdout.read(1048576), b""):
                    total += len(block)
                    if total > limit:
                        p.kill()
                        raise ValueError("LZ4 exceeds capacity")
                    out.write(block)
                if p.wait():
                    raise ValueError("LZ4 failed")
        raw = tmp / "raw"
        if identify(src) == "sparse":
            with src.open("rb") as f:
                magic, major, minor, header, chunk, block, count, chunks, crc = struct.unpack(
                    "<I4H4I", f.read(28))
            size = block * count
            if major != 1 or not size or size > min(limit, shutil.disk_usage(tmp).free):
                raise ValueError("invalid sparse geometry or capacity")
            subprocess.run(["simg2img", str(src.resolve()), str(raw)], check=True)
            if raw.stat().st_size != size:
                raise ValueError("expanded size mismatch")
        elif 0 < src.stat().st_size <= limit:
            shutil.copyfile(src, raw)
        else:
            raise ValueError("invalid raw size")
        kind = identify(raw)
        if kind == "erofs":
            subprocess.run(["fsck.erofs", str(raw)], check=True)
        elif kind == "ext4-family":
            subprocess.run(["e2fsck", "-fn", str(raw)], check=True)
        elif kind not in ("super", "boot", "vendor_boot", "vbmeta"):
            raise ValueError("unrecognised image")
        raw.rename(dest)
        return dict(format=kind, bytes=dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("capacity_bytes", type=int)
    a = p.parse_args()
    print(json.dumps(normalise(a.source, a.output, a.capacity_bytes)))
