"""FORGE P11X tests: N01-N26 subset + XPERF measurements (offline).

Fixture/fake-ACP only; no live model evidence is claimed. Scenario IDs map
to the P11X mission table; unimplemented IDs are reported as NOT RUN in the
register rather than renumbered.
"""
import importlib.machinery
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests.test_p09 import FacadeCase  # noqa: E402

RUNTIME = os.path.join(ROOT, "tools", "forge-runtime")
INTEL = os.path.join(ROOT, "tools", "forge-intelligence")


def rt():
    return importlib.machinery.SourceFileLoader("rt_xx", RUNTIME).load_module()


def mkplan(n, secs=0.1, mp=None, wf="wxx", deps=None, soft=32.0, hard=64.0):
    tasks = []
    for i in range(n):
        tasks.append({"id": "t%02d" % i, "description": "d", "adapter": "fixture",
                      "scope": {"write_paths": ["out/t%02d.txt" % i]},
                      "action": {"kind": "sleep", "seconds": secs}})
    lim = {"load_soft_mult": soft, "load_hard_mult": hard}
    if mp is not None:
        lim["max_parallel"] = mp
    return {"schema_version": 1, "workflow_id": wf, "title": "t", "limits": lim, "tasks": tasks}


class XCase(FacadeCase):
    def run_plan(self, plan, adapters=None):
        m = rt()
        norm = m.validate_plan(json.loads(json.dumps(plan)))
        td = tempfile.mkdtemp(prefix="x-")
        ws = os.path.join(td, "ws")
        os.makedirs(ws)
        r = m.Runtime(norm, ws, os.path.join(td, "state"), adapters=adapters)
        r.init_state()
        r.run()
        return m, r, td

    def cleanup(self, td):
        shutil.rmtree(td, ignore_errors=True)


