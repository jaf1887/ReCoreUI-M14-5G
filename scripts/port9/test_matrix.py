import unittest

from hal_delta import endpoints
from matrix_kernel import compare


class Matrix(unittest.TestCase):
    xml = """<compatibility-matrix type="framework" level="7">
      <kernel version="5.15.41" level="7">
        <config><key>CONFIG_X</key><value type="tristate">y</value></config>
      </kernel>
      <kernel version="5.15.41" level="7">
        <conditions><config><key>CONFIG_A</key><value type="tristate">y</value></config></conditions>
        <config><key>CONFIG_NAME</key><value type="string">abc</value></config>
      </kernel>
    </compatibility-matrix>"""

    def test_conditional(self):
        self.assertEqual(compare("5.15.41", "CONFIG_X=y", self.xml)["conditional"], 0)
        rule = compare("5.15.41", "CONFIG_X=y\nCONFIG_A=y", self.xml)
        self.assertEqual(rule["mismatches"], [("CONFIG_NAME", '"abc"', "n")])

    def test_version(self):
        for version in ["5.15.39", "6.1.1"]:
            self.assertFalse(compare(version, "CONFIG_X=y", self.xml)["version_ok"])

    def test_wrong_level(self):
        with self.assertRaises(ValueError):
            compare("5.15.41", "", self.xml.replace('level="7"', 'level="8"'))

    def test_aliases(self):
        entry = dict(format="hidl", name="nfc", versions=["1.2"], override=False,
                     fqnames=["@1.2::INfc/default"], interfaces={"INfc": ["default"]})
        self.assertEqual(endpoints(dict(declarations=[entry])),
                         {("nfc", "hidl", False, "1.2", "INfc/default")})

    def test_empty_override(self):
        entry = dict(format="aidl", name="ims", versions=[], override=True,
                     fqnames=[], interfaces={})
        self.assertEqual(endpoints(dict(declarations=[entry])), {("ims", "aidl", True, "", "")})
        entry["override"] = False
        with self.assertRaises(ValueError):
            endpoints(dict(declarations=[entry]))
