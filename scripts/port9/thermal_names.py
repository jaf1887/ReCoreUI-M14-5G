"""Compare the reviewed DZI1 and DZK6 LRP2 name paths. No HAL execution."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

import thermal


ENUM = "com/sec/android/sdhms/thermal/siop/Temperature"
SERVICE = "vendor/bin/hw/vendor.samsung.hardware.thermal@1.0-service"
REVIEW = {
    "m14-tree": ("Q/o", 0x1efa4, "556553dcd1dff62433048f1608bb5609ff5553bd0688055f89d7f4c6a2b1fdae"),
    "m17-fixed": ("a1/m", 0x1ea24, "5793fbf84824fbfad91e0264562967e9d797ba36b6a66ecea7226f6852d482a2"),
}


def producer(data, tree):
    _, offset, digest = REVIEW[tree]
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("unreviewed Samsung thermal HAL")
    # Same AArch64 short-string initialization sequence in both services.
    block = data[offset:offset+192]
    if hashlib.sha256(block).hexdigest() != "b34e4002f0bfeca98ec36595eb90d5c91a07b416762048186d5b5b477a173d65":
        raise ValueError("unexpected prefix constructor")
    suffixes = [data[i:i+1].decode("ascii") for i in (0x7531, 0x74a4)]
    return [p+s for p in ("AP2_", "CHG2_", "DC2_", "MEM2_", "WIFI2_") for s in suffixes]


def method(text, name):
    found = re.findall(r"^\.method (?:[^\n]* )?"+re.escape(name)+r"\([^\n]*\n(.*?)^\.end method", text, re.M | re.S)
    if len(found) != 1:
        raise ValueError("ambiguous sensor method "+name)
    return found[0]


def ordered(text, *tokens):
    for token in tokens:
        _, match, text = text.partition(token)
        if not match:
            raise ValueError("missing sensor operation "+token)


def bases(enum, manager):
    names = {}
    for entry in method(enum, "<clinit>").split("new-instance ")[1:]:
        name = re.search(r'const-string \w+, "([A-Z0-9]+)"', entry)
        field = re.search(r"sput-object \w+, L"+ENUM+r";->(\w+):L"+ENUM+";", entry)
        if name and field:
            if field[1] in names:
                raise ValueError("duplicate enum field")
            names[field[1]] = name[1]
    init = method(manager, "<clinit>")
    ordered(init, "filled-new-array {v0, v1, v2, v3}", "->A:[Ljava/lang/String;")
    keys = re.findall(r"sget-object (v\d+), L"+ENUM+r";->(\w+):", init.split("filled-new-array")[0])
    if [reg for reg, _ in keys] != ["v0", "v1", "v2", "v3"] or init.count("Enum;->name()") != 4:
        raise ValueError("unexpected sensor array")
    result = [names.get(field) for _, field in keys]
    if result != ["AP2", "CHG2", "MEM2", "WIFI2"]:
        raise ValueError("unexpected LRP2 names")
    return result


def consumer(enum, manager):
    scale = ("SehTemperature;->value:F", "0x41200000", "mul-float/2addr", "Math;->round(F)I")
    key = "SehTemperature;->name:Ljava/lang/String;"
    ordered(method(manager, "K"), *scale, "-0x3e7", key, "HashMap;->put(", '"2_"')
    callback = method(manager, "O")
    ordered(callback, "SehTemperature;->type:I", "StringBuilder;->append(I)", key,
            "StringBuilder;->toString()", key, *scale, "->H(Ljava/lang/String;I)I",
            key, "HashMap;->get(", key, "ConcurrentHashMap;->put(", "-0x3e7", key, "HashMap;->put(")
    if callback.count("SehTemperature;->type:I") != 1:
        raise ValueError("additional callback type usage")
    ordered(method(manager, "D"), '"_F"', '"_R"', "->A:[Ljava/lang/String;",
            "->P(", "->P(", "->P(", '"LRP2"', "->G(", "ConcurrentHashMap;->put(")
    return [base+suffix for base in bases(enum, manager) for suffix in ("_F", "_R")]


def audit(root, tree, apk, expected_hash):
    manager = REVIEW[tree][0]
    raw = thermal.read(root/tree, apk)
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError("unreviewed health APK")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        source = folder/"health.apk"
        source.write_bytes(raw)
        cp = str(root/"dex-tools/usr/share/java/*")+":/usr/share/java/*"
        subprocess.run(["java", "-cp", cp, "org.jf.baksmali.Main", "d", "--classes",
                        f"L{manager};,L{ENUM};", "-o", tmp, source], check=True)
        return consumer((folder/(ENUM+".smali")).read_text(), (folder/(manager+".smali")).read_text())


def compare(root, apk, inputs, maps):
    names = {tree: audit(root, tree, apk, inputs[tree][1]) for tree in REVIEW}
    services = {tree: thermal.read(root/tree, SERVICE) for tree in REVIEW}
    producers = {tree: producer(data, tree) for tree, data in services.items()}
    required = set(names["m17-fixed"])
    if names["m14-tree"] != names["m17-fixed"] or any(required-set(v) for v in producers.values()):
        raise ValueError("LRP2 name mismatch")
    for tree in REVIEW:
        for grid in maps[tree].values():
            for side in ("front", "rear"):
                if {s[:-3] for s in required} - set(grid[side]["regions"]):
                    raise ValueError("missing Mercury region")
    thresholds = {tree: skin_thresholds(data, tree) for tree, data in services.items()}
    return dict(skin_thresholds=thresholds, consumer_keys=names, vendor_prefix_suffix_combinations=producers,
                runtime_delivery_verified=False, calibration_interchangeable=False)


def threshold_vectors(data):
    """Decode reviewed AArch64 unsigned-immediate SIMD loads from the 0x7000 page."""
    import struct
    values = []
    for pc, base, width in ((0x1899c, 0x3dc00100, 16), (0x189a4, 0x3dc00101, 16),
                            (0x189b4, 0x3dc00100, 16), (0x189c0, 0xfd400101, 8)):
        word, = struct.unpack_from("<I", data, pc)
        if word & ~(0xfff << 10) != base:
            raise ValueError("unexpected threshold load")
        offset = 0x7000 + ((word >> 10) & 0xfff) * width
        if offset + width > 0x8000:
            raise ValueError("threshold outside reviewed page")
        values.extend(struct.unpack_from("<"+str(width//4)+"f", data, offset))
    return dict(hot=values[:7], cold=values[7:])


def skin_thresholds(data, tree):
    if hashlib.sha256(data).hexdigest() != REVIEW[tree][2] or data[0x788b:0x7890] != b"SKIN\0":
        raise ValueError("unreviewed SKIN table")
    return threshold_vectors(data)


def skin_consumer(enum):
    init = method(enum, "<clinit>")
    ordered(init, '"SKIN"', "invoke-direct {v14, v0, v15}", "sput-object v14, L"+ENUM+";->q:",
            "filled-new-array/range {v1 .. v16}", "->h0:")
    interval = init.split("sput-object v14, L"+ENUM+";->q:")[1].split("filled-new-array/range {v1 .. v16}")[0]
    if re.search(r"^\s*\S+ v14,", interval, re.M):
        raise ValueError("SKIN register reassigned")
    ordered(method(enum, "c"), "->h0:", "return-object v0")
    ordered(method(enum, "m"), "->d()I", "move-result v0", "->a()I", "move-result v1",
            "->c()I", "move-result v2", "{p0, v0, v1, v2, p1}", "->l(IIIZ)V")
    store = method(enum, "l")
    ordered(store, "->prev:I", "iput p1, p0, L"+ENUM+";->raw:I",
            "iput p2, p0, L"+ENUM+";->pst:I", "iput p3, p0, L"+ENUM+";->skin:I")
    if re.search(r"^\s*(if-|goto|invoke-|.*switch)", store, re.M):
        raise ValueError("SKIN update flow changed")
    return dict(missing_key_raw=-999, missing_key_pst=-999, missing_key_skin=-999,
                downstream_throttling_verified=False)
