"""run_tests.py [K/N [WORKERS]] : the test list of docs/GET_EVERYTHING.md, or part K of N of it"""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from dev_paths import PY as py, REPO as repo, STUDIO as studio, WORK
logs = os.path.join(WORK, "tests"); os.makedirs(logs, exist_ok=True)
doc = open(os.path.join(repo, "docs", "GET_EVERYTHING.md"), encoding="utf-8").read()
mods = list(dict.fromkeys(re.findall(r"\btests\.(test_\w+)", doc)))
jobs = [(m, [py, "-m", "unittest", "tests." + m]) for m in mods]
jobs.append(("script_vector_bridge", [py, "-I", os.path.join("tests", "test_vector_bridge.py")]))
# run_tests.py [K/N [WORKERS]] : part K of N, shared out by the time each module took last time (tests/times.json)
import json
times_f = os.path.join(logs, "times.json"); times = json.load(open(times_f)) if os.path.exists(times_f) else {}
part, parts = map(int, sys.argv[1].split("/")) if len(sys.argv) > 1 else (1, 1)
bins = [[0, []] for _ in range(parts)]
for job in sorted(jobs, key=lambda j: -times.get(j[0], 5)):
    b = min(bins, key=lambda b: b[0]); b[0] += times.get(job[0], 5); b[1].append(job)
jobs = bins[part - 1][1]
def run(job):
    name, cmd = job; t = time.time(); log = os.path.join(logs, name + ".log")
    with open(log, "wb") as f:
        try: rc = subprocess.run(cmd, cwd=studio, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=540).returncode
        except subprocess.TimeoutExpired: rc = "TIMEOUT"
    text = open(log, encoding="utf-8", errors="replace").read()
    ran = re.findall(r"Ran (\d+) tests?", text); last = (text.strip().splitlines() or [""])[-1]
    return name, rc, int(ran[-1]) if ran else 0, round(time.time() - t, 1), last[:150]
t0 = time.time()
with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as ex: res = list(ex.map(run, jobs))
for r in sorted(res, key=lambda r: (r[1] == 0, -r[3])): print(*r, sep=" | ")
print("modules", len(mods), "tests", sum(r[2] for r in res), "bad", [r[0] for r in res if r[1] != 0], "wall", round(time.time() - t0))
