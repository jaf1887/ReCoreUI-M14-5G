import unittest

from csc_mounts import mounts


class Mounts(unittest.TestCase):
    def setUp(self):
        self.rows = "".join(f"/dev/block/by-name/{name} /{name} ext4 ro,barrier=1 "
                            "nofail,avb,first_stage_mount\n" for name in ("prism", "optics"))

    def test_both_tables(self):
        self.assertEqual(set(mounts(self.rows)), {"prism", "optics"})
        recovery = self.rows.replace("ro,barrier=1 nofail,avb,first_stage_mount", "defaults recoveryonly")
        self.assertEqual(mounts(recovery, True)["prism"], ["defaults", "recoveryonly"])
        with self.assertRaises(ValueError):
            mounts(recovery)

    def test_missing_or_ambiguous(self):
        for text in (self.rows.splitlines()[0], self.rows*2, self.rows.replace("/prism ", "/wrong ", 1)):
            with self.assertRaises(ValueError):
                mounts(text)

    def test_flags(self):
        for removed in ("avb,", "first_stage_mount", "ro,", "nofail,"):
            with self.assertRaises(ValueError):
                mounts(self.rows.replace(removed, ""))
