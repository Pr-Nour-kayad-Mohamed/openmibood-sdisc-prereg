#!/usr/bin/env python3
"""Puissance par simulation (v2) du test de Delta-AUROC apparie, bootstrap par grappes (modele binormal a effets de grappe). Ajoute la puissance conjointe de Holm (m=2) pour deux benchmarks independants. numpy + scipy."""
import json, hashlib, time, numpy as np
from scipy.stats import norm
def auc_fast(a, b):
    n0, n1 = len(a), len(b); v = np.concatenate([a, b]); r = np.empty(len(v)); r[np.argsort(v)] = np.arange(1, len(v)+1)
    return (r[n0:].sum()-n1*(n1+1)/2)/(n0*n1)
def sim_cell(nc_id, nc_ood, m, delta, icc, rho, auc_b=0.85, R=250, B=250, seed=0):
    g = np.random.default_rng(seed); dB = np.sqrt(2)*norm.ppf(auc_b); dA = np.sqrt(2)*norm.ppf(auc_b+delta)
    su, se = np.sqrt(icc), np.sqrt(1-icc); L = np.array([[1, 0], [rho, np.sqrt(1-rho**2)]]); pv = []
    def gen(nc, shift):
        x = (g.standard_normal((nc, 2))@L.T*su)[:, None, :] + (g.standard_normal((nc, m, 2))@L.T)*se
        x[..., 0] += shift[0]; x[..., 1] += shift[1]; return x
    for _ in range(R):
        idx = gen(nc_id, (0, 0)); ood = gen(nc_ood, (dB, dA)); cnt = 0
        for _b in range(B):
            a = g.integers(0, nc_id, nc_id); b = g.integers(0, nc_ood, nc_ood)
            xi = idx[a].reshape(-1, 2); xo = ood[b].reshape(-1, 2)
            cnt += (auc_fast(xi[:, 1], xo[:, 1]) - auc_fast(xi[:, 0], xo[:, 0])) <= 0
        pv.append((1+cnt)/(B+1))
    pv = np.array(pv); P1, P2 = np.meshgrid(pv, pv); lo = np.minimum(P1, P2); hi = np.maximum(P1, P2)
    return {'power_alpha0.025': round(float((pv <= 0.025).mean()), 3), 'power_alpha0.05': round(float((pv <= 0.05).mean()), 3),
            'joint_power_holm_m2': round(float(((lo <= 0.025) & (hi <= 0.05)).mean()), 3), 'R': R, 'B': B}
cells = []
for (ni, no) in ((6, 25), (10, 10), (25, 25), (50, 50), (100, 100)):
    for d in (0, 0.02, 0.04, 0.06): cells.append((ni, no, d, 0.2, 0.6))
cells += [(25, 25, 0.04, 0.5, 0.6), (25, 25, 0.04, 0.2, 0.2), (25, 25, 0.04, 0.2, 0.9)]
out = {}; t0 = time.time()
for i, (ni, no, d, icc, rho) in enumerate(cells):
    out[f'idclusters={ni};oodclusters={no};delta={d};icc={icc};rho={rho}'] = sim_cell(ni, no, 20, d, icc, rho, seed=1000+i)
s = json.dumps(out, sort_keys=True, indent=1); open('power_sim_results.json', 'w').write(s); print(s); print('seconds_total (hors JSON):', round(time.time()-t0, 1))
print(hashlib.sha256(open(__file__, 'rb').read()).hexdigest(), __file__)
