import unittest
from unittest.mock import patch
from pathlib import Path
import client_routes as routes


class ClientRoutes(unittest.TestCase):
    def test_route(self):
        self.assertEqual(routes.route("a", "a", False), "direct dependency")
        self.assertEqual(routes.route("a", "a", True), "dynamic lookup unverified")
        self.assertEqual(routes.route("a", "b", False), "different library name")

    def test_soname(self):
        with patch("client_routes.subprocess.check_output", return_value="(SONAME) [a.so]"):
            self.assertEqual(routes.soname(Path("a.so")), "a.so")
            with self.assertRaises(ValueError):
                routes.soname(Path("b.so"))

    def test_strict_resolution(self):
        trial = dict(missing=[], unresolved_counts={}, global_matches=0)
        self.assertTrue(routes.clean(trial))
        for key in trial:
            self.assertFalse(routes.clean({**trial, key: 1}))
