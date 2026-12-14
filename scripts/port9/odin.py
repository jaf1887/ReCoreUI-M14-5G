"""Check embedded Odin integrity trailers. MD5 is not a signature."""
import hashlib
import re
import sys
from pathlib import Path


def verify(path):
    suffix = b"  " + path.name.removesuffix(".md5").encode()
    with path.open("rb") as f:
        length = f.seek(0, 2)
        f.seek(max(0, length-1024))
        tail = f.read()
        match = re.search(rb"([0-9a-f]{32})" + re.escape(suffix) + rb"\r?\n?\Z", tail)
        if not match:
            raise ValueError(f"missing Odin checksum: {path.name}")
        remaining = length - len(tail) + match.start()
        f.seek(0)
        h = hashlib.md5(usedforsecurity=False)
        sha = hashlib.sha256()
        while remaining:
            chunk = f.read(min(remaining, 4 << 20))
            if not chunk:
                raise EOFError(path)
            remaining -= len(chunk)
            h.update(chunk)
            sha.update(chunk)
        if h.hexdigest().encode() != match[1]:
            raise ValueError(f"bad Odin checksum: {path.name}")
        sha.update(f.read())
        return sha.hexdigest()


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(verify(Path(arg)), Path(arg).name, flush=True)
