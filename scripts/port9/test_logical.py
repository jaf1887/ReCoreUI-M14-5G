import hashlib
import io
import struct
import tempfile
import unittest
from pathlib import Path

import logical
import odin


def fixture(second=49, limit=8192):
    geometry = bytearray(4096)
    struct.pack_into("<II32xIII", geometry, 0, 0x616c4467, 52, 4096, 1, 4096)
    geometry[8:40] = hashlib.sha256(geometry[:52]).digest()
    data = bytearray(4096)
    entries = [
        (1, struct.pack("<36sIIII", b"system", 1, 0, 2, 0)),
        (2, struct.pack("<QIQIQIQI", 1, 0, 48, 0, 1, 0, second, 0)),
        (1, struct.pack("<36sIQ", b"main", 0, limit)),
        (1, struct.pack("<QIIQ36sI", 48, 4096, 0, 32768, b"super", 0)),
    ]
    table = b""
    for i, (count, row) in enumerate(entries):
        struct.pack_into("<III", data, 80+12*i, len(table), count, len(row)//count)
        table += row
    struct.pack_into("<IHHI32xI", data, 0, 0x414c5030, 10, 0, 128, len(table))
    data[48:80] = hashlib.sha256(table).digest()
    data[12:44] = hashlib.sha256(data[:128]).digest()
    data[128:128+len(table)] = table
    return io.BytesIO(bytes(4096)+geometry*2+data*2+bytes(4096)+b"A"*512+b"B"*7680)


class Dynamic(unittest.TestCase):
    def test_extract(self):
        src = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)/"out"
            logical.extract(src, logical.layout(src), dst)
            self.assertEqual((dst/"system.img").read_bytes(), b"A"*512+b"B"*512)

    def test_bounds(self):
        for src in (fixture(48), fixture(64), fixture(limit=512)):
            with self.assertRaises(ValueError):
                logical.layout(src)

    def test_checksums(self):
        for position in (4104, 12288+12, 12288+130, 16384+130):
            src = fixture()
            src.getbuffer()[position] ^= 1
            with self.assertRaises(ValueError):
                logical.layout(src)

    def test_odin(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"AP_a.tar.md5"
            data = b"abc900150983cd24fb0d6963f7d28e17f72  AP_a.tar\n"
            path.write_bytes(data)
            self.assertEqual(odin.verify(path), hashlib.sha256(data).hexdigest())
            path.write_bytes(b"x"+data[1:])
            with self.assertRaises(ValueError):
                odin.verify(path)
