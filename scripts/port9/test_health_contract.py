import unittest

from health_contract import compare, matching_components, parse_dex, summarize, NAMES


class HealthContract(unittest.TestCase):
    def policy(self, nodes):
        return summarize(b'<!DOCTYPE siop_document [<!ELEMENT siop_document ANY>]>'
                         b'<siop_document><components>' + nodes + b'</components></siop_document>')

    def test_regional_components(self):
        data = self.policy(b'<component name="CP" tempType="SKIN"/>'
                           b'<component name="CP" tempType="SKIN" region="XSG"/>')
        self.assertEqual([c["region"] for c in data["components"]], [None, "XSG"])

    def test_threshold_difference(self):
        data = b'<component name="CHG" tempType="SKIN"><limiter name="Charging" temp="380"/></component>'
        a = self.policy(data)
        b = self.policy(data.replace(b"380", b"381"))
        self.assertEqual(matching_components(a, {"default": a, "model": b}),
                         {"default": ["CHG"], "model": []})
        before = dict.fromkeys(NAMES, a)
        self.assertEqual(compare(before, dict(before, siop_model=b)), ["siop_model"])

    def test_reject_incomplete(self):
        for data in [b"", b'<component name="CHG"/>', b'<limiter/>']:
            with self.assertRaises(ValueError):
                self.policy(data)

    def test_reject_entities(self):
        for raw in (b'<!DOCTYPE x SYSTEM "sample"><x/>',
                    b'<!DOCTYPE x [<!ENTITY test "text">]><x/>'):
            with self.assertRaisesRegex(ValueError, "DTD"):
                summarize(raw)

    def test_incomplete_dex_output(self):
        report = "shadowed=2\napp_classes=2 types=20 members=42 unresolved=1\n"
        for code, text in [(1, report), (0, report+"missing\n"), (1, ""), (0, "unresolved=0")]:
            with self.assertRaises(ValueError):
                parse_dex(code, text)
        self.assertEqual(parse_dex(1, report+"x\n")["missing"], ["x"])
        self.assertEqual(parse_dex(0, report.replace("unresolved=1", "unresolved=0"))["missing"], [])
