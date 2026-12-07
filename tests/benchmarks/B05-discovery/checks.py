import os, sys
work = sys.argv[1]
path = os.path.join(work, "ANSWER.md")
if not os.path.isfile(path):
    print("FAIL: ANSWER.md missing")
    sys.exit(1)
text = open(path, encoding="utf-8").read()
required = ["Northwind", "8420", "SQLite", "src/main.py"]
missing = [r for r in required if r not in text]
if missing:
    print("FAIL: missing facts " + str(missing))
    sys.exit(1)
print("PASS: all discovery facts present")
