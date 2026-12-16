import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_vintf import parse, partitions, prepare


class Vintf(unittest.TestCase):
    header = "[INFO] Loaded APEX Infos\n[INFO] read kernel configs\n"
    diagnostic = ("ERROR: files are incompatible: The following instances are in the device manifest "
                  "but not specified in framework compatibility matrix:\n"
                  "    vendor.example@1.0::ITest/default\nSuggested fix:\nINCOMPATIBLE\n")

    def test_disagreement(self):
        self.assertEqual(parse(65, self.header+self.diagnostic), ["vendor.example@1.0::ITest/default"])
        self.assertEqual(parse(0, self.header+"COMPATIBLE\n"), [])

    def test_reject_partial_or_conflicting_results(self):
        for code, text in ((0, self.header+"INCOMPATIBLE"), (65, self.diagnostic),
                           (0, self.header+"ERROR: incomplete\nCOMPATIBLE"),
                           (65, self.header+self.diagnostic.split("Suggested")[0]),
                           (1, self.header+"COMPATIBLE")):
            with self.assertRaises(ValueError):
                parse(code, text)

    def test_core_partition_provenance(self):
        parts = partitions(Path("/data"), "m17-fixed", "m14-tree")
        for name in ("system", "system_ext", "product"):
            self.assertTrue(parts[name].is_relative_to("/data/m17-fixed"))
        for name in ("vendor", "odm"):
            self.assertTrue(parts[name].is_relative_to("/data/m14-tree"))

    def test_target_product(self):
        parts = partitions(Path("/data"), "m17-fixed", "m14-tree", "m14-tree")
        self.assertEqual(parts["product"], Path("/data/m14-tree/product"))
        self.assertEqual(parts["system"], Path("/data/m17-fixed/system/system"))

    def test_untrusted_archive(self):
        with TemporaryDirectory() as tmp:
            archive = Path(tmp)/"ota.zip"
            archive.write_bytes(b"not reviewed")
            with self.assertRaisesRegex(ValueError, "unexpected Android CI"):
                prepare(archive, Path(tmp))
            self.assertFalse((Path(tmp)/"bin").exists())
