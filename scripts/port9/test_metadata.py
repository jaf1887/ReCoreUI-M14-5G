import hashlib
import io
import tempfile
import unittest
from pathlib import Path

import metadata


class Metadata(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tree = Path(tmp.name)
        self.index = self.tree / "fixture.tsv"
        label = b"security.selinux".hex() + "=" + b"u:object_r:system_file:s0".hex() + ","
        self.row = f"\t1\t16877\t0\t0\t1640995200\t0\t2\t{label}\t\n"
        self.index.write_text(self.row)

    def test_label_loss(self):
        self.index.write_text(self.row.replace(b"security.selinux".hex(), b"user.pa".hex()))
        with self.assertRaises(ValueError):
            metadata.inventory(self.index)

    def test_traversal(self):
        self.index.write_text(b"/../escape".hex() + self.row)
        with self.assertRaises(ValueError):
            metadata.inventory(self.index)

    def test_duplicate(self):
        self.index.write_text(self.row * 2)
        with self.assertRaises(ValueError):
            metadata.inventory(self.index)

    def test_payload_and_binary_attributes(self):
        records = metadata.inventory(self.index)
        attrs = {"security.selinux": b"u:object_r:system_file:s0",
                 "security.capability": b"\x01\0\0\x02\xc0" + bytes(15)}
        (self.tree / "file").write_bytes(b"hello")
        records["/file"] = (0o100755, 1000, 2000, 1640995200, 1, attrs,
                            hashlib.sha256(b"hello").hexdigest())
        buf = io.BytesIO()
        metadata.stream(records, self.tree, buf)
        self.assertIn(b"SCHILY.xattr.security.capability=" + attrs["security.capability"], buf.getvalue())
        (self.tree / "file").write_bytes(b"other")
        with self.assertRaises(ValueError):
            metadata.stream(records, self.tree, io.BytesIO())

    def test_mismatch(self):
        a = metadata.inventory(self.index)
        self.index.write_text(self.row.replace("16877", "16832"))
        with self.assertRaises(ValueError):
            metadata.compare(a, metadata.inventory(self.index))
