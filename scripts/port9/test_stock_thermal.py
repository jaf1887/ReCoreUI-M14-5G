import unittest
from stock_thermal import parse, sample

ROW = "Temperature{mValue=32.5, mType=3, mName=SKIN, mStatus=0}"
HEADER = "HAL Ready: true\nCurrent temperatures from HAL:\n"


class StockThermal(unittest.TestCase):
    def test_only_current(self):
        raw = "Cached temperatures:\n"+ROW+"\n"+HEADER+ROW.replace("SKIN", "private")
        result = parse(raw)
        self.assertEqual(result["android_hal_type_3"], [dict(literal_skin=False, celsius=32.5, status=0)])
        self.assertNotIn("private", str(result))
        self.assertFalse(result["samsung_callback_verified"])

    def test_reject_invalid(self):
        for value in ("NaN", "Infinity", "-99.9", "-888", "32768"):
            with self.assertRaises(ValueError):
                parse(HEADER+ROW.replace("32.5", value))
        for raw in (HEADER+HEADER+ROW, ROW, HEADER+ROW.replace("mType=3", "mType=2")):
            with self.assertRaises(ValueError):
                parse(raw)

    def test_wrong_device(self):
        calls = []
        with self.assertRaises(ValueError):
            sample(lambda *args: calls.append(args))
        self.assertEqual(calls, [("getprop", "ro.product.model")])
