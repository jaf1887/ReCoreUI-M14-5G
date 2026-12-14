"""Record device declarations, without claiming full checkvintf equivalence."""
import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def scan(root):
    result = {"declarations": [], "target_level": None}
    for partition in ("vendor", "odm"):
        base = root / partition / "etc/vintf"
        paths = [base / "manifest.xml", *sorted((base / "manifest").glob("*.xml"))]
        for path in paths:
            if not path.exists():
                continue
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("external manifest")
            doc = ET.parse(path).getroot()
            if doc.tag != "manifest" or doc.get("type") != "device":
                raise ValueError(path)
            if partition == "vendor" and path == paths[0]:
                result["target_level"] = doc.get("target-level")
            for hal in doc.findall("hal"):
                result["declarations"].append({
                    "source": str(path.relative_to(root)),
                    "name": hal.findtext("name"),
                    "format": hal.get("format", "hidl"),
                    "override": hal.get("override") == "true",
                    "versions": [x.text for x in hal.findall("version")],
                    "fqnames": [x.text for x in hal.findall("fqname")],
                    "interfaces": {x.findtext("name"): [v.text for v in x.findall("instance")]
                                   for x in hal.findall("interface")}})
    if not result["target_level"] or not result["declarations"]:
        raise ValueError("missing vendor declarations")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    print(json.dumps(scan(p.parse_args().root), indent=2))
