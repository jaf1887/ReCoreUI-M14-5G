import unittest

from health_callers import index, paths, check_receiver


class Callers(unittest.TestCase):
    def test_exact_overloads(self):
        refs = ["LB;->get(I)V", "LB;->get()V", "LC;"]
        sites, graph, parents = index([""".class LA;
.super LC;
.method public run()V
    invoke-static/range {v0 .. v0}, LB;->get(I)V
    const-string v0, "LB;->get()V"
.end method
"""], refs)
        self.assertEqual(parents["LA;"], "LC;")
        self.assertEqual(graph["LA;->run()V"], {refs[0]})
        self.assertEqual(sites[refs[0]], {("LA;->run()V", "invoke-static/range")})
        self.assertFalse(sites[refs[1]])
        self.assertEqual(sites["LC;"], {("LA;", ".super")})

    def test_cycles_and_unknowns(self):
        graph = {"start": {"a", "external"}, "a": {"start", "b"}, "b": set(), "unused": set()}
        result = paths(graph, "start")
        self.assertEqual(result["b"], ["start", "a", "b"])
        self.assertNotIn("unused", result)
        self.assertNotIn("external", result)
        with self.assertRaises(ValueError):
            paths(graph, "missing")

    def test_wrong_registration_receiver(self):
        method = """.method public e()V
new-instance v0, LK/f;
iget-object v1, p0, Lp/b;->a:Landroid/content/Context;
invoke-direct {v0, v1}, LK/f;-><init>(Landroid/content/Context;)V
invoke-virtual {p0, v0}, Lp/b;->j(Lq/q;)V
.end method"""
        check_receiver(method)
        with self.assertRaises(ValueError):
            check_receiver(method.replace("{p0, v0}", "{p0, v2}"))
