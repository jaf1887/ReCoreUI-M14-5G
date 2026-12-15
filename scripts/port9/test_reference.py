import gzip
import hashlib
import io
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import csc_check
import kernel_check as kc

XML = """<kernel minlts="5.15.41"/>
<group><conditions><config><key>CONFIG_ARM64</key><value type="bool">y</value></config>
<config><key>CONFIG_KASAN</key><value type="bool">n</value></config></conditions>
<config><key>CONFIG_VM</key><value type="bool">y</value></config></group>"""


class Reference(unittest.TestCase):
    def test_config(self):
        src = "# Linux/arm64 5.15.197 Kernel Configuration\nCONFIG_ARM64=y\n"
        data = b"Linux version 5.15.197-android13-3\0IKCFG_ST"+gzip.compress(src.encode())+b"IKCFG_ED"
        header = bytearray(4096)
        header[:8] = b"ANDROID!"
        struct.pack_into("<I", header, 8, len(data))
        struct.pack_into("<I", header, 40, 4)
        self.assertEqual(kc.extract(header+data), ("5.15.197", src))
        with self.assertRaises(ValueError):
            kc.extract(header+data[:-1])

    def test_conditional(self):
        cfg = "CONFIG_ARM64=y\nCONFIG_VM=m\n"
        result = kc.compare("5.15.197", cfg, "# CONFIG_UNUSED is not set", XML)
        self.assertEqual(result["mismatches"], [dict(key="CONFIG_VM", expected="y", actual="m")])
        result = kc.compare("5.15.40", cfg+"CONFIG_KASAN=y", "CONFIG_ARM64=y", XML)
        self.assertEqual(result["applied_groups"], 0)
        self.assertFalse(result["version_ok"])

    def test_pins(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "android-base.config"
            path.write_text("CONFIG_BAD=y")
            with self.assertRaises(ValueError):
                kc.reference(path.parent, path.name, False)

    def test_leaf_and_tree(self):
        salt = b"test"
        def sha(b):
            return hashlib.sha256(salt+b).digest()
        data = [bytes(4096), b"x"*4096]
        leaf = b"".join(map(sha, data)).ljust(4096, b"\0")
        d = SimpleNamespace(data_block_size=4096, hash_block_size=4096, image_size=8192,
                            tree_offset=8192, hash_algorithm="sha256", salt=salt,
                            root_digest=sha(leaf), tree_size=4096, fec_num_roots=0)
        raw = bytearray(b"".join(data)+leaf)
        self.assertEqual(csc_check.differences(io.BytesIO(raw), d)["mismatches"], [])
        raw[0] ^= 1
        self.assertEqual(csc_check.differences(io.BytesIO(raw), d)["mismatches"], [0])
        raw[-1] ^= 1
        with self.assertRaises(ValueError):
            csc_check.differences(io.BytesIO(raw), d)
