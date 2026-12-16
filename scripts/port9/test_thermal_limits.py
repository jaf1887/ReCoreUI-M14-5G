import unittest
import xml.etree.ElementTree as ET

from thermal_limits import classify, early_guard


class LimitPaths(unittest.TestCase):
    def test_precedence_and_sensor(self):
        doc = ET.fromstring("""<x>
            <limiter name="CPUFreqMax" multistage="1" value=""/>
            <limiter name="CPUFreqMax" multistage="1"/>
            <limiter name="GPUFreqMax" multistage="1" tempType="AP"/>
            <limiter name="GPUFreqMax" tempType="SKIN"/>
            <limiter name="other" multistage="1"/>
        </x>""")
        self.assertEqual(classify(doc, "LRP2"), {"CPUFreqMax/value": 1,
            "CPUFreqMax/multistage/LRP2": 1, "GPUFreqMax/multistage/AP": 1, "GPUFreqMax/other": 1})

    def test_empty_attribute_is_not_absent(self):
        doc = ET.fromstring('<limiter name="GPUFreqMax" multistage="1" tempType=""/>')
        self.assertEqual(classify(doc, "SKIN"), {"GPUFreqMax/multistage/": 1})

    def test_sentinel_return(self):
        code = """iget v0, p0, Lk5/a1;->e:I
        const/16 v1, -0x378
        if-eq v0, v1, :cond_68
        const/16 v1, -0x3e7
        if-eq v0, v1, :cond_68
        const-string v0, "HighModeDefault"
        const-string v3, "HighModeEarlyThermalControl"
        const-string v4, "EarlyThermalControl"
        :cond_68
        return-void"""
        early_guard(code)
        for bad in (code.replace("if-eq", "if-ne"), code.replace("0x378", "0x379"),
                    code.replace("return-void", "goto :other")):
            with self.assertRaises(ValueError):
                early_guard(bad)
