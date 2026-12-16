import unittest

from service_policy import label


class Contexts(unittest.TestCase):
    def test_match(self):
        lines = ["# ignored", "name2 u:object_r:wrong:s0", "name\tu:object_r:expected:s0 # exact"]
        self.assertEqual(label(lines, "name"), "expected")

    def test_ambiguous(self):
        for lines in ([], ["name u:object_r:x:s0"]*2, ["name bad"], ["name u:object_r::s0"]):
            with self.assertRaises(ValueError):
                label(lines, "name")
