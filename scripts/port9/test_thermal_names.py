import unittest
from pathlib import Path
from unittest.mock import patch

import thermal_names as n


class ThermalNames(unittest.TestCase):
    def fixtures(self):
        start = ".method static constructor <clinit>()V\n"
        enum = manager = start
        for i, key in enumerate(("AP2", "CHG2", "MEM2", "WIFI2")):
            field = f"L{n.ENUM};->key{i}:L{n.ENUM};"
            enum += f'new-instance v0, L{n.ENUM};\nconst-string v1, "{key}"\nsput-object v0, {field}\n'
            manager += f"sget-object v{i}, {field}\ninvoke-virtual {{v{i}}}, Ljava/lang/Enum;->name()Ljava/lang/String;\n"
        manager += "filled-new-array {v0, v1, v2, v3}, [Ljava/lang/String;\nsput-object v0, Lx;->A:[Ljava/lang/String;\n"
        return enum+".end method", manager+".end method"

    def test_names_survive_obfuscation(self):
        enum, manager = self.fixtures()
        self.assertEqual(n.bases(enum, manager), ["AP2", "CHG2", "MEM2", "WIFI2"])
        self.assertEqual(n.bases(enum.replace("key", "a"), manager.replace("key", "a")),
                         n.bases(enum, manager))

    def test_wrong_member_or_name(self):
        enum, manager = self.fixtures()
        with self.assertRaises(ValueError):
            n.bases(enum, manager.replace("key0", "key1"))
        with self.assertRaises(ValueError):
            n.bases(enum.replace("CHG2", "DC2"), manager)

    def test_reject_changed_hal(self):
        with self.assertRaises(ValueError):
            n.producer(b"wrong", "m14-tree")

    def test_missing_region(self):
        grid = {"front": {"regions": ["AP"]}, "rear": {"regions": ["CHG"]}}
        maps = {t: {"mercury.json": grid} for t in n.REVIEW}
        inputs = {t: ("", "") for t in n.REVIEW}
        with patch.object(n, "audit", return_value=["AP2_F", "AP2_R"]), \
             patch.object(n, "producer", return_value=["AP2_F", "AP2_R"]), \
             patch.object(n.thermal, "read", return_value=b""):
            with self.assertRaisesRegex(ValueError, "missing Mercury region"):
                n.compare(Path("."), "", inputs, maps)


class Thresholds(unittest.TestCase):
    def test_split_across_loads(self):
        import struct
        data = bytearray(0x19000)
        for pc, op, displacement in ((0x1899c, 0x3dc00100, 0), (0x189a4, 0x3dc00101, 1),
                                     (0x189b4, 0x3dc00100, 2), (0x189c0, 0xfd400101, 6)):
            struct.pack_into("<I", data, pc, op | displacement << 10)
        struct.pack_into("<14f", data, 0x7000, *range(14))
        self.assertEqual(n.threshold_vectors(data), dict(hot=list(range(7)), cold=list(range(7, 14))))
        data[0x1899c] ^= 1
        with self.assertRaises(ValueError):
            n.threshold_vectors(data)

    def test_unreviewed_service(self):
        with self.assertRaises(ValueError):
            n.skin_thresholds(b"SKIN", "m14-tree")

    def test_package_private_reporter(self):
        text = ".method l(IIIIIII)V\nreturn-void\n.end method"
        self.assertEqual(n.method(text, "l").strip(), "return-void")
        with self.assertRaises(ValueError):
            n.method(text+"\n"+text, "l")
