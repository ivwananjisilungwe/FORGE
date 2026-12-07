"""FORGE P11 tests: final integration R-scenarios (offline, deterministic).

R scenarios are P11 evidence; they do not replace earlier tests. Only a
genuine authorized model run would be live evidence (none this mission).
"""
import importlib.machinery
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests.test_p09 import FacadeCase  # noqa: E402

RUNTIME = os.path.join(ROOT, "tools", "forge-runtime")
POLICY = os.path.join(ROOT, "tools", "forge-policy")


def rt():
    return importlib.machinery.SourceFileLoader("rt_p11", RUNTIME).load_module()


def base_plan(**extra):
    p = {"schema_version": 1, "workflow_id": "w1", "title": "t", "limits": {},
         "tasks": [{"id": "t1", "description": "d", "adapter": "fixture",
                    "action": {"kind": "sleep", "seconds": 0.05}}]}
    p.update(extra)
    return p


def profile(name="restricted", boundary="bwrap", network="blocked", **pol):
    policy = {"approval_mode": "deny", "shell_execution": False, "network": network,
              "workspace_writable": True, "model_dispatch": True,
              "untrusted_code_execution": True, "read_only": False}
    policy.update(pol)
    return {"name": name, "schema_version": 1, "description": "t", "policy": policy,
            "boundary": boundary, "requires": {}}


class TestR02PolicyBinding(FacadeCase):
    def test_r02_profile_survives_normalize_digest_resume(self):
        m = rt()
        p = base_plan(security_profile=profile())
        n = m.validate_plan(json.loads(json.dumps(p)))
        self.assertIn("security_profile", n)
        self.assertEqual(n["effective_policy"]["profile"], "restricted")
        self.assertEqual(n["effective_policy"]["boundary"], "bwrap")
        self.assertEqual(len(n["effective_policy"]["policy_digest"]), 64)
        # digest binds the profile
        n_bare = m.validate_plan(base_plan())
        self.assertNotEqual(m.plan_digest(n), m.plan_digest(n_bare))
        # policy change invalidates resume (digest mismatch)
        p2 = base_plan(security_profile=profile(boundary="systemd-run"))
        n2 = m.validate_plan(json.loads(json.dumps(p2)))
        self.assertNotEqual(m.plan_digest(n), m.plan_digest(n2))
        # stable across reload
        self.assertEqual(m.plan_digest(n), m.plan_digest(m.validate_plan(json.loads(json.dumps(p)))))

    def test_r02_resume_refuses_changed_policy(self):
        m = rt()
        td = tempfile.mkdtemp(prefix="p11-")
        try:
            ws = os.path.join(td, "ws")
            os.makedirs(ws)
            sr = os.path.join(td, "state")
            n = m.validate_plan(json.loads(json.dumps(base_plan(security_profile=profile()))))
            r = m.Runtime(n, ws, sr)
            r.init_state(resume=False)
            n2 = m.validate_plan(json.loads(json.dumps(base_plan(security_profile=profile(boundary="systemd-run"))))) if False else None
            # tamper the profile field directly to simulate a policy change
            n_changed = json.loads(json.dumps(n))
            n_changed["security_profile"]["boundary"] = "systemd-run"
            r2 = m.Runtime(n_changed, ws, sr)
            with self.assertRaises(m.PlanError):
                r2.init_state(resume=True)
        finally:
            shutil.rmtree(td, ignore_errors=True)


class TestR06OperatorPolicy(FacadeCase):
    def test_r06_untrusted_plan_cannot_loosen_operator_policy(self):
        m = rt()
        op = profile()
        # plan requests weaker profile -> refused
        with self.assertRaises(m.PlanError):
            m.reconcile_operator_policy(base_plan(security_profile=profile("trusted-local", boundary="none")), op)
        # plan requests tighter profile -> allowed
        tighter = profile("offline-readonly", boundary="none", model_dispatch=False,
                          shell_execution=False, untrusted_code_execution=False, read_only=True,
                          workspace_writable=False)
        out = m.reconcile_operator_policy(base_plan(security_profile=tighter), op)
        self.assertEqual(out["effective_policy"]["profile"], "offline-readonly")
        # plan without profile adopts operator policy
        out2 = m.reconcile_operator_policy(base_plan(), op)
        self.assertEqual(out2["effective_policy"]["profile"], "restricted")
        self.assertEqual(out2["effective_policy"]["source"], "operator")
        # plan cannot loosen a policy field under the same profile
        loose = profile(network="unrestricted")
        with self.assertRaises(m.PlanError):
            m.reconcile_operator_policy(base_plan(security_profile=loose), op)
        # plan may tighten a field
        tight = profile(network="blocked", shell_execution=False)
        out3 = m.reconcile_operator_policy(base_plan(security_profile=tight), op)
        self.assertEqual(out3["effective_policy"]["profile"], "restricted")
        # no operator policy -> plan alone (legacy semantics, documented)
        out4 = m.reconcile_operator_policy(base_plan(), None)
        self.assertNotIn("security_profile", out4)


