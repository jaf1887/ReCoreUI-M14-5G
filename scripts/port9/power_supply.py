"""Compare DZI1 and DZK6 health HAL files without changing the vendor trees."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from module_graph import ramdisk

PINS = {
    "bin/hw/vendor.samsung.hardware.health-service": "7d47770a792d42e91e576cde627565b410b40c7fd65b8ba8c3711be499e9b3d6",
    "etc/init/vendor.samsung.hardware.health-service.rc": "496218eb480fe77e0118a2af392acbb057d70878631066be4cb6a8d9db9a2f66",
    "etc/vintf/manifest/vendor.samsung.hardware.health-service.xml": "034b6dd38782057353b42648e1f7041150bd582344d80ea5408e5bdf85ac564f",
    "lib64/vendor.samsung.hardware.health-V1-ndk.so": "d328bff81e834aa0a0593b7831f3e79ac7be8e40137561387b6b3cd68fa84397",
    "lib64/vendor.samsung.hardware.thermal@1.0.so": "d602a9d7ed3abc01b93e7ed408cc5a1ad601078e23e628c3e9db94a1b9c1c095"
}
BATTERY = "f1c164361189561db5d80adf11410b93658b5fb17d1c918f8c6df5d2dd6115bd"


def attribute_strings(service, driver):
    prefix = b"/sys/class/power_supply/battery/"
    names = {s[len(prefix):] for s in service.split(bytes(1)) if s.startswith(prefix)}
    if not names:
        raise ValueError("no battery attribute references")
    strings = set(driver.split(bytes(1)))
    return {name.decode("ascii"): name in strings for name in sorted(names)}


def audit(root):
    for source in ("m14-tree", "m17-fixed"):
        for path, digest in PINS.items():
            data = (root/source/"vendor"/path).read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"unexpected {source} vendor file {path}")
    driver = subprocess.check_output(["cpio", "-i", "--quiet", "--to-stdout",
                                      "lib/modules/sec-battery.ko"], input=ramdisk(root))
    if hashlib.sha256(driver).hexdigest() != BATTERY:
        raise ValueError("unexpected battery module")
    service = (root/"m14-tree/vendor/bin/hw/vendor.samsung.hardware.health-service").read_bytes()
    return dict(shared_vendor_files=PINS, battery_module=BATTERY,
                literal_matches=attribute_strings(service, driver), runtime_verified=False)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
