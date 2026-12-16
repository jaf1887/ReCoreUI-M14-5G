import unittest
from core_policy import NAMES, USB, transform


class CorePolicy(unittest.TestCase):
    mapping = b"(typeattribute telephony_prop_33_0)\n"+b"".join(
        b"(expandtypeattribute ("+name+b") true)\n" for name in NAMES)
    vendor = b"(neverallow test test (file (write)))\n"+USB+b"\n(allow a b (dir (read)))\n"
    platform = USB.replace(b"sysfs_ss_writable", b"sysfs_usb")

    def test_exact_delta(self):
        mapped, vendor = transform(self.mapping, self.vendor, self.platform, b"")
        self.assertEqual(mapped.splitlines()[:2], [b"(typeattribute "+n+b")" for n in NAMES])
        self.assertEqual(mapped.split(b"\n", 2)[2], self.mapping)
        self.assertEqual(vendor, self.vendor.replace(USB+b"\n", b""))
        with self.assertRaises(ValueError):
            transform(mapped, self.vendor, self.platform, b"")

    def test_reject_drift(self):
        for args in [(self.mapping, self.vendor+USB, self.platform, b""),
                     (self.mapping, self.vendor, USB, b""),
                     (self.mapping, self.vendor, self.platform, b"(typeattribute heatmap_default_33_0)"),
                     (self.mapping.split(b"\n", 1)[1], self.vendor, self.platform, b"")]:
            with self.assertRaises(ValueError):
                transform(*args)
