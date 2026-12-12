"""FORGE P02 automated tests: installer lifecycle and live discovery.

Run: python3 -m unittest discover -s tests -v
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
INSTALL = os.path.join(TOOLS, "forge-install")
DIST = os.path.join(ROOT, "distribution")


def run(cmd, env=None, cwd=None):
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    return subprocess.run(cmd, capture_output=True, text=True, env=full_env, cwd=cwd or ROOT, timeout=180)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class TestInstaller(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="forge-install-test-")
        self.dest = os.path.join(self.td, "cfg")

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def install(self, *extra):
        return run([sys.executable, INSTALL, "install", "--dest", self.dest, *extra])

    def test_dry_run_writes_nothing(self):
        r = self.install("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(self.dest))

    def test_install_status_and_idempotent_reinstall(self):
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.dest, "agents", "forge.md")))
        self.assertTrue(os.path.isfile(os.path.join(self.dest, "skills", "debugging", "SKILL.md")))
        self.assertTrue(os.access(os.path.join(self.dest, "forge", "bin", "forge-state"), os.X_OK))
        manifest = json.load(open(os.path.join(self.dest, ".forge", "manifest.json"), encoding="utf-8"))
        # 130 = 66 (P02 baseline) + 64 CI01: forge-arch bin + 50 vendored
        # Floorplan files + 10 /forge-* commands + codebase-intelligence
        # skill + 2 codebase-intelligence docs
        self.assertEqual(len(manifest["files"]), 130)
        r = run([sys.executable, INSTALL, "status", "--dest", self.dest, "--json"])
        status = json.loads(r.stdout)
        self.assertTrue(status["installed"])
        self.assertEqual(status["ok"], 130)
        self.assertEqual(status["modified"], [])
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(os.listdir(os.path.join(self.dest, ".forge", "backups"))) if os.path.isdir(os.path.join(self.dest, ".forge", "backups")) else 0, 0)

    def test_never_overwrites_existing_config(self):
        os.makedirs(self.dest)
        cfg = os.path.join(self.dest, "opencode.json")
        open(cfg, "w", encoding="utf-8").write('{"user": "config"}')
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read(cfg), '{"user": "config"}')

    def test_existing_template_preserved(self):
        os.makedirs(self.dest)
        tmpl = os.path.join(self.dest, "opencode.json.example")
        open(tmpl, "w", encoding="utf-8").write("user template\n")
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read(tmpl), "user template\n")

    def test_update_refuses_modified_then_force_backs_up_and_rollback_restores(self):
        self.assertEqual(self.install().returncode, 0)
        target = os.path.join(self.dest, "agents", "forge.md")
        with open(target, "a", encoding="utf-8") as fh:
            fh.write("# operator edit\n")
        edited = read(target)
        r = run([sys.executable, INSTALL, "update", "--dest", self.dest])
        self.assertEqual(r.returncode, 3)
        self.assertEqual(read(target), edited)
        r = run([sys.executable, INSTALL, "update", "--dest", self.dest, "--force"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("operator edit", read(target))
        r = run([sys.executable, INSTALL, "rollback", "--dest", self.dest])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("operator edit", read(target))

    def test_uninstall_keeps_modified_files(self):
        self.assertEqual(self.install().returncode, 0)
        target = os.path.join(self.dest, "agents", "forge-security.md")
        with open(target, "a", encoding="utf-8") as fh:
            fh.write("# local change\n")
        r = run([sys.executable, INSTALL, "uninstall", "--dest", self.dest, "--json"])
        self.assertEqual(r.returncode, 0, r.stderr)
        payload = json.loads(r.stdout)
        self.assertEqual(len(payload["removed"]), 129)  # 130 manifest files - 1 modified kept
        self.assertEqual(len(payload["kept"]), 1)
        self.assertTrue(os.path.isfile(target))
        self.assertFalse(os.path.exists(os.path.join(self.dest, "agents", "forge.md")))
        self.assertFalse(os.path.exists(os.path.join(self.dest, ".forge", "manifest.json")))

    def test_project_mode(self):
        proj = os.path.join(self.td, "proj")
        os.makedirs(proj)
        r = run([sys.executable, INSTALL, "install", "--mode", "project"], cwd=proj)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(proj, ".opencode", "agents", "forge.md")))

    def test_install_rejects_unsafe_source(self):
        bad = os.path.join(self.td, "bad")
        shutil.copytree(DIST, bad)
        target = os.path.join(bad, "agents", "specialists", "forge-backend.md")
        text = open(target, encoding="utf-8").read().replace("effect: ask", "effect: allow", 1)
        open(target, "w", encoding="utf-8").write(text)
        r = run([sys.executable, INSTALL, "install", "--dest", self.dest, "--source", bad])
        self.assertEqual(r.returncode, 1)
        self.assertFalse(os.path.exists(os.path.join(self.dest, "agents")))


class TestLiveDiscovery(unittest.TestCase):
    """Real bundled-CLI check; skipped when the binary is not present."""

    def find_cli(self):
        env = os.environ.get("FORGE_OPENCODE_CLI")
        if env and os.path.isfile(env):
            return env
        import glob
        hits = sorted(glob.glob(os.path.expanduser("~/.local/share/rune-opencode/cli/*/opencode-cli")))
        return hits[-1] if hits else None

    def test_staged_agents_discovered_by_private_server(self):
        cli = self.find_cli()
        if not cli:
            self.skipTest("bundled OpenCode CLI not available")
        with tempfile.TemporaryDirectory() as td:
            home = os.path.join(td, "home")
            cfg = os.path.join(home, ".config", "opencode")
            os.makedirs(cfg)
            r = run([sys.executable, os.path.join(TOOLS, "forge-stage"), "--dest", cfg])
            self.assertEqual(r.returncode, 0, r.stderr)
            proj = os.path.join(td, "proj")
            os.makedirs(proj)
            env = {"HOME": home, "PATH": "/usr/bin:/bin", "XDG_DATA_HOME": os.path.join(td, "data"),
                   "XDG_STATE_HOME": os.path.join(td, "state"), "XDG_CACHE_HOME": os.path.join(td, "cache")}
            # The standalone server loads file agents asynchronously; poll
            # until the registry is populated (bounded). Assertions unchanged.
            import time as _time
            agents = None
            last_err = ""
            for _attempt in range(12):
                r = run([cli, "--standalone", "debug", "agents"], env=env, cwd=proj)
                last_err = r.stderr[-2000:]
                if r.returncode == 0:
                    try:
                        agents = json.loads(r.stdout)
                    except ValueError:
                        agents = None
                    if agents and any(a.get("id") == "forge" for a in agents):
                        break
                _time.sleep(2)
            self.assertIsNotNone(agents, "debug agents never returned a parsed registry: " + last_err)
            self.assertEqual(r.returncode, 0, last_err)
            ids = {a["id"] for a in agents}
            self.assertIn("forge", ids)
            self.assertIn("forge-security", ids)
            self.assertEqual(len([i for i in ids if i.startswith("forge")]), 16)
            forge = [a for a in agents if a["id"] == "forge"][0]
            perms = {(p["action"], p["resource"], p["effect"]) for p in forge["permissions"]}
            self.assertIn(("shell", "git push *", "deny"), perms)
            self.assertIn(("shell", "*", "ask"), perms)


if __name__ == "__main__":
    unittest.main()
