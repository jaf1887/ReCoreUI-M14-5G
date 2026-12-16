import unittest
from counter_policy import compare, genfs


class CounterPolicy(unittest.TestCase):
    def test_longest_sysfs_match(self):
        entries = [("/", "sysfs"), ("/hardware/battery", "battery")]
        self.assertEqual(genfs(entries, "/hardware/battery/support_functions"), "battery")
        with self.assertRaises(ValueError):
            genfs(entries*2, "/hardware/battery")
        with self.assertRaises(ValueError):
            genfs([], "/")

    def test_comparison(self):
        row = dict(class_label="sysfs_battery", device_label="sysfs_battery",
                   counter_label="app_efs_file", directory_label="app_efs_file",
                   missing_unconditional={"sysfs_battery:file": [], "app_efs_file:file": [],
                                          "app_efs_file:dir": []}, runtime_verified=False)
        trial = dict(counter_probe=row, strict_policy_verified=False)
        stock = {"m14-tree": row, "m17-fixed": row}
        compare(stock, trial)
        with self.assertRaises(ValueError):
            compare(stock, dict(trial, strict_policy_verified=True))
        with self.assertRaises(ValueError):
            compare(stock, dict(trial, counter_probe=dict(row, device_label="sysfs")))
        row["missing_unconditional"]["app_efs_file:file"].append("read")
        with self.assertRaises(ValueError):
            compare(stock, trial)
