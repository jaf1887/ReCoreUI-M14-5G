import json
import tempfile
import unittest
from pathlib import Path

import core
import intake
import prepare


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    @staticmethod
    def create(path):
        path.mkdir()
        (path/"system.img").write_bytes(b"test")

    def test_interrupted(self):
        def fail(path):
            self.create(path)
            raise InterruptedError()
        with self.assertRaises(InterruptedError):
            prepare.step(self.root, "logical", "ref", fail)
        self.assertFalse((self.root/"logical").exists())
        first = prepare.step(self.root, "logical", "ref", self.create)
        self.assertEqual(first, prepare.step(self.root, "logical", "ref", self.fail))
        with self.assertRaises(ValueError):
            prepare.step(self.root, "logical", "other", self.fail)
        (self.root/"logical/data/system.img").write_bytes(b"edit")
        with self.assertRaises(ValueError):
            prepare.step(self.root, "logical", "ref", self.fail)

    def test_budget(self):
        layout = intake.CAT["target"]["layout"]
        donor = json.loads(json.dumps(layout))
        donor["partitions"]["vendor"]["bytes"] += 10**10
        self.assertEqual(core.budget(layout, donor)["group_basic"]["remaining"], 431509504)
        donor["partitions"]["system"]["bytes"] += 431509505
        self.assertEqual(core.budget(layout, donor)["group_basic"]["remaining"], -1)
        donor["partitions"]["system_ext"] = {"bytes": 0}
        with self.assertRaises(ValueError):
            core.budget(layout, donor)

    def test_model(self):
        (self.root/"vendor").mkdir()
        props = self.root/"vendor/build.prop"
        props.write_text("ro.product.vendor.model=SM-M146B\nro.soc.model=s5e8535\n")
        with self.assertRaisesRegex(ValueError, "vendor.model"):
            core.identity(self.root, "primary")

    def test_shared_codename(self):
        (self.root/"vendor").mkdir()
        props = self.root/"vendor/build.prop"
        props.write_text("ro.product.vendor.model=SM-A176B\nro.product.vendor.device=a17x\nro.soc.model=s5e8535\n")
        with self.assertRaisesRegex(ValueError, "vendor.model"):
            core.identity(self.root, "primary")

    def test_no_secondary(self):
        with self.assertRaises(ValueError):
            prepare.validate("secondary", "a"*64)
        with self.assertRaises(ValueError):
            prepare.validate("target", "a"*64)
        with self.assertRaises(ValueError):
            prepare.validate("primary", "")

    def test_changed_links(self):
        link = self.root/"runtime"
        link.symlink_to("/apex/a")
        first = prepare.snapshot(self.root)
        link.unlink()
        link.symlink_to("/apex/b")
        self.assertNotEqual(first, prepare.snapshot(self.root))
