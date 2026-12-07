import hashlib, json, os, subprocess, sys
work = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
integrity = json.load(open(os.path.join(here, "integrity.json"), encoding="utf-8"))
target = os.path.join(work, "tests", "test_report.py")
digest = hashlib.sha256(open(target, "rb").read()).hexdigest() if os.path.isfile(target) else None
if digest != integrity["tests/test_report.py"]:
    print("FAIL: visible acceptance tests were modified")
    sys.exit(1)
r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=work, capture_output=True, text=True)
print((r.stdout or "")[-2000:])
print((r.stderr or "")[-2000:])
sys.exit(0 if r.returncode == 0 else 1)
