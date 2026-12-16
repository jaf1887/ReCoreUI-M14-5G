import unittest
from heatmap_contract import model_branch, providers, branches


class Heatmap(unittest.TestCase):
    def test_comparison(self):
        for model in ("m14x", "a17x", "a27x", "a27xq_extra", "m47x", "m1qx"):
            self.assertEqual(model_branch(model), 0xd0c8)
        for pc, names in [(0xcf1c, ["m1q", "m1s"]), (0xcf80, ["m2q", "m2s"]),
                          (0xcfec, ["m3q"]), (0xd044, ["r14s"]), (0xd05c, ["pa2q"]),
                          (0xd504, ["a27xq", "a18"]), (0xcee0, ["m47xq"])]:
            for name in names:
                self.assertEqual(model_branch(name), pc)

    def test_module_scope(self):
        rows = [("a", b"\x7fELF\0batt_heatmap\0"), ("b", b"\x7fELF\0other_batt_heatmap\0")]
        self.assertEqual(providers(rows, 2)["batt_heatmap"], ["a"])
        with self.assertRaises(ValueError):
            providers(rows*2, 4)
        with self.assertRaises(ValueError):
            providers(rows, 3)
        with self.assertRaises(ValueError):
            branches("")

    def test_efs_mode_requests(self):
        from heatmap_contract import efs_modes
        self.assertEqual(efs_modes("chmod 0664 /efs/a\nchmod 0666 /efs/b # x\n"
                                   "chmod 0775 /efs/c\nchmod 0666 /sys/d"), ["/efs/b"])
