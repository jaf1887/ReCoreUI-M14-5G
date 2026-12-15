import hashlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path

import client_contract
import metadata
import oem_client as oem


def fixture():
    attrs = {"security.selinux": b"u:object_r:system_file:s0"}
    directory = (0o40755, 0, 0, 1640995200, 3, attrs, "")
    apk = (0o100644, 0, 0, 1640995200, 1, attrs, oem.DONOR)
    return {oem.DIR: directory, oem.APK: apk, oem.DIR + "/oat": directory,
            oem.DIR + "/oat/arm64": directory, oem.CACHE + ".odex": apk,
            oem.CACHE + ".vdex": apk, "/unrelated": apk}


class OemClient(unittest.TestCase):
    def test_patch_scope(self):
        original = fixture()
        result = oem.plan(original)
        self.assertEqual(set(result), {oem.DIR, oem.APK, "/unrelated"})
        self.assertEqual(result[oem.DIR][4], 2)
        self.assertEqual(result[oem.APK][-1], oem.TARGET)
        self.assertEqual(result[oem.APK][:-1], original[oem.APK][:-1])
        self.assertEqual(result["/unrelated"], original["/unrelated"])
        self.assertEqual(original, fixture())

    def test_reject_extra_artifact(self):
        records = fixture()
        records[oem.DIR + "/unexpected"] = records[oem.APK]
        with self.assertRaises(ValueError):
            oem.plan(records)

    def test_reject_wrong_digest(self):
        records = fixture()
        records[oem.APK] = (*records[oem.APK][:-1], oem.TARGET)
        with self.assertRaises(ValueError):
            oem.plan(records)

    def test_reject_changed_label(self):
        records = fixture()
        records[oem.APK][5]["security.selinux"] = b"wrong"
        with self.assertRaises(ValueError):
            oem.plan(records)

    def test_alternate_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            other = root / "other"
            other.mkdir()
            (root/"file").write_bytes(b"source")
            (other/"file").write_bytes(b"target")
            records = {"/file": (0o100644, 0, 0, 0, 1, {}, hashlib.sha256(b"target").hexdigest())}
            out = io.BytesIO()
            metadata.stream(records, root, out, {"/file": other})
            out.seek(0)
            with tarfile.open(fileobj=out) as tar:
                self.assertEqual(tar.extractfile("file").read(), b"target")
            with self.assertRaises(ValueError):
                metadata.stream(records, root, io.BytesIO(), {"/missing": other})

    def test_binding_contract(self):
        name = "vendor.samsung.hardware.tlc.ucm@2.0.so"
        self.assertEqual(client_contract.binding([name], "ucm", "hidl"), name)
        for names, fmt in [([name], "aidl"), ([name, name], "hidl"), ([], "hidl")]:
            with self.assertRaises(ValueError):
                client_contract.binding(names, "ucm", fmt)
