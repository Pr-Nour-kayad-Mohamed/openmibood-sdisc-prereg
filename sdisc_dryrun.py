#!/usr/bin/env python3
"""Essai a blanc v2.1 de S_disc(x) : standardisation (A-012), signe de S_lambda hyperparametre (A-013). Donnees synthetiques uniquement."""
import json, hashlib, time, numpy as np
from scipy.optimize import linprog
from scipy.sparse.csgraph import shortest_path
from sklearn.metrics import roc_auc_score
D, n_ref, k, alpha = 8, 500, 10, 0.5
rng = np.random.default_rng(11)
cent = rng.standard_normal((3, D)); cent = 5*cent/np.linalg.norm(cent, axis=1, keepdims=True)
unit = lambda X: X/np.linalg.norm(X, axis=1, keepdims=True)
def idsamp(n, sd=1.0):
    c = rng.integers(0, 3, n); return cent[c] + sd*rng.standard_normal((n, D)), c
Xtr, ctr = idsamp(n_ref); Zref = unit(Xtr)
def knn_graph(Z, k):
    d2 = ((Z[:, None]-Z[None])**2).sum(-1); np.fill_diagonal(d2, np.inf); idx = np.argsort(d2, 1)[:, :k]
    A = np.zeros((len(Z), len(Z)), bool)
    for i in range(len(Z)): A[i, idx[i]] = True
    return A | A.T
Aref = knn_graph(Zref, k); nbr = [np.nonzero(Aref[i])[0] for i in range(n_ref)]
data = {'val_id': unit(idsamp(120)[0]), 'val_n': unit(idsamp(120, 1.8)[0])}
data['te_id'] = unit(idsamp(150)[0]); data['te_n'] = unit(idsamp(150, 1.8)[0]); data['te_f'] = unit(rng.standard_normal((150, D)))
def w1(a, b, Dm):
    na, nb = len(a), len(b); Aeq = np.zeros((na+nb, na*nb))
    for i in range(na): Aeq[i, i*nb:(i+1)*nb] = 1
    for j in range(nb): Aeq[na+j, j::nb] = 1
    return linprog(Dm.ravel(), A_eq=Aeq, b_eq=np.concatenate([a, b]), bounds=(0, None), method='highs').fun
def kappa_edge(A, u, v, Dist):
    def meas(w):
        nb_ = np.nonzero(A[w])[0]; return np.concatenate([[w], nb_]), np.concatenate([[alpha], np.full(len(nb_), (1-alpha)/len(nb_))])
    su, mu = meas(u); sv, mv = meas(v); return 1 - w1(mu, mv, Dist[np.ix_(su, sv)])/Dist[u, v]
def Phi(A):
    n_ = len(A); deg = A.sum(1); dbar = A.sum()/n_
    if dbar <= 1: return np.nan
    dm = np.where(deg > 0, deg, 1.0)**-0.5; L = np.eye(n_) - dm[:, None]*A*dm[None]
    l2 = np.sort(np.linalg.eigvalsh(L))[1]; return max(1 - 2*np.sqrt(dbar-1)/dbar - l2, 0)**2
def local(z, exclude=None):
    d = ((Zref-z)**2).sum(1)
    if exclude is not None: d[exclude] = np.inf
    N = np.argsort(d)[:k]; S = set(N.tolist())
    for v in N: S |= set(nbr[v].tolist())
    if exclude is not None: S.discard(exclude)
    S = np.array(sorted(S)); Am = Aref[np.ix_(S, S)].astype(float); pos = {s: i for i, s in enumerate(S)}
    m = len(S); Ap = np.zeros((m+1, m+1)); Ap[:m, :m] = Am
    for v in N: Ap[m, pos[v]] = Ap[pos[v], m] = 1
    return Am, Ap, m
def score(z, exclude=None):
    Am, Ap, m = local(z, exclude); Dist = shortest_path(Ap, unweighted=True, directed=False)
    ks = np.array([kappa_edge(Ap, m, v, Dist) for v in np.nonzero(Ap[m])[0]]); return ks, Phi(Ap), Phi(Am)
