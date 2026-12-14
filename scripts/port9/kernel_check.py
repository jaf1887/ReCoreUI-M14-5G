"""Read-only binary F boot.img IKCONFIG comparison with Android 17 FCM 7."""
import argparse
import base64
import gzip
import hashlib
import io
import json
import re
import struct
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SOURCE = "https://android.googlesource.com/kernel/configs/+/refs/tags/android-17.0.0_r1/t/android-5.15/"
PINS = {
    "android-base.config": "dc7893aead235affc744e1a5f38b2ac70b7646e84ac99ef922c4d699e1e92021",
    "android-base-conditional.xml": "e1e45c3799618ce34e10b5ad6c26bc62cdff55c45f3043f3836b0430a607f212",
}


def reference(directory, name, fetch):
    path = directory / name
    if not path.exists() and fetch:
        with urllib.request.urlopen(SOURCE + name + "?format=TEXT", timeout=20) as r:
            data = base64.b64decode(r.read(1048576), validate=True)
        if hashlib.sha256(data).hexdigest() != PINS[name]:
            raise ValueError("source digest mismatch")
        directory.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError("invalid cached baseline " + name)
    return data.decode()


def extract(image):
    if image[:8] != b"ANDROID!" or struct.unpack_from("<I", image, 40)[0] != 4:
        raise ValueError("expected boot header v4")
    size = struct.unpack_from("<I", image, 8)[0]
    kernel = image[4096:4096+size]
    if len(kernel) != size or kernel.count(b"IKCFG_ST") != 1:
        raise ValueError("missing or ambiguous kernel configuration")
    payload, end, _ = kernel.split(b"IKCFG_ST")[1].partition(b"IKCFG_ED")
    if not end:
        raise ValueError("truncated IKCONFIG")
    with gzip.GzipFile(fileobj=io.BytesIO(payload)) as f:
        data = f.read((2 << 20)+1)
    if len(data) > 2 << 20:
        raise ValueError("IKCONFIG too large")
    text = data.decode()
    version = re.search(r"^# Linux/arm64 (\d+\.\d+\.\d+) Kernel Configuration$", text, re.M)
    if not version or b"Linux version "+version[1].encode()+b"-android13-" not in kernel:
        raise ValueError("kernel banner and arm64 config mismatch")
    return version[1], text


def parse(text):
    result = {}
    for line in text.splitlines():
        entry = re.fullmatch(r"(CONFIG_\w+)=(.+)", line)
        disabled = re.fullmatch(r"# (CONFIG_\w+) is not set", line)
        if not entry and not disabled:
            if line and not line.startswith("#"):
                raise ValueError("unexpected Kconfig line")
            continue
        key, value = entry.groups() if entry else (disabled[1], "n")
        if key in result and result[key] != value:
            raise ValueError("conflicting " + key)
        result[key] = value
    return result


def compare(version, config, base, xml):
    actual = parse(config)
    required = parse(base)
    doc = ET.fromstring("<root>" + xml + "</root>")
    minimum = doc.find("kernel").attrib["minlts"]
    rules = list(required.items())

    def pairs(node):
        for item in node.findall("config"):
            value = item.find("value")
            if value.get("type") != "bool" or value.text not in ("y", "n"):
                raise ValueError("unexpected conditional type")
            yield item.findtext("key"), value.text

    applied = 0
    for group in doc.findall("group"):
        if all(actual.get(k, "n") == v for k, v in pairs(group.find("conditions"))):
            rules.extend(pairs(group))
            applied += 1
    number = tuple(map(int, version.split(".")))
    threshold = tuple(map(int, minimum.split(".")))
    return dict(version=version, minimum=minimum,
                version_ok=number[:2] == threshold[:2] and number >= threshold,
                baseline_rules=len(required), applied_groups=applied,
                conditional_rules=len(rules)-len(required),
                mismatches=[dict(key=k, expected=v, actual=actual.get(k, "n"))
                            for k, v in rules if actual.get(k, "n") != v])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("boot", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    image = args.boot.read_bytes()
    version, config = extract(image)
    result = compare(version, config, *(reference(args.cache, n, args.fetch) for n in PINS))
    result.update(boot_sha256=hashlib.sha256(image).hexdigest(), source=SOURCE)
    print(json.dumps(result, indent=2))
    if result["mismatches"] or not result["version_ok"]:
        raise SystemExit(1)
