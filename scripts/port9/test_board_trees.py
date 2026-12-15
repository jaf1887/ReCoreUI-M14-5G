import struct
import unittest

from board_trees import changed, nodes, power_nodes, ranges, table


def words(*values):
    return struct.pack(">%dI" % len(values), *values)


def blob(low=0, high=1):
    names = b"dtbo-hw_rev\0dtbo-hw_rev_end\0"
    body = words(1, 0, 3, 4, 0, low, 3, 4, 12, high, 2, 9)
    start = 56 + len(body)
    return (words(0xd00dfeed, start+len(names), 56, start, 40, 17, 16, 0,
                  len(names), len(body)) + bytes(16) + body + names)


class BoardTests(unittest.TestCase):
    def test_table(self):
        dt = blob()
        raw = (words(0xd7b7ab1e, 64+len(dt), 32, 32, 1, 32, 2048, 0)
               + words(len(dt), 64, 0, 0, 0, 1, 0, 0) + dt)
        self.assertEqual(table(raw), [(0, 1, dt)])
        for bad in (raw[:-1], raw[:36]+words(60)+raw[40:]):
            with self.assertRaises(ValueError):
                table(bad)

    def test_ranges(self):
        ranges([(0, 1, blob()), (2, 3, blob(2, 3))], "dtbo", 3)
        for low, high in [(1, 3), (3, 3), (2, 1), (2, 2)]:
            with self.assertRaises(ValueError):
                ranges([(0, 1, blob()), (low, high, blob(low, high))], "dtbo", 3)
        with self.assertRaises(ValueError):
            ranges([(0, 3, blob())], "dtbo", 3)

    def test_properties(self):
        self.assertEqual(nodes(blob())["/"]["dtbo-hw_rev_end"], words(1))
        for index in (0, 300):
            with self.assertRaises(ValueError):
                nodes(blob()[:88]+words(index)+blob()[92:])

    def test_diff(self):
        self.assertEqual(changed(nodes(blob()), nodes(blob(0, 3))),
                         {"/": ["dtbo-hw_rev_end"]})
        with self.assertRaises(ValueError):
            changed(nodes(blob()), {})

    def test_parent(self):
        tree = {"/": {}, "/bus": {"status": b"disabled\0"},
                "/bus/battery": {"status": b"okay\0"}}
        self.assertEqual(power_nodes(tree)["/bus/battery"]["unavailable"], ["/bus"])