t0 = time.time()
kcal = []
for u in rng.choice(n_ref, 50, replace=False): kcal += list(score(Zref[u], exclude=u)[0])
kappa_ref = float(np.median(kcal)); res = {}
for name in data:
    res[name] = np.array([(np.mean((ks-kappa_ref)**2), pp-pm) for ks, pp, pm in (score(z) for z in data[name])])
auc = lambda a, b: roc_auc_score(np.r_[np.zeros(len(a)), np.ones(len(b))], np.r_[a, b])
mu = np.array([Zref[ctr == c].mean(0) for c in range(3)]); Ci = np.linalg.inv(np.cov((Zref-mu[ctr]).T)+1e-6*np.eye(D))
mds = lambda Z: np.min([np.einsum('ij,jk,ik->i', Z-m, Ci, Z-m) for m in mu], axis=0)
knnd = lambda Z: np.sort(np.sqrt(((Z[:, None]-Zref[None])**2).sum(-1)), 1)[:, k-1]
sk = lambda n: res[n][:, 0]; sl = lambda n: res[n][:, 1]
rob = lambda ref, x: (x-np.median(ref))/(np.median(np.abs(ref-np.median(ref)))*1.4826+1e-12)
def sdisc(split, r, sg):
    zk = rob(sk('val_id'), sk(split)); zl = rob(sl('val_id'), sl(split))
    return zk + (zl*sg if r == np.inf else r*sg*zl)
best = None
for r in (0, 0.25, 0.5, 1, 2, 4, np.inf):
    for sg in (1, -1):
        if r == 0 and sg == -1: continue
        a = auc(sdisc('val_id', r, sg), sdisc('val_n', r, sg))
        if best is None or a > best[0]+1e-9: best = (a, r, sg)
_, r_sel, sg_sel = best
kd = lambda n: knnd(data[n]); kref = kd('val_id')
bg = None
for g in (0, 0.25, 0.5, 1, 2):
    f = lambda n: rob(kref, kd(n)) + g*rob(sdisc('val_id', r_sel, sg_sel), sdisc(n, r_sel, sg_sel))
    a = auc(f('val_id'), f('val_n'))
    if bg is None or a > bg[0]+1e-9: bg = (a, g)
g_sel = bg[1]
S = lambda n: sdisc(n, r_sel, sg_sel)
H = lambda n: rob(kref, kd(n)) + g_sel*rob(S('val_id'), S(n))
rb = np.random.default_rng(0); dl = []
for _ in range(500):
    a_ = rb.integers(0, 150, 150); b_ = rb.integers(0, 150, 150)
    dl.append(auc(H('te_id')[a_], H('te_n')[b_]) - auc(kd('te_id')[a_], kd('te_n')[b_]))
out = {'kappa_ref': round(kappa_ref, 4), 'S_lambda_abs_max': round(float(np.abs(np.r_[sl('te_id'), sl('te_n'), sl('te_f')]).max()), 5),
       'selected': {'ratio_w_lambda_over_w_kappa': 'inf' if r_sel == np.inf else r_sel, 'sign_lambda': int(sg_sel), 'gamma': g_sel}}
rows = {'MDS': (lambda n: mds(data[n])), 'KNN_dist': kd, 'S_kappa': sk, 'S_lambda': sl, 'S_disc_selected': S, 'S_comb_KNN': H}
for nm, f in rows.items():
    out[nm] = {'val_nOOD': round(auc(f('val_id'), f('val_n')), 3), 'test_nOOD': round(auc(f('te_id'), f('te_n')), 3), 'test_fOOD': round(auc(f('te_id'), f('te_f')), 3)}
out['delta_AUROC_nOOD_comb_vs_KNN'] = {'mean': round(float(np.mean(dl)), 4), 'CI95': [round(float(x), 4) for x in np.percentile(dl, [2.5, 97.5])]}
s_ = json.dumps(out, sort_keys=True, indent=1); open('sdisc_dryrun_results.json', 'w').write(s_); print(s_)
print('seconds_total (hors JSON):', round(time.time()-t0, 1))
print(hashlib.sha256(open(__file__, 'rb').read()).hexdigest(), __file__)
