from pathlib import Path
import tempfile
import unittest

from policy_members import compare, expand
from policy_probe import precompiled
from power_paths import closure, SYSFS


class ExpandedPolicy(unittest.TestCase):
    def test_self_intersection(self):
        a = "(neverallow apps self (file (read write)))"
        b = "(allow all self (file (write execute)))"
        types = {"apps": {"x", "y"}, "all": {"x", "y", "z"}}
        self.assertEqual(expand((a, b), types),
                         {("x", "x", "file", "write"), ("y", "y", "file", "write")})

    def test_one_self(self):
        a = "(neverallow apps targets (file (read)))"
        b = "(allow apps self (file (read)))"
        types = {"apps": {"x", "y"}, "targets": {"x", "z"}}
        self.assertEqual(expand((a, b), types), {("x", "x", "file", "read")})

    def test_empty_overlap(self):
        pair = ("(neverallow a b (file (write)))", "(allow a c (file (write)))")
        with self.assertRaises(ValueError):
            expand(pair, {k: {k} for k in "abc"})

    def test_shared_text_can_change(self):
        k = ("same", "text")
        row = ("a", "b", "file", "read")
        added = ("c", "d", "file", "read")
        d = compare({k: {row}}, {}, {k: {row, added}})
        self.assertEqual(d["from_shared_text_only"], 1)

    def test_new_text_same_types(self):
        row = ("a", "b", "file", "read")
        d = compare({("x", "y"): {row}}, {}, {("w", "z"): {row}})
        self.assertEqual(d["trial_only"], 0)
        self.assertEqual(d["new_text_rows"], 1)

    def test_precompiled_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pre = root/"odm/etc/selinux/precompiled_sepolicy"
            pre.parent.mkdir(parents=True)
            pre.touch()
            actual = root/"system/system/etc/selinux/plat_sepolicy_and_mapping.sha256"
            actual.parent.mkdir(parents=True)
            actual.write_text("abc\n")
            self.assertFalse(precompiled(root, root)["eligible"])
            sidecar = pre.with_name(pre.name + "." + actual.name)
            sidecar.write_text("def\n")
            self.assertFalse(precompiled(root, root)["eligible"])
            sidecar.write_text("abc\n")
            self.assertTrue(precompiled(root, root)["eligible"])

    def test_graph_cycle(self):
        nodes = {"a": {"edges": {"b": "b"}}, "b": {"edges": {"a": "a"}}}
        self.assertEqual(closure(nodes, ["a"]), ["a", "b"])
        with self.assertRaises(KeyError):
            closure(nodes, ["missing"])

    def test_cpu_paths(self):
        data = b"CPU /sys/cpu%d/temp\0/sys/class/usb/port0\0"
        self.assertEqual(SYSFS.findall(data), [b"/sys/cpu%d/temp", b"/sys/class/usb/port0"])
