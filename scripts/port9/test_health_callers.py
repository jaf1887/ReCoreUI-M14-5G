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

    def test_protected_ranges(self):
        from health_callers import protected_sites
        call = "invoke-static {}, LB;->get()V"
        body = f"""{call}
:start
{call}
:end
.catch Ljava/lang/Exception; {{:start .. :end}} :fail
.catchall {{:start .. :end}} :cleanup
{call}
:fail
:cleanup"""
        sites = protected_sites(body, "LB;->get()V")
        self.assertEqual([len(s["handlers"]) for s in sites], [0, 2, 0])
        self.assertEqual(sites[1]["handlers"][1]["type"], "catchall")
        with self.assertRaises(ValueError):
            protected_sites(body, "LB;->get(I)V")

    def test_propagation(self):
        from health_callers import protection
        files = [""".class LA;
.method public start()V
:t
invoke-direct {p0}, LA;->next()V
:u
.catch Ljava/lang/Throwable; {:t .. :u} :u
.end method
.method private next()V
invoke-static {}, LB;->get()V
.end method"""]
        route = ["LA;->start()V", "LA;->next()V"]
        sites = {"LB;->get()V": [dict(startup_path=route, operation="invoke-static")]}
        hops = protection(files, sites)[0]["hops"]
        self.assertEqual(hops[0]["sites"][0]["handlers"][0]["type"], "Ljava/lang/Throwable;")
        self.assertFalse(hops[1]["sites"][0]["handlers"])
