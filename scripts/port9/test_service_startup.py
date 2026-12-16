import unittest
from service_startup import parse


class Startup(unittest.TestCase):
    def test_boundaries(self):
        services, starts = {}, {}
        parse("""service scs /system/bin/scs
    class main
    oneshot
service unrelated /system/bin/other
    disabled
on post-fs
    exec_start scs # comment
    on property:example=1
    start scs
""", services, starts)
        self.assertTrue(services["scs"]["oneshot"])
        self.assertFalse(services["scs"]["disabled"])
        self.assertEqual(starts["scs"], [dict(action="exec_start", trigger="post-fs"),
                                         dict(action="start", trigger="property:example=1")])

    def test_duplicate_and_unexpected_path(self):
        for text in ("service scs /vendor/bin/../bad", "service scs /data/local/tmp/x",
                     "service scs /system/bin/scs\nservice scs /vendor/bin/scs"):
            with self.assertRaises(ValueError):
                parse(text, {}, {})

    def test_newc_inventory(self):
        from authon import modules

        def entry(name, body):
            fields = [0]*13
            fields[6], fields[11] = len(body), len(name)+1
            prefix = b"070701"+b"".join(b"%08x" % v for v in fields)+name+b"\0"
            return prefix+b"\0"*(-len(prefix)%4)+body+b"\0"*(-len(body)%4)

        data = (entry(b"x.ko", b"AuthOn") + entry(b"authon.ko", b"other") +
                entry(b"modules.load", b"authon") + entry(b"TRAILER!!!", b""))
        self.assertEqual(modules(data), dict(count=2, authon_modules=["x.ko"], status_modules=[]))
        for invalid in (data[:-6], b"invalid", data[:113]):
            with self.assertRaises(ValueError):
                modules(invalid)

    def test_missing_load_list(self):
        from authon import declarations
        from unittest.mock import patch
        with patch("authon.subprocess.check_output", return_value=b""):
            with self.assertRaisesRegex(ValueError, "missing module"):
                declarations(b"", b"")

    def test_framework_path_scope(self):
        from authon import framework_paths
        from io import BytesIO
        from zipfile import ZipFile
        jar = BytesIO()
        prefix = b"/sys/class/power_supply/sec_auth/"
        with ZipFile(jar, "w") as z:
            z.writestr("classes2.dex", b"dex\n"+prefix+b"asoc\0"+prefix+b"truncated")
            z.writestr("assets/ignored.dex", prefix+b"other\0")
        self.assertEqual(framework_paths(jar), {prefix.decode()+"asoc"})
