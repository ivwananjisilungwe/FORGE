"""FORGE P05 tests: intelligence catalog, routing, quota, budgets, continuity."""
import importlib.machinery
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTEL = os.path.join(ROOT, "tools", "forge-intelligence")
RUNTIME = os.path.join(ROOT, "tools", "forge-runtime")
INSTALL = os.path.join(ROOT, "tools", "forge-install")
NOW0 = 1765000000.0  # fixed epoch for injected-clock tests


def load_intel():
    return importlib.machinery.SourceFileLoader("forge_intelligence_t", INTEL).load_module()


def route(rid, pool="pool-a", billing="free", scope="*", ctx=128000, tools=True, structured=False, cap=0):
    return {"id": rid, "provider": "prov", "model": "prov/" + rid, "pool": pool,
            "billing": {"class": billing, "evidence": "fixture evidence"},
            "authorization": {"status": "authorized", "scope": scope},
            "capabilities": {"context_tokens": ctx, "tools": tools,
                             "structured": structured, "modalities": ["text"]},
            "limits": {"max_cost_usd_per_task": cap},
            "provenance": {"source": "operator", "ts": "fixture"}}


def profile(**kw):
    p = {"task_id": "t1", "work_class": "implementation", "max_cost_usd": 0,
         "requires_tools": True}
    p.update(kw)
    return p


