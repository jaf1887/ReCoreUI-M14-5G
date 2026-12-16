import unittest
from battery_counters import check_counter, properties, temperature_possible


class Counters(unittest.TestCase):
    def test_launch_and_device(self):
        for device in ("m14x", "a17x"):
            self.assertFalse(temperature_possible(device, 36))
            self.assertTrue(temperature_possible(device, 37))
        for prefix in ("m1q", "m2q", "m3q", "m1s", "m2s", "m3s"):
            self.assertTrue(temperature_possible(prefix+"suffix", 33))

    def test_property_collision(self):
        stock = "ro.product.vendor.device=m14x\nro.product.first_api_level=33"
        self.assertEqual(properties(stock), ("m14x", 33))
        for bad in ("", stock+"\nro.product.first_api_level=37", stock+"\n"+stock):
            with self.assertRaises(ValueError):
                properties(bad)

    def test_reject_redirect(self):
        path = "/efs/FactoryApp/batt_full_status_usage"
        trace = "\n".join([f"0 CONST_STRING v8 {path}"]+["unused"]*6+[
            "15 IF_NEZ v2 target=23",
            "17 IGET_OBJECT v2 v0 Lcom/android/server/battery/batteryInfo/BaseData;->efsPaths:Ljava/util/ArrayList;",
            "19 INVOKE_VIRTUAL v2 v8 Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z",
            "22 GOTO target=63"])
        self.assertEqual(check_counter(trace, "", 0, 63), path)
        for bad in (trace.replace("efsPaths", "authPaths"), trace.replace("target=63", "target=23")):
            with self.assertRaises(ValueError):
                check_counter(bad, "", 0, 63)

    def test_stock_support_scope(self):
        from stock_counters import EXPECTED, sample

        def read(cmd, key=None):
            if cmd == "getprop":
                return EXPECTED[key]
            if cmd == "getenforce":
                return "Enforcing"
            self.assertEqual((cmd, key), ("cat", "/sys/class/power_supply/battery/support_functions"))
            return "other BFSU"

        self.assertEqual(sample(read), {"stock_support_contains_BFSU": True, "core_runtime_verified": False})
        with self.assertRaises(ValueError):
            sample(lambda *args: "wrong")
