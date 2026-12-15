from pathlib import Path
import tempfile
import unittest

from policy_delta import delta, conflicts


class PolicyDelta(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def log(self, name, types):
        path = self.root / name
        entries = [f"neverallow check failed at a:1\n  (neverallow {t} b (file (read)))\n"
                   f"    allow at b:2\n      (allow {t} b (file (read)))\n" for t in types]
        path.write_text("".join(entries) + "Failed to build policydb\n")
        return path

    def test_excludes_both_baselines(self):
        result = delta(self.log("a", ["a"]), self.log("b", ["b"]),
                       self.log("c", ["a", "b", "c", "c"]))
        self.assertEqual(result["assertions"]["trial"], 4)
        self.assertEqual(result["new_pair_count"], 1)
        self.assertEqual(result["trial_unique_pairs"], 3)

    def test_incomplete(self):
        path = self.log("x", ["a"])
        path.write_text(path.read_text().split("Failed to build")[0])
        with self.assertRaises(ValueError):
            conflicts(path)

    def test_empty(self):
        with self.assertRaises(ValueError):
            conflicts(self.log("x", []))

    def test_extended_without_printed_allow(self):
        path = self.log("x", ["a"])
        path.write_text("neverallowx check failed at a:1\n  (neverallowx t t (ioctl file (0x0)))\n"
                        + path.read_text())
        count, pairs = conflicts(path)
        self.assertEqual((count, len(pairs)), (2, 1))