class IntelCase(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="forge-p05-")
        self.state = os.path.join(self.td, "state")
        os.makedirs(self.state)
        self.env = dict(os.environ)
        self.env.update({"XDG_STATE_HOME": self.state,
                         "FORGE_INTEL_NOW": str(NOW0)})

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def intel(self, *args, timeout=120):
        return subprocess.run([sys.executable, INTEL] + list(args), capture_output=True,
                              text=True, timeout=timeout, env=self.env)

    def write_json(self, name, obj):
        path = os.path.join(self.td, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(obj, fh)
        return path

    def write_catalog(self, routes):
        return self.write_json("catalog.json", {"schema_version": 1, "routes": routes})


class TestCatalogIntel(IntelCase):
    def test_i01_catalog_validation(self):
        mod = load_intel()
        good = {"schema_version": 1, "routes": [route("r1")]}
        mod.validate_catalog(good)
        bad = {"schema_version": 1, "routes": [dict(route("r1"), bogus=1)]}
        with self.assertRaises(Exception):
            mod.validate_catalog(bad)
        bad2 = {"schema_version": 1, "routes": [route("r1")]}
        bad2["routes"][0]["billing"] = {"class": "free"}  # no evidence
        with self.assertRaises(Exception):
            mod.validate_catalog(bad2)
        bad3 = {"schema_version": 99, "routes": []}
        with self.assertRaises(Exception):
            mod.validate_catalog(bad3)

    def test_i01_doctor_redacts_evidence(self):
        r = route("rsecret")
        r["billing"]["evidence"] = "SECRET-MARKER-12345"
        cp = self.write_catalog([r])
        out = self.intel("catalog", "list", "--catalog", cp, "--json")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotIn("SECRET-MARKER", out.stdout)

    def test_i03_filters_and_no_eligible(self):
        mod = load_intel()
        cat = {"schema_version": 1, "routes": [
            route("free-a"),
            route("paid-b", billing="paid", cap=1.0),
            route("notools", tools=False),
            route("smallctx", ctx=1000),
        ]}
        health = {"schema_version": 1, "pools": {}, "routes": {}}
        dec = mod.decide(profile(est_context_tokens=5000), cat, health, [], now_ts=NOW0)
        self.assertEqual(dec["selected"], "free-a")
        excl = {e["route_id"]: e["reasons"] for e in dec["excluded"]}
        self.assertIn("billing_not_free_zero_cap", excl["paid-b"])
        self.assertIn("tools_required", excl["notools"])
        self.assertIn("context_capacity_insufficient", excl["smallctx"])
        dec2 = mod.decide(profile(max_cost_usd=0, requires_tools=True, est_context_tokens=999999),
                          {"schema_version": 1, "routes": [route("only-paid", billing="paid", cap=1.0)]},
                          health, [], now_ts=NOW0)
        self.assertIsNone(dec2["selected"])

    def test_i03_stable_tiebreak_and_preference(self):
        mod = load_intel()
        cat = {"schema_version": 1, "routes": [route("zeta"), route("alpha")]}
        health = {"schema_version": 1, "pools": {}, "routes": {}}
        d1 = mod.decide(profile(), cat, health, [], now_ts=NOW0)
        d2 = mod.decide(profile(), cat, health, [], now_ts=NOW0)
        self.assertEqual(d1["selected"], d2["selected"])
        self.assertEqual(d1["selected"], "alpha")  # stable tie-break by route id
        d3 = mod.decide(profile(preferred_route="zeta"), cat, health, [], now_ts=NOW0)
        self.assertEqual(d3["selected"], "zeta")

    def test_i04_quota_observation_and_retry_after(self):
        cp = self.write_catalog([route("r1", pool="pool-x")])
        r = self.intel("observe", "--route", "r1", "--category", "quota_exhausted",
                       "--retry-after-s", "3600", "--catalog", cp, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        health = json.load(open(os.path.join(self.state, "forge-intelligence", "health.json"), encoding="utf-8"))
        pool = health["pools"]["pool-x"]
        self.assertEqual(pool["state"], "open")
        import time as _t
        self.assertEqual(pool["retry_at"], _t.strftime("%Y-%m-%dT%H:%M:%SZ", _t.gmtime(NOW0 + 3600)))
        # malformed retry value via API default: observe without retry-after -> 3600 default
        r = self.intel("observe", "--route", "r1", "--category", "quota_exhausted", "--catalog", cp, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_i05_shared_pool_no_fanout_and_persistence(self):
        cp = self.write_catalog([route("a1", pool="shared"), route("a2", pool="shared"),
                                 route("a3", pool="shared"), route("other", pool="other-pool")])
        prof = self.write_json("prof.json", profile())
        r = self.intel("observe", "--route", "a1", "--category", "quota_exhausted",
                       "--retry-after-s", "7200", "--catalog", cp, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        # fresh process: all shared-pool routes excluded, independent pool selectable
        r = self.intel("decide", "--catalog", cp, "--profile", prof, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        dec = json.loads(r.stdout)
        self.assertNotIn(dec["selected"], ("a1", "a2", "a3"))
        ex = {e["route_id"] for e in dec["excluded"]}
        self.assertTrue({"a1", "a2", "a3"} <= ex)
        # half-open after expiry via injected clock
        self.env["FORGE_INTEL_NOW"] = str(NOW0 + 7201)
        r = self.intel("decide", "--catalog", cp, "--profile", prof, "--json")
        dec = json.loads(r.stdout)
        excl2 = {e["route_id"]: e["reasons"] for e in dec["excluded"]}
        self.assertNotIn("pool_open", excl2.get("a1", []))
        self.assertNotIn("pool_cooldown", excl2.get("a1", []))

    def test_i06_half_open_single_lease(self):
        cp = self.write_catalog([route("r1", pool="pool-x")])
        self.intel("observe", "--route", "r1", "--category", "quota_exhausted",
                   "--retry-after-s", "10", "--catalog", cp, "--json")
        self.env["FORGE_INTEL_NOW"] = str(NOW0 + 11)
        r1 = self.intel("lease", "--pool", "pool-x", "--id", "lease-1", "--json")
        self.assertEqual(r1.returncode, 0, r1.stdout)
        r2 = self.intel("lease", "--pool", "pool-x", "--id", "lease-2", "--json")
        self.assertEqual(r2.returncode, 4)
        # failed probe reopens with cooldown
        r = self.intel("observe", "--route", "r1", "--category", "transient_429",
                       "--retry-after-s", "60", "--catalog", cp, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        health = json.load(open(os.path.join(self.state, "forge-intelligence", "health.json"), encoding="utf-8"))
        self.assertEqual(health["pools"]["pool-x"]["state"], "cooldown")

    def test_i07_error_taxonomy_mapping(self):
        mod = importlib.machinery.SourceFileLoader("forge_runtime_t", RUNTIME).load_module()
        self.assertEqual(mod._acp_error_category({"error": {"data": {"status": 429}}})[0], "transient_429")
        self.assertEqual(mod._acp_error_category({"error": {"data": {"status": 401}}})[0], "auth")
        self.assertEqual(mod._acp_error_category({"error": {"data": {"status": 403}}})[0], "auth")
        self.assertEqual(mod._acp_error_category({"error": {"message": "boom"}})[0], "provider_unavailable")
        cat, ra = mod._acp_error_category({"error": {"data": {"status": 429, "retryAfterMs": 60000}}})
        self.assertEqual((cat, ra), ("transient_429", 60.0))
        self.assertIn("auth", mod.FAIL_CATEGORIES)

    def test_i08_budget_reserve_settle(self):
        mod = load_intel()
        base = self.state
        free_r = route("free1")
        rid = mod.budget_reserve(base, "t1", free_r, 0.0, now_ts=NOW0)
        self.assertTrue(rid)
        mod.budget_settle(base, rid, None, now_ts=NOW0)
        budgets = mod.load_budgets(base)
        self.assertIn("free1", budgets["unknown_cost_routes"])  # unknown stays flagged
        # paid unknown-cost declined at zero ceiling via decide-level reserve input
        paid_r = route("paid1", billing="paid", cap=5.0)
        with self.assertRaises(Exception):
            mod.budget_reserve(base, "t2", paid_r, None, now_ts=NOW0)
        # race: two reservations against ceiling 1.0
        budgets2 = mod.load_budgets(base)
        budgets2["ceilings"] = {"max_cost_usd_total": 1.0}
        mod._atomic_write_json(os.path.join(base, "budgets.json"), budgets2)
        r1 = mod.budget_reserve(base, "t3", paid_r, 0.6, now_ts=NOW0)
        with self.assertRaises(Exception):
            mod.budget_reserve(base, "t4", paid_r, 0.6, now_ts=NOW0)
        mod.budget_settle(base, r1, 0.5, now_ts=NOW0)
        budgets3 = mod.load_budgets(base)
        self.assertAlmostEqual(budgets3["spent"]["paid1"], 0.5)
        with self.assertRaises(Exception):
            mod.budget_settle(base, r1, 0.5, now_ts=NOW0)  # replay refused

    def test_i09_context_capacity_exclusion(self):
        mod = load_intel()
        cat = {"schema_version": 1, "routes": [route("small", ctx=1000)]}
        health = {"schema_version": 1, "pools": {}, "routes": {}}
        dec = mod.decide(profile(est_context_tokens=5000), cat, health, [], now_ts=NOW0)
        self.assertIsNone(dec["selected"])
        self.assertIn("context_capacity_insufficient", dec["excluded"][0]["reasons"])




class TestContinuityIntel(IntelCase):
    def _graph(self):
        return {"schema_version": 1, "graph_id": "rel", "nodes": [
            {"id": "impl", "kind": "implementation", "state": "completed"},
            {"id": "offline", "kind": "offline_verification", "depends_on": ["impl"], "state": "ready"},
            {"id": "live", "kind": "live_verification", "depends_on": ["offline"], "state": "blocked_external",
             "blocker": {"category": "external", "retry_at": "2026-12-08T00:00:00Z",
                         "action_needed": "quota reset"}},
            {"id": "publish", "kind": "publication", "depends_on": ["live"], "state": "blocked_dependency",
             "blocker": {"category": "dependency", "action_needed": "live first"}},
            {"id": "docs", "kind": "implementation", "state": "ready"},
        ]}

    def test_i10_graph_ready_and_scoped_block(self):
        mod = load_intel()
        g = mod.validate_graph(self._graph())
        ex = mod.graph_explain(g, now_ts=NOW0)
        self.assertEqual(sorted(ex["ready"]), ["docs", "offline"])
        self.assertEqual(ex["publication_ready"], [])
        self.assertTrue(ex["operator_action_required"])
        # unrelated docs node can progress despite external block
        g2 = mod.graph_transition(g, "docs", "running")
        g2 = mod.graph_transition(g2, "docs", "completed")
        ex2 = mod.graph_explain(g2, now_ts=NOW0)
        self.assertEqual(ex2["publication_ready"], [])
        # publication cannot be forced ready while live blocked
        with self.assertRaises(Exception):
            mod.graph_transition(g2, "publish", "running")

    def test_i10_graph_validation_negatives(self):
        mod = load_intel()
        bad = self._graph()
        bad["nodes"].append({"id": "impl", "kind": "implementation"})
        with self.assertRaises(Exception):
            mod.validate_graph(bad)
        cyc = {"schema_version": 1, "graph_id": "c", "nodes": [
            {"id": "a", "kind": "implementation", "depends_on": ["b"]},
            {"id": "b", "kind": "implementation", "depends_on": ["a"]}]}
        with self.assertRaises(Exception):
            mod.validate_graph(cyc)

    def test_i11_graph_cli_persistence_and_corruption(self):
        gf = self.write_json("graph.json", self._graph())
        r = self.intel("graph", "init", "--id", "rel", "--file", gf, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.intel("graph", "status", "--id", "rel", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["ready"], ["offline", "docs"])
        # terminal state cannot resurrect
        r = self.intel("graph", "set-state", "--id", "rel", "--node", "impl", "--state", "ready", "--json")
        self.assertNotEqual(r.returncode, 0)
        # corrupt graph file refused cleanly
        gp = os.path.join(self.state, "forge-intelligence", "graphs", "rel.json")
        with open(gp, "w", encoding="utf-8") as fh:
            fh.write("{broken")
        r = self.intel("graph", "status", "--id", "rel", "--json")
        self.assertEqual(r.returncode, 3)
        self.assertNotIn("Traceback", r.stderr)

    def test_i12_evidence_separation(self):
        mod = load_intel()
        base = self.state
        for i in range(3):
            mod.record_observation(base, {"route_id": "fx", "pool": "p", "category": "success",
                                          "fixture": True, "acceptance": "pass",
                                          "duration_s": 1.0, "input_tokens": 100}, now_ts=NOW0)
        live = mod.load_observations(base, fixture=False)
        fixt = mod.load_observations(base, fixture=True)
        self.assertEqual(len(live), 0)
        self.assertEqual(len(fixt), 3)
        stats = mod._live_stats(live, "fx", "implementation")
        self.assertEqual(stats["n"], 0)  # fixtures never count as live evidence

    def test_i17_publication_never_ready_early(self):
        mod = load_intel()
        g = self._graph()
        # walk the honest path: offline -> live (blocked) stays blocked
        ex = mod.graph_explain(g, now_ts=NOW0)
        self.assertNotIn("publish", ex["ready"])
        self.assertEqual(ex["publication_ready"], [])


class TestRuntimeIntegration(IntelCase):
    def _runtime(self, *args, timeout=300):
        env = dict(self.env)
        return subprocess.run([sys.executable, RUNTIME] + list(args), capture_output=True,
                              text=True, timeout=timeout, env=env, cwd=self.td)

    def _ws_plan(self, task_extra=None, wid="integ"):
        ws = os.path.join(self.td, "ws")
        os.makedirs(ws, exist_ok=True)
        task = {"id": "w", "description": "write", "adapter": "fixture",
                "action": {"kind": "write_file", "path": "out.txt", "content": "hi"},
                "scope": {"read_only": False, "read_paths": [], "write_paths": ["out.txt"]}}
        if task_extra:
            task.update(task_extra)
        plan = {"schema_version": 1, "workflow_id": wid, "tasks": [task]}
        pp = os.path.join(self.td, "plan.json")
        json.dump(plan, open(pp, "w"))
        return pp, ws

    def test_i13_route_pinned_dispatch_and_stale_health(self):
        # builtin free route pinned -> dispatched, route recorded
        pp, ws = self._ws_plan({"route": "opencode-subq-free", "work_class": "implementation"})
        r = self._runtime("run", "--plan", pp, "--workspace", ws,
                          "--state-root", os.path.join(self.td, "rs"), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        st = json.load(open(os.path.join(self.td, "rs", "integ", "state.json"), encoding="utf-8"))
        self.assertEqual(st["tasks"]["w"]["attempts"][0].get("route_id"), "opencode-subq-free")
        ev = open(os.path.join(self.td, "rs", "integ", "events.jsonl"), encoding="utf-8").read()
        self.assertIn("route_selected", ev)

    def test_i13_unknown_route_declined(self):
        pp, ws = self._ws_plan({"route": "does-not-exist"})
        r = self._runtime("run", "--plan", pp, "--workspace", ws,
                          "--state-root", os.path.join(self.td, "rs"), "--json")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(os.path.join(ws, "out.txt")))

    def test_i14_hostile_decision_state_ignored(self):
        # forged budgets file with absurd schema must fail closed, not reset
        os.makedirs(os.path.join(self.state, "forge-intelligence"), exist_ok=True)
        with open(os.path.join(self.state, "forge-intelligence", "budgets.json"), "w", encoding="utf-8") as fh:
            json.dump({"schema_version": 99, "ceilings": {"max_cost_usd_total": 1e9}}, fh)
        pp, ws = self._ws_plan({"route": "opencode-subq-free"})
        r = self._runtime("run", "--plan", pp, "--workspace", ws,
                          "--state-root", os.path.join(self.td, "rs"), "--json")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(os.path.join(ws, "out.txt")))


class TestInstallerIntel(IntelCase):
    def test_i15_installer_includes_intelligence_and_preserves_state(self):
        dest = os.path.join(self.td, "cfg")
        r = subprocess.run([sys.executable, INSTALL, "install", "--dest", dest],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        tool = os.path.join(dest, "forge", "bin", "forge-intelligence")
        self.assertTrue(os.path.isfile(tool))
        self.assertTrue(os.path.isfile(os.path.join(dest, "forge", "docs", "intelligence.md")))
        keep = os.path.join(self.state, "forge-intelligence", "keep.txt")
        os.makedirs(os.path.dirname(keep), exist_ok=True)
        open(keep, "w").write("keep")
        r = subprocess.run([sys.executable, INSTALL, "uninstall", "--dest", dest],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(tool))
        self.assertTrue(os.path.isfile(keep))


class TestLiveIntel(IntelCase):
    def test_live_route_dispatch_opt_in(self):
        if os.environ.get("FORGE_LIVE_ACP") != "1":
            self.skipTest("live ACP opt-in not enabled (FORGE_LIVE_ACP=1)")
        import glob as _glob
        if not _glob.glob(os.path.expanduser("~/.local/share/rune-opencode/cli/*/opencode-cli")):
            self.skipTest("bundled opencode CLI not available")
        ws = os.path.join(self.td, "ws")
        os.makedirs(ws)
        home = os.path.join(self.td, "home")
        cfg = os.path.join(home, ".config", "opencode")
        os.makedirs(cfg)
        stage = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "forge-stage"),
                                "--dest", cfg], capture_output=True, text=True, timeout=120, env=self.env)
        self.assertEqual(stage.returncode, 0, stage.stderr)
        with open(os.path.join(cfg, "opencode.json"), "w", encoding="utf-8") as fh:
            json.dump({"default_agent": "forge", "model": "opencode/subq-savant-1.4-free"}, fh)
        task = {"id": "live", "description": "say ok", "adapter": "acp", "route": "opencode-subq-free",
                "work_class": "small_fix",
                "action": {"kind": "prompt", "text": "Reply with exactly OK and nothing else."},
                "scope": {"read_only": True, "read_paths": [], "write_paths": []},
                "model": "opencode/subq-savant-1.4-free"}
        plan = {"schema_version": 1, "workflow_id": "live-i", "tasks": [task]}
        pp = os.path.join(self.td, "liveplan.json")
        json.dump(plan, open(pp, "w"))
        env = dict(self.env)
        env.update({"HOME": home})
        r = subprocess.run([sys.executable, RUNTIME, "run", "--plan", pp, "--workspace", ws,
                            "--state-root", os.path.join(self.td, "rs"), "--json"],
                           capture_output=True, text=True, timeout=600, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        st = json.load(open(os.path.join(self.td, "rs", "live-i", "state.json"), encoding="utf-8"))
        self.assertEqual(st["tasks"]["live"]["attempts"][0].get("route_id"), "opencode-subq-free")


if __name__ == "__main__":
    unittest.main()
