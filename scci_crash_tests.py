#!/usr/bin/env python3
"""SCCI-core crash tests (numpy only, Termux-compatible).
Usage: python scci_crash_tests.py            # runs on the built-in toy reference score
       python scci_crash_tests.py mymod:MyCls # runs on your class (setup/postprocess contract)
Contract: obj.setup(train_feats, val_feats) ; obj.postprocess(feats) -> (pred, conf), conf higher = more ID.
"""
import sys, time, hashlib, importlib, traceback
import numpy as np

class ToyScore:
    """Reference kNN-distance score. conf = -S, S grows with anomaly."""
    def __init__(self, k=10, seed=0):
        self.k, self.seed, self.ref = k, seed, None
    def setup(self, train, val=None):
        t = np.asarray(train, dtype=np.float64)
        self.mu = np.median(t, 0)
        self.sd = np.median(np.abs(t - self.mu), 0) + 1e-12
        self.ref = (t - self.mu) / self.sd
    def postprocess(self, x):
        x = (np.asarray(x, dtype=np.float64) - self.mu) / self.sd
        d = ((x[:, None, :] - self.ref[None, :, :]) ** 2).sum(-1)
        k = min(self.k, d.shape[1])
        s = np.sort(d, 1)[:, k - 1]
        return np.zeros(len(x), dtype=int), -s

RESULTS = []
def check(layer, name):
    def deco(f):
        def run(factory):
            t0 = time.time()
            try:
                f(factory); ok, msg = True, ""
            except Exception as e:
                ok, msg = False, "%s: %s" % (type(e).__name__, str(e)[:120])
            RESULTS.append((layer, name, ok, msg, time.time() - t0))
        run.layer = layer
        TESTS.append(run)
        return run
    return deco
TESTS = []

def data(n=200, d=16, seed=0, shift=0.0):
    r = np.random.default_rng(seed)
    return r.normal(shift, 1.0, (n, d))

def fit(factory, seed=0):
    m = factory(); m.setup(data(300, 16, seed), data(100, 16, seed + 1)); return m

# ---------- Layer 1: generic ----------
@check("generique", "contrat de sortie (forme, finitude)")
def _(f):
    p, c = fit(f).postprocess(data(50, 16, 5))
    assert len(p) == len(c) == 50 and np.all(np.isfinite(c))

@check("generique", "batch de taille 1")
def _(f):
    p, c = fit(f).postprocess(data(1, 16, 6)); assert len(c) == 1 and np.isfinite(c[0])

@check("generique", "batch vide ne plante pas ou leve une erreur explicite")
def _(f):
    try:
        p, c = fit(f).postprocess(np.zeros((0, 16))); assert len(c) == 0
    except (ValueError, IndexError):
        pass

@check("generique", "features constantes (variance nulle)")
def _(f):
    m = f(); m.setup(np.ones((100, 16)), np.ones((20, 16)))
    _, c = m.postprocess(np.ones((5, 16))); assert np.all(np.isfinite(c))

@check("generique", "valeurs extremes (1e30)")
def _(f):
    _, c = fit(f).postprocess(np.full((4, 16), 1e30)); assert not np.any(np.isnan(c))

@check("generique", "entrees float32 et float64 coherentes")
def _(f):
    m = fit(f); x = data(20, 16, 7)
    a = m.postprocess(x)[1]; b = m.postprocess(x.astype(np.float32))[1]
    assert np.allclose(a, b, rtol=1e-3, atol=1e-3)

# ---------- Layer 2: originel (invariants SCCI-core) ----------
@check("originel", "determinisme (meme graine -> memes scores)")
def _(f):
    x = data(30, 16, 8)
    a = fit(f, 0).postprocess(x)[1]; b = fit(f, 0).postprocess(x)[1]
    assert np.array_equal(a, b)

@check("originel", "setup idempotent (deux appels = meme resultat)")
def _(f):
    m = fit(f); x = data(10, 16, 9); a = m.postprocess(x)[1]
    m.setup(data(300, 16, 0), data(100, 16, 1)); b = m.postprocess(x)[1]
    assert np.allclose(a, b)

@check("originel", "aucune mutation des donnees d'entree")
def _(f):
    m = fit(f); x = data(10, 16, 10); h = hashlib.sha256(x.tobytes()).hexdigest()
    m.postprocess(x); assert h == hashlib.sha256(x.tobytes()).hexdigest()

@check("originel", "stabilite sur graines 0-8 et 42")
def _(f):
    x = data(20, 16, 11)
    for s in list(range(9)) + [42]:
        c = fit(f, s).postprocess(x)[1]; assert np.all(np.isfinite(c))

# ---------- Layer 3: specifique (S_disc) ----------
@check("specifique", "sens: conf plus grand pour ID que pour OOD decale")
def _(f):
    m = fit(f); cid = m.postprocess(data(200, 16, 12))[1]; cood = m.postprocess(data(200, 16, 13, shift=4.0))[1]
    assert cid.mean() > cood.mean()

@check("specifique", "AUROC > 0.9 sur decalage net (OOD = positif)")
def _(f):
    m = fit(f); cid = m.postprocess(data(200, 16, 14))[1]; cood = m.postprocess(data(200, 16, 15, shift=4.0))[1]
    s_id, s_ood = -cid, -cood
    auc = (s_ood[:, None] > s_id[None, :]).mean() + 0.5 * (s_ood[:, None] == s_id[None, :]).mean()
    assert auc > 0.9, "auroc=%.3f" % auc

@check("specifique", "monotonie: plus le decalage est grand, plus conf baisse")
def _(f):
    m = fit(f); v = [m.postprocess(data(100, 16, 16, shift=s))[1].mean() for s in (0, 1, 2, 4)]
    assert all(v[i] > v[i + 1] for i in range(3)), v

def main():
    if len(sys.argv) > 1:
        mod, cls = sys.argv[1].split(":"); C = getattr(importlib.import_module(mod), cls); factory = lambda: C()
    else:
        factory = lambda: ToyScore()
    for t in TESTS: t(factory)
    bad = 0
    for layer in ("generique", "originel", "specifique"):
        print("== %s ==" % layer)
        for l, n, ok, msg, dt in RESULTS:
            if l == layer:
                print("%s %s (%.2fs) %s" % ("PASS" if ok else "FAIL", n, dt, msg)); bad += (not ok)
    print("TOTAL %d tests, %d echec(s)" % (len(RESULTS), bad))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
