import json
import unittest
import tempfile
from pathlib import Path

import thermal


class Policy(unittest.TestCase):
    def test_grid(self):
        row = {"mean": 0, "scale": 1, "coef": [1, 0]}
        plane = dict(heatsource={"AP": [0, 0, 0, 1]}, BAT=row, CHG=row, intercept=row)
        grid = dict(width=2, height=1, front=plane, rear=plane)
        def check():
            return thermal.calibration(json.dumps({"heatmap": grid}).encode())
        self.assertEqual(check()["rear"]["inputs"], ["BAT", "CHG"])
        for key, value in (("coef", [0]), ("scale", 0), ("mean", float("nan"))):
            old = row[key]
            row[key] = value
            with self.assertRaises(ValueError):
                check()
            row[key] = old
        plane["heatsource"]["AP"][2] = 1
        with self.assertRaises(ValueError):
            check()

    def test_extra_donor_map(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"vendor/etc").mkdir(parents=True)
            for name in ("mercury.json", "mercury_hv.json"):
                (root/"vendor/etc"/name).touch()
            with self.assertRaisesRegex(ValueError, "inventory"):
                thermal.mercury(root)

    def test_duplicate_calibration(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            thermal.calibration(b'{"heatmap": {}, "heatmap": {}}')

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
