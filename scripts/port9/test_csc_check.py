import hashlib
import io
from types import SimpleNamespace
import unittest

from csc_check import differences


class Parity(unittest.TestCase):
    def setUp(self):
        self.d = SimpleNamespace(hash_algorithm="sha256", data_block_size=4096, hash_block_size=4096,
                                 image_size=8192, tree_offset=8192, tree_size=4096, salt=b"s",
                                 fec_offset=12288, fec_size=8192, fec_num_roots=2)
        def digest(x):
            return hashlib.sha256(self.d.salt+x).digest()
        a = b"SignerVer03".rjust(800, b"\0").ljust(4096, b"A")
        b = b"B"*4096
        leaf = (digest(a)+digest(b)).ljust(4096, b"\0")
        self.d.root_digest = digest(leaf)
        parity = bytearray(8192)
        parity[::2] = bytes(x ^ y ^ z for x, y, z in zip(a, b, leaf))
        self.img = bytearray(a+b+leaf+parity)
        self.img[151] ^= 1

    def test_failure_preserved(self):
        raw = io.BytesIO(self.img)
        result = differences(raw, self.d)
        self.assertEqual(result["mismatches"], [0])
        self.assertEqual(result["first_block"]["last_change"], 151)
        self.assertTrue(result["first_block"]["signer_marker_unchanged"])
        self.assertEqual(raw.getvalue(), self.img)

    def test_corrupt_parity(self):
        self.img[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "signed leaf"):
            differences(io.BytesIO(self.img), self.d)

    def test_multiple_mismatches(self):
        self.img[4100] ^= 1
        self.assertEqual(differences(io.BytesIO(self.img), self.d), dict(blocks=2, mismatches=[0, 1]))
