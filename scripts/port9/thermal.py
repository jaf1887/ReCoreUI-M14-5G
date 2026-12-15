"""Static M14 SIOP resource and vendor thermal contract audit."""
import argparse
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile


def read(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("missing or external " + relative)
    return path.read_bytes()


def components(raw):
    policy = ET.fromstring(raw)
    entries = policy.findall("./components/component")
    mapping = {entry.attrib["name"]: entry.attrib["tempType"] for entry in entries}
    if len(mapping) != len(entries) or not {"AP", "CAM", "CHG", "CP", "DISPLAY",
                                          "WIFI", "CHG+DISPLAY"} <= mapping.keys():
        raise ValueError("ambiguous or incomplete M14 thermal components")
    return mapping


def calibration(raw):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate calibration key")
        return result

    def numeric(value):
        return type(value) in (int, float) and math.isfinite(value)

    grid = json.loads(raw, object_pairs_hook=unique)["heatmap"]
    w, h = grid["width"], grid["height"]
    if any(type(x) != int or x <= 0 for x in (w, h)):
        raise ValueError("thermal dimensions")
    result = dict(width=w, height=h, sha256=hashlib.sha256(raw).hexdigest())
    for side in ("front", "rear"):
        plane = grid[side]
        regions = plane["heatsource"]
        if not regions or "intercept" not in plane:
            raise ValueError("incomplete thermal plane")
        for box in regions.values():
            if (not isinstance(box, list) or len(box) != 4 or any(type(x) != int for x in box)
                    or not (0 <= box[0] <= box[2] < h and 0 <= box[1] <= box[3] < w)):
                raise ValueError("thermal region outside grid")
        inputs = set(plane) - {"heatsource", "intercept"}
        if not {"BAT", "CHG"} <= inputs:
            raise ValueError("missing battery or charging calibration")
        for name in inputs | {"intercept"}:
            row = plane[name]
            if (not isinstance(row["coef"], list) or len(row["coef"]) != w*h
                    or not all(map(numeric, row["coef"])) or not numeric(row["mean"])
                    or not numeric(row["scale"]) or row["scale"] <= 0):
                raise ValueError("invalid calibration vector " + name)
        result[side] = dict(inputs=sorted(inputs), regions=sorted(regions))
    return result


def mercury(root, donor=False):
    folder = root/"vendor/etc"
    names = {"mercury.json"}
    if donor:
        names.add("mercury_hv.json")
    if {p.name for p in folder.glob("mercury*.json")} != names:
        raise ValueError("unexpected Mercury calibration inventory")
    return {name: calibration(read(root, "vendor/etc/"+name)) for name in sorted(names)}


def audit(root):
    vendor = read(root, "vendor/build.prop").decode().splitlines()
    for prop in ("ro.product.vendor.model=SM-M146B", "ro.product.vendor.device=m14x",
                 "ro.soc.model=s5e8535"):
        if prop not in vendor:
            raise ValueError("target identity missing " + prop)
    system = root / "system/system"
    if not system.resolve().is_relative_to(root.resolve()):
        raise ValueError("external system")
    features = ET.fromstring(read(system, "etc/floating_feature.xml"))
    keys = features.findall(".//SEC_FLOATING_FEATURE_SYSTEM_CONFIG_SIOP_POLICY_FILENAME")
    if len(keys) != 1 or keys[0].text != "siop_m14x_s5e8535":
        raise ValueError("M14 SIOP selector mismatch")
    apk = "priv-app/SamsungDeviceHealthManagerService/SamsungDeviceHealthManagerService.apk"
    import io
    with ZipFile(io.BytesIO(read(system, apk))) as z:
        resource = "res/raw/" + keys[0].text + ".xml"
        if z.namelist().count(resource) != 1 or z.getinfo(resource).file_size > 2**20:
            raise ValueError("invalid M14 SIOP resource")
        raw = z.read(resource)
    files = ["vendor/etc/vintf/manifest/vendor.samsung.hardware.thermal@1.0-manifest.xml",
             "vendor/etc/vintf/manifest/power-samsung.xml",
             "vendor/etc/init/vendor.samsung.hardware.thermal@1.0-service.rc",
             "vendor/bin/hw/vendor.samsung.hardware.thermal@1.0-service"]
    hashes = {path: hashlib.sha256(read(root, path)).hexdigest() for path in files}
    return {"policy": resource, "sha256": hashlib.sha256(raw).hexdigest(),
            "components": components(raw), "vendor_sha256": hashes, "mercury": mercury(root)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--baseline", type=Path)
    a = p.parse_args()
    result = audit(a.root)
    if a.baseline and json.loads(a.baseline.read_text()) != result:
        raise SystemExit("Thermal baseline changed. Review before packaging.")
    print(json.dumps(result, indent=2, sort_keys=True))