class TestRBoundary(FacadeCase):
    def test_r03_unsupported_boundary_refused_before_spawn(self):
        m = rt()
        task = {"_security_profile": profile(boundary="none")}
        r = m._policy_launch_cmd(task, ["/usr/bin/python3", "-c", "pass"])
        self.assertIsInstance(r, m.AdapterResult)
        self.assertEqual(r.category, "unsupported")

    def test_r04_r05_actual_boundary_behavior(self):
        m = rt()
        caps = importlib.machinery.SourceFileLoader("pol_p11", POLICY).load_module()._capability_probe()
        if not caps.get("bwrap_functional"):
            self.skipTest("bwrap boundary not functional on this host")
        td = tempfile.mkdtemp(prefix="p11b-")
        try:
            ws = os.path.join(td, "ws")
            os.makedirs(ws)
            probe = os.path.join(ws, "probe.py")
            with open(probe, "w") as fh:
                fh.write(
                    "import os, socket, sys\n"
                    "res = {}\n"
                    "try:\n"
                    "    open(os.path.expanduser('~/.config/opencode/opencode.json')).read()\n"
                    "    res['home_read'] = 'ALLOWED'\n"
                    "except Exception as e:\n"
                    "    res['home_read'] = 'denied'\n"
                    "try:\n"
                    "    open(os.path.join(sys.argv[1], 'w.txt'), 'w').write('ok')\n"
                    "    res['ws_write'] = 'ALLOWED'\n"
                    "except Exception:\n"
                    "    res['ws_write'] = 'denied'\n"
                    "try:\n"
                    "    open('/home/escape.txt', 'w').write('x')\n"
                    "    res['home_write'] = 'ALLOWED'\n"
                    "except Exception:\n"
                    "    res['home_write'] = 'denied'\n"
                    "try:\n"
                    "    socket.create_connection(('1.1.1.1', 80), timeout=2).close()\n"
                    "    res['net'] = 'ALLOWED'\n"
                    "except Exception:\n"
                    "    res['net'] = 'denied'\n"
                    "res['HOME'] = os.environ.get('HOME', 'ABSENT')\n"
                    "print(res)\n")
            cmd = m._policy_launch_cmd({"_security_profile": profile(), "_cwd": ws},
                                       ["/usr/bin/python3", probe, ws])
            self.assertIsInstance(cmd, list)
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(r.stdout.strip().replace("'", '"'))
            self.assertEqual(out["home_read"], "denied")
            self.assertEqual(out["ws_write"], "ALLOWED")     # allowed path works
            self.assertEqual(out["home_write"], "denied")    # protected path refused
            self.assertEqual(out["net"], "denied")           # no network
            self.assertEqual(out["HOME"], "ABSENT")          # no inherited env
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_r05_provider_only_refused(self):
        m = rt()
        r = m._policy_launch_cmd({"_security_profile": profile(network="provider-only")},
                                 ["/usr/bin/python3", "-c", "pass"])
        self.assertIsInstance(r, m.AdapterResult)
        self.assertEqual(r.category, "unsupported")


class TestR23DirectFirst(FacadeCase):
    def test_r23_direct_first_prompt_contract(self):
        path = os.path.join(ROOT, "distribution", "agents", "forge.md")
        self.assertLess(os.path.getsize(path), 11249)
        text = open(path, encoding="utf-8").read()
        low = text.lower()
        self.assertNotIn("always run forge-bench", low)
        self.assertNotIn("always use forge-runtime", low)
        self.assertIn("direct execution", low)


if __name__ == "__main__":
    unittest.main()
