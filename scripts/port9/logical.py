"""Read AOSP liblp slot zero on a single raw super device."""
import argparse
import hashlib
import json
import re
import struct
import tempfile
from pathlib import Path

from images import identify


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def name(field):
    s = field.split(b"\0")[0].decode("ascii")
    require(re.fullmatch("[a-zA-Z0-9_-]+", s), "invalid LP name")
    return s


def checked(blob, tag):
    magic, size = struct.unpack_from("<II", blob)
    require(magic == tag and size == 52, "geometry format")
    require(hashlib.sha256(blob[:8]+bytes(32)+blob[40:size]).digest() == blob[8:40],
            "geometry checksum")
    return struct.unpack_from("<III", blob, 40)


def layout(f):
    length = f.seek(0, 2)
    f.seek(4096)
    geometry = f.read(4096)
    maximum, slots, block = checked(geometry, 0x616c4467)
    require(geometry == f.read(4096), "geometry copies differ")
    require(0 < maximum <= 16 << 20 and 0 < slots <= 32 and block == 4096, "geometry")
    data = f.read(maximum)
    f.seek(12288 + maximum * slots)
    backup = f.read(maximum)
    magic, major, minor, size = struct.unpack_from("<IHHI", data)
    require(magic == 0x414c5030 and major == 10 and minor <= 2 and size in (128, 256),
            "metadata version")
    require(hashlib.sha256(data[:12]+bytes(32)+data[44:size]).digest() == data[12:44],
            "header checksum")
    total = struct.unpack_from("<I", data, 44)[0]
    table = data[size:size+total]
    require(len(table) == total and hashlib.sha256(table).digest() == data[48:80],
            "table checksum")
    require(data[:size+total] == backup[:size+total], "backup metadata mismatch")

    def rows(index, fmt):
        start, count, width = struct.unpack_from("<III", data, 80+index*12)
        end = start + count*width
        require(width == struct.calcsize(fmt) and end <= total, "table bounds")
        return list(struct.iter_unpack(fmt, table[start:end]))

    devices = rows(3, "<QIIQ36sI")
    require(len(devices) == 1, "multiple physical devices")
    first, alignment, offset, capacity, device, flags = devices[0]
    require(capacity == length and first*512 >= 12288+maximum*slots*2, "device bounds")
    groups = [{"name": name(n), "maximum": limit, "used": 0}
              for n, flags, limit in rows(2, "<36sIQ")]
    extents = rows(1, "<QIQI")
    partitions = {}
    occupied = []
    for n, attrs, start, count, g in rows(0, "<36sIIII"):
        key = name(n)
        require(key not in partitions and start+count <= len(extents) and g < len(groups),
                "partition bounds")
        runs = []
        used = 0
        for sectors, kind, sector, source in extents[start:start+count]:
            require(kind in (0, 1) and source == 0 and sectors > 0, "extent type")
            if kind == 0:
                require(first <= sector and (sector+sectors)*512 <= length, "extent range")
                occupied.append((sector, sector+sectors))
            used += sectors*512
            runs.append((None if kind else sector*512, sectors*512))
        groups[g]["used"] += used
        partitions[key] = dict(attributes=attrs, group=groups[g]["name"], bytes=used, runs=runs)
    occupied.sort()
    require(all(x[1] <= y[0] for x, y in zip(occupied, occupied[1:])), "overlap")
    require(sum(g["used"] for g in groups) <= length, "expanded image limit")
    for g in groups:
        require(not g["maximum"] or g["used"] <= g["maximum"], "group overflow")
    return dict(device=name(device), capacity=capacity, slots=slots, slot=0,
                metadata_size=maximum, alignment=alignment, groups=groups, partitions=partitions)


def extract(f, info, output):
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "images"
        stage.mkdir()
        for key, part in info["partitions"].items():
            image = stage / (key+".img")
            h = hashlib.sha256()
            with image.open("xb") as dst:
                for offset, remaining in part["runs"]:
                    if offset is not None:
                        f.seek(offset)
                    while remaining:
                        n = min(4 << 20, remaining)
                        data = bytes(n) if offset is None else f.read(n)
                        require(len(data) == n, "truncated extent")
                        h.update(data)
                        dst.write(data)
                        remaining -= n
            part.update(sha256=h.hexdigest(), filesystem=identify(image))
        (stage/"layout.json").write_text(json.dumps(info, indent=2))
        stage.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("super", type=Path)
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    with args.super.open("rb") as src:
        info = layout(src)
        if args.extract:
            extract(src, info, args.extract)
        print(json.dumps(info, indent=2))
