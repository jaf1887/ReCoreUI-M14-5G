"""Stream checked source files with EROFS metadata or compare two inventories."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys
import tarfile


def inventory(path):
    records = {}
    ids = set()
    for line in path.read_text().splitlines():
        name, nid, mode, uid, gid, sec, ns, links, attrs, digest = line.split("\t")
        name = bytes.fromhex(name).decode()
        if name and (not name.startswith("/") or
                     any(p in ("", ".", "..") for p in name[1:].split("/"))):
            raise ValueError("unsafe path")
        if name in records or nid in ids or int(ns):
            raise ValueError("duplicate, hardlink or subsecond timestamp")
        ids.add(nid)
        attributes = {}
        for pair in attrs.rstrip(",").split(","):
            k, v = pair.split("=")
            key = bytes.fromhex(k).decode("ascii")
            if key in attributes or key not in {"security.selinux", "security.capability", "user.pa"}:
                raise ValueError("review xattr " + key)
            attributes[key] = bytes.fromhex(v)
        if not attributes.get("security.selinux"):
            raise ValueError("missing SELinux label " + name)
        records[name] = (int(mode), int(uid), int(gid), int(sec), int(links), attributes, digest)
    if "" not in records or not stat.S_ISDIR(records[""][0]):
        raise ValueError("missing root")
    return records


def stream(records, tree, output, alternate_roots=None):
    tree = tree.resolve(strict=True)
    alternate_roots = alternate_roots or {}
    if alternate_roots.keys() - records.keys():
        raise ValueError("unknown input override")
    with tarfile.open(fileobj=output, mode="w|", bufsize=1 << 20) as tar:
        for name, (mode, uid, gid, sec, _, attrs, digest) in sorted(records.items()):
            path = alternate_roots.get(name, tree) / name[1:]
            if name and path.parent.resolve(strict=True) != path.parent:
                raise ValueError("symlink in parent " + name)
            if stat.S_IFMT(path.lstat().st_mode) != stat.S_IFMT(mode):
                raise ValueError("file type " + name)
            info = tarfile.TarInfo(name[1:] or ".")
            info.mode, info.uid, info.gid, info.mtime = stat.S_IMODE(mode), uid, gid, sec
            info.pax_headers = {"SCHILY.xattr." + k: v.decode("utf8", "surrogateescape")
                                for k, v in sorted(attrs.items())}
            if stat.S_ISDIR(mode):
                info.type = tarfile.DIRTYPE
            elif stat.S_ISLNK(mode):
                info.type = tarfile.SYMTYPE
                info.linkname = os.readlink(path)
                if hashlib.sha256(os.fsencode(info.linkname)).hexdigest() != digest:
                    raise ValueError("changed link " + name)
            elif stat.S_ISREG(mode):
                with path.open("rb") as f:
                    h = hashlib.sha256()
                    for data in iter(lambda: f.read(1 << 20), b""):
                        h.update(data)
                    if h.hexdigest() != digest:
                        raise ValueError("changed file " + name)
                    info.size = f.tell()
                    f.seek(0)
                    tar.addfile(info, f)
                continue
            else:
                raise ValueError("unsupported inode " + name)
            tar.addfile(info)


def compare(a, b):
    changes = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    if changes:
        k = changes[0]
        raise ValueError(f"{len(changes)} differences, first {k!r}: {a.get(k)} vs {b.get(k)}")
    print(f"{len(a)} entries match")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["tar", "compare"])
    p.add_argument("source", type=Path)
    p.add_argument("other", type=Path)
    args = p.parse_args()
    source = inventory(args.source)
    if args.action == "tar":
        stream(source, args.other, sys.stdout.buffer)
    else:
        compare(source, inventory(args.other))
