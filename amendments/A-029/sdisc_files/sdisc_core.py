"""sdisc_core.py - S_disc en fonctions pures (meme arithmetique que sdisc_dryrun.py v2.1)."""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse.csgraph import shortest_path

def unit(X):
    return X/np.linalg.norm(X, axis=1, keepdims=True)

def sqdist_rows(Za, Zb, block=64):
    out = np.empty((len(Za), len(Zb)))
    for s in range(0, len(Za), block):
        out[s:s+block] = ((Za[s:s+block, None]-Zb[None])**2).sum(-1)
    return out

def knn_graph(Z, k, block=64):
    n = len(Z); A = np.zeros((n, n), bool)
    for s in range(0, n, block):
        d2 = ((Z[s:s+block, None]-Z[None])**2).sum(-1)
        for i in range(d2.shape[0]): d2[i, s+i] = np.inf
        idx = np.argsort(d2, 1)[:, :k]
        for i in range(len(idx)): A[s+i, idx[i]] = True
    return A | A.T

class Reference:
    def __init__(self, Zref, k, alpha=0.5, block=64):
        self.Z, self.k, self.alpha = Zref, k, alpha
        self.A = knn_graph(Zref, k, block)
        self.nbr = [np.nonzero(self.A[i])[0] for i in range(len(Zref))]

def w1(a, b, Dm):
    na, nb = len(a), len(b); Aeq = np.zeros((na+nb, na*nb))
    for i in range(na): Aeq[i, i*nb:(i+1)*nb] = 1
    for j in range(nb): Aeq[na+j, j::nb] = 1
    return linprog(Dm.ravel(), A_eq=Aeq, b_eq=np.concatenate([a, b]), bounds=(0, None), method='highs').fun

def kappa_edge(A, u, v, Dist, alpha):
    def meas(w):
        nb_ = np.nonzero(A[w])[0]
        return np.concatenate([[w], nb_]), np.concatenate([[alpha], np.full(len(nb_), (1-alpha)/len(nb_))])
    su, mu = meas(u); sv, mv = meas(v)
    return 1 - w1(mu, mv, Dist[np.ix_(su, sv)])/Dist[u, v]

def Phi(A):
    n_ = len(A); deg = A.sum(1); dbar = A.sum()/n_
    if dbar <= 1: return np.nan
    dm = np.where(deg > 0, deg, 1.0)**-0.5; L = np.eye(n_) - dm[:, None]*A*dm[None]
    l2 = np.sort(np.linalg.eigvalsh(L))[1]
    return max(1 - 2*np.sqrt(dbar-1)/dbar - l2, 0)**2

def local(z, ref, exclude=None):
    d = ((ref.Z-z)**2).sum(1)
    if exclude is not None: d[exclude] = np.inf
    N = np.argsort(d)[:ref.k]; S = set(N.tolist())
    for v in N: S |= set(ref.nbr[v].tolist())
    if exclude is not None: S.discard(exclude)
    S = np.array(sorted(S)); Am = ref.A[np.ix_(S, S)].astype(float); pos = {s: i for i, s in enumerate(S)}
    m = len(S); Ap = np.zeros((m+1, m+1)); Ap[:m, :m] = Am
    for v in N: Ap[m, pos[v]] = Ap[pos[v], m] = 1
    return Am, Ap, m

def score(z, ref, exclude=None):
    Am, Ap, m = local(z, ref, exclude); Dist = shortest_path(Ap, unweighted=True, directed=False)
    ks = np.array([kappa_edge(Ap, m, v, Dist, ref.alpha) for v in np.nonzero(Ap[m])[0]])
    return ks, Phi(Ap), Phi(Am)

def calibrate_kappa_ref(ref, idx):
    kcal = []
    for u in idx: kcal += list(score(ref.Z[u], ref, exclude=u)[0])
    return float(np.median(kcal))

def raw_scores(Z, ref, kappa_ref):
    return np.array([(np.mean((ks-kappa_ref)**2), pp-pm) for ks, pp, pm in (score(z, ref) for z in Z)])

def rob(ref_scores, x):
    med = np.median(ref_scores)
    return (x-med)/(np.median(np.abs(ref_scores-med))*1.4826+1e-12)

def combine(zk, zl, r, sg):
    return zk + (zl*sg if r == np.inf else r*sg*zl)

def knn_kth_distance(Z, ref, block=64):
    return np.sort(np.sqrt(sqdist_rows(Z, ref.Z, block)), 1)[:, ref.k-1]
