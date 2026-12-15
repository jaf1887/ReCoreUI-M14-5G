from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import health_sources


class Sources(unittest.TestCase):
    def test_external_hook_requires_review(self):
        with self.assertRaisesRegex(ValueError, "alternate policy"):
            health_sources.loader(".method private e()Lorg/w3c/dom/Document;\n"
                                  "    invoke-static {}, Lx;->get()V\n    return-object p0\n.end method")

    def test_overlay_and_policy_discovery(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            root = path/"tree"
            (root/"overlay").mkdir(parents=True)
            with ZipFile(root/"overlay/o.apk", "w") as z:
                z.writestr("AndroidManifest.xml", b"mock")
                z.writestr("assets/siop_model", b"")
            with patch("health_sources.subprocess.check_output",
                       return_value='android:targetPackage(0x1)="com.sec.android.sdhms"'):
                result = health_sources.inventory(root, path/"tmp.apk")
            self.assertEqual(result["targeted"], ["overlay/o.apk"])
            self.assertEqual(result["policy_archives"], ["overlay/o.apk"])

    def test_ambiguous_target(self):
        with TemporaryDirectory() as folder, patch("health_sources.subprocess.check_output", return_value=""):
            with self.assertRaisesRegex(ValueError, "ambiguous overlay"):
                health_sources.overlay_target(b"mock", Path(folder)/"manifest.apk")

    def test_transport(self):
        android = """<manifest><hal format="hidl"><name>android.hardware.thermal</name>
        <transport>hwbinder</transport><fqname>@1.0::IThermal/default</fqname>
        <fqname>@2.0::IThermal/default</fqname></hal></manifest>"""
        samsung = """<manifest><hal format="hidl"><name>vendor.samsung.hardware.thermal</name>
        <transport>hwbinder</transport><version>1.0</version><interface>
        <name>ISehThermal</name><instance>default</instance></interface></hal></manifest>"""
        self.assertEqual(len(health_sources.transport([android, samsung])), 3)
        for extra in (android.replace("hidl", "aidl"), samsung.replace("default", "other")):
            with self.assertRaises(ValueError):
                health_sources.transport([android, extra])
        with self.assertRaises(ValueError):
            health_sources.transport([android, samsung, android.replace("hidl", "aidl")])
