import unittest

from core_size import estimate


def layout(size):
    names = "system product vendor odm vendor_dlkm system_dlkm".split()
    return dict(capacity=65536, alignment=4096,
                groups=[dict(name="basic", maximum=24576)],
                partitions={k: dict(group="basic", bytes=size, sha256=k) for k in names})


class CoreSize(unittest.TestCase):
    def test_selection(self):
        result = estimate(layout(4096), layout(2048))
        self.assertEqual(result["remaining"], 4096)
        self.assertEqual(result["aligned_remaining"], 0)
        self.assertEqual(result["images"]["system_dlkm"]["role"], "target")

    def test_overflow(self):
        self.assertLess(estimate(layout(4096), layout(8192))["remaining"], 0)

    def test_new_partition(self):
        donor = layout(4096)
        donor["partitions"]["system_ext"] = donor["partitions"]["system"]
        with self.assertRaises(ValueError):
            estimate(layout(4096), donor)

    def test_split_group(self):
        target = layout(4096)
        target["partitions"]["vendor"]["group"] = "other"
        with self.assertRaises(ValueError):
            estimate(target, layout(4096))
