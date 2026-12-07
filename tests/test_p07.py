"""FORGE P07 tests: interaction projection, tail/watch, controls, isolation."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTERACT = os.path.join(ROOT, "tools", "forge-interact")
RUNTIME = os.path.join(ROOT, "tools", "forge-runtime")
INSTALL = os.path.join(ROOT, "tools", "forge-install")
CANARY = "CANARY-SECRET-99aa77"


def write_runtime_state(state_root, wid="wf1", tasks=None, status="running", events=None):
    wdir = os.path.join(state_root, wid)
    os.makedirs(wdir, exist_ok=True)
    st = {"schema_version": 1, "workflow_id": wid, "status": status,
          "strategy": {"strategy": "concurrent", "rationale": "independent-tasks", "cap": 2},
          "peak_active_workers": 2,
          "usage": {"input_tokens": 100, "output_tokens": 5, "cost_usd": 0.0,
                    "tokens_unknown": False, "cost_unknown": False},
          "tasks": tasks or {}}
    with open(os.path.join(wdir, "state.json"), "w", encoding="utf-8") as fh:
        json.dump(st, fh)
    if events is not None:
        with open(os.path.join(wdir, "events.jsonl"), "w", encoding="utf-8") as fh:
            for ev in events:
                fh.write(json.dumps(ev) + "\n")
    return wdir


def task(status, category=None, verify_id=None):
    t = {"status": status, "attempts": [{"verify_attempt_id": verify_id}]}
    if category:
        t["last_category"] = category
    return t


class InteractCase(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp(prefix="forge-p07-")
        self.ws = os.path.join(self.td, "ws")
        self.sroot = os.path.join(self.ws, ".forge", "runtime-state")
        os.makedirs(self.ws)
        self.env = dict(os.environ)
        self.env.update({"XDG_STATE_HOME": os.path.join(self.td, "xdg"),
                         "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"})

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def interact(self, *args, timeout=120, env_extra=None):
        env = dict(self.env)
        if env_extra:
            env.update(env_extra)
        return subprocess.run([sys.executable, INTERACT] + list(args), capture_output=True,
                              text=True, timeout=timeout, env=env, cwd=self.ws)


class TestProjection(InteractCase):
    def test_u01_schema_and_empty_status(self):
        r = self.interact("status", "--root", self.ws, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["workflows"], [])
        r = self.interact("bogus-cmd", "--root", self.ws)
        self.assertEqual(r.returncode, 2)

    def test_u02_state_mapping(self):
        write_runtime_state(self.sroot, tasks={
            "a": task("pending"), "b": task("running"), "c": task("awaiting_approval"),
            "d": task("retry_wait"), "e": task("succeeded"), "f": task("failed", "timeout"),
            "g": task("blocked"), "h": task("interrupted"), "i": task("cancelled")})
        r = self.interact("status", "--root", self.ws, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        wf = json.loads(r.stdout)["workflows"][0]
        expect = {"a": "queued", "b": "active", "c": "waiting_operator", "d": "retry_scheduled",
                  "e": "succeeded", "f": "failed", "g": "blocked", "h": "uncertain", "i": "cancelled"}
        for tid, want in expect.items():
            self.assertEqual(wf["tasks"][tid]["state"], want, tid)
        self.assertEqual(wf["counts"]["active"], 1)

    def test_u04_terminal_not_resurrected_by_old_events(self):
        ev = [{"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
               "from": "running", "to": "succeeded", "ts": "2026-12-07T00:00:00Z"},
              {"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
               "from": "succeeded", "to": "running", "ts": "2026-12-07T00:01:00Z"}]
        write_runtime_state(self.sroot, tasks={"a": task("succeeded")}, status="succeeded", events=ev)
        r = self.interact("status", "--root", self.ws, "--json")
        wf = json.loads(r.stdout)["workflows"][0]
        self.assertEqual(wf["tasks"]["a"]["state"], "succeeded")  # state.json authoritative

    def test_u05_corrupt_state_clean(self):
        wdir = write_runtime_state(self.sroot, tasks={"a": task("running")})
        with open(os.path.join(wdir, "state.json"), "w", encoding="utf-8") as fh:
            fh.write("{broken")
        r = self.interact("status", "--root", self.ws, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        wf = json.loads(r.stdout)["workflows"][0]
        self.assertEqual(wf["state"], "corrupt")

    def test_u08_canary_never_rendered(self):
        write_runtime_state(self.sroot, tasks={
            "a": {"status": "failed", "last_category": CANARY,
                  "attempts": [{"summary": CANARY}]}})
        r = self.interact("status", "--root", self.ws, "--json")
        self.assertNotIn(CANARY, r.stdout)
        r = self.interact("status", "--root", self.ws)
        self.assertNotIn(CANARY, r.stdout)
        self.assertNotIn(CANARY, r.stderr)

    def test_u16_width_and_no_color(self):
        write_runtime_state(self.sroot, tasks={"a": task("running")})
        for width in ("40", "80", "120"):
            r = self.interact("status", "--root", self.ws, "--width", width, "--no-color")
            self.assertEqual(r.returncode, 0, r.stderr)
            for line in r.stdout.splitlines():
                self.assertLessEqual(len(line), int(width))
            self.assertNotIn("\x1b[", r.stdout)


class TestTailing(InteractCase):
    def _events_file(self, lines):
        wdir = write_runtime_state(self.sroot, tasks={"a": task("running")}, events=lines)
        return wdir

    def test_u03_incremental_tail_no_duplicates_partial(self):
        wdir = self._events_file([
            {"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
             "from": "ready", "to": "running", "ts": "2026-12-07T00:00:00Z"},
        ])
        evp = os.path.join(wdir, "events.jsonl")
        with open(evp, "a", encoding="utf-8") as fh:
            fh.write('{"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1, "from": "run')
        r = self.interact("events", "--root", self.ws, "--workflow", "wf1", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
        self.assertEqual(len(lines), 1)  # partial tail line not yet emitted
        with open(evp, "a", encoding="utf-8") as fh:
            fh.write('ning", "to": "succeeded", "ts": "2026-12-07T00:01:00Z"}\n')
        r = self.interact("events", "--root", self.ws, "--workflow", "wf1", "--json")
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[1]["state"], "succeeded")
        self.assertEqual(lines[1]["seq"], 2)

    def test_u03_rotation_gap(self):
        wdir = self._events_file([
            {"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
             "from": "ready", "to": "running", "ts": "2026-12-07T00:00:00Z"},
        ])
        evp = os.path.join(wdir, "events.jsonl")
        with open(evp, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": "workflow_finished", "workflow_id": "wf1",
                                 "final_status": "succeeded", "ts": "2026-12-07T00:02:00Z"}) + "\n")
        r = self.interact("events", "--root", self.ws, "--workflow", "wf1", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        types = [json.loads(x)["type"] for x in r.stdout.splitlines() if x.strip()]
        self.assertIn("workflow_finished", types)

    def test_u06_caps_and_empty(self):
        many = [{"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
                 "from": "ready", "to": "running", "ts": "2026-12-07T00:00:%02dZ" % (i % 60)}
                for i in range(300)]
        self._events_file(many)
        r = self.interact("events", "--root", self.ws, "--workflow", "wf1", "--tail", "5", "--json")
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
        self.assertEqual(len(lines), 5)
        r = self.interact("events", "--root", self.ws, "--workflow", "ghost", "--json")
        self.assertEqual(r.returncode, 1)

    def test_u07_escape_stripping(self):
        evil = "\x1b[31mFAKE APPROVAL GRANTED\x1b[0m \u202eRTN\nnext"
        ev = [{"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
               "from": "ready", "to": "running", "category": evil, "ts": "2026-12-07T00:00:00Z"}]
        self._events_file(ev)
        r = self.interact("events", "--root", self.ws, "--workflow", "wf1", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("\x1b[", r.stdout)
        self.assertNotIn("\u202e", r.stdout)


class TestControls(InteractCase):
    def test_u13_readonly_no_state_creation(self):
        before = []
        for dp, _dn, fs in os.walk(self.ws):
            for f in fs:
                before.append(os.path.join(dp, f))
        for args in (["status", "--root", self.ws], ["summary", "--root", self.ws],
                     ["doctor", "--root", self.ws], ["events", "--root", self.ws]):
            r = self.interact(*args)
            self.assertIn(r.returncode, (0, 1), args)
        after = []
        for dp, _dn, fs in os.walk(self.ws):
            for f in fs:
                after.append(os.path.join(dp, f))
        self.assertEqual(sorted(before), sorted(after))

    def test_u14_cancel_scoped_and_wrong_identity(self):
        write_runtime_state(self.sroot, tasks={"a": task("running")}, status="running")
        r = self.interact("cancel", "--root", self.ws, "--workflow", "ghost")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        r = self.interact("cancel", "--root", self.ws, "--workflow", "wf1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.sroot, "wf1", "cancel.request")))

    def test_u15_watch_interrupt_clean(self):
        write_runtime_state(self.sroot, tasks={"a": task("running")}, status="running",
                            events=[{"event": "transition", "workflow_id": "wf1", "task_id": "a",
                                     "attempt": 1, "from": "ready", "to": "running",
                                     "ts": "2026-12-07T00:00:00Z"}])
        proc = subprocess.Popen([sys.executable, INTERACT, "watch", "--root", self.ws,
                                 "--workflow", "wf1", "--max-seconds", "30"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env)
        import signal as _sig
        import time as _t
        _t.sleep(1.5)
        proc.send_signal(_sig.SIGINT)
        out, err = proc.communicate(timeout=30)
        self.assertEqual(proc.returncode, 0, out + err)


class TestInstallerInteract(InteractCase):
    def test_u18_installer_includes_interact(self):
        dest = os.path.join(self.td, "cfg")
        r = subprocess.run([sys.executable, INSTALL, "install", "--dest", dest],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(dest, "forge", "bin", "forge-interact")))
        self.assertTrue(os.path.isfile(os.path.join(dest, "forge", "docs", "interact.md")))
        home = os.path.join(self.td, "home")
        os.makedirs(home)
        env = dict(self.env); env["HOME"] = home
        # forge-doctor is not a shipped bin tool; the repo doctor discovers
        # forge-interact as a sibling in tools/: 
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "forge-doctor"), "--json"],
                           capture_output=True, text=True, timeout=120, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("forge-interact", r.stdout)



class TestAgreement(InteractCase):
    def test_u09_json_human_agreement(self):
        write_runtime_state(self.sroot, tasks={
            "a": task("succeeded"), "b": task("running", "timeout")}, status="running",
            events=[{"event": "transition", "workflow_id": "wf1", "task_id": "b",
                     "attempt": 1, "from": "ready", "to": "running",
                     "ts": "2026-12-07T00:00:00Z"}])
        rj = self.interact("status", "--root", self.ws, "--json")
        self.assertEqual(rj.returncode, 0, rj.stderr)
        wf = json.loads(rj.stdout)["workflows"][0]
        self.assertEqual(wf["counts"], {"succeeded": 1, "active": 1})
        rt = self.interact("status", "--root", self.ws)
        self.assertEqual(rt.returncode, 0, rt.stderr)
        self.assertIn("wf1", rt.stdout)
        self.assertIn("succeeded=1", rt.stdout)
        self.assertIn("active=1", rt.stdout)
        self.assertIn("[timeout]", rt.stdout)
        rj = self.interact("summary", "--root", self.ws, "--json")
        self.assertEqual(json.loads(rj.stdout)["workflows"], 1)
        rt = self.interact("summary", "--root", self.ws)
        self.assertIn("workflows=1", rt.stdout)
        rj = self.interact("inspect", "--root", self.ws, "--workflow", "wf1", "--json")
        self.assertEqual(json.loads(rj.stdout)["workflow_id"], "wf1")
        rt = self.interact("inspect", "--root", self.ws, "--workflow", "wf1")
        self.assertEqual(rt.returncode, 0, rt.stderr)
        self.assertIn("recent events:", rt.stdout)
        self.assertIn("active", rt.stdout)

    def test_u16_tty_color_and_no_color_env(self):
        write_runtime_state(self.sroot, tasks={"a": task("succeeded")}, status="succeeded")
        import fcntl
        import pty
        import struct
        import termios

        def run_tty(env_extra):
            master, slave = pty.openpty()
            winsz = struct.pack("HHHH", 24, 120, 0, 0)
            fcntl.ioctl(slave, termios.TIOCSWINSZ, winsz)
            env = dict(self.env)
            env.update(env_extra)
            proc = subprocess.Popen([sys.executable, INTERACT, "status", "--root", self.ws],
                                    stdout=slave, stderr=slave, stdin=subprocess.DEVNULL,
                                    env=env, cwd=self.ws)
            os.close(slave)
            out = b""
            while True:
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                out += chunk
            proc.wait(timeout=60)
            os.close(master)
            return proc.returncode, out.decode("utf-8", "replace")

        rc, out = run_tty({})
        self.assertEqual(rc, 0)
        self.assertIn("\x1b[", out)  # color on a real TTY
        rc, out = run_tty({"NO_COLOR": "1"})
        self.assertEqual(rc, 0)
        self.assertNotIn("\x1b[", out)
        for line in out.splitlines():
            self.assertLessEqual(len(line), 120)


class TestCooldownClock(InteractCase):
    def _write_health(self):
        base = os.path.join(self.td, "xdg", "forge-intelligence")
        os.makedirs(base, exist_ok=True)
        health = {"pools": {"opencode-free": {
            "state": "open", "retry_at": "2026-12-07T23:53:00Z",
            "consecutive_failures": 3, "last_category": "transient_429"}},
            "routes": {}}
        with open(os.path.join(base, "health.json"), "w", encoding="utf-8") as fh:
            json.dump(health, fh)

    def test_u10_cooldown_display_fake_clock(self):
        self._write_health()
        r = self.interact("summary", "--root", self.ws, "--now", "2026-12-07T20:00:00Z", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        pool = json.loads(r.stdout)["pools"]["opencode-free"]
        self.assertEqual(pool["state"], "open")
        self.assertEqual(pool["effective_state"], "open")
        self.assertEqual(pool["retry_at"], "2026-12-07T23:53:00Z")
        self.assertEqual(pool["consecutive_failures"], 3)
        r = self.interact("summary", "--root", self.ws, "--now", "2026-12-08T02:00:00Z", "--json")
        pool = json.loads(r.stdout)["pools"]["opencode-free"]
        self.assertEqual(pool["state"], "open")            # stored state preserved
        self.assertEqual(pool["effective_state"], "half_open")
        r = self.interact("summary", "--root", self.ws, "--json",
                          env_extra={"FORGE_INTERACT_NOW": "2026-12-08T02:00:00Z"})
        pool = json.loads(r.stdout)["pools"]["opencode-free"]
        self.assertEqual(pool["effective_state"], "half_open")
        r = self.interact("summary", "--root", self.ws, "--now", "not-a-time", "--json")
        self.assertEqual(r.returncode, 2)
        r = self.interact("summary", "--root", self.ws, "--now", "2026-12-07T20:00:00Z")
        self.assertIn("effective=open", r.stdout)


class TestStaleCorruptExtra(InteractCase):
    def test_u11_corrupt_event_line_verify_and_age(self):
        import hashlib
        wdir = write_runtime_state(self.sroot, tasks={"a": task("running")}, status="running")
        evp = os.path.join(wdir, "events.jsonl")
        good1 = {"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
                 "from": "ready", "to": "running", "ts": "2026-12-07T00:00:00Z"}
        good2 = {"event": "transition", "workflow_id": "wf1", "task_id": "a", "attempt": 1,
                 "from": "running", "to": "succeeded", "ts": "2026-12-07T00:01:00Z"}
        with open(evp, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(good1) + "\n{broken\n" + json.dumps(good2) + "\n")
        r = self.interact("events", "--root", self.ws, "--workflow", "wf1", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        evs = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
        self.assertEqual([e["type"] for e in evs],
                         ["transition", "corrupt_line", "transition"])
        self.assertEqual([e["seq"] for e in evs], [1, 2, 3])
        # corrupt verify bundle surfaces as corrupt annotation, status is clean
        pid = hashlib.sha256(os.path.realpath(self.ws).encode("utf-8")).hexdigest()[:16]
        pdir = os.path.join(self.td, "xdg", "forge-verify", pid, "planx")
        os.makedirs(os.path.join(pdir, "att1"))
        with open(os.path.join(pdir, "latest.json"), "w", encoding="utf-8") as fh:
            json.dump({"attempt_id": "att1"}, fh)
        with open(os.path.join(pdir, "att1", "evidence.json"), "w", encoding="utf-8") as fh:
            fh.write("{broken")
        r = self.interact("status", "--root", self.ws, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        payload = json.loads(r.stdout)
        self.assertEqual(payload["verify"]["planx"], "corrupt")
        age = payload["workflows"][0]["checkpoint_age_s"]
        self.assertIsInstance(age, int)
        self.assertGreaterEqual(age, 0)


class TestControlRejection(InteractCase):
    def test_u12_control_rejection(self):
        write_runtime_state(self.sroot, tasks={"a": task("running")}, status="running")
        for verb in ("approve", "reject"):
            r = self.interact(verb, "--root", self.ws, "--workflow", "wf1")
            self.assertEqual(r.returncode, 2, (verb, r.stdout, r.stderr))
        r = self.interact("cancel", "--root", self.ws)
        self.assertEqual(r.returncode, 2)
        r = self.interact("cancel", "--root", self.ws, "--workflow", "../escape")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(
            os.path.join(self.ws, ".forge", "escape", "cancel.request")))
        r = self.interact("resume", "--root", self.ws, "--workflow", "wf1")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        r = self.interact("inspect", "--root", self.ws, "--workflow", "ghost")
        self.assertEqual(r.returncode, 1)
        self.assertFalse(os.path.isfile(os.path.join(self.sroot, "wf1", "cancel.request")))


class TestWatchFinish(InteractCase):
    def test_u17_watch_finishes_at_terminal(self):
        import time as _t
        write_runtime_state(self.sroot, tasks={"a": task("succeeded")}, status="succeeded",
                            events=[{"event": "workflow_finished", "workflow_id": "wf1",
                                     "final_status": "succeeded",
                                     "ts": "2026-12-07T00:02:00Z"}])
        start = _t.monotonic()
        r = self.interact("watch", "--root", self.ws, "--workflow", "wf1",
                          "--max-seconds", "60", timeout=90)
        elapsed = _t.monotonic() - start
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(elapsed, 60)
        self.assertIn("succeeded", r.stdout)


class TestPerfBounds(InteractCase):
    def test_u19_projection_perf_bounds(self):
        import time as _t
        states = ["pending", "running", "succeeded", "failed", "blocked"]
        tasks = {}
        for i in range(100):
            tasks["t%03d" % i] = task(states[i % len(states)])
        evs = [{"event": "transition", "workflow_id": "wf1",
                "task_id": "t%03d" % (i % 100), "attempt": 1,
                "from": "ready", "to": "running",
                "ts": "2026-12-07T00:%02d:%02dZ" % ((i // 60) % 60, i % 60)}
               for i in range(1000)]
        write_runtime_state(self.sroot, tasks=tasks, status="running", events=evs)
        start = _t.monotonic()
        r = self.interact("status", "--root", self.ws, "--json", timeout=120)
        self.assertLess(_t.monotonic() - start, 30)
        self.assertEqual(r.returncode, 0, r.stderr)
        wf = json.loads(r.stdout)["workflows"][0]
        self.assertEqual(len(wf["tasks"]), 100)
        start = _t.monotonic()
        r = self.interact("events", "--root", self.ws, "--workflow", "wf1",
                          "--tail", "1000", "--json", timeout=120)
        self.assertLess(_t.monotonic() - start, 30)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip()]
        self.assertEqual(len(lines), 1000)
        self.assertEqual([e["seq"] for e in lines], list(range(1, 1001)))


class TestPromptInteract(InteractCase):
    def test_u18_prompt_section15_within_budget(self):
        path = os.path.join(ROOT, "distribution", "agents", "forge.md")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("## 15. Interaction (forge-interact)", text)
        self.assertIn("forge-interact", text)
        self.assertLess(os.path.getsize(path), 11249)


class TestLifecycleInteract(InteractCase):
    def test_u20_installer_lifecycle(self):
        dest = os.path.join(self.td, "cfg2")
        r = subprocess.run([sys.executable, INSTALL, "install", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        installed = os.path.join(dest, "forge", "bin", "forge-interact")
        self.assertTrue(os.path.isfile(installed))
        r = subprocess.run([sys.executable, installed, "--version"],
                           capture_output=True, text=True, timeout=60, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("forge-interact", r.stdout)
        r = subprocess.run([sys.executable, installed, "doctor", "--json"],
                           capture_output=True, text=True, timeout=120, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout)["tools"]["forge-interact"]["present"])
        r = subprocess.run([sys.executable, INSTALL, "uninstall", "--dest", dest, "--json"],
                           capture_output=True, text=True, timeout=180, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(installed))


if __name__ == "__main__":
    unittest.main()
