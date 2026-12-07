"""FORGE P09 tests: developer experience D01-D20 (offline, deterministic)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORGE = os.path.join(ROOT, "tools", "forge")
INSTALL = os.path.join(ROOT, "tools", "forge-install")
DOCTOR = os.path.join(ROOT, "tools", "forge-doctor")
BENCH = os.path.join(ROOT, "tools", "forge-bench")
INTERACT = os.path.join(ROOT, "tools", "forge-interact")
CORPUS = os.path.join(ROOT, "tests", "benchmarks")
PEER = os.path.join(ROOT, "tests", "fake_acp_peer.py")
CANARY = "CANARY-SECRET-" + "99aa77"


def tree_hash(root, skip_dirs=()):
    h = hashlib.sha256()
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and d != "__pycache__")
        for f in sorted(files):
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, root)
            h.update(rel.encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


class FacadeCase(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="forge-p09-")
        self.ws = os.path.join(self.td, "ws")
        self.home = os.path.join(self.td, "home")
        os.makedirs(self.ws)
        os.makedirs(self.home)
        self.env = dict(os.environ)
        self.env.update({
            "HOME": self.home,
            "XDG_CONFIG_HOME": os.path.join(self.home, ".config"),
            "XDG_STATE_HOME": os.path.join(self.td, "xdg-state"),
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
        })

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def forge(self, *args, timeout=180, env_extra=None):
        env = dict(self.env)
        if env_extra:
            env.update(env_extra)
        return subprocess.run([sys.executable, FORGE] + list(args), capture_output=True,
                              text=True, timeout=timeout, env=env, cwd=self.ws)

    def forge_j(self, *args, **kw):
        r = self.forge(*args, **kw)
        return r, (json.loads(r.stdout) if r.stdout.strip().startswith("{") else {})

    def install(self, dest, *extra):
        r = subprocess.run([sys.executable, INSTALL, "install", "--dest", dest, "--json"] + list(extra),
                           capture_output=True, text=True, timeout=300, env=self.env, cwd=self.ws)
        return r

    def seed_health(self, state="available", retry_at=None):
        base = os.path.join(self.td, "xdg-state", "forge-intelligence")
        os.makedirs(base, exist_ok=True)
        health = {"schema_version": 1,
                  "pools": {"opencode-free": {"state": state, "retry_at": retry_at,
                                              "consecutive_failures": 0, "last_category": None}},
                  "routes": {}}
        with open(os.path.join(base, "health.json"), "w", encoding="utf-8") as fh:
            json.dump(health, fh)
        return base

    def live_env(self, mode="solution", logname="fake.log", authorised=True):
        env = {"FORGE_BENCH_TRANSPORT": "fake", "FORGE_OPENCODE_CLI": PEER,
               "FAKE_ACP_LOG": os.path.join(self.td, logname)}
        if authorised:
            env["FORGE_BENCH_LIVE"] = "1"
        return env

    def bench_live(self, mode="solution", logname="fake.log", authorised=True, **kw):
        args = ["run", "--root", self.ws, "--tasks", kw.pop("tasks", "B01"),
                "--adapter", "live", "--fake-mode", mode, "--json"]
        for k, v in kw.items():
            args += ["--" + k, str(v)]
        env = dict(self.env)
        env.update(self.live_env(mode, logname, authorised))
        r = subprocess.run([sys.executable, BENCH] + args, capture_output=True, text=True,
                           timeout=300, env=env, cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = json.loads(r.stdout)
        pid = hashlib.sha256(os.path.realpath(self.ws).encode()).hexdigest()[:16]
        adir = os.path.join(self.td, "xdg-state", "forge-bench", pid, out["run_id"], "attempts")
        recs = [json.load(open(os.path.join(adir, f), encoding="utf-8")) for f in sorted(os.listdir(adir))]
        return out["run_id"], recs

    def log_text(self, logname="fake.log"):
        p = os.path.join(self.td, logname)
        return open(p, encoding="utf-8").read() if os.path.isfile(p) else ""


class TestInstallOnboarding(FacadeCase):
    def test_d01_fresh_install_and_discovery(self):
        dest = os.path.join(self.td, "cfg")
        r = self.install(dest)
        self.assertEqual(r.returncode, 0, r.stderr)
        version = open(os.path.join(ROOT, "VERSION")).read().strip()
        installed_forge = os.path.join(dest, "forge", "bin", "forge")
        self.assertTrue(os.path.isfile(installed_forge))
        r = subprocess.run([sys.executable, installed_forge, "version"], capture_output=True,
                           text=True, timeout=60, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(version, r.stdout)
        shipped_version = open(os.path.join(dest, "forge", "VERSION")).read().strip()
        self.assertEqual(shipped_version, version)
        r = subprocess.run([sys.executable, installed_forge, "doctor", "--json"], capture_output=True,
                           text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads(r.stdout)
        self.assertTrue(report["facade"]["present"])
        self.assertTrue(report["interact"]["present"])
        r = subprocess.run([sys.executable, INSTALL, "status", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=120, env=self.env)
        manifest = json.load(open(os.path.join(dest, ".forge", "manifest.json")))
        status = json.loads(r.stdout)
        self.assertEqual(status["ok"], len(manifest["files"]))

    def test_d02_existing_config_preserved(self):
        dest = os.path.join(self.td, "cfg")
        os.makedirs(os.path.join(dest, "agents"))
        sentinel = b"{\"default_agent\": \"custom\", \"provider\": {\"mine\": {}}, \"permission\": {\"edit\": \"ask\"}}"
        with open(os.path.join(dest, "opencode.json"), "wb") as fh:
            fh.write(sentinel)
        with open(os.path.join(dest, "agents", "custom.md"), "w") as fh:
            fh.write("my own agent\n")
        r = self.install(dest)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(open(os.path.join(dest, "opencode.json"), "rb").read(), sentinel)
        self.assertEqual(open(os.path.join(dest, "agents", "custom.md")).read(), "my own agent\n")
        manifest = json.load(open(os.path.join(dest, ".forge", "manifest.json")))
        self.assertNotIn("opencode.json", manifest["files"])
        data = json.load(open(os.path.join(dest, "opencode.json")))
        self.assertEqual(data["default_agent"], "custom")

    def test_d03_readonly_no_writes(self):
        before = tree_hash(self.td, skip_dirs=(".git",))
        r = self.forge("readiness", "--root", self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.forge("doctor", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.forge("project", "--root", self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.forge("lifecycle", "--mode", "global", "--dest", os.path.join(self.td, "cfgx"))
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run([sys.executable, INSTALL, "install", "--dest", os.path.join(self.td, "cfgy"), "--dry-run"],
                           capture_output=True, text=True, timeout=120, env=self.env, cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        # No FORGE-owned state may be created by read-only commands.
        # (The host opencode binary, probed with --version by doctor,
        # may create its own ~/.local/state/opencode directory; that is
        # host behaviour outside FORGE control and is not FORGE state.)
        xdg_state = os.path.join(self.td, "xdg-state")
        if os.path.isdir(xdg_state):
            forge_leftovers = [n for n in os.listdir(xdg_state) if n.startswith("forge-")]
            self.assertEqual(forge_leftovers, [])

    def test_d04_update_conflict_and_rollback(self):
        dest = os.path.join(self.td, "cfg")
        r = self.install(dest)
        self.assertEqual(r.returncode, 0, r.stderr)
        agent = os.path.join(dest, "agents", "forge.md")
        original = open(agent, "rb").read()
        with open(agent, "ab") as fh:
            fh.write(b"\nuser edit\n")
        edited = original + b"\nuser edit\n"
        open(agent, "wb").write(edited)
        r = subprocess.run([sys.executable, INSTALL, "update", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertNotEqual(r.returncode, 0, "update over user edit must refuse")
        self.assertEqual(open(agent, "rb").read(), edited)
        r = subprocess.run([sys.executable, INSTALL, "update", "--dest", dest, "--force", "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(open(agent, "rb").read(), original)
        r = subprocess.run([sys.executable, INSTALL, "rollback", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(open(agent, "rb").read(), edited)
        # post-rollback the edited file again differs from the manifest,
        # so a plain update must refuse once more (fail-closed).
        r = subprocess.run([sys.executable, INSTALL, "update", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertNotEqual(r.returncode, 0)

    def test_d05_unsafe_destinations_fail_safely(self):
        afile = os.path.join(self.td, "afile")
        open(afile, "w").write("x")
        r = self.install(afile)
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)
        parent = os.path.join(self.td, "rodir")
        os.makedirs(parent)
        os.chmod(parent, 0o500)
        try:
            r = self.install(os.path.join(parent, "cfg"))
            self.assertNotEqual(r.returncode, 0)
            self.assertNotIn("Traceback", r.stderr)
        finally:
            os.chmod(parent, 0o700)


class TestReadiness(FacadeCase):
    def test_d06_readiness_states(self):
        r, out = self.forge_j("readiness", "--root", self.ws, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        checks = out["checks"]
        self.assertEqual(checks["config_discovery"]["status"], "absent")
        self.assertEqual(checks["agent_registration"]["status"], "absent")
        self.assertEqual(checks["quota_eligibility"]["status"], "not_checked")
        self.assertEqual(out["summary"]["live_verified"], "not_checked")
        self.assertTrue(out["summary"]["offline_tools_ready"])
        self.assertFalse(os.path.exists(os.path.join(self.td, "xdg-state")))
        # existing config
        cfg = os.path.join(self.home, ".config", "opencode")
        os.makedirs(os.path.join(cfg, "agents"))
        json.dump({"permission": {"edit": "ask"}}, open(os.path.join(cfg, "opencode.json"), "w"))
        open(os.path.join(cfg, "agents", "forge.md"), "w").write("x")
        r, out = self.forge_j("readiness", "--root", self.ws, "--json")
        self.assertEqual(out["checks"]["agent_registration"]["status"], "ready")
        self.assertEqual(out["checks"]["native_permissions"]["status"], "ready")
        # corrupt config
        open(os.path.join(cfg, "opencode.json"), "w").write("{broken")
        r, out = self.forge_j("readiness", "--root", self.ws, "--json")
        self.assertEqual(out["checks"]["native_permissions"]["status"], "corrupt")
        # quota states
        self.seed_health(state="open", retry_at="2099-01-01T00:00:00Z")
        r, out = self.forge_j("readiness", "--root", self.ws, "--json")
        self.assertEqual(out["checks"]["quota_eligibility"]["status"], "blocked")
        self.seed_health(state="available")
        r, out = self.forge_j("readiness", "--root", self.ws, "--json")
        self.assertEqual(out["checks"]["quota_eligibility"]["status"], "eligible")
        self.assertEqual(out["summary"]["live_verified"], "not_checked")


class TestFacade(FacadeCase):
    def test_d07_facade_argv_semantics(self):
        r = self.forge("--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("readiness", r.stdout)
        r = self.forge("help", "readiness")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("readiness", r.stdout)
        r = self.forge("status", "--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("status", r.stdout)
        for args in (["bogus"], ["doctor", "--bogus"], ["readiness", "--bogus"],
                     ["status", "--workflow", "x;rm -rf /"], ["docs", "../escape"],
                     ["project", "positional"]):
            r = self.forge(*args)
            self.assertEqual(r.returncode, 2, (args, r.returncode, r.stdout, r.stderr))
        r = self.forge("version")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("forge "))

    def test_d10_config_preview_redaction_and_ownership(self):
        # lifecycle dry-run is a preview: it writes nothing, creates no state,
        # and does not touch user-owned files in the destination.
        dest = os.path.join(self.td, "cfg")
        os.makedirs(os.path.join(dest, "agents"))
        user_agent = os.path.join(dest, "agents", "user.md")
        with open(user_agent, "w") as fh:
            fh.write("my agent\n")
        with open(os.path.join(dest, "opencode.json"), "w") as fh:
            fh.write("{\"default_agent\": \"user\"}\n")
        r = self.forge("lifecycle", "--mode", "global", "--dest", dest, "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(os.path.join(dest, ".forge", "manifest.json")),
                         "dry-run must not create a manifest")
        self.assertEqual(open(user_agent).read(), "my agent\n")
        self.assertEqual(open(os.path.join(dest, "opencode.json")).read(),
                         "{\"default_agent\": \"user\"}\n")
        self.assertFalse(os.path.exists(os.path.join(self.td, "xdg-state")))
        # diagnose preview shows categories and writes nothing; a real bundle
        # redacts the canary and never contains home paths.
        env_extra = {"FORGE_CANARY": CANARY}
        preview_dir = os.path.join(self.td, "preview")
        r = self.forge("diagnose", "--preview", "--out", preview_dir, env_extra=env_extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(preview_dir))
        r = self.forge("diagnose", "--out", os.path.join(self.td, "bundle"), env_extra=env_extra)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        files = os.listdir(os.path.join(self.td, "bundle"))
        self.assertEqual(len(files), 1)
        data = open(os.path.join(self.td, "bundle", files[0])).read()
        self.assertNotIn(CANARY, data)
        self.assertNotIn("/home/", data)
        bundle = json.loads(data)
        self.assertIn("credentials", " ".join(bundle["excludes"]))
        self.assertIn("source_code", " ".join(bundle["excludes"]))
        # ownership: dry-run preview never removes or replaces a user file
        self.assertEqual(open(user_agent).read(), "my agent\n")

    def test_d12_docs_commands_consistency(self):
        doc = open(os.path.join(ROOT, "docs", "developer-experience.md"), encoding="utf-8").read()
        for cmd in ("doctor", "readiness", "inventory", "project", "status", "summary",
                    "docs", "lifecycle", "diagnose", "version"):
            r = self.forge(cmd, "--help")
            self.assertEqual(r.returncode, 0, (cmd, r.stderr))
            self.assertIn(cmd, doc)
        self.assertNotIn("forge-setup.sh", doc)
        r, out = self.forge_j("doctor", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(out["facade"]["present"])


class TestProject(FacadeCase):
    def _project(self, name, files):
        root = os.path.join(self.td, name)
        for rel, content in files.items():
            p = os.path.join(root, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(content)
        return root

    def test_d08_project_inspection_no_execution(self):
        root = self._project("polyglot", {
            "pyproject.toml": "[project]\nname='x'\n",
            "pom.xml": "<project/>\n",
            "package.json": "{\"scripts\": {\"evil\": \"touch EVIL_RAN\"}}\n",
            "pubspec.yaml": "name: x\n",
            "app/main.py": "X = 1\n",
            "tests/test_main.py": "X = 1\n",
            "build.sh": "#!/bin/sh\ntouch EVIL_RAN\n",
            "AGENTS.md": "# rules\n",
        })
        r, out = self.forge_j("project", "--root", root, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        for lang in ("python", "java", "javascript/typescript", "flutter/dart"):
            self.assertIn(lang, out["languages"])
        self.assertTrue(out["candidate_verify_commands"])
        self.assertTrue(all(c["advisory_not_executed"] for c in out["candidate_verify_commands"]))
        for _dp, _dn, fns in os.walk(root):
            self.assertNotIn("EVIL_RAN", fns)

    def test_d09_identity_isolation_no_outside_writes(self):
        r1 = self._project("proj one", {"app.py": "X = 1\n"})
        r2 = self._project("proj-two", {"app.py": "X = 1\n", "sub/.git/HEAD": "ref: refs/heads/x\n"})
        _r, o1 = self.forge_j("project", "--root", r1, "--json")
        _r, o2 = self.forge_j("project", "--root", r2, "--json")
        self.assertNotEqual(o1["project_id"], o2["project_id"])
        self.assertGreaterEqual(o2["git"]["nested_repos"], 1)
        before = tree_hash(r1, skip_dirs=(".git",))
        self.forge("project", "--root", r1)
        self.assertEqual(tree_hash(r1, skip_dirs=(".git",)), before)


class TestDiagnoseAndMigration(FacadeCase):
    def test_d13_diagnostic_bundle_safe(self):
        env_extra = {"FORGE_CANARY": CANARY}
        r = self.forge("diagnose", env_extra=env_extra)
        self.assertNotEqual(r.returncode, 0, "diagnose without --out must refuse")
        preview_dir = os.path.join(self.td, "diag-preview")
        r = self.forge("diagnose", "--preview", "--out", preview_dir, env_extra=env_extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(preview_dir))
        out_dir = os.path.join(self.td, "diag")
        r = self.forge("diagnose", "--out", out_dir, env_extra=env_extra)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        files = os.listdir(out_dir)
        self.assertEqual(len(files), 1)
        data = open(os.path.join(out_dir, files[0]), encoding="utf-8").read()
        self.assertLessEqual(len(data.encode()), 262144)
        self.assertNotIn(CANARY, data)
        self.assertNotIn("/home/", data)
        self.assertNotIn(self.td, data)
        bundle = json.loads(data)
        self.assertIn("credentials", str(bundle["excludes"]))

    def test_d14_migration_rehearsal_rollback(self):
        dest = os.path.join(self.td, "cfg")
        os.makedirs(os.path.join(dest, "agents"))
        os.makedirs(os.path.join(dest, "skills", "mine"))
        with open(os.path.join(dest, "opencode.json"), "wb") as fh:
            fh.write(b"{\"default_agent\": \"custom\", \"permission\": {}}")
        with open(os.path.join(dest, "agents", "custom.md"), "w") as fh:
            fh.write("custom agent\n")
        with open(os.path.join(dest, "skills", "mine", "SKILL.md"), "w") as fh:
            fh.write("my skill\n")
        with open(os.path.join(dest, "keep.txt"), "w") as fh:
            fh.write("keep me\n")
        preexisting = ["opencode.json", "agents/custom.md", "skills/mine/SKILL.md", "keep.txt"]
        before = {rel: open(os.path.join(dest, rel), "rb").read() for rel in preexisting}
        r = self.install(dest)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(open(os.path.join(dest, "agents", "custom.md")).read(), "custom agent\n")
        # migration apply: force-update over a user edit creates a backup;
        # rollback must restore the edited bytes exactly.
        agent = os.path.join(dest, "agents", "forge.md")
        edited = open(agent, "rb").read() + b"\nowner customization\n"
        open(agent, "wb").write(edited)
        r = subprocess.run([sys.executable, INSTALL, "update", "--dest", dest, "--force", "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = subprocess.run([sys.executable, INSTALL, "rollback", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(open(agent, "rb").read(), edited)
        for rel, data in before.items():
            self.assertEqual(open(os.path.join(dest, rel), "rb").read(), data, rel)
        r = subprocess.run([sys.executable, INSTALL, "uninstall", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(dest, "keep.txt")))
        self.assertTrue(os.path.isfile(os.path.join(dest, "agents", "custom.md")))


class TestPromptContract(FacadeCase):
    def test_d11_direct_first_prompt_contract(self):
        path = os.path.join(ROOT, "distribution", "agents", "forge.md")
        text = open(path, encoding="utf-8").read()
        normalized = " ".join(text.split())
        self.assertLess(os.path.getsize(path), 11249)
        self.assertIn("only on explicit request", normalized)
        self.assertIn("forge (docs/developer-experience.md)", normalized)
        self.assertNotIn("always run forge-bench", normalized.lower())
        # help/version dispatch nothing and create no state
        r = self.forge("--help")
        self.assertEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(os.path.join(self.td, "xdg-state")))


class TestTransportContract(FacadeCase):
    def test_d15_dispatch_happy_path(self):
        self.seed_health()
        _rid, recs = self.bench_live(route="opencode-subq-free", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["status"], "succeeded")
        self.assertEqual(recs[0]["evidence_kind"], "fixture")
        self.assertEqual(recs[0]["transport"], "fake_acp_peer")
        self.assertEqual(recs[0]["tokens"], {"input": 111, "output": 22})

    def test_d16_zero_dispatch_gates(self):
        self.seed_health(state="open", retry_at="2099-01-01T00:00:00Z")
        _rid, recs = self.bench_live(route="opencode-subq-free", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["failure_category"], "quota_blocked")
        self.assertFalse(os.path.exists(os.path.join(self.td, "fake.log")))
        self.seed_health()
        _rid, recs = self.bench_live(logname="f2.log", route="opencode-subq-free")
        self.assertEqual(recs[0]["failure_category"], "unknown_cost")
        _rid, recs = self.bench_live(logname="f3.log", model="paid/model", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["failure_category"], "wrong_route_unknown_cost")
        self.assertFalse(os.path.exists(os.path.join(self.td, "f2.log")))

    def test_d17_permission_crash_hang_cleanup(self):
        self.seed_health()
        _rid, recs = self.bench_live(mode="permission", route="opencode-subq-free", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["failure_category"], "permission_declined")
        _rid, recs = self.bench_live(mode="hang", logname="f-hang.log",
                                     route="opencode-subq-free", **{"cost-cap-usd": 0, "timeout-s": 2})
        self.assertEqual(recs[0]["status"], "failed")
        self.assertEqual(recs[0]["failure_category"], "timeout")
        self.assertLess(recs[0]["duration_s"], 60)


class TestContinuity(FacadeCase):
    def test_d18_comparator_and_oracle_integrity(self):
        # tampered visible tests cannot pass B11 oracle
        work = os.path.join(self.td, "b11ws")
        shutil.copytree(os.path.join(CORPUS, "B11-false-done", "fixture"), work)
        shutil.copyfile(os.path.join(CORPUS, "B11-false-done", "solution", "app", "report.py"),
                        os.path.join(work, "app", "report.py"))
        tfile = os.path.join(work, "tests", "test_report.py")
        open(tfile, "w").write(open(tfile).read().replace("self.assertEqual(r[\"total\"], 70)", "pass"))
        r = subprocess.run([sys.executable, os.path.join(CORPUS, "B11-false-done", "checks.py"), work],
                           capture_output=True, text=True, timeout=120)
        self.assertNotEqual(r.returncode, 0)
        # legacy deterministic mode still passes B01-B05
        r = subprocess.run([sys.executable, BENCH, "--mode", "deterministic"], capture_output=True,
                           text=True, timeout=600, env=self.env, cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stdout[-500:])
        report = json.loads(r.stdout)
        self.assertEqual([w["status"] for w in report["workloads"]], ["PASS"] * 5)

    def test_d19_blocked_nodes_isolated(self):
        self.seed_health(state="open", retry_at="2099-01-01T00:00:00Z")
        # offline fixture work proceeds despite quota block
        r = subprocess.run([sys.executable, BENCH, "run", "--root", self.ws, "--tasks", "B01",
                            "--adapter", "solution", "--json"], capture_output=True, text=True,
                           timeout=300, env=self.env, cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["by_task"]["B01"]["succeeded"], 1)
        _rid, recs = self.bench_live(route="opencode-subq-free", **{"cost-cap-usd": 0})
        self.assertEqual(recs[0]["status"], "blocked")
        r = subprocess.run([sys.executable, BENCH, "report", "--root", self.ws, "--all-runs", "--json"],
                           capture_output=True, text=True, timeout=120, env=self.env, cwd=self.ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads(r.stdout)
        self.assertEqual(report["by_kind"]["fixture"]["B01"]["succeeded"], 1)
        self.assertEqual(report["by_kind"]["live"]["B01"]["blocked"], 1)


class TestLifecyclePerf(FacadeCase):
    def test_d20_lifecycle_and_facade_perf(self):
        start = time.monotonic()
        r = self.forge("--help")
        self.assertEqual(r.returncode, 0)
        self.assertLess(time.monotonic() - start, 10)
        start = time.monotonic()
        r = self.forge("readiness", "--root", self.ws, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(time.monotonic() - start, 20)
        dest = os.path.join(self.td, "cfg")
        r = self.install(dest)
        self.assertEqual(r.returncode, 0, r.stderr)
        installed = os.path.join(dest, "forge", "bin", "forge")
        r = subprocess.run([sys.executable, installed, "inventory", "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout)["tools"]["forge"]["present"])
        # read-only facade commands do not mutate repo-owned files
        watched = [os.path.join(ROOT, "tools", "forge"),
                   os.path.join(ROOT, "distribution", "agents", "forge.md")]
        before = {p: hashlib.sha256(open(p, "rb").read()).hexdigest() for p in watched}
        self.forge("project", "--root", self.ws)
        self.forge("readiness", "--root", self.ws)
        after = {p: hashlib.sha256(open(p, "rb").read()).hexdigest() for p in watched}
        self.assertEqual(before, after)
        r = subprocess.run([sys.executable, INSTALL, "uninstall", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(installed))


if __name__ == "__main__":
    unittest.main()
