"""Read-only binary F DT table selection checks. Apply stock overlays in temporary storage."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from csc_mounts import PINS
from module_graph import ramdisk, key

DTBO = "f04861880ec6556da692476a3891e9b4af2f4f107ada7c07e089ff1c48b18857"


def table(data):
    magic, size, header, stride, count, offset, page, version = struct.unpack_from(">8I", data)
    if ((magic, header, stride, offset, page, version) != (0xd7b7ab1e,32,32,32,2048,0)
            or not count or not offset+stride*count <= size <= len(data)):
        raise ValueError("invalid DZI1 DT table")
    cursor = offset+stride*count
    result = []
    for i in range(count):
        length, pos, ident, rev, low, high, x, y = struct.unpack_from(">8I", data, offset+i*stride)
        if pos != cursor or length < 40 or pos+length > size or ident or rev or x or y:
            raise ValueError("unexpected DT entry")
        result.append((low, high, data[pos:pos+length]))
        cursor += length
    if cursor != size:
        raise ValueError("unaccounted DT data")
    return result


def string(data, offset):
    if not 0 <= offset < len(data):
        raise ValueError("invalid FDT string reference")
    end = data.index(b"\0", offset)
    return data[offset:end].decode("ascii"), end+1


def nodes(data):
    magic, size, body, strings, _, version, _, _, nstrings, nbody = struct.unpack_from(">10I", data)
    if (magic != 0xd00dfeed or version != 17 or size != len(data)
            or not 40 <= body < body+nbody <= strings <= strings+nstrings <= size):
        raise ValueError("invalid FDT layout")
    names = data[strings:strings+nstrings]
    raw = data[body:body+nbody]
    result = {}
    stack = []
    i = 0
    while i < len(raw):
        token, = struct.unpack_from(">I", raw, i)
        i += 4
        if token == 1:
            name, i = string(raw, i)
            if "/" in name or bool(stack) != bool(name):
                raise ValueError("invalid FDT name")
            stack.append(name)
            path = "/".join(stack) or "/"
            if path in result:
                raise ValueError("duplicate node")
            result[path] = {}
        elif token == 2 and stack:
            stack.pop()
        elif token == 3 and stack:
            length, index = struct.unpack_from(">II", raw, i)
            i += 8
            name, _ = string(names, index)
            props = result["/".join(stack) or "/"]
            if name in props or i+length > len(raw):
                raise ValueError("duplicate or truncated property")
            props[name] = raw[i:i+length]
            i += length
        elif token == 9 and not stack and i == len(raw) and "/" in result:
            return result
        elif token != 4:
            raise ValueError("unexpected FDT token")
        i = (i+3) & ~3
    raise ValueError("incomplete FDT")


def ranges(entries, prefix, last):
    next_rev = 0
    for low, high, blob in entries:
        root = nodes(blob)["/"]
        if low != next_rev or high < low:
            raise ValueError("gap or overlap in hardware revisions")
        for suffix, value in (("", low), ("_end", high)):
            if root[prefix+"-hw_rev"+suffix] != struct.pack(">I", value):
                raise ValueError("revision metadata mismatch")
        next_rev = high+1
    if next_rev != last+1:
        raise ValueError("incomplete hardware revision coverage")


def changed(a, b):
    if set(a) != set(b):
        raise ValueError("unexpected change to node inventory")
    diff = {}
    for path in sorted(a):
        fields = sorted(k for k in a[path].keys() | b[path].keys()
                        if a[path].get(k) != b[path].get(k))
        if fields:
            diff[path] = fields
    return diff


def power_nodes(tree):
    result = {}
    for path in sorted(tree):
        if not any(name in path for name in ("battery", "sm5714", "s2mf301")):
            continue
        chain = {}
        current = path
        while True:
            status = tree[current].get("status")
            if status is not None:
                chain[current] = status.rstrip(b"\0").decode("ascii")
            if current == "/":
                break
            current = current.rpartition("/")[0] or "/"
        result[path] = dict(status_chain=chain, unavailable=[
            node for node, value in chain.items() if value not in ("ok", "okay")])
    return result


def sm5714_children(archive):
    module = subprocess.check_output(["cpio", "-i", "--quiet", "--to-stdout",
                                      "lib/modules/mfd_sm5714.ko"], input=archive)
    # DZI1 only. Probe at .text+0x1010 passes sm5714_devs and count 4
    # to mfd_add_devices. ABS64 relocations point into .rodata at file 0x710.
    if hashlib.sha256(module).hexdigest() != "b8be49324c206ba8fa249d8acc771bf7835c16335c3cf164399be83ccee8966f":
        raise ValueError("unreviewed SM5714 driver")
    return [string(module, 0x710 + index)[0] for index in (0x267, 0x45b, 0x219, 0xef)]


def audit(root, tmp):
    vb = (root/"boot-f/vendor_boot.img").read_bytes()
    overlay = (root/"boot-f/dtbo.img").read_bytes()
    if hashlib.sha256(vb).hexdigest() != PINS["vendor_boot"] or hashlib.sha256(overlay).hexdigest() != DTBO:
        raise ValueError("expected original DZI1 boot inputs")
    length = struct.unpack_from("<I", vb, 2100)[0]
    offset = 4096+((struct.unpack_from("<I", vb, 24)[0]+4095)//4096)*4096
    bases = table(vb[offset:offset+length])
    rows = table(overlay)
    ranges(bases, "dtb", 255)
    ranges(rows, "dtbo", 32)
    if len(bases) != 1 or len(rows) != 3:
        raise ValueError("unexpected DZI1 tree count")
    base = tmp/"base.dtb"
    base.write_bytes(bases[0][2])
    archive = ramdisk(root)
    def metadata(name):
        return subprocess.check_output(["cpio", "-i", "--quiet", "--to-stdout",
                                        "lib/modules/modules."+name], input=archive).decode().splitlines()
    loaded = set(map(key, metadata("load")))
    aliases = metadata("alias")
    reports, trees = [], []
    for low, high, blob in rows:
        props = nodes(blob)["/"]
        if props["compatible"].split(b"\0") != [b"SAMSUNG,M14X_EUR_OPEN", b"SAMSUNG,S5E8535", b""]:
            raise ValueError("unexpected device family")
        part, merged = tmp/"part.dtbo", tmp/"merged.dtb"
        part.write_bytes(blob)
        subprocess.run(["fdtoverlay", "-i", base, "-o", merged, part], check=True)
        tree = nodes(merged.read_bytes())
        trees.append(tree)
        evidence = {}
        for compat, module in (("samsung,exynos-tmu-v2","exynos_thermal_v2"),
                               ("samsung,sec-battery","sec_battery"),
                               ("samsung,exynos-migov","exynos_main_profiler"),
                               ("arm,mali","mali_kbase"), ("siliconmitus,sm5714mfd","mfd_sm5714")):
            paths = [p for p, values in tree.items() if compat.encode() in values.get("compatible", b"").split(b"\0")]
            if not paths or module not in loaded or f"alias of:N*T*C{compat} {module}" not in aliases:
                raise ValueError("missing stock compatible/alias pair "+compat)
            evidence[compat] = dict(module=module, local_status={
                p: tree[p].get("status", b"unspecified").rstrip(b"\0").decode() for p in paths})
        reports.append(dict(revisions=[low, high], nodes=len(tree), evidence=evidence,
                            sha256=hashlib.sha256(merged.read_bytes()).hexdigest(),
                            power=power_nodes(tree)))
    return dict(sm5714_probe_children=sm5714_children(archive), overlays=reports, differences=[changed(a,b) for a,b in zip(trees, trees[1:])],
                selected_revision=None, physical_binding_verified=False)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(sys.argv[1]).resolve(), Path(tmp)), indent=2))
