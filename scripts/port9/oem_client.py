"""Retain the signed M14 HIDL diagnostic client in an isolated Core experiment."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from hal_delta import endpoints
from metadata import compare, inventory, stream
from vintf import scan

DIR = "/system/system_ext/app/ModemLogging"
APK = DIR + "/ModemLogging.apk"
CACHE = DIR + "/oat/arm64/ModemLogging"
TARGET = "c60e61763ee3a993b5bbe7cbb8bfbe388ede33fdbc13164715d816ad97e5abb3"
DONOR = "652238c12d47d65ee3b562e2954d6830626ef40c22747ca408d77b4c9d929d2f"
CERT = "34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42"
PKG = "com.samsung.slsi.telephony.silentlogging"
HAL = "vendor.samsung_slsi.telephony.hardware.oemservice"


def plan(records):
    result = records.copy()
    paths = {p for p in records if p == DIR or p.startswith(DIR + "/")}
    remove = {DIR + "/oat", DIR + "/oat/arm64", CACHE + ".odex", CACHE + ".vdex"}
    if paths != remove | {DIR, APK} or records[APK][-1] != DONOR:
        raise ValueError("unexpected donor application or cache layout")
    if records[DIR][4] != 3 or records[APK][:3] != (0o100644, 0, 0):
        raise ValueError("unexpected ownership or links")
    if records[APK][5] != {"security.selinux": b"u:object_r:system_file:s0"}:
        raise ValueError("unexpected APK security metadata")
    for path in remove:
        del result[path]
    result[DIR] = (*records[DIR][:4], 2, *records[DIR][5:])
    result[APK] = (*records[APK][:-1], TARGET)
    return result


def verify(apk):
    signer = Path.home() / "apkcheck/usr/share/java/*"
    output = subprocess.check_output(["java", "-cp", str(signer),
        "com.android.apksigner.ApkSignerTool", "verify", "--print-certs", str(apk)], text=True)
    if re.findall(r"^Signer #\d+ certificate SHA-256 digest: (\w+)$", output, re.M) != [CERT]:
        raise ValueError("unexpected signer")


def check(root):
    for tree, digest, fmt, version in (("m14-tree", TARGET, "hidl", "1.0"),
                                       ("m17-fixed", DONOR, "aidl", "1")):
        base = root / tree
        apk = base / "system" / APK[1:]
        if hashlib.sha256(apk.read_bytes()).hexdigest() != digest:
            raise ValueError("APK digest mismatch")
        verify(apk)
        verify(base / "system/system/framework/framework-res.apk")
        if (HAL, fmt, False, version, "IOemService/dm0") not in endpoints(scan(base)):
            raise ValueError("unexpected dm0 manifest")
        ctx = (base / "vendor/etc/selinux/vendor_seapp_contexts").read_text().splitlines()
        if f"user=system seinfo=platform name={PKG} domain=vendor_telephony_silentlogging_app levelFrom=all" not in ctx:
            raise ValueError("missing platform domain")
    return dict(package=PKG, target_sha256=TARGET, donor_sha256=DONOR,
                signer_sha256=CERT, endpoint="HIDL 1.0 dm0", flashable=False)


if __name__ == "__main__":
    mode = sys.argv[1]
    root = Path(sys.argv[2]).resolve()
    if mode == "check":
        print(json.dumps(check(root), indent=2))
    elif mode in ("tar", "compare"):
        expected = plan(inventory(Path(sys.argv[3])))
        if mode == "tar":
            stream(expected, root/"m17-fixed/system", sys.stdout.buffer,
                   {APK: (root/"m14-tree/system").resolve(strict=True)})
        else:
            compare(expected, inventory(Path(sys.argv[4])))
    else:
        raise SystemExit("expected check, tar or compare")
