import json
import unittest
from pathlib import Path

import thermal


class Policy(unittest.TestCase):
    def setUp(self):
        baseline = json.loads(Path(__file__).with_name("m14-f-thermal.json").read_text())
        self.expected = baseline["components"]

    def xml(self, parts):
        rows = ''.join(f'<component name="{key}" tempType="{value}"/>' for key, value in parts)
        return f'<siop_document><components>{rows}</components></siop_document>'

    def test_stock_mapping(self):
        self.assertEqual(thermal.components(self.xml(self.expected.items())), self.expected)

    def test_reject_missing_charging(self):
        del self.expected["CHG"]
        with self.assertRaises(ValueError):
            thermal.components(self.xml(self.expected.items()))

    def test_reject_duplicate(self):
        with self.assertRaises(ValueError):
            thermal.components(self.xml(list(self.expected.items()) + [("CHG", "BAT")]))
