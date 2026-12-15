import unittest
from xml.etree import ElementTree as ET

from siop_controls import controls, delta, overheat, requires_review


class Controls(unittest.TestCase):
    def layer(self, body, skin="SKIN"):
        return ET.fromstring(f'<doc><modelsettings><Skin type="{skin}"/></modelsettings>'
                             f'<components>{body}</components></doc>')

    def item(self, key, sensor="SKIN", region="", temp="1"):
        return (f'<component name="AP" tempType="{sensor}" region="{region}">'
                f'<limiter name="{key}" temp="{temp}"/></component>')

    def merged(self, body, skin="SKIN"):
        return controls({"siop_default": self.layer(self.item("CPU")),
                         "siop_model": self.layer(body, skin)})

    def test_skin_rebind_and_merge(self):
        result = self.merged(self.item("GPU"), "LRP2")
        self.assertEqual(result["AP/CPU"]["component_sensor"], "LRP2")
        self.assertEqual(result["AP/GPU"]["source"], "siop_model")

    def test_replacement(self):
        self.assertEqual(list(self.merged(self.item("GPU", "LRP"))), ["AP/GPU"])

    def test_region(self):
        layers = [self.item("CPU", region=r, temp=t) for r, t in (("INS","2"), ("","3"), ("KSA","4"))]
        for items in (layers, reversed(layers)):
            self.assertEqual(self.merged("".join(items))["AP/CPU"]["attrs"]["temp"], "2")

    def test_reject_ambiguous(self):
        for body in (self.item("CPU")*2, self.item("GPU").replace('temp=', 'delete="CPU" temp=')):
            with self.assertRaises(ValueError):
                self.merged(body)

    def test_gate(self):
        a = self.merged(self.item("CPU"))
        b = self.merged(self.item("CPU", temp="2"))
        report = dict.fromkeys(("ordinary","overheat","scenarios","fallback_pair"), delta(a, a))
        self.assertFalse(requires_review(report))
        report["ordinary"] = delta(a, b)
        self.assertTrue(requires_review(report))
        self.assertEqual(report["ordinary"]["changed"]["AP/CPU"]["attributes"], ["temp"])

    def test_fallback_is_separate(self):
        result = controls({"siop_default": self.layer(self.item("CPU")),
                           "ssrm_default": self.layer(self.item("F"))}, fallback=True)
        self.assertEqual(list(result), ["AP/F"])

    def test_overheat(self):
        def rule(formula):
            return ET.fromstring(f'<doc><overheatcontrol><complex><SS formula="{formula}" '
                                 'temp="1"/></complex></overheatcontrol></doc>')
        rows = overheat({"siop_default": rule("BAT"), "siop_model": rule("PA")})
        self.assertEqual(rows["SS"]["component_sensor"], "PA")
