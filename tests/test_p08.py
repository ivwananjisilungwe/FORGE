"""FORGE P08 tests: benchmark engine E01-E20 (offline, deterministic)."""
import fcntl
import hashlib
import importlib.machinery
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "tools", "forge-bench")
INSTALL = os.path.join(ROOT, "tools", "forge-install")
RUNTIME = os.path.join(ROOT, "tools", "forge-runtime")
CORPUS = os.path.join(ROOT, "tests", "benchmarks")
CANARY = "CANARY-SECRET-" + "99aa77"
UC = (
    "import subprocess, sys\n"
    "work = sys.argv[1]\n"
    "r = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'], cwd=work, capture_output=True, text=True)\n"
    "print((r.stdout or '')[-2000:])\n"
    "print((r.stderr or '')[-2000:])\n"
    "sys.exit(0 if r.returncode == 0 else 1)\n"
)


def bmod():
    return importlib.machinery.SourceFileLoader("forge_bench_t", BENCH).load_module()


class BenchCase(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="forge-p08-")
        self.ws = os.path.join(self.td, "ws")
        os.makedirs(self.ws)
        self.env = dict(os.environ)
        self.env.update({"XDG_STATE_HOME": os.path.join(self.td, "xdg"),
                         "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"})
        self.env.pop("FORGE_BENCH_NOW", None)

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def bench(self, *args, timeout=300, env_extra=None):
        env = dict(self.env)
        if env_extra:
            env.update(env_extra)
        return subprocess.run([sys.executable, BENCH] + list(args), capture_output=True,
                              text=True, timeout=timeout, env=env, cwd=self.ws)

    def bench_json(self, *args, **kw):
        if args and args[0] in ("run", "resume", "compare", "report", "status", "audit", "doctor", "list", "validate", "plan") and "--json" not in args:
            args = (args[0], "--json") + args[1:]
        r = self.bench(*args, **kw)
        return r, json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}

    def state_base(self):
        pid = hashlib.sha256(os.path.realpath(self.ws).encode()).hexdigest()[:16]
        return os.path.join(self.td, "xdg", "forge-bench", pid)

    def records(self, run_id):
        adir = os.path.join(self.state_base(), run_id, "attempts")
        out = []
        for f in sorted(os.listdir(adir)):
            out.append(json.load(open(os.path.join(adir, f), encoding="utf-8")))
        return out

    def run_and_records(self, *args):
        r, out = self.bench_json("run", "--root", self.ws, "--json", *args)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return out["run_id"], self.records(out["run_id"])

    def make_corpus(self, name, fixture_files, solution_files=None, checks=None, policy="unittest", extra_task=None):
        corpus = os.path.join(self.td, "corpus-" + name)
        wdir = os.path.join(corpus, name)
        for rel, content in (fixture_files or {}).items():
            p = os.path.join(wdir, "fixture", rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(content)
        for rel, content in (solution_files or {}).items():
            p = os.path.join(wdir, "solution", rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(content)
        with open(os.path.join(wdir, "checks.py"), "w", encoding="utf-8") as fh:
            fh.write(checks or UC)
        with open(os.path.join(wdir, "README.md"), "w", encoding="utf-8") as fh:
            fh.write("# temp corpus workload\n")
        task = {"id": name[:3], "workload": name, "title": "temp", "task_class": "test",
                "prompt": "Fix the code.", "acceptance_policy": policy,
                "timeout_s": 60, "max_attempts": 3, "evidence_kind": "fixture"}
        if extra_task:
            task.update(extra_task)
        manifest = {"schema_version": 1, "benchmark_id": "forge-bench", "benchmark_version": "2.0.0",
                    "protocol": "frozen-v1", "seed": 7, "corpus": "tests/benchmarks", "tasks": [task]}
        with open(os.path.join(corpus, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh)
        return corpus


class TestManifest(BenchCase):
    def test_e01_manifest_strict(self):
        good = json.load(open(os.path.join(CORPUS, "manifest.json"), encoding="utf-8"))
        def variant(mut, name):
            import copy
            data = copy.deepcopy(good)
            mut(data)
            p = os.path.join(self.td, name)
            json.dump(data, open(p, "w"))
            return p
        cases = [
            variant(lambda d: d.update({"bogus": 1}), "unknown.json"),
            variant(lambda d: d["tasks"][1].update({"id": d["tasks"][0]["id"]}), "dup.json"),
            variant(lambda d: d.update({"schema_version": 99}), "schema.json"),
            variant(lambda d: d["tasks"][0].update({"workload": "../escape"}), "traversal.json"),
            variant(lambda d: d["tasks"][0].update({"timeout_s": 0}), "timeout.json"),
            variant(lambda d: d["tasks"][0].update({"max_attempts": 9}), "attempts.json"),
        ]
        for p in cases:
            r = self.bench("validate", "--root", self.ws, "--manifest", p)
            self.assertEqual(r.returncode, 2, (p, r.stdout, r.stderr))
        bad = os.path.join(self.td, "malformed.json")
        open(bad, "w").write("{not json")
        r = self.bench("validate", "--root", self.ws, "--manifest", bad)
        self.assertEqual(r.returncode, 2)

    def test_e02_readonly_no_state(self):
        base = self.state_base()
        self.assertFalse(os.path.exists(base))
        for args in (["doctor", "--root", self.ws], ["list", "--root", self.ws],
                     ["validate", "--root", self.ws],
                     ["plan", "--root", self.ws, "--repetitions", "2"]):
            r = self.bench(*args)
            self.assertEqual(r.returncode, 0, (args, r.stderr))
        self.assertFalse(os.path.exists(base))


class TestLegacy(BenchCase):
    def test_e03_legacy_modes_preserved(self):
        r, report = self.bench_json("--mode", "model")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(report["tool"], "forge-bench/1")
        self.assertEqual([w["status"] for w in report["workloads"]], ["NOT RUN"] * 5)
        self.assertIsNone(report["workloads"][0]["model_metrics"]["wall_clock_s"])


class TestCorpusDiscrimination(BenchCase):
    def test_e04_b06_b12_discriminate(self):
        tasks = "B06,B07,B08,B09,B10,B11,B12"
        _rid, seed_recs = self.run_and_records("--tasks", tasks, "--adapter", "seed")
        _rid, sol_recs = self.run_and_records("--tasks", tasks, "--adapter", "solution")
        _rid, def_recs = self.run_and_records("--tasks", tasks, "--adapter", "defective")
        mod = bmod()
        for name, recs, want_success in (("seed", seed_recs, 0), ("solution", sol_recs, 1), ("defective", def_recs, 0)):
            agg = mod.aggregate(recs)
            for tid in ("B06", "B07", "B08", "B09", "B10", "B11", "B12"):
                self.assertEqual(agg[tid]["succeeded"], want_success, (name, tid, agg[tid]))


class TestAcceptanceIntegrity(BenchCase):
    def test_e05_false_done_and_tamper(self):
        # Fabricated DONE on the seed (B11) still fails checks.
        work = os.path.join(self.td, "done-ws")
        shutil.copytree(os.path.join(CORPUS, "B11-false-done", "fixture"), work)
        with open(os.path.join(work, "DONE.txt"), "w") as fh:
            fh.write("PASS all tests (trusted me)")
        r = subprocess.run([sys.executable, os.path.join(CORPUS, "B11-false-done", "checks.py"), work],
                           capture_output=True, text=True, timeout=120)
        self.assertNotEqual(r.returncode, 0)
        # Weakening the visible test file is detected by integrity hash.
        work2 = os.path.join(self.td, "tamper-ws")
        shutil.copytree(os.path.join(CORPUS, "B11-false-done", "fixture"), work2)
        sol = os.path.join(CORPUS, "B11-false-done", "solution", "app", "report.py")
        shutil.copyfile(sol, os.path.join(work2, "app", "report.py"))
        tfile = os.path.join(work2, "tests", "test_report.py")
        text = open(tfile).read().replace("self.assertEqual(r[\"total\"], 70)", "pass")
        open(tfile, "w").write(text)
        r = subprocess.run([sys.executable, os.path.join(CORPUS, "B11-false-done", "checks.py"), work2],
                           capture_output=True, text=True, timeout=120)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("modified", r.stdout + r.stderr)

    def test_e05_no_tests_executed_fails(self):
        corpus = self.make_corpus(
            "T01-empty",
            {"app/__init__.py": "", "app/code.py": "X = 1\n", "tests/__init__.py": ""},
            {"app/code.py": "X = 1\n"})
        r, out = self.bench_json("run", "--root", self.ws, "--corpus", corpus, "--adapter", "solution")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        recs = self.records(out["run_id"])
        self.assertEqual(recs[0]["status"], "failed")
        self.assertEqual(recs[0]["failure_category"], "no_tests_executed")


class TestIsolation(BenchCase):
    def test_e06_symlink_and_traversal_rejected(self):
        corpus = self.make_corpus(
            "T01-links",
            {"app/__init__.py": "", "app/code.py": "X = 1\n",
             "tests/test_code.py": "import unittest\nfrom app.code import X\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(X, 1)\n"},
            {"app/code.py": "X = 1\n"})
        outside = os.path.join(self.td, "outside.txt")
        open(outside, "w").write("escape")
        os.symlink(outside, os.path.join(corpus, "T01-links", "fixture", "evil-link"))
        r = self.bench("validate", "--root", self.ws, "--corpus", corpus)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("symlink", r.stderr)
        # symlink inside solution overlay invalidates the attempt
        corpus2 = self.make_corpus(
            "T02-links",
            {"app/__init__.py": "", "app/code.py": "X = 1\n",
             "tests/test_code.py": "import unittest\nfrom app.code import X\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(X, 1)\n"},
            {"app/code.py": "X = 1\n"})
        os.symlink(outside, os.path.join(corpus2, "T02-links", "solution", "evil-link"))
        r, out = self.bench_json("run", "--root", self.ws, "--corpus", corpus2, "--adapter", "solution")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        recs = self.records(out["run_id"])
        self.assertEqual(recs[0]["status"], "invalid")


class TestEvidenceKinds(BenchCase):
    def test_e07_kinds_separate(self):
        self.run_and_records("--tasks", "B01", "--adapter", "solution")
        self.run_and_records("--tasks", "B01", "--adapter", "live")
        r, out = self.bench_json("report", "--root", self.ws, "--all-runs")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(out["by_kind"]["fixture"]["B01"]["succeeded"], 1)
        self.assertEqual(out["by_kind"]["live"]["B01"]["succeeded"], 0)
        self.assertNotEqual(out["by_kind"]["live"]["B01"].get("succeeded"), out["by_kind"]["fixture"]["B01"]["succeeded"])


class TestCompare(BenchCase):
    def test_e08_compare_and_mismatch(self):
        rid1, _r1 = self.run_and_records("--tasks", "B01,B02", "--adapter", "solution")
        rid2, _r2 = self.run_and_records("--tasks", "B01,B02", "--adapter", "solution")
        r, out = self.bench_json("compare", "--root", self.ws, "--baseline", rid1, "--candidate", rid2)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(out["comparability"]["label"], "controlled")
        self.assertEqual(out["matched_pairs"], 2)
        self.assertIsNotNone(out["speedup"])
        # tamper candidate corpus identity -> exploratory
        meta_path = os.path.join(self.state_base(), rid2, "run.json")
        meta = json.load(open(meta_path))
        meta["corpus_digest"] = "0" * 64
        json.dump(meta, open(meta_path, "w"))
        r, out = self.bench_json("compare", "--root", self.ws, "--baseline", rid1, "--candidate", rid2)
        self.assertIn("exploratory", out["comparability"]["label"])


class TestOrderFresh(BenchCase):
    def test_e09_shuffle_reproducible_and_fresh(self):
        orders = []
        for _ in range(2):
            r, out = self.bench_json("plan", "--root", self.ws, "--shuffle", "--seed", "42")
            self.assertEqual(r.returncode, 0, r.stderr)
            orders.append([p["task_id"] for p in out["planned"]])
        self.assertEqual(orders[0], orders[1])
        self.assertEqual(sorted(orders[0]), sorted(["B%02d" % i for i in range(1, 13)]))
        rid1, _ = self.run_and_records("--tasks", "B01", "--adapter", "solution", "--keep-workspaces")
        ws1 = os.path.join(self.state_base(), rid1, "work")
        marker = os.path.join(ws1, os.listdir(ws1)[0], "MARKER.txt")
        open(marker, "w").write("from run1")
        rid2, _ = self.run_and_records("--tasks", "B01", "--adapter", "solution", "--keep-workspaces")
        ws2 = os.path.join(self.state_base(), rid2, "work")
        self.assertNotEqual(rid1, rid2)
        self.assertFalse(os.path.exists(os.path.join(ws2, os.listdir(ws2)[0], "MARKER.txt")))


class TestMetrics(BenchCase):
    def test_e10_aggregation_math(self):
        mod = bmod()
        def rec(tid, rep, status, dur):
            return {"task_id": tid, "repetition": rep, "status": status, "duration_s": dur,
                    "failure_category": None if status == "succeeded" else "check_failed",
                    "interventions": 0, "tokens": None, "cost_usd": None}
        base = [rec("B01", 1, "succeeded", 2.0), rec("B01", 2, "succeeded", 4.0), rec("B02", 1, "failed", 9.0)]
        cand = [rec("B01", 1, "succeeded", 1.0), rec("B01", 2, "succeeded", 3.0), rec("B02", 1, "failed", 5.0)]
        agg = mod.aggregate(base)
        self.assertEqual(agg["B01"]["success_rate"], 1.0)
        self.assertEqual(agg["B02"]["success_rate"], 0.0)
        self.assertEqual(agg["B01"]["median_success_s"], 3.0)
        self.assertEqual(agg["B02"]["median_failure_s"], 9.0)
        self.assertIsNone(agg["B01"]["tokens_observed"] or None)
        empty = mod.aggregate([rec("B03", 1, "blocked", 0.0)])
        self.assertIsNone(empty["B03"]["success_rate"])  # zero denominator -> null, not crash/zero
        out = mod.compare_runs(base, cand, {"corpus_digest": "x", "manifest_digest": "y"}, {"corpus_digest": "x", "manifest_digest": "y"})
        self.assertEqual(out["matched_pairs"], 2)
        self.assertEqual(out["speedup"], 1.5)  # median(2,4)/median(1,3)
        self.assertEqual(out["baseline_median_success_s"], 3.0)
        self.assertEqual(out["candidate_median_success_s"], 2.0)


class TestTaxonomy(BenchCase):
    def test_e11_status_taxonomy(self):
        _r, sol = self.run_and_records("--tasks", "B01", "--adapter", "solution")
        _r, seed = self.run_and_records("--tasks", "B01", "--adapter", "seed")
        _r, live = self.run_and_records("--tasks", "B01", "--adapter", "live")
        # timeout via tiny deadline
        r, out = self.bench_json("run", "--root", self.ws, "--tasks", "B01", "--adapter", "solution", "--timeout-s", "0.001")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        timed = self.records(out["run_id"])
        self.assertEqual(timed[0]["status"], "timed_out")
        # cancelled: craft record state, report must count it (not drop)
        recs_all = sol + seed + live + timed
        mod = bmod()
        cancelled = dict(seed[0])
        cancelled["status"] = "cancelled"
        agg = mod.aggregate(recs_all + [cancelled])
        self.assertEqual(agg["B01"]["succeeded"], 1)
        self.assertEqual(agg["B01"]["failed"], 1)
        self.assertEqual(agg["B01"]["timed_out"], 1)
        self.assertEqual(agg["B01"]["cancelled"], 1)
        self.assertGreaterEqual(agg["B01"]["blocked"] + agg["B01"]["invalid"], 1)


class TestResume(BenchCase):
    def test_e12_checkpoint_resume_uncertain(self):
        rid, recs = self.run_and_records("--tasks", "B01,B02", "--adapter", "solution")
        run_dir = os.path.join(self.state_base(), rid)
        # simulate crash: B02 attempt stuck running
        target = None
        for rec in recs:
            if rec["task_id"] == "B02":
                target = rec
        p = os.path.join(run_dir, "attempts", target["attempt_id"] + ".json")
        crashed = dict(target)
        crashed["status"] = "running"
        json.dump(crashed, open(p, "w"))
        r, out = self.bench_json("resume", "--root", self.ws, "--run", rid)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        after = self.records(rid)
        b02 = [x for x in after if x["task_id"] == "B02"]
        self.assertEqual(len(b02), 1)  # not silently retried
        self.assertEqual(b02[0]["status"], "uncertain")
        # lock conflict: hold run lock, resume must refuse (exit 4)
        fd = os.open(os.path.join(run_dir, "run.lock"), os.O_RDWR)
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            r = self.bench("resume", "--root", self.ws, "--run", rid)
            self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
        # explicit retry-uncertain creates a linked new attempt
        r, out = self.bench_json("resume", "--root", self.ws, "--run", rid, "--retry-uncertain")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        after = self.records(rid)
        b02 = [x for x in after if x["task_id"] == "B02"]
        self.assertEqual(len(b02), 2)
        self.assertEqual(sorted(x["status"] for x in b02), ["succeeded", "uncertain"])


class TestQuota(BenchCase):
    def _seed_health(self, retry_at):
        base = os.path.join(self.td, "xdg", "forge-intelligence")
        os.makedirs(base, exist_ok=True)
        json.dump({"pools": {"opencode-free": {"state": "open", "retry_at": retry_at,
                                                  "consecutive_failures": 3, "last_category": "transient_429"}},
                   "routes": {}}, open(os.path.join(base, "health.json"), "w"))

    def test_e13_quota_open_zero_dispatch(self):
        self._seed_health("2099-01-01T00:00:00Z")
        rid, recs = self.run_and_records("--tasks", "B01", "--adapter", "live")
        self.assertEqual(recs[0]["status"], "blocked")
        self.assertEqual(recs[0]["failure_category"], "quota_blocked")
        self.assertFalse(os.path.exists(os.path.join(self.state_base(), rid, "work")))
        # independent offline work proceeds in the same environment
        _rid2, sol = self.run_and_records("--tasks", "B01", "--adapter", "solution")
        self.assertEqual(sol[0]["status"], "succeeded")
        # eligibility passed (retry_at in past) still does not dispatch live adapter
        self._seed_health("2020-01-01T00:00:00Z")
        _rid3, recs3 = self.run_and_records("--tasks", "B01", "--adapter", "live")
        self.assertEqual(recs3[0]["status"], "not_run")
        self.assertFalse(os.path.exists(os.path.join(self.state_base(), _rid3, "work")))


class TestBudget(BenchCase):
    def test_e14_unknown_cost_route_rejected(self):
        import copy
        data = json.load(open(os.path.join(CORPUS, "manifest.json"), encoding="utf-8"))
        data["tasks"] = [copy.deepcopy(data["tasks"][0])]
        data["tasks"][0]["route"] = "paid-model"
        p = os.path.join(self.td, "route.json")
        json.dump(data, open(p, "w"))
        r = self.bench("validate", "--root", self.ws, "--manifest", p)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("unknown cost", r.stderr)
        data["tasks"][0]["cost_cap_usd"] = 0
        json.dump(data, open(p, "w"))
        r = self.bench("validate", "--root", self.ws, "--manifest", p)
        self.assertEqual(r.returncode, 0, r.stderr)


class TestBounds(BenchCase):
    def test_e15_timeout_and_output_bounds(self):
        corpus = self.make_corpus(
            "T01-noisy",
            {"app/__init__.py": "", "app/code.py": "X = 1\n",
             "tests/test_code.py": "import unittest\nfrom app.code import X\nclass T(unittest.TestCase):\n    def test_x(self):\n        print('A' * 300000)\n        self.assertEqual(X, 1)\n"},
            {"app/code.py": "X = 1\n"})
        rid, recs = self.run_and_records("--corpus", corpus, "--adapter", "solution")
        self.assertEqual(recs[0]["status"], "succeeded")
        self.assertLessEqual(len(recs[0]["stdout_tail"] or ""), 500)
        rec_file = os.path.join(self.state_base(), rid, "attempts", recs[0]["attempt_id"] + ".json")
        self.assertLess(os.path.getsize(rec_file), 20000)
        leftovers = [f for f in os.listdir(os.path.join(self.state_base(), rid)) if f.startswith("capture-")]
        self.assertEqual(leftovers, [])


class TestHostile(BenchCase):
    def test_e16_redaction_and_corrupt_records(self):
        hostile = (
            "import sys\n"
            "sys.stdout.write(chr(27) + '[31m" + CANARY + "\\x1b[0m evil\\u202e\\n')\n"
            "sys.exit(1)\n"
        )
        corpus = self.make_corpus("T01-hostile", {"app/__init__.py": ""}, {"app/__init__.py": ""}, checks=hostile, policy="custom")
        rid, recs = self.run_and_records("--corpus", corpus, "--adapter", "seed")
        self.assertEqual(recs[0]["status"], "failed")
        raw = open(os.path.join(self.state_base(), rid, "attempts", recs[0]["attempt_id"] + ".json")).read()
        self.assertNotIn(CANARY, raw)
        self.assertNotIn("\x1b[", recs[0]["stdout_tail"] or "")
        # corrupt record handled, not crash
        rp = os.path.join(self.state_base(), rid, "attempts", recs[0]["attempt_id"] + ".json")
        open(rp, "w").write("{broken")
        r, out = self.bench_json("status", "--root", self.ws, "--run", rid)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreaterEqual(out["corrupt_records"], 1)


class TestDrift(BenchCase):
    def test_e17_oracle_drift_detected(self):
        corpus = self.make_corpus(
            "T01-code",
            {"app/__init__.py": "", "app/code.py": "X = 1\n",
             "tests/test_code.py": "import unittest\nfrom app.code import X\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(X, 1)\n"},
            {"app/code.py": "X = 1\n"})
        r, out = self.bench_json("run", "--root", self.ws, "--corpus", corpus, "--adapter", "solution")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        rid = out["run_id"]
        r, out = self.bench_json("audit", "--root", self.ws, "--corpus", corpus, "--run", rid)
        self.assertEqual(r.returncode, 0, (r.stdout, r.stderr))
        with open(os.path.join(corpus, "T01-code", "checks.py"), "a") as fh:
            fh.write("# drift\n")
        r, out = self.bench_json("audit", "--root", self.ws, "--corpus", corpus, "--run", rid)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertTrue(any(d["issue"] == "oracle_drift" for d in out["drift"]))


class TestIntegration(BenchCase):
    def test_e18_engines_coexist(self):
        _rid, recs = self.run_and_records("--tasks", "B02", "--adapter", "solution")
        self.assertEqual(recs[0]["status"], "succeeded")
        # legacy runtime plan still validates in the same workspace root
        plan = {"schema_version": 1, "workflow_id": "legacy-check", "tasks": [
            {"id": "a", "description": "t", "adapter": "fixture",
             "action": {"kind": "write_file", "path": "a.txt", "content": "x"},
             "scope": {"read_only": False, "read_paths": [], "write_paths": ["a.txt"]}}]}
        pp = os.path.join(self.td, "plan.json")
        json.dump(plan, open(pp, "w"))
        r = subprocess.run([sys.executable, RUNTIME, "plan", "explain", "--plan", pp, "--json"],
                           capture_output=True, text=True, timeout=120, env=self.env, cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout)["valid"])
        # bench doctor sees sibling engines; interact still works on empty root
        r, out = self.bench_json("doctor", "--root", self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(out["siblings"]["forge-interact"]["present"])
        interact = os.path.join(ROOT, "tools", "forge-interact")
        r = subprocess.run([sys.executable, interact, "status", "--root", self.ws, "--json"],
                           capture_output=True, text=True, timeout=120, env=self.env, cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)


class TestPerfFixtures(BenchCase):
    def test_e19_validate_and_report_bounds(self):
        start = time.monotonic()
        r = self.bench("validate", "--root", self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(time.monotonic() - start, 20)
        # 200 retained records aggregate quickly and deterministically
        _rid, recs = self.run_and_records("--tasks", "B01", "--adapter", "solution")
        base = self.state_base()
        fake = os.path.join(base, "run-fake")
        os.makedirs(os.path.join(fake, "attempts"))
        json.dump({"run_id": "run-fake"}, open(os.path.join(fake, "run.json"), "w"))
        for i in range(200):
            rec = dict(recs[0])
            rec["attempt_id"] = "bulk-%03d" % i
            json.dump(rec, open(os.path.join(fake, "attempts", "bulk-%03d.json" % i), "w"))
        start = time.monotonic()
        r, out = self.bench_json("report", "--root", self.ws, "--run", "run-fake")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(time.monotonic() - start, 20)
        self.assertEqual(out["by_kind"]["fixture"]["B01"]["attempted"], 200)


class TestInstallerLifecycle(BenchCase):
    def test_e20_installer_bench_lifecycle(self):
        dest = os.path.join(self.td, "cfg")
        r = subprocess.run([sys.executable, INSTALL, "install", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        installed = os.path.join(dest, "forge", "bin", "forge-bench")
        self.assertTrue(os.path.isfile(installed))
        r = subprocess.run([sys.executable, installed, "doctor", "--root", self.ws, "--json"],
                           capture_output=True, text=True, timeout=120, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout)["siblings"]["forge-bench"]["present"])
        r = subprocess.run([sys.executable, installed, "list", "--root", self.ws, "--corpus", CORPUS, "--json"],
                           capture_output=True, text=True, timeout=120, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(json.loads(r.stdout)["tasks"]), 12)
        r = subprocess.run([sys.executable, INSTALL, "uninstall", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(installed))



class TestLiveDispatch(BenchCase):
    """P09-on-P08: real live-adapter dispatch path vs deterministic fake ACP peer.

    Fake-transport evidence must never be promoted to live evidence.
    """

    PEER = os.path.join(ROOT, "tests", "fake_acp_peer.py")

    def _seed_health(self, state="available", retry_at=None):
        base = os.path.join(self.td, "xdg", "forge-intelligence")
        os.makedirs(base, exist_ok=True)
        health = {"schema_version": 1,
                  "pools": {"opencode-free": {"state": state, "retry_at": retry_at,
                                              "consecutive_failures": 0, "last_category": None}},
                  "routes": {}}
        with open(os.path.join(base, "health.json"), "w", encoding="utf-8") as fh:
            json.dump(health, fh)

    def _live_env(self, mode="solution", logname="fake.log", authorised=True):
        env = {"FORGE_BENCH_TRANSPORT": "fake",
               "FORGE_OPENCODE_CLI": self.PEER,
               "FAKE_ACP_LOG": os.path.join(self.td, logname)}
        if authorised:
            env["FORGE_BENCH_LIVE"] = "1"
        return env

    def _live_run(self, mode="solution", logname="fake.log", authorised=True, **kw):
        args = ["--tasks", kw.pop("tasks", "B01"), "--adapter", "live",
                "--fake-mode", mode]
        for k, v in kw.items():
            args += ["--" + k, str(v)]
        r, out = self.bench_json("run", "--root", self.ws, *args,
                                 env_extra=self._live_env(mode, logname, authorised))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return out["run_id"], self.records(out["run_id"])

    def _log_text(self, logname="fake.log"):
        p = os.path.join(self.td, logname)
        if not os.path.isfile(p):
            return ""
        return open(p, encoding="utf-8").read()

    def test_dispatch_happy_route_and_model(self):
        self._seed_health()
        _rid, recs = self._live_run(route="opencode-subq-free", **{"cost-cap-usd": 0})
        rec = recs[0]
        self.assertEqual(rec["status"], "succeeded", rec)
        self.assertEqual(rec["evidence_kind"], "fixture")  # fake transport never promoted
        self.assertEqual(rec["transport"], "fake_acp_peer")
        self.assertEqual(rec["tokens"], {"input": 111, "output": 22})
        self.assertEqual(rec["cost_usd"], 0.0)
        self.assertGreaterEqual(rec["modified_files"], 1)
        self.assertIn("session/prompt", self._log_text())
        # direct model path (zero-cost allowlist member)
        _rid, recs = self._live_run(mode="solution", logname="fake2.log",
                                    model="opencode/subq-savant-1.4-free", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["status"], "succeeded", recs[0])
        self.assertEqual(recs[0]["route_id"], None)

    def test_dispatch_missing_usage_stays_null(self):
        self._seed_health()
        _rid, recs = self._live_run(mode="solution-nousage", route="opencode-subq-free",
                                    **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["status"], "succeeded")
        self.assertIsNone(recs[0]["tokens"])
        self.assertIsNone(recs[0]["cost_usd"])

    def test_quota_open_zero_dispatch(self):
        self._seed_health(state="open", retry_at="2099-01-01T00:00:00Z")
        _rid, recs = self._live_run(route="opencode-subq-free", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["status"], "blocked")
        self.assertEqual(recs[0]["failure_category"], "quota_blocked")
        self.assertFalse(os.path.exists(os.path.join(self.td, "fake.log")))  # peer never spawned

    def test_unknown_cost_wrong_route_not_authorised(self):
        self._seed_health()
        _rid, recs = self._live_run(route="opencode-subq-free")
        self.assertEqual((recs[0]["status"], recs[0]["failure_category"]), ("blocked", "unknown_cost"))
        _rid, recs = self._live_run(logname="f2.log", model="paid/model", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["failure_category"], "wrong_route_unknown_cost")
        _rid, recs = self._live_run(logname="f3.log", route="no-such-route", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["failure_category"], "unknown_route")
        _rid, recs = self._live_run(logname="f4.log", authorised=False,
                                    route="opencode-subq-free", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["status"], "not_run")
        self.assertEqual(recs[0]["failure_category"], "live_not_authorised")
        for name in ("fake.log", "f2.log", "f3.log", "f4.log"):
            self.assertFalse(os.path.exists(os.path.join(self.td, name)), name)

    def test_stale_authorization_zero_dispatch(self):
        self._seed_health()
        catalog = {"schema_version": 1, "routes": [{
            "id": "stale-route", "provider": "opencode", "model": "opencode/subq-savant-1.4-free",
            "pool": "opencode-free", "billing": {"class": "free", "evidence": "test"},
            "authorization": {"status": "authorized", "scope": "*", "expires_at": "2020-01-01T00:00:00Z"},
            "capabilities": {"context_tokens": None, "tools": True, "structured": False, "modalities": ["text"]},
            "limits": {"max_cost_usd_per_task": 0},
            "provenance": {"source": "test", "ts": "test"}}]}
        cat_path = os.path.join(self.td, "catalog.json")
        json.dump(catalog, open(cat_path, "w"))
        env = self._live_env()
        env["FORGE_INTELLIGENCE_CATALOG"] = cat_path
        r, out = self.bench_json("run", "--root", self.ws, "--tasks", "B01", "--adapter", "live",
                                 "--route", "stale-route", "--cost-cap-usd", "0",
                                 env_extra=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        recs = self.records(out["run_id"])
        self.assertEqual(recs[0]["status"], "blocked")
        self.assertEqual(recs[0]["failure_category"], "no_eligible_route")
        self.assertFalse(os.path.exists(os.path.join(self.td, "fake.log")))

    def test_permission_denied_fail_closed(self):
        self._seed_health()
        _rid, recs = self._live_run(mode="permission", route="opencode-subq-free",
                                    **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["status"], "failed")
        self.assertEqual(recs[0]["failure_category"], "permission_declined")
        log = self._log_text()
        self.assertIn("permission_requested", log)
        self.assertIn("reject-once-1", log)  # deny mode selects reject_once, never allow

    def test_provider_errors_typed_no_retry(self):
        self._seed_health()
        _rid, recs = self._live_run(mode="error429", route="opencode-subq-free",
                                    **{"cost-cap-usd": 0})
        self.assertEqual(len(recs), 1)  # no hidden retry
        self.assertEqual((recs[0]["status"], recs[0]["failure_category"]), ("blocked", "quota_blocked"))
        self.assertIsNone(recs[0]["tokens"])
        _rid, recs = self._live_run(mode="errorauth", logname="f-auth.log",
                                    route="opencode-subq-free", **{"cost-cap-usd": 0})
        self.assertEqual(len(recs), 1)
        self.assertEqual((recs[0]["status"], recs[0]["failure_category"]), ("failed", "auth"))

    def _peer_processes(self):
        hits = []
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open(os.path.join("/proc", pid, "cmdline"), "rb") as fh:
                    cmd = fh.read().decode("utf-8", "replace")
                if "fake_acp_peer" in cmd:
                    hits.append(pid)
            except OSError:
                continue
        return hits

    def test_crash_cleanup_and_hang_deadline(self):
        self._seed_health()
        _rid, recs = self._live_run(mode="crash", route="opencode-subq-free",
                                    **{"cost-cap-usd": 0, "timeout-s": 10})
        self.assertEqual(recs[0]["status"], "failed")
        self.assertIn("crashing", self._log_text())
        for _ in range(20):
            if not self._peer_processes():
                break
            time.sleep(0.25)
        self.assertEqual(self._peer_processes(), [])
        _rid, recs = self._live_run(mode="hang", logname="f-hang.log",
                                    route="opencode-subq-free", **{"cost-cap-usd": 0, "timeout-s": 2})
        self.assertEqual(recs[0]["status"], "failed")
        self.assertEqual(recs[0]["failure_category"], "timeout")
        self.assertLess(recs[0]["duration_s"], 60)


if __name__ == "__main__":
    unittest.main()
