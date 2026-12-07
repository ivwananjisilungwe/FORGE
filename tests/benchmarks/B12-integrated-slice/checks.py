import subprocess, sys
work = sys.argv[1]
r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=work, capture_output=True, text=True)
print((r.stdout or "")[-2000:])
print((r.stderr or "")[-2000:])
sys.exit(0 if r.returncode == 0 else 1)
