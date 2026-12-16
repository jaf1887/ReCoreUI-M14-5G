import hashlib
import unittest

from logical import layout
from super_trial import verify
from test_logical import fixture


class Readback(unittest.TestCase):
    def setUp(self):
        self.src = fixture()
        self.stock = layout(self.src)
        self.hashes = {"system": hashlib.sha256(b"A"*512 + b"B"*512).hexdigest()}
        self.stock["partitions"]["system"].update(sha256="old", filesystem="erofs")

    def test_split_extent(self):
        verify(self.src, self.stock, self.hashes)

    def test_wrong_contents(self):
        self.src.seek(49*512)
        self.src.write(b"C")
        with self.assertRaisesRegex(ValueError, "readback"):
            verify(self.src, self.stock, self.hashes)

    def test_wrong_capacity(self):
        self.stock["capacity"] += 4096
        with self.assertRaisesRegex(ValueError, "layout changed"):
            verify(self.src, self.stock, self.hashes)
