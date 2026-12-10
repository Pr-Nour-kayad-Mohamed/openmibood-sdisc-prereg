#!/usr/bin/env python3
"""Crash test boite noire de sdisc_dryrun.py (aucune modification du fichier teste)."""
import sys, os, json, math, hashlib, subprocess, tempfile, shutil, time
TARGET = sys.argv[1] if len(sys.argv) > 1 else "sdisc_dryrun.py"
OUT = "sdisc_dryrun_results.json"
res = []
def rec(name, ok, msg=""):
    res.append(ok); print("%s %s %s" % ("PASS" if ok else "FAIL", name, msg))
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
def finite(o):
    if isinstance(o, float): return math.isfinite(o)
    if isinstance(o, dict): return all(finite(v) for v in o.values())
    if isinstance(o, (list, tuple)): return all(finite(v) for v in o)
    return True
def run(tag):
    d = tempfile.mkdtemp(prefix="sd_" + tag)
    shutil.copy(TARGET, d)
    t0 = time.time()
    p = subprocess.run([sys.executable, os.path.basename(TARGET)], cwd=d, capture_output=True, text=True, timeout=900)
    dt = time.time() - t0
    o = os.path.join(d, OUT)
    data = open(o, "rb").read() if os.path.exists(o) else None
    return p, data, dt

h = sha(TARGET); print("SHA-256", TARGET, h)
if os.path.exists("SHA256SUMS"):
    line = [l for l in open("SHA256SUMS") if os.path.basename(TARGET) in l]
    if line: rec("SHA256 conforme a SHA256SUMS", line[0].split()[0] == h)
    else: print("INFO  fichier absent de SHA256SUMS")
p1, d1, t1 = run("a")
rec("execution 1: code de sortie 0", p1.returncode == 0, p1.stderr[-300:])
rec("execution 1: JSON produit", d1 is not None)
p2, d2, t2 = run("b")
rec("execution 2: code de sortie 0", p2.returncode == 0, p2.stderr[-300:])
rec("determinisme: JSON identique octet par octet", d1 is not None and d1 == d2)
strip = lambda s: "\n".join(l.split()[0] if len(l.split()) == 2 and len(l.split()[0]) == 64 else l for l in s.splitlines() if not l.startswith("seconds_total"))
rec("determinisme: stdout identique (hors seconds_total)", strip(p1.stdout) == strip(p2.stdout))
if d1:
    try:
        j = json.loads(d1); rec("JSON sans NaN ni Inf", finite(j))
    except Exception as e:
        rec("JSON valide", False, str(e))
    print("sha256 JSON", hashlib.sha256(d1).hexdigest())
print("temps: %.1fs / %.1fs" % (t1, t2))
print("TOTAL %d tests, %d echec(s)" % (len(res), res.count(False)))
sys.exit(1 if False in res else 0)
