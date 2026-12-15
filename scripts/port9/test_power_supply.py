import unittest

from power_supply import attribute_strings


class Supply(unittest.TestCase):
    def test_exact(self):
        base = b"/sys/class/power_supply/battery/"
        self.assertEqual(attribute_strings(base+b"lrp\0"+base+b"temp\0", b"lrp\0temp_ext\0"),
                         {"lrp": True, "temp": False})

    def test_unrelated(self):
        with self.assertRaises(ValueError):
            attribute_strings(b"/sys/class/power_supply/usb/temp\0", b"temp\0")