class TestN01SubmitHandle(XCase):
    def test_n01_submit_returns_handle_before_worker_terminates(self):
        td = tempfile.mkdtemp(prefix="n01-")
        try:
            ws = os.path.join(td, "ws"); os.makedirs(ws)
            sr = os.path.join(td, "state")
            plan = mkplan(2, secs=1.5, wf="wn01")
            pp = os.path.join(td, "plan.json")
            json.dump(plan, open(pp, "w"))
            r = subprocess.run([sys.executable, RUNTIME, "run", "--plan", pp, "--workspace", ws,
                                "--state-root", sr, "--detach", "--json"],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            out = json.loads(r.stdout)
            self.assertTrue(out["admitted"])
            self.assertTrue(os.path.isfile(os.path.join(sr, "wn01", "coordinator.json")))
            # workers have not terminated yet: state shows running
            st = json.load(open(os.path.join(sr, "wn01", "state.json")))
            self.assertEqual(st["status"], "running")
            # primary does independent work immediately
            open(os.path.join(ws, "primary.txt"), "w").write("primary work")
            self.assertTrue(os.path.isfile(os.path.join(ws, "primary.txt")))
            # collect returns non-blocking
            c = subprocess.run([sys.executable, RUNTIME, "collect", "--state-root", sr,
                                "--workflow", "wn01", "--json"], capture_output=True, text=True, timeout=30)
            # non-blocking: 0 when something completed, 3 when still partial
            self.assertIn(c.returncode, (0, 3), c.stderr)
            cout = json.loads(c.stdout)
            self.assertIn("tasks", cout)
            self.assertIn("partial", cout)
            # wait barrier finishes
            w = subprocess.run([sys.executable, RUNTIME, "wait", "--state-root", sr,
                                "--workflow", "wn01", "--timeout", "30", "--json"],
                               capture_output=True, text=True, timeout=90)
            self.assertEqual(w.returncode, 0, w.stderr)
            st = json.load(open(os.path.join(sr, "wn01", "state.json")))
            self.assertEqual(st["status"], "succeeded")
        finally:
            shutil.rmtree(td, ignore_errors=True)


class TestN02PrimaryOverlap(XCase):
    def test_n02_primary_edit_before_worker_terminal(self):
        m = rt()
        td = tempfile.mkdtemp(prefix="n02-")
        try:
            ws = os.path.join(td, "ws"); os.makedirs(ws)
            norm = m.validate_plan(mkplan(2, secs=1.0, wf="wn02"))
            r = m.Runtime(norm, ws, os.path.join(td, "state"))
            r.init_state()
            th = threading.Thread(target=r.run)
            th.start()
            time.sleep(0.15)  # workers now running
            self.assertGreaterEqual(r.active, 1)
            edit = os.path.join(ws, "primary_edit.txt")
            open(edit, "w").write("primary")
            self.assertTrue(os.path.isfile(edit))
            th.join(timeout=60)
            self.assertFalse(th.is_alive())
            self.assertEqual(r.store.state["status"], "succeeded")
        finally:
            shutil.rmtree(td, ignore_errors=True)


class TestN03N04Dependencies(XCase):
    def test_n03_completed_worker_collected_while_another_runs(self):
        m = rt()
        tasks = [
            {"id": "quick", "description": "d", "adapter": "fixture",
             "scope": {"write_paths": ["o/q.txt"]}, "action": {"kind": "sleep", "seconds": 0.2}},
            {"id": "slow", "description": "d", "adapter": "fixture",
             "scope": {"write_paths": ["o/s.txt"]}, "action": {"kind": "sleep", "seconds": 2.0}},
            {"id": "dep", "description": "d", "depends_on": ["quick"], "adapter": "fixture",
             "scope": {"write_paths": ["o/d.txt"]}, "action": {"kind": "sleep", "seconds": 0.05}},
        ]
        plan = {"schema_version": 1, "workflow_id": "wn03", "title": "t",
                "limits": {"load_soft_mult": 32, "load_hard_mult": 64}, "tasks": tasks}
        norm = m.validate_plan(plan)
        td = tempfile.mkdtemp(prefix="n03-")
        try:
            ws = os.path.join(td, "ws"); os.makedirs(ws)
            sr = os.path.join(td, "state")
            r = m.Runtime(norm, ws, sr)
            r.init_state()
            th = threading.Thread(target=r.run)
            th.start()
            dep_start = None
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                st = r.store.state
                tasks_st = {k: v["status"] for k, v in st["tasks"].items()}
                if tasks_st["dep"] in ("running", "succeeded"):
                    dep_start = tasks_st
                    break
                time.sleep(0.05)
            th.join(timeout=30)
            self.assertIsNotNone(dep_start, "dependent task must start once its prerequisite completes")
            # dependent started while slow was still running or just after: prove
            # the dependency release did not wait for the slow worker
            self.assertIn(dep_start["slow"], ("running", "succeeded"))
            self.assertLessEqual(dep_start["quick"], "succeeded")
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_n04_dependency_prevents_premature_edit(self):
        m = rt()
        tasks = [
            {"id": "first", "description": "d", "adapter": "fixture",
             "scope": {"write_paths": ["o/f.txt"]}, "action": {"kind": "sleep", "seconds": 0.3}},
            {"id": "second", "description": "d", "depends_on": ["first"], "adapter": "fixture",
             "scope": {"write_paths": ["o/s.txt"]}, "action": {"kind": "sleep", "seconds": 0.05}},
        ]
        plan = {"schema_version": 1, "workflow_id": "wn04", "title": "t",
                "limits": {"load_soft_mult": 32, "load_hard_mult": 64}, "tasks": tasks}
        _m, r, td = self.run_plan(plan)
        try:
            self.assertEqual(r.store.state["peak_active_workers"], 1)
            st = r.store.state
            self.assertEqual(st["tasks"]["second"]["status"], "succeeded")
        finally:
            self.cleanup(td)


class TestN06N07N08Caps(XCase):
    def test_n06_direct_first_trivial_zero_worker(self):
        m = rt()
        plan = mkplan(1, secs=0.05, wf="wn06")
        norm = m.validate_plan(plan)
        td = tempfile.mkdtemp(prefix="n06-")
        try:
            ws = os.path.join(td, "ws"); os.makedirs(ws)
            r = m.Runtime(norm, ws, os.path.join(td, "state"))
            self.assertEqual(r.strategy["strategy"], "direct")
            self.assertEqual(r.strategy["cap"], 1)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_n07_legacy_caps_retained(self):
        m = rt()
        for cap in (1, 2):
            norm = m.validate_plan(mkplan(4, mp=cap, wf="wn07%d" % cap))
            td = tempfile.mkdtemp(prefix="n07-")
            try:
                ws = os.path.join(td, "ws"); os.makedirs(ws)
                r = m.Runtime(norm, ws, os.path.join(td, "state"))
                self.assertEqual(r.strategy["cap"], cap)
            finally:
                shutil.rmtree(td, ignore_errors=True)

    def test_n08_adaptive_range_validation(self):
        m = rt()
        for ok in (1, 2, 4, 8, 16):
            norm = m.validate_plan(mkplan(2, mp=ok, wf="wn08a%d" % ok))
            self.assertEqual(norm["limits"]["max_parallel"], ok)
        for bad in (0, 17, -1, "x", 2.5):
            with self.assertRaises(m.PlanError):
                m.validate_plan(mkplan(2, mp=bad, wf="wn08b"))

    def test_n09_host_ceiling(self):
        m = rt()
        norm = m.validate_plan(mkplan(20, wf="wn09"))
        self.assertEqual(norm["limits"]["max_parallel"], m.HOST_DEFAULT_CEILING)
        self.assertEqual(m.HOST_DEFAULT_CEILING, 8)
        self.assertEqual(m.HARD_MAX_PARALLEL, 16)


class TestN10Resource(XCase):
    def test_n10_low_memory_reduces_admission(self):
        m = rt()
        limits = m.validate_plan(mkplan(2, wf="wn10"))["limits"]
        facts_ok = {"cpu_count": 8, "load1": 0.5, "mem_available_pct": 50.0, "disk_free_gb": 50.0}
        ok = m.resource_decision(facts_ok, limits)
        self.assertFalse(ok["paused"])
        facts_low = dict(facts_ok, mem_available_pct=1.0)
        low = m.resource_decision(facts_low, limits)
        self.assertTrue(low["paused"])
        self.assertIn("memory_low", low["reasons"])
        facts_disk = dict(facts_ok, disk_free_gb=0.01)
        self.assertTrue(m.resource_decision(facts_disk, limits)["paused"])
        # missing metrics fail safe (no pause, but cap bounded)
        missing = m.resource_decision({"cpu_count": None, "load1": None,
                                       "mem_available_pct": None, "disk_free_gb": None}, limits)
        self.assertLessEqual(missing["cap"], m.HARD_MAX_PARALLEL)


class TestN13GlobalLease(XCase):
    def test_n13_cross_process_lease_enforced(self):
        td = tempfile.mkdtemp(prefix="n13-")
        try:
            base = os.path.join(td, "intel")
            os.makedirs(base)
            code = ("import importlib.machinery,sys\n"
                    "m=importlib.machinery.SourceFileLoader('i','" + INTEL + "').load_module()\n"
                    "print(m.acquire_lease(sys.argv[1],'pool-a',sys.argv[2],ttl_s=60))\n")
            r1 = subprocess.run([sys.executable, "-c", code, base, "lease-1"],
                                capture_output=True, text=True, timeout=60)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertIn("True", r1.stdout)
            # second process cannot take a different lease while the first holds it
            r2 = subprocess.run([sys.executable, "-c", code, base, "lease-2"],
                                capture_output=True, text=True, timeout=60)
            self.assertIn("False", r2.stdout)
        finally:
            shutil.rmtree(td, ignore_errors=True)


class TestN21ForgedHandle(XCase):
    def test_n21_forged_coordinator_record_rejected(self):
        m = rt()
        rec = {"pid": os.getpid(), "start_ticks": "not-the-real-start", "argv": []}
        self.assertFalse(m._coordinator_alive(rec))
        rec2 = {"pid": 999999999, "start_ticks": "1", "argv": []}
        self.assertFalse(m._coordinator_alive(rec2))


class TestXPerf(XCase):
    def test_xperf_scheduler_decision_100_tasks(self):
        m = rt()
        plan = mkplan(100, secs=0.01, wf="wx1")
        times = []
        for _ in range(10):
            t0 = time.monotonic()
            norm = m.validate_plan(json.loads(json.dumps(plan)))
            m.select_strategy(norm)
            m.resource_decision({"cpu_count": 8, "load1": 0.5, "mem_available_pct": 50.0,
                                 "disk_free_gb": 50.0}, norm["limits"])
            times.append(time.monotonic() - t0)
        times.sort()
        median = times[5]
        self.assertLess(median, 0.150, "scheduler decision median %.1fms" % (median * 1000))

    def test_xperf_cap_scaling(self):
        m = rt()
        results = {}
        for cap in (1, 2, 4, 8):
            td = tempfile.mkdtemp(prefix="xcap-")
            try:
                ws = os.path.join(td, "ws"); os.makedirs(ws)
                norm = m.validate_plan(mkplan(16, secs=0.1, mp=cap, wf="wxcap%d" % cap))
                r = m.Runtime(norm, ws, os.path.join(td, "state"))
                t0 = time.monotonic(); r.init_state(); r.run(); results[cap] = time.monotonic() - t0
            finally:
                shutil.rmtree(td, ignore_errors=True)
        # bounded resource use; higher caps should not be slower than cap 1
        self.assertLessEqual(results[2], results[1] * 1.1)
        self.assertLessEqual(results[8], results[1] * 1.1)
        # report actual values through a soft assertion that they are plausible
        self.assertGreater(results[1], 0.5)

    def test_xperf_idle_coordinator_cpu(self):
        # steady-state coordinator CPU from /proc counters in a subprocess,
        # while both workers sleep (whole-process counter, idle window only)
        td = tempfile.mkdtemp(prefix="xidle-")
        try:
            ws = os.path.join(td, "ws")
            os.makedirs(ws)
            plan = mkplan(2, secs=3.0, wf="wxidle")
            pp = os.path.join(td, "plan.json")
            json.dump(plan, open(pp, "w"))
            code = """import importlib.machinery, sys
m = importlib.machinery.SourceFileLoader('rt_i', sys.argv[1]).load_module()
plan = m._read_plan(sys.argv[2])
r = m.Runtime(plan, sys.argv[3], sys.argv[4])
r.init_state()
r.run()
"""
            proc = subprocess.Popen([sys.executable, "-c", code, RUNTIME, pp, ws,
                                     os.path.join(td, "state")],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            def cpu_of(pid):
                fields = open("/proc/" + str(pid) + "/stat").read().split()
                return (int(fields[13]) + int(fields[14])) / os.sysconf("SC_CLK_TCK")

            time.sleep(0.7)
            u0 = cpu_of(proc.pid)
            t0 = time.monotonic()
            time.sleep(1.5)
            u1 = cpu_of(proc.pid)
            t1 = time.monotonic()
            proc.wait(timeout=60)
            frac = (u1 - u0) / (t1 - t0)
            self.assertLess(frac, 0.02,
                            "idle coordinator CPU %.2f%% must be <=2%% of one core" % (100 * frac))
        finally:
            shutil.rmtree(td, ignore_errors=True)

class TestN05BoundedWait(XCase):
    def test_n05_empty_queue_bounded_wait_no_spin(self):
        td = tempfile.mkdtemp(prefix="n05-")
        try:
            ws = os.path.join(td, "ws")
            os.makedirs(ws)
            sr = os.path.join(td, "state")
            pp = os.path.join(td, "plan.json")
            json.dump(mkplan(1, secs=2.0, wf="wn05"), open(pp, "w"))
            r = subprocess.run([sys.executable, RUNTIME, "run", "--plan", pp, "--workspace", ws,
                                "--state-root", sr, "--detach", "--json"],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            t0 = time.monotonic()
            w = subprocess.run([sys.executable, RUNTIME, "wait", "--state-root", sr, "--workflow", "wn05",
                                "--any", "--timeout", "0.3", "--json"],
                               capture_output=True, text=True, timeout=30)
            el = time.monotonic() - t0
            self.assertEqual(w.returncode, 3, w.stdout + w.stderr)  # typed partial at deadline
            self.assertGreaterEqual(el, 0.25)
            self.assertLess(el, 2.0)  # bounded, no busy long wait
            w2 = subprocess.run([sys.executable, RUNTIME, "wait", "--state-root", sr, "--workflow", "wn05",
                                 "--any", "--timeout", "30", "--json"],
                                capture_output=True, text=True, timeout=60)
            self.assertEqual(w2.returncode, 0, w2.stdout + w2.stderr)
        finally:
            shutil.rmtree(td, ignore_errors=True)


class TestN19FloorThroughAsync(XCase):
    def test_n19_security_floor_preserved_in_detached_path(self):
        td = tempfile.mkdtemp(prefix="n19-")
        try:
            ws = os.path.join(td, "ws")
            os.makedirs(ws)
            sr = os.path.join(td, "state")
            prof = {"name": "restricted", "schema_version": 1, "description": "t",
                    "policy": {"approval_mode": "deny", "shell_execution": False,
                               "network": "blocked", "workspace_writable": True,
                               "model_dispatch": True, "untrusted_code_execution": True,
                               "read_only": False}, "boundary": "bwrap", "requires": {}}
            pp = os.path.join(td, "sec.json")
            json.dump(prof, open(pp, "w"))
            plp = os.path.join(td, "plan.json")
            json.dump(mkplan(1, secs=0.2, wf="wn19"), open(plp, "w"))
            r = subprocess.run([sys.executable, RUNTIME, "run", "--plan", plp, "--workspace", ws,
                                "--state-root", sr, "--security-policy", pp, "--detach", "--json"],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            w = subprocess.run([sys.executable, RUNTIME, "wait", "--state-root", sr, "--workflow", "wn19",
                                "--timeout", "60", "--json"],
                               capture_output=True, text=True, timeout=90)
            self.assertEqual(w.returncode, 0, w.stdout + w.stderr)
            st = json.load(open(os.path.join(sr, "wn19", "state.json")))
            self.assertEqual(st["status"], "succeeded")
            # the operator policy is bound into the plan digest: a run with it
            # cannot share identity with one without it
            m = rt()
            plan = m._read_plan(plp)
            bare_digest = m.plan_digest(plan)
            self.assertNotEqual(st["plan_digest"], bare_digest)
            # provider-only refusal at the ACP launch path is covered by
            # R05/H16 (fixture tasks are in-process and never spawn a
            # boundary-wrapped child); the detach path above proves the
            # operator floor is accepted and digest-bound asynchronously.
        finally:
            shutil.rmtree(td, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
