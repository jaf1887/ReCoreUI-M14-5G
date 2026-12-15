import unittest

from power_supply import attribute_strings, registration


class Supply(unittest.TestCase):
    def test_exact(self):
        base = b"/sys/class/power_supply/battery/"
        self.assertEqual(attribute_strings(base+b"lrp\0"+base+b"temp\0", b"lrp\0temp_ext\0"),
                         {"lrp": True, "temp": False})

    def test_unrelated(self):
        with self.assertRaises(ValueError):
            attribute_strings(b"/sys/class/power_supply/usb/temp\0", b"temp\0")

    def test_registration_branch(self):
        trace = """Lcom/android/server/BatteryService;->registerContentObserver()V
0 CONST_STRING /sys/class/power_supply/battery/wc_param_info
2 INVOKE_STATIC LExample;->readNode()Ljava/lang/String;
5 IF_EQ target=16
7 INVOKE_VIRTUAL Ljava/lang/String;->isEmpty()Z
10 MOVE_RESULT
11 IF_NEZ target=16
13 INVOKE_VIRTUAL LExample;->sehWriteEnableToParam()V
16 RETURN_VOID"""
        self.assertEqual(registration(trace)["write_pc"], 13)
        for bad in ("IF_EQZ target=16", "IF_NEZ target=13"):
            with self.assertRaises(ValueError):
                registration(trace.replace("IF_NEZ target=16", bad))
