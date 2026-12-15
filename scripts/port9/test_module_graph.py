import struct
import unittest

from module_graph import schedule, soft_dependencies, version_table


class Modules(unittest.TestCase):
    def setUp(self):
        self.hard = {"display": {"bus"}, "bus": {"clock"}, "clock": set()}
        self.dep = {"display": ["bus", "clock"], "bus": ["clock"], "clock": []}

    def test_later_providers(self):
        self.assertEqual(schedule(list(self.hard), self.hard, self.dep), ["clock", "bus", "display"])

    def test_bad_dependency_order(self):
        self.dep["display"].reverse()
        with self.assertRaises(ValueError):
            schedule(list(self.hard), self.hard, self.dep)

    def test_missing_module(self):
        with self.assertRaises(ValueError):
            schedule(["display", "bus"], self.hard, self.dep)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            schedule(list(self.hard)+["clock"], self.hard, self.dep)

    def test_soft(self):
        self.assertEqual(soft_dependencies(["softdep display pre:bus post: foo-bar clock"], self.hard),
                         [["display", "post", "foo-bar"]])

    def test_modversions(self):
        rec = struct.pack("<Q56s", 123, b"module_layout")
        self.assertEqual(version_table(rec), {b"module_layout": 123})
        for bad in (rec+rec, rec[:-1], b"", b"x"*64, struct.pack("<Q56s", 2**32, b"x")):
            with self.assertRaises(ValueError):
                version_table(bad)
