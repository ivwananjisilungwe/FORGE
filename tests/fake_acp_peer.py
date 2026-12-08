#!/usr/bin/env python3
"""Deterministic fake ACP peer for forge-bench transport-contract tests.

Speaks the subset of ACP used by forge-runtime AcpAdapter over stdio:
initialize, authenticate, session/new, session/set_config_option,
session/prompt, session/request_permission, session/cancel.
Behavior is driven by .forge-bench-fake.json in the workspace:
{"mode": ..., "solution_dir": ..., "log_path": ..., "cost": <float|null>}
Modes: solution, solution-nousage, permission, error429, errorauth,
crash, hang. This is a test transport only; it is never a live model.
"""
import json
import os
import shutil
import signal
import sys
import time

_TERM = {"flag": False, "permission_logged": False}


def _on_term(signum, frame):
    _TERM["flag"] = True

CONFIG = {}
LOG_PATH = None


def log(event, **kw):
    if not LOG_PATH:
        return
    try:
        os.makedirs(os.path.dirname(os.path.abspath(LOG_PATH)), exist_ok=True)
        rec = {"event": event}
        rec.update(kw)
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
    except OSError:
        pass


def send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def load_config():
    global CONFIG, LOG_PATH
    path = os.path.join(os.getcwd(), ".forge-bench-fake.json")
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as fh:
                CONFIG = json.load(fh)
        except Exception:
            CONFIG = {}
    LOG_PATH = CONFIG.get("log_path")


def apply_solution():
    src_root = CONFIG.get("solution_dir") or ""
    if not src_root or not os.path.isdir(src_root):
        return 0
    n = 0
    for dirpath, _dirs, files in os.walk(src_root):
        for f in files:
            src = os.path.join(dirpath, f)
            rel = os.path.relpath(src, src_root)
            dst = os.path.join(os.getcwd(), rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            n += 1
    return n


def notify_update(sid, update):
    send({"jsonrpc": "2.0", "method": "session/update",
          "params": {"sessionId": sid, "update": update}})


def handle_prompt(msg):
    mode = CONFIG.get("mode", "solution")
    sid = ((msg.get("params") or {}).get("sessionId") or "fake-session-1")
    mid = msg.get("id")
    log("prompt", mode=mode)
    if mode == "crash":
        log("crashing")
        sys.stdout.flush()
        os._exit(3)
    if mode == "hang":
        log("hanging")
        time.sleep(120)
        return
    if mode == "error429":
        send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32000,
              "message": "429 free-limit reached",
              "data": {"status": 429, "errorName": "free-limit", "retryAfterMs": 60000}}})
        return
    if mode == "errorauth":
        send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32000,
              "message": "401 authentication failed", "data": {"status": 401}}})
        return
    if mode == "authfail":
        # authenticate itself fails; runtime must fail closed with typed auth
        return
    if mode == "invalidjson":
        sys.stdout.write("not-json{{{\n")
        sys.stdout.flush()
        return
    if mode == "fragmented":
        # deliver the prompt result in partial writes (raw-fd reader must
        # reassemble; regression for the 2c0215c fast-peer stranding bug)
        n = apply_solution()
        log("solution_applied_fragmented", files=n)
        notify_update(sid, {"sessionUpdate": "agent_message_chunk",
                            "content": {"type": "text", "text": "fragmented worker"}})
        raw = json.dumps({"jsonrpc": "2.0", "id": mid, "result": {"stopReason": "end_turn",
                                                                   "usage": {"inputTokens": 7, "outputTokens": 3}}})
        third = len(raw) // 3 + 1
        for part in (raw[:third], raw[third:2 * third], raw[2 * third:]):
            sys.stdout.write(part)
            sys.stdout.flush()
        sys.stdout.write("\n")
        sys.stdout.flush()
        return
    if mode == "permission":
        send({"jsonrpc": "2.0", "id": 900, "method": "session/request_permission",
              "params": {"sessionId": sid,
                         "toolCall": {"name": "bash", "title": "run command",
                                      "rawInput": {"command": "echo hi"}},
                         "options": [{"optionId": "allow-once-1", "kind": "allow_once", "name": "Allow once"},
                                     {"optionId": "reject-once-1", "kind": "reject_once", "name": "Reject once"}]}})
        log("permission_requested")
        # runtime replies on stdin; the main loop cannot also read here,
        # so read one line synchronously and log the outcome.
        line = sys.stdin.readline()
        if line:
            try:
                resp = json.loads(line)
                log("permission_response", result=resp.get("result"))
            except ValueError:
                log("permission_response_unparsable")
            _TERM["permission_logged"] = True
        send({"jsonrpc": "2.0", "id": mid, "result": {"stopReason": "end_turn"}})
        return
    if mode == "stderr_flood":
        # ~300 KiB of stderr: without a draining reader the child blocks on a
        # full pipe and the prompt times out; with the bounded drain it flows.
        for _ in range(300):
            sys.stderr.write("x" * 1024 + "\n")
        sys.stderr.flush()
        log("stderr_flood_written")
        # fall through to the solution path below
    # solution modes
    n = apply_solution()
    log("solution_applied", files=n)
    notify_update(sid, {"sessionUpdate": "agent_message_chunk",
                        "content": {"type": "text", "text": "fake worker applied solution"}})
    result = {"stopReason": "end_turn"}
    if mode != "solution-nousage":
        cost = CONFIG.get("cost", 0.0)
        if isinstance(cost, (int, float)):
            notify_update(sid, {"sessionUpdate": "usage_update", "cost": {"amount": float(cost)}})
        result["usage"] = {"inputTokens": 111, "outputTokens": 22}
    send({"jsonrpc": "2.0", "id": mid, "result": result})


def main():
    signal.signal(signal.SIGTERM, _on_term)
    signal.signal(signal.SIGINT, _on_term)
    load_config()
    log("started", argv=list(sys.argv))
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        method = msg.get("method")
        if method is None:
            log("response", id=msg.get("id"))
            continue
        log("request", method=method, id=msg.get("id"))
        if method == "session/cancel":
            log("cancelled")
            return 0
        if "id" not in msg:
            continue
        mid = msg["id"]
        if method == "initialize":
            send({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": 1, "agentCapabilities": {}}})
        elif method == "authenticate":
            if CONFIG.get("mode") == "authfail":
                send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32000,
                      "message": "401 authentication failed", "data": {"status": 401}}})
            else:
                send({"jsonrpc": "2.0", "id": mid, "result": {}})
        elif method == "session/new":
            send({"jsonrpc": "2.0", "id": mid, "result": {"sessionId": "fake-session-1"}})
        elif method == "session/set_config_option":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        elif method == "session/prompt":
            handle_prompt(msg)
        else:
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        if _TERM["flag"] and _TERM["permission_logged"]:
            log("terminated_after_permission_response")
            return 0
    log("eof")
    return 0


if __name__ == "__main__":
    sys.exit(main())
