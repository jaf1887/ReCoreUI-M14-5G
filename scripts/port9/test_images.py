import tempfile
import subprocess
import unittest
from pathlib import Path

import images


class Filesystems(unittest.TestCase):
    def test_filesystems(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            tree = root / "tree"
            tree.mkdir()
            (tree / "fixture").write_text("ReCoreUI")
            for fs in ["erofs", "ext4-family"]:
                src = root / fs
                if fs == "erofs":
                    subprocess.run(["mkfs.erofs", src, tree], check=True)
                else:
                    subprocess.run(["mkfs.ext4", "-q", "-d", tree, src, "16M"], check=True)
                sparse = src.with_suffix(".sparse")
                packed = src.with_suffix(".lz4")
                subprocess.run(["img2simg", src, sparse], check=True)
                subprocess.run(["lz4", "-q", sparse, packed], check=True)
                dest = src.with_suffix(".raw")
                with self.assertRaises(ValueError):
                    images.normalise(sparse, dest, src.stat().st_size - 1)
                self.assertFalse(dest.exists())
                self.assertEqual(images.normalise(packed, dest, 32 << 20)["format"], fs)
                self.assertEqual(src.read_bytes(), dest.read_bytes())

    def test_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "bad"
            src.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                images.normalise(src, Path(d) / "out", 16)
