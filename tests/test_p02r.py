"""FORGE P02R tests: installer security and recovery edge cases."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
INSTALL = os.path.join(TOOLS, "forge-install")


def run(cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd or ROOT, timeout=180)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class TestInstallerSecurity(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="forge-p02r-")
        self.dest = os.path.join(self.td, "cfg")

    def tearDown(self):
        for dirpath, dirs, _files in os.walk(self.td):
            for d in dirs:
                try:
                    os.chmod(os.path.join(dirpath, d), 0o755)
                except OSError:
                    pass
        shutil.rmtree(self.td, ignore_errors=True)

    def install(self, *extra):
        return run([sys.executable, INSTALL, "install", "--dest", self.dest, *extra])

    def test_manifest_tampering_and_path_traversal(self):
        self.assertEqual(self.install().returncode, 0)
        outside = os.path.join(self.td, "outside.txt")
        open(outside, "w", encoding="utf-8").write("keep")
        manifest = os.path.join(self.dest, ".forge", "manifest.json")
        data = json.load(open(manifest, encoding="utf-8"))
        data["files"]["../outside.txt"] = "0" * 64
        data["files"]["agents/forge.md"] = "f" * 64
        json.dump(data, open(manifest, "w", encoding="utf-8"))
        # P10: a tampered manifest (digest mismatch) fails closed before any
        # write; uninstall refuses and no file is touched.
        r = run([sys.executable, INSTALL, "uninstall", "--dest", self.dest, "--json"])
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("nothing installed", r.stderr)
        self.assertTrue(os.path.isfile(outside))
        self.assertEqual(read(outside), "keep")
        self.assertTrue(os.path.isfile(os.path.join(self.dest, "agents", "forge.md")))

    def test_symlinked_parent_escape_refused(self):
        outside = os.path.join(self.td, "outside")
        os.makedirs(outside)
        os.makedirs(self.dest)
        os.symlink(outside, os.path.join(self.dest, "agents"))
        r = self.install()
        self.assertEqual(r.returncode, 3)
        self.assertEqual(os.listdir(outside), [])

    def test_symlink_target_refused(self):
        os.makedirs(self.dest)
        outside = os.path.join(self.td, "outside.md")
        open(outside, "w", encoding="utf-8").write("outside")
        os.makedirs(os.path.join(self.dest, "agents"))
        os.symlink(outside, os.path.join(self.dest, "agents", "forge.md"))
        r = self.install()
        self.assertEqual(r.returncode, 3)
        self.assertEqual(read(outside), "outside")

    def test_read_only_destination_fails_cleanly(self):
        os.makedirs(self.dest)
        os.chmod(self.dest, stat.S_IRUSR | stat.S_IXUSR)
        r = self.install()
        os.chmod(self.dest, 0o755)
        self.assertEqual(r.returncode, 1)
        self.assertIn("write failed", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_partial_install_recovery(self):
        # Simulate an interrupted install: some files present, no manifest.
        r = self.install()
        self.assertEqual(r.returncode, 0)
        os.remove(os.path.join(self.dest, ".forge", "manifest.json"))
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run([sys.executable, INSTALL, "status", "--dest", self.dest, "--json"])
        self.assertEqual(json.loads(r.stdout)["ok"], 130)  # 66 + 64 CI01 (see test_p02)

    def test_provider_and_default_agent_config_preserved(self):
        os.makedirs(self.dest)
        cfg = os.path.join(self.dest, "opencode.json")
        original = '{"default_agent": "my-agent", "providers": {"acme": {"models": {"m1": {}}}}}'
        open(cfg, "w", encoding="utf-8").write(original)
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(read(cfg), original)

    def test_rollback_ignores_symlink_target(self):
        self.assertEqual(self.install().returncode, 0)
        target = os.path.join(self.dest, "agents", "forge.md")
        with open(target, "a", encoding="utf-8") as fh:
            fh.write("# edit\n")
        self.assertEqual(run([sys.executable, INSTALL, "update", "--dest", self.dest, "--force"]).returncode, 0)
        outside = os.path.join(self.td, "outside.md")
        open(outside, "w", encoding="utf-8").write("outside")
        os.remove(target)
        os.symlink(outside, target)
        r = run([sys.executable, INSTALL, "rollback", "--dest", self.dest])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read(outside), "outside")


if __name__ == "__main__":
    unittest.main()
