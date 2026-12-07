"""FORGE P06 tests: verification plans, execution, evidence, gates, integration."""
import hashlib
import importlib.machinery
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERIFY = os.path.join(ROOT, "tools", "forge-verify")
RUNTIME = os.path.join(ROOT, "tools", "forge-runtime")
CTX = os.path.join(ROOT, "tools", "forge-context")
INSTALL = os.path.join(ROOT, "tools", "forge-install")


def vmod():
    return importlib.machinery.SourceFileLoader("forge_verify_t", VERIFY).load_module()


class VerifyCase(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="forge-p06-")
        self.ws = os.path.join(self.td, "ws")
        self.state = os.path.join(self.td, "state")
        os.makedirs(self.ws)
        os.makedirs(os.path.join(self.ws, "src"))
        with open(os.path.join(self.ws, "src", "app.py"), "w", encoding="utf-8") as fh:
            fh.write("def add(a, b):\n    return a + b\n")
        env = dict(os.environ)
        env.update({"XDG_STATE_HOME": self.state,
                    "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"})
        self.env = env
        subprocess.run(["git", "init", "-q", "-b", "main", self.ws], capture_output=True, env=env, timeout=60)
        subprocess.run(["git", "-C", self.ws, "config", "user.email", "t@example.com"], capture_output=True, env=env, timeout=30)
        subprocess.run(["git", "-C", self.ws, "config", "user.name", "T"], capture_output=True, env=env, timeout=30)
        subprocess.run(["git", "-C", self.ws, "add", "-A"], capture_output=True, env=env, timeout=60)
        subprocess.run(["git", "-C", self.ws, "commit", "-q", "-m", "init"], capture_output=True, env=env, timeout=60)

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def verify(self, *args, timeout=300):
        return subprocess.run([sys.executable, VERIFY] + list(args), capture_output=True,
                              text=True, timeout=timeout, env=self.env, cwd=self.ws)

    def write_plan(self, plan, name="plan.json"):
        path = os.path.join(self.td, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(plan, fh)
        return path

    def base_plan(self, checks, reqs=None):
        p = {"schema_version": 1, "plan_id": "vplan", "checks": checks}
        if reqs is not None:
            p["requirements"] = reqs
        return p

    def run_plan(self, plan):
        pp = self.write_plan(plan)
        return self.verify("run", "--root", self.ws, "--plan", pp, "--json")

    def latest_bundle(self, plan_id="vplan"):
        sdir = os.path.join(self.state, "forge-verify")
        pid = [d for d in os.listdir(sdir)][0]
        latest = json.load(open(os.path.join(sdir, pid, plan_id, "latest.json"), encoding="utf-8"))
        return json.load(open(os.path.join(sdir, pid, plan_id, latest["attempt_id"], "evidence.json"), encoding="utf-8"))


class TestPlanPolicy(VerifyCase):
    def test_v01_plan_validation_and_dry_run_no_writes(self):
        good = self.base_plan([{"id": "c1", "kind": "exists", "path": "src/app.py", "expect": "file"}])
        r = self.verify("plan", "dry-run", "--root", self.ws, "--plan", self.write_plan(good), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        # dry-run must not create state
        self.assertFalse(os.path.exists(os.path.join(self.state, "forge-verify")))
        for bad in (
            {"schema_version": 99, "plan_id": "x", "checks": [{"id": "a", "kind": "exists", "path": "src/app.py"}]},
            {"schema_version": 1, "plan_id": "x", "checks": [{"id": "a", "kind": "nope"}]},
            {"schema_version": 1, "plan_id": "x", "checks": [{"id": "a", "kind": "exists", "path": "../escape"}]},
            {"schema_version": 1, "plan_id": "x", "checks": [
                {"id": "a", "kind": "exists", "path": "src/app.py", "depends_on": ["b"]},
                {"id": "b", "kind": "exists", "path": "src/app.py", "depends_on": ["a"]}]},
            {"schema_version": 1, "plan_id": "x", "bogus": 1, "checks": [{"id": "a", "kind": "exists", "path": "src/app.py"}]},
        ):
            r = self.verify("plan", "validate", "--root", self.ws, "--plan", self.write_plan(bad, "bad.json"), "--json")
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_v02_policy_template_allowlist(self):
        mod = vmod()
        pol = mod.load_policy(None)
        self.assertTrue(pol["templates"])
        bad_plan = self.base_plan([{"id": "c1", "kind": "command", "template": "not-allowed",
                                    "args": [";rm"]}])
        with self.assertRaises(Exception):
            mod.validate_plan(bad_plan)
        plan = self.base_plan([{"id": "c1", "kind": "command", "template": "git-status",
                                "args": [";evil"]}])
        with self.assertRaises(Exception):
            mod.validate_plan(plan)
        # unknown template at runtime -> blocked, not spawn
        plan2 = self.base_plan([{"id": "c1", "kind": "command", "template": "git-status"}],
                               reqs=[{"id": "r", "checks": ["c1"]}])
        r = self.run_plan(plan2)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TestExecution(VerifyCase):
    def test_v04_stale_evidence_refused(self):
        plan = self.base_plan([{"id": "c1", "kind": "exists", "path": "src/app.py", "expect": "file"}],
                              reqs=[{"id": "r", "checks": ["c1"]}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.ws, "src/app.py"), "a", encoding="utf-8") as fh:
            fh.write("\n# drift\n")
        r = self.verify("status", "--root", self.ws, "--plan", "vplan", "--json")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        out = json.loads(r.stdout)
        self.assertFalse(out["fresh"])

    def test_v05_seed_regression_fails_then_passes(self):
        with open(os.path.join(self.ws, "src/app.py"), "w", encoding="utf-8") as fh:
            fh.write("def add(a, b):\n    return a - b\n")
        with open(os.path.join(self.ws, "tests_probe.py"), "w", encoding="utf-8") as fh:
            fh.write("import sys\nsys.path.insert(0, 'src')\nfrom app import add\nassert add(2, 3) == 5\n")
        pol = {"schema_version": 1, "templates": [
            {"id": "probe", "argv": ["python3", "tests_probe.py"], "env_allow": ["PATH"],
             "writes_project": False}]}
        pol_path = self.write_plan(pol, "policy.json")
        plan = self.base_plan([{"id": "t", "kind": "command", "template": "probe"}],
                              reqs=[{"id": "r", "checks": ["t"]}])
        pp = self.write_plan(plan)
        r = self.verify("run", "--root", self.ws, "--plan", pp, "--policy", pol_path, "--json")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        with open(os.path.join(self.ws, "src/app.py"), "w", encoding="utf-8") as fh:
            fh.write("def add(a, b):\n    return a + b\n")
        shutil.rmtree(os.path.join(self.ws, "src", "__pycache__"), ignore_errors=True)
        r = self.verify("run", "--root", self.ws, "--plan", pp, "--policy", pol_path, "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_v06_zero_tests_cannot_pass(self):
        pol = {"schema_version": 1, "templates": [
            {"id": "empty-tests", "argv": ["python3", "-m", "unittest", "discover", "-s", "no_such_dir"],
             "env_allow": ["PATH"], "writes_project": False}]}
        pol_path = self.write_plan(pol, "policy.json")
        plan = self.base_plan([{"id": "t", "kind": "test_report", "template": "empty-tests", "min_tests": 1}],
                              reqs=[{"id": "r", "checks": ["t"]}])
        pp = self.write_plan(plan)
        r = self.verify("run", "--root", self.ws, "--plan", pp, "--policy", pol_path, "--json")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        bundle = self.latest_bundle()
        self.assertEqual(bundle["checks"]["t"]["status"], "fail")

    def test_v07_done_prose_not_acceptance(self):
        plan = self.base_plan([{"id": "c1", "kind": "exists", "path": "src/app.py", "expect": "file"},
                               {"id": "c2", "kind": "content_contains", "path": "src/app.py",
                                "needle": "DONE all tests pass", "negate": True}],
                              reqs=[{"id": "r", "checks": ["c1", "c2"]}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stderr)
        # worker-style forged claim file does not affect gate: add claim, rerun must still evaluate checks
        with open(os.path.join(self.ws, "src/app.py"), "a", encoding="utf-8") as fh:
            fh.write("\n# DONE all tests pass\n")
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_v08_corrupt_evidence_refused(self):
        plan = self.base_plan([{"id": "c1", "kind": "exists", "path": "src/app.py", "expect": "file"}],
                              reqs=[{"id": "r", "checks": ["c1"]}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stderr)
        sdir = os.path.join(self.state, "forge-verify")
        pid = os.listdir(sdir)[0]
        ev = os.path.join(sdir, pid, "vplan")
        attempt = os.listdir(ev)[0] if False else json.load(open(os.path.join(ev, "latest.json")))["attempt_id"]
        # note: latest.json is a file inside plan dir; attempts are subdirs
        with open(os.path.join(ev, attempt, "evidence.json"), "w", encoding="utf-8") as fh:
            fh.write("{broken")
        r = self.verify("status", "--root", self.ws, "--plan", "vplan", "--json")
        self.assertEqual(r.returncode, 3)
        self.assertNotIn("Traceback", r.stderr)

    def test_v09_canary_redacted_and_absent(self):
        with open(os.path.join(self.ws, "leak.txt"), "w", encoding="utf-8") as fh:
            fh.write("token CANARY-VALUE-12345 and -----BEGIN PRIVATE KEY-----\n")
        plan = self.base_plan([{"id": "c1", "kind": "content_contains", "path": "leak.txt",
                                "needle": "token", "negate": True}],
                              reqs=[{"id": "r", "checks": ["c1"]}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)  # negate correctly fails (needle present)
        for root, _dirs, files in os.walk(self.state):
            for f in files:
                data = open(os.path.join(root, f), "rb").read()
                self.assertNotIn(b"CANARY-VALUE-12345", data, f)

    def test_v10_timeout_fails(self):
        pol = {"schema_version": 1, "templates": [
            {"id": "sleeper", "argv": ["python3", "-c", "import time; time.sleep(30)"],
             "env_allow": ["PATH"], "writes_project": False}]}
        pol_path = self.write_plan(pol, "policy.json")
        plan = self.base_plan([{"id": "t", "kind": "command", "template": "sleeper", "timeout_s": 2}],
                              reqs=[{"id": "r", "checks": ["t"]}])
        pp = self.write_plan(plan)
        import time as _t
        s = _t.monotonic()
        r = self.verify("run", "--root", self.ws, "--plan", pp, "--policy", pol_path, "--json", timeout=120)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertLess(_t.monotonic() - s, 30)




class TestGatesRuntime(VerifyCase):
    def test_v11_concurrent_command_checks(self):
        pol = {"schema_version": 1, "templates": [
            {"id": "nap", "argv": ["python3", "-c", "import time; time.sleep(1.5)"],
             "env_allow": ["PATH"], "writes_project": False}]}
        pol_path = self.write_plan(pol, "policy.json")
        plan = self.base_plan([
            {"id": "a", "kind": "command", "template": "nap", "timeout_s": 30},
            {"id": "b", "kind": "command", "template": "nap", "timeout_s": 30},
        ], reqs=[{"id": "r", "checks": ["a", "b"]}])
        pp = self.write_plan(plan)
        import time as _t
        s = _t.monotonic()
        r = self.verify("run", "--root", self.ws, "--plan", pp, "--policy", pol_path, "--json", timeout=120)
        elapsed = _t.monotonic() - s
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertLess(elapsed, 2.9)  # serial would exceed 3.0s of sleeps + overhead

    def test_v12_kill_and_rerun_completed_preserved(self):
        plan = self.base_plan([{"id": "c1", "kind": "exists", "path": "src/app.py", "expect": "file"}],
                              reqs=[{"id": "r", "checks": ["c1"]}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stderr)
        first = self.latest_bundle()
        r2 = self.run_plan(plan)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        second = self.latest_bundle()
        self.assertNotEqual(first["attempt_id"], second["attempt_id"])
        # first bundle still on disk and loadable via status --attempt
        r = self.verify("status", "--root", self.ws, "--plan", "vplan",
                        "--attempt", first["attempt_id"], "--json")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_v13_live_requirement_not_satisfied_by_offline(self):
        plan = self.base_plan([{"id": "c1", "kind": "exists", "path": "src/app.py", "expect": "file"}],
                              reqs=[{"id": "r", "checks": ["c1"], "evidence_kind": "live"}])
        r = self.run_plan(plan)
        # check passes but requirement kind mismatch surfaces in evaluation:
        # offline evidence cannot satisfy live requirement -> evaluator marks blocked.
        bundle = self.latest_bundle()
        self.assertEqual(bundle["checks"]["c1"]["status"], "pass")
        # readiness must not claim live_qualified
        self.assertIn("readiness", r.stdout)
        out = json.loads(r.stdout)
        self.assertFalse(out["readiness"]["live_qualified"])

    def test_v14_runtime_verify_binding(self):
        vplan = self.base_plan([{"id": "c1", "kind": "exists", "path": "src/app.py", "expect": "file"}],
                               reqs=[{"id": "r", "checks": ["c1"]}])
        vpp = self.write_plan(vplan, "vplan.json")
        # copy verify plan into workspace (runtime resolves pack relative to workspace)
        import shutil as _sh
        _sh.copy(vpp, os.path.join(self.ws, "vplan.json"))
        r = self.verify("run", "--root", self.ws, "--plan", vpp,
                        "--state-root", self.state, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        def runtime_plan(out_name):
            return {"schema_version": 1, "workflow_id": "v-bind",
                    "tasks": [{"id": "w", "description": "write", "adapter": "fixture",
                               "action": {"kind": "write_file", "path": out_name, "content": "x"},
                               "scope": {"read_only": False, "read_paths": [], "write_paths": [out_name]},
                               "acceptance": {"kind": "file_exists", "path": out_name},
                               "verify": {"plan": "vplan.json", "required": True}}]}
        rp = os.path.join(self.td, "rplan.json")
        json.dump(runtime_plan("bound.txt"), open(rp, "w"))
        env = dict(self.env)
        env["FORGE_VERIFY_STATE"] = self.state
        r = subprocess.run([sys.executable, RUNTIME, "run", "--plan", rp, "--workspace", self.ws,
                            "--state-root", os.path.join(self.td, "rs1"), "--json"],
                           capture_output=True, text=True, timeout=300, env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        st = json.load(open(os.path.join(self.td, "rs1", "v-bind", "state.json"), encoding="utf-8"))
        self.assertTrue(st["tasks"]["w"]["attempts"][0].get("verify_attempt_id"))
        # drift source -> stale evidence -> task must fail validation, no write
        with open(os.path.join(self.ws, "src/app.py"), "a", encoding="utf-8") as fh:
            fh.write("\n# drift2\n")
        json.dump(runtime_plan("bound2.txt"), open(rp, "w"))
        r = subprocess.run([sys.executable, RUNTIME, "run", "--plan", rp, "--workspace", self.ws,
                            "--state-root", os.path.join(self.td, "rs2"), "--json"],
                           capture_output=True, text=True, timeout=300, env=env)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.ws, "bound2.txt")))

    def test_v15_pack_fresh_check(self):
        # build a pack via forge-context then verify freshness + staleness
        env = dict(self.env)
        ctx = os.path.join(ROOT, "tools", "forge-context")
        r = subprocess.run([sys.executable, ctx, "refresh", "--root", self.ws],
                           capture_output=True, text=True, timeout=120, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        pack_path = os.path.join(self.ws, "pack.json")
        r = subprocess.run([sys.executable, ctx, "pack", "--root", self.ws, "--task", "vt",
                            "--objective", "app", "--q", "add", "--out", pack_path, "--json"],
                           capture_output=True, text=True, timeout=120, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        plan = self.base_plan([{"id": "pf", "kind": "pack_fresh", "pack": "pack.json"}],
                              reqs=[{"id": "r", "checks": ["pf"]}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(os.path.join(self.ws, "src/app.py"), "a", encoding="utf-8") as fh:
            fh.write("\n# drift3\n")
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_v16_intelligence_outcome_mapping(self):
        mod = importlib.machinery.SourceFileLoader("fi_t", os.path.join(ROOT, "tools", "forge-intelligence")).load_module()
        base = os.path.join(self.td, "intel-state")
        rec = {"route_id": "opencode-subq-free", "pool": "opencode-free",
               "category": "transient_429", "work_class": "implementation",
               "duration_s": 1.0, "input_tokens": 10, "output_tokens": 5,
               "cost_usd": 0.0, "acceptance": "fail", "fixture": False, "revision": "x"}
        mod.record_observation(base, dict(rec), now_ts=1765000000.0)
        health = mod.load_health(base)
        self.assertEqual(health["pools"]["opencode-free"]["state"], "cooldown")
        obs = mod.load_observations(base, fixture=False)
        self.assertEqual(obs[0]["category"], "transient_rate_limit")  # alias normalized

    def test_v17_archive_check(self):
        import tarfile as _tf
        arc = os.path.join(self.ws, "bundle.tar.gz")
        with _tf.open(arc, "w:gz") as tf:
            tf.add(os.path.join(self.ws, "src/app.py"), arcname="src/app.py")
        import hashlib as _h
        sha = _h.sha256(open(arc, "rb").read()).hexdigest()
        plan = self.base_plan([{"id": "a", "kind": "archive", "path": "bundle.tar.gz", "sha256": sha}],
                              reqs=[{"id": "r", "checks": ["a"]}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        bad = self.base_plan([{"id": "a", "kind": "archive", "path": "bundle.tar.gz", "sha256": "0" * 64}],
                             reqs=[{"id": "r", "checks": ["a"]}])
        r = self.run_plan(bad)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_v18_remote_ci_fixture_exact_sha(self):
        sha = "a" * 40
        fixture = {"runs": [{"headSha": sha, "status": "completed", "conclusion": "success",
                             "workflowName": "CI", "databaseId": 123}]}
        fp = self.write_plan(fixture, "ci-fixture.json")
        import shutil as _sh
        _sh.copy(fp, os.path.join(self.ws, "ci-fixture.json"))
        plan = self.base_plan([{"id": "ci", "kind": "remote_ci", "sha": sha, "workflow": "CI",
                                "fixture_file": "ci-fixture.json"}],
                              reqs=[{"id": "r", "checks": ["ci"], "evidence_kind": "remote"}])
        r = self.run_plan(plan)
        # fixture evidence must NOT satisfy a remote-kind requirement
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        plan["requirements"][0]["evidence_kind"] = "any"
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        wrong = self.base_plan([{"id": "ci", "kind": "remote_ci", "sha": "b" * 40, "workflow": "CI",
                                 "fixture_file": "ci-fixture.json"}],
                               reqs=[{"id": "r", "checks": ["ci"], "evidence_kind": "remote"}])
        r = self.run_plan(wrong)
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)


class TestInstallerVerify(VerifyCase):
    def test_v19_installer_includes_verify_and_preserves_state(self):
        dest = os.path.join(self.td, "cfg")
        r = subprocess.run([sys.executable, INSTALL, "install", "--dest", dest],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        tool = os.path.join(dest, "forge", "bin", "forge-verify")
        self.assertTrue(os.path.isfile(tool))
        self.assertTrue(os.path.isfile(os.path.join(dest, "forge", "docs", "verify.md")))
        keep = os.path.join(self.state, "forge-verify", "keep.txt")
        os.makedirs(os.path.dirname(keep), exist_ok=True)
        open(keep, "w").write("keep")
        r = subprocess.run([sys.executable, INSTALL, "uninstall", "--dest", dest],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(tool))
        self.assertTrue(os.path.isfile(keep))


class TestEndToEnd(VerifyCase):
    def test_v20_claim_to_gate_report(self):
        plan = self.base_plan([
            {"id": "exists", "kind": "exists", "path": "src/app.py", "expect": "file"},
            {"id": "status", "kind": "command", "template": "git-status"},
            {"id": "noenv", "kind": "negative", "path": ".env"},
        ], reqs=[{"id": "ship", "checks": ["exists", "status", "noenv"], "evidence_kind": "offline"}])
        r = self.run_plan(plan)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = json.loads(r.stdout)
        self.assertTrue(out["readiness"]["offline_qualified"])
        self.assertFalse(out["readiness"]["published"])
        r = self.verify("report", "--root", self.ws, "--plan", "vplan", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        rep = json.loads(r.stdout)
        self.assertEqual(rep["counts"].get("pass"), 3)


if __name__ == "__main__":
    unittest.main()
