import io
import tempfile
import unittest
import zipfile
from pathlib import Path

import apex_scan
import native


class Native(unittest.TestCase):
    def test_tethering_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = {n: Path(tmp)/n for n in
                     "runtime system system_ext art tethering vendor odm vndk".split()}
            name = "libcom.android.tethering.connectivity_native.so"
            path = roots["tethering"]/"lib64"/name
            path.parent.mkdir(parents=True)
            path.touch()
            self.assertEqual(native.resolve(name, "lib64", "system", roots, set()),
                             ("tethering", path))
            self.assertIsNone(native.resolve(name, "lib64", "vendor", roots, set()))

    def test_abi(self):
        arm = b"\x7fELF\x02\x01\x01" + bytes(11) + b"\xb7\x00"
        self.assertEqual(native.architecture(arm), "lib64")
        for bad in (arm[:4], arm[:4]+b"\x01"+arm[5:], arm[:18]+b"\x3e\x00"):
            with self.assertRaises(ValueError):
                native.architecture(bad)

    def test_version(self):
        data = """Symbol table '.dynsym' contains 5 entries:
1: 0000 0 FUNC GLOBAL DEFAULT UND foo@OLD (2)
2: 0000 0 FUNC WEAK DEFAULT UND optional
3: 0000 0 FUNC GLOBAL DEFAULT 11 bar@@V
4: 0000 0 <OS specific>: 10 GLOBAL DEFAULT 11 memcpy@@LIBC
5: 0000 0 FUNC GLOBAL HIDDEN 11 hidden"""
        imports, exports, _, _ = native.symbols(data)
        self.assertEqual(imports, {"foo@OLD"})
        self.assertEqual(exports, {"bar@V", "bar", "memcpy", "memcpy@LIBC"})

    def test_scope(self):
        nodes = {"root": {"edges": {"lib.so": "dep"}}, "dep": {"edges": {}}}
        tables = {"root": ({"f@VERSION"}, set(), set(), False),
                  "dep": (set(), {"f"}, {"f"}, False)}
        self.assertEqual(native.unresolved(nodes, tables), ({}, {"root": {"f@VERSION": "dep"}}))
        tables["dep"] = (set(), {"f", "f@OTHER"}, set(), True)
        self.assertEqual(native.unresolved(nodes, tables), ({"root": ["f@VERSION"]}, {}))

    def test_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = {k: Path(tmp)/k for k in ("vendor", "odm", "system", "runtime", "vndk")}
            lib = roots["system"]/"lib64/libprivate.so"
            lib.parent.mkdir(parents=True)
            lib.touch()
            self.assertIsNone(native.resolve(lib.name, "lib64", "vendor", roots, set()))
            self.assertEqual(native.resolve(lib.name, "lib64", "vendor", roots, {lib.name}),
                             ("system", lib))

    def test_compressed_apex(self):
        original = io.BytesIO()
        with zipfile.ZipFile(original, "w") as z:
            z.writestr("apex_payload.img", b"image")
            z.writestr("apex_pubkey", b"key")
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, "w") as z:
            z.writestr("original_apex", original.getvalue())
        self.assertEqual(apex_scan.payload(packed), (b"image", b"key"))
        with zipfile.ZipFile(original) as z, self.assertRaises(ValueError):
            apex_scan.member(z, "apex_payload.img", 2)
