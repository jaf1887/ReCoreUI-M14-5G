"""Run pinned Android CI checkvintf on both stock controls and the Core partition mix."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import kernel_check

ARCHIVE = "94a1d7e36851598f730ddba6521d1631928ba3190fa1a089336113ddfbb82ecd"
TOOLS = {"checkvintf", "apexd_host", "deapexer", "debugfs_static", "fsck.erofs",
         "fsck.f2fs", "apex_compression_tool"}
BOOTS = {"m14-tree": "c273ebc54038e9eb6cec23fd7d8c155dcd2579659fe6fa5ab5c5435a503ea865",
         "m17-fixed": "62e8463ca1b8afbda6fb59db8e3fad653a8d737031d76ac5cf20db39821faf90"}


def prepare(archive, dest):
    digest = hashlib.sha256()
    with archive.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != ARCHIVE:
            raise ValueError("unexpected Android CI 17174557 archive")
        stream.seek(0)
        with zipfile.ZipFile(stream) as z:
            for name in z.namelist():
                if name in {"bin/"+t for t in TOOLS} or re.fullmatch(r"lib64/[^/]+\.so", name):
                    Path(z.extract(name, dest)).chmod(0o755)


def parse(code, log):
    if "Loaded APEX Infos" not in log or "read kernel configs" not in log:
        raise ValueError("incomplete kernel or APEX review")
    if code == 0 and log.strip().endswith("\nCOMPATIBLE") and "ERROR:" not in log:
        return []
    marker = "The following instances are in the device manifest but not specified in framework compatibility matrix:"
    if code != 65 or log.count("ERROR:") != 1 or marker not in log or not log.strip().endswith("INCOMPATIBLE"):
        raise ValueError("unexpected checkvintf result, inspect local log")
    section, separator, _ = log.split(marker, 1)[1].partition("Suggested fix:")
    rows = [line.strip() for line in section.splitlines() if line.strip()]
    if not separator or not rows or any("/" not in row for row in rows):
        raise ValueError("incomplete VINTF diagnostics")
    return sorted(set(rows))


def partitions(root, system, device, product=None):
    base = root/system/"system/system"
    return dict(system=base, system_ext=base/"system_ext", product=root/(product or system)/"product",
                vendor=root/device/"vendor", odm=root/device/"odm")


def run(root, tools, label, system, device, product=None):
    parts = partitions(root, system, device, product)
    api = re.findall(r"^ro.product.first_api_level=(\d+)$", (parts["vendor"]/"build.prop").read_text(), re.M)
    if api != (["33"] if device == "m14-tree" else ["35"]):
        raise ValueError("unexpected vendor launch API")
    image = ((root/"boot-f/boot.img").read_bytes() if device == "m14-tree" else
             subprocess.check_output(["lz4", "-dc", root/"m17-parts/AP/boot.img.lz4"]))
    if hashlib.sha256(image).hexdigest() != BOOTS[device]:
        raise ValueError("unexpected boot image")
    version, config = kernel_check.extract(image)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        cfg = folder/"config"
        cfg.write_text(config)
        apex = folder/"apex"
        apex.mkdir()
        activate = [tools/"bin/apexd_host", "--tool_path", tools, "--apex_path", apex]
        for name, path in parts.items():
            activate.extend(["--"+name+"_path", path])
        subprocess.run(activate, check=True, stdout=sys.stderr)
        modules = ET.parse(apex/"apex-info-list.xml").findall("apex-info")
        expected = {"/"+name+"/apex/"+p.name for name, path in parts.items()
                    for p in (path/"apex").glob("*") if p.suffix in (".apex", ".capex")}
        observed = {m.get("preinstalledModulePath") for m in modules if m.get("isActive") == "true"}
        if not expected or expected != observed or len(modules) != len(expected):
            raise ValueError(f"APEX inventory difference {expected ^ observed}")
        cmd = [tools/"bin/checkvintf", "--check-compat", "--property", "ro.product.first_api_level="+api[0],
               "--kernel", version+":"+str(cfg)]
        for name, path in dict(parts, apex=apex).items():
            cmd.extend(["--dirmap", "/"+name+":"+str(path)])
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (root/("checkvintf-"+label+".log")).write_text(proc.stdout)
        return dict(kernel=version, boot_sha256=BOOTS[device], first_api=int(api[0]), apex_count=len(modules),
                    exit_code=proc.returncode, undeclared=parse(proc.returncode, proc.stdout))


def main(root, target_product=False):
    with tempfile.TemporaryDirectory() as tmp:
        tools = Path(tmp)
        prepare(root/"ota17174557/otatools.zip", tools)
        target, donor = BOOTS
        results = {}
        for label, system, device in (("stock14", target, target), ("stock17", donor, donor),
                                      ("core", donor, target)):
            results[label] = run(root, tools, label, system, device,
                                 target if label == "core" and target_product else system)
            print(label, results[label]["exit_code"], file=sys.stderr, flush=True)
    extra = set(results["core"]["undeclared"]).difference(
        results["stock14"]["undeclared"], results["stock17"]["undeclared"])
    print(json.dumps(dict(core_product=target if target_product else donor, build=17174557, archive_sha256=ARCHIVE, configurations=results,
                          core_only=sorted(extra), hardware_verified=False), indent=2))
    return 2 if any(v["exit_code"] for v in results.values()) else 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--target-product", action="store_true")
    args = parser.parse_args()
    sys.exit(main(args.root.resolve(strict=True), args.target_product))
