import struct
import unittest
import subprocess
from stock_power import sample

from ssrm_jni import API, PROXY, SERVICE, HISTORY, battery, registrations


class Contracts(unittest.TestCase):
    def test_other_phone(self):
        calls = []
        with self.assertRaises(ValueError):
            sample(lambda *args: calls.append(args))
        self.assertEqual(calls, [("getprop", "ro.product.model")])

    def test_read_failure_is_not_zero(self):
        answers = iter(["SM-M146B", "m14x", "M146BXXSFDZI1", "M146BXXSFDZI1",
                        "Enforcing", "Full", "300", "-10", "invalid"])

        def read(*args):
            if args[-1].endswith("/power_avg"):
                raise subprocess.CalledProcessError(1, "cat")
            return next(answers)

        result = sample(read)["shell_sample_raw"]
        self.assertEqual(result["current_now"], -10)
        self.assertEqual(result["current_avg"], "unexpected")
        self.assertEqual(result["power_avg"], "read_failed")

    def table(self, width=8, fn=200, sig=108):
        data = b"nativeX\0(I)V\0".ljust(16, b"\0") + struct.pack(
            "<III" if width == 4 else "<QQQ", 100, sig, fn)
        layout = {".rodata": (100, 0, 13), ".text": (200, 13, 2),
                  ".data.rel.ro": (300, 16, width*3)}
        return registrations(data, layout, width)

    def test_arm_and_thumb(self):
        self.assertEqual(self.table(), {"nativeX(I)V"})
        self.assertEqual(self.table(4, 201), self.table())

    def test_bad_function(self):
        with self.assertRaisesRegex(ValueError, "outside text"):
            self.table(fn=202)

    def test_missing_signature(self):
        with self.assertRaisesRegex(ValueError, "no registrations"):
            self.table(sig=109)

    def test_battery_layout(self):
        def header(owner):
            return "classes.dex+0 "+owner+";->setTemperatureNCurrent(IIIII)V\n"
        write = "  INVOKE_VIRTUAL Landroid/os/Parcel;->writeInt(I)V\n"
        permission = "  INVOKE_VIRTUAL "+API+"$Stub;->setTemperatureNCurrent_enforcePermission()V\n"
        trace = (header(API)+header(API+"$Default")+header(PROXY)
                 +"  INVOKE_VIRTUAL Landroid/os/Parcel;->writeInterfaceToken(Ljava/lang/String;)V\n"
                 +write*5+header(SERVICE)+permission+header(HISTORY))
        for field in "ap_temp:B pa_temp:B skin_temp:B sub_batt_temp:B current:S".split():
            op = "SHORT" if field.endswith(":S") else "BYTE"
            trace += f"  IPUT_{op} Landroid/os/BatteryStats$HistoryItem;->{field}\n"
        self.assertEqual(len(battery(trace, "m14-tree")["history"]), 5)
        for missing in (header(API), write, permission, "skin_temp", "IIIII"):
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                battery(trace.replace(missing, "", 1), "m14-tree")
        with self.assertRaises(ValueError):
            battery(trace, "m17-fixed")
