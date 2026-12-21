#!/usr/bin/env python3
"""EHK-SCCI V1.3 (script v3 : correction de temps fini sur V t^2 ; code de sortie 4 si all_pass est faux) - verifications numeriques (numpy seul). Termux ARM64: pkg install python python-numpy
Usage: python ehkscci_checks_v3.py   -> ehkscci_checks_v3_results.json, ehkscci_checks_v3_env.json, ehkscci_checks_v3.sha256"""
import json, hashlib, os, platform, sys, time
import numpy as np

R = {}
def rd(x, k=6): return float(np.round(x, k))

# ---- (1) derivee de lambda2(L_sym) par rapport aux positions (graphe doux) + (2) gradient de V_B
def build(seed=3, n=24, p=3):
    rng = np.random.default_rng(seed)
    return rng, n, p, rng.standard_normal((n, p))
rng, n, p, psi0 = build()
tau, eta, lam, lamR, thr, beta, sc = 1.5, 1.0, 1.0, 1.0, 0.9, 4.0, 0.3
def weights(psi):
    D2 = ((psi[:, None] - psi[None]) ** 2).sum(-1); W = np.exp(-D2 / tau**2); np.fill_diagonal(W, 0); return W
W0 = weights(psi0); L0 = np.diag(W0.sum(1)) - W0
def l2g(psi):
    W = weights(psi); d = W.sum(1); N = W / np.sqrt(np.outer(d, d)); mu, U = np.linalg.eigh(N)
    m2 = mu[-2]; u = U[:, -2]; q = u**2 / d
    G = -(2*np.outer(u, u)/np.sqrt(np.outer(d, d)) - m2*(q[:, None] + q[None, :]))
    dW = -(2/tau**2) * (psi[:, None] - psi[None]) * W[..., None]
    return 1 - m2, (G[..., None] * dW).sum(1)
def Ig(psi):
    l2, g = l2g(psi); a = max(thr - l2, 0); return lamR*a**2, -2*lamR*a*g
sg = lambda x: 1/(1+np.exp(-x))
Th = lambda I: sg(beta*(I-sc)); dTh = lambda I: beta*sg(beta*(I-sc))*(1-sg(beta*(I-sc)))
th0 = float(sg(-beta*sc))
def VB(e):
    I, _ = Ig(psi0+e)
    return eta/2*0.5*np.sum(W0*((e[:, None]-e[None])**2).sum(-1)) + lam/4*Th(I)*np.sum((e**2).sum(1)**2)
def gradVB(e):
    I, gI = Ig(psi0+e); n2 = (e**2).sum(1)
    return eta*L0@e + lam*Th(I)*n2[:, None]*e + lam/4*dTh(I)*np.sum(n2**2)*gI, gI
e = 0.3*rng.standard_normal((n, p)); h = 1e-6
psi = psi0 + e; _, g = l2g(psi); gn = np.zeros_like(g)
for i in range(n):
    for k in range(p):
        a = psi.copy(); a[i, k] += h; b = psi.copy(); b[i, k] -= h
        gn[i, k] = (l2g(a)[0]-l2g(b)[0])/(2*h)
R['lambda2_grad_maxerr'] = float(f"{np.abs(g-gn).max():.2e}")
ga, _ = gradVB(e); gv = np.zeros_like(e)
for i in range(n):
    for k in range(p):
        a = e.copy(); a[i, k] += h; b = e.copy(); b[i, k] -= h
        gv[i, k] = (VB(a)-VB(b))/(2*h)
R['gradVB_rel_err'] = float(f"{np.abs(ga-gv).max()/np.abs(gv).max():.2e}")
R['gradVB_check_pass'] = bool(R['gradVB_rel_err'] < 1e-6 and R['lambda2_grad_maxerr'] < 1e-6)

# ---- (3) fraction de violations de B2 (forte) et C2 sur tirages aleatoires
v_strong = v_c2 = tot = 0
for s in (0.05, 0.3, 1.0, 2.0, 4.0):
    for _ in range(300):
        ee = s*rng.standard_normal((n, p)); I, gI = Ig(psi0+ee); ip = float(np.sum(gI*ee))
        tot += 1; v_strong += ip < 0; v_c2 += dTh(I)*ip < -2*th0
R['B2_strong_violations'] = [int(v_strong), tot]; R['C2_violations'] = [int(v_c2), tot]

# ---- (4) flot option B (24 noeuds): monotonie et borne
e = 0.8*rng.standard_normal((n, p)); dt = 0.01; V0 = VB(e); C = float(np.sqrt(lam*th0/n))
prev = V0; mono = True; ok = True
for s in range(10000):
    gg, _ = gradVB(e)
    if s % 100 == 0:
        v = VB(e); mono &= v <= prev+1e-10; prev = v; ok &= v <= (V0**-0.5 + C*s*dt)**-2*(1+1e-9)
    e = e - dt*gg
R['flowB_monotone'] = bool(mono); R['flowB_below_bound'] = bool(ok); R['flowB_C'] = rd(C, 6)

# ---- (5) 1D Neumann: borne du Thm 1 et equivalent asymptotique
N = 120; dx = 1/N; x = (np.arange(N)+0.5)*dx; Thx = 0.2 + 0.8*x; thbar = Thx.mean(); th0x = Thx.min(); M = 1.0
Lap = np.zeros((N, N))
for i in range(N):
    Lap[i, i] = -2
    if i > 0: Lap[i, i-1] = 1
    if i < N-1: Lap[i, i+1] = 1
Lap[0, 0] = -1; Lap[-1, -1] = -1; Lap /= dx**2
dt = 0.01; Minv = np.linalg.inv(np.eye(N) - dt*eta*Lap)
r2 = np.random.default_rng(2); e = 2*r2.standard_normal(N) + 1.0
def V1(e):
    de = np.diff(e)/dx; return eta/2*dx*np.sum(de**2) + lam/4*dx*np.sum(Thx*e**4)
V0 = V1(e); ts = []; Vs = []
for s in range(int(300/dt)):
    if s % 100 == 0: ts.append(s*dt); Vs.append(V1(e))
    e = Minv @ (e - dt*lam*Thx*e**3)
ts = np.array(ts); Vs = np.array(Vs); Cb = np.sqrt(lam*th0x/M); b = (V0**-0.5 + Cb*ts)**-2
R['neumann1d_below_bound'] = bool(np.all(Vs <= b*(1+1e-6)))
R['neumann1d_Vt2_late'] = rd((Vs*ts**2)[ts > 250].mean(), 5)
R['neumann1d_pred_M_over_16_lam_Thbar'] = rd(M/(16*lam*thbar), 5)

# ---- (6) k-NN: composantes, decroissance algebrique
def knn_union(X, k):
    D = ((X[:, None]-X[None])**2).sum(-1); np.fill_diagonal(D, np.inf)
    idx = np.argsort(D, 1)[:, :k]; nn = len(X); B = np.zeros((nn, nn))
    for i in range(nn): B[i, idx[i]] = 1
    return np.maximum(B, B.T)
r3 = np.random.default_rng(5); X = r3.standard_normal((256, 8)); A = knn_union(X, 10); d = A.sum(1); Lg = np.diag(d)-A
ev = np.sort(np.linalg.eigvalsh(Lg)); R['knn_n'] = 256; R['knn_lambda2_comb'] = rd(ev[1], 4); R['knn_connected'] = bool(ev[1] > 1e-9)
ThC = 0.3; e = 3*r3.standard_normal(256) + 1.5; dt = 0.01
Vg = lambda e: eta/2*e@Lg@e + lam/4*ThC*np.sum(e**4)
ts2 = []; Vs2 = []; prev = Vg(e); mono = True
for s in range(int(300/dt)):
    if s % 200 == 0 and s > 0: ts2.append(s*dt); Vs2.append(Vg(e))
    e = e - dt*(eta*Lg@e + lam*ThC*e**3)
    if s % 50 == 0: v = Vg(e); mono &= v <= prev+1e-9; prev = v
ts2 = np.array(ts2); Vs2 = np.array(Vs2); sel = ts2 > 100
R['knn_monotone'] = bool(mono); R['knn_loglog_slope'] = rd(np.polyfit(np.log(ts2[sel]), np.log(Vs2[sel]), 1)[0], 2)
R['knn_Vt2_pred_n_over_16_lam_Th'] = rd(256/(16*lam*ThC), 3); R['knn_Vt2_measured'] = rd((Vs2*ts2**2)[-1], 3)
# correction de temps fini (v3) : V t^2 = pred*(1 + c/(2 lam Th t))^-2 ; le rapport V t^2/pred tend vers 1 en 1/t
pred2 = 256/(16*lam*ThC); ratio2 = Vs2*ts2**2/pred2
yfit = (pred2/(Vs2[sel]*ts2[sel]**2))**0.5 - 1; cfit = np.polyfit(1/(2*lam*ThC*ts2[sel]), yfit, 1)
R['knn_Vt2_ratio_last'] = rd(ratio2[-1], 5)
R['knn_Vt2_ratio_monotone'] = bool(np.all(np.diff(ratio2[sel]) > 0))
R['knn_Vt2_fit_offset_c'] = rd(cfit[0], 3); R['knn_Vt2_fit_intercept'] = float(f"{cfit[1]:.2e}")
R['knn_Vt2_asymptote_ok'] = bool(R['knn_Vt2_ratio_monotone'] and abs(cfit[1]) < 1e-3 and ratio2[-1] > 0.98)

# ---- (7) signe du tenseur de bord (boule plate, differences finies)
cs = []
for nn_ in (3, 4, 5, 6):
    r0 = 1.7; kap = 1.0; S = lambda r: (1/kap)*(nn_-1)*r**(nn_-2); hh = 1e-6
    dS = (S(r0+hh)-S(r0-hh))/(2*hh); trT = (1/kap)*((nn_-1)/r0 - (nn_-1)*(nn_-1)/r0)
    pred = 0.5*r0**(nn_-1)*(-(2/r0))*trT  # c=1 ; Omega=1 des deux cotes
    cs.append(dS/pred)
R['boule_plate_c'] = [rd(c, 6) for c in cs]; R['boule_plate_pass'] = bool(np.allclose(cs, 1, atol=1e-6))


# ---- (8) rayon spectral rho(B) de la matrice de non-retour contre dbar-1 (Ihara-Bass + iteration de puissance)
def rho_B_ihara(A):
    nn = len(A); d = A.sum(1)
    Mx = np.block([[A, np.eye(nn) - np.diag(d)], [np.eye(nn), np.zeros((nn, nn))]])
    return float(np.max(np.abs(np.linalg.eigvals(Mx))))
def rho_B_power(A, iters=600):
    src, dst = np.nonzero(A); nn = len(A); key = src*nn + dst; order = np.argsort(key); src = src[order]; dst = dst[order]; key = key[order]
    rev = np.searchsorted(key, dst*nn + src); x = np.ones(len(src)); lamb = 0.0
    for _ in range(iters):
        sv = np.bincount(src, weights=x, minlength=nn); y = sv[dst] - x[rev] + x
        lamb = np.linalg.norm(y)/np.linalg.norm(x); x = y/np.linalg.norm(y)
    return float(lamb - 1.0)
rows = []
for m in (2, 8, 32):
    rg = np.random.default_rng(100 + m); Ab = knn_union(rg.standard_normal((256, m)), 10); db = Ab.sum(1)
    dbar = db.mean(); cv = db.std()/dbar; deff = (db**2).sum()/db.sum()
    rI = rho_B_ihara(Ab); rP = rho_B_power(Ab)
    rows.append(dict(m=m, k=10, n=256, dbar=rd(dbar, 4), CV_d=rd(cv, 4), rho_B=rd(rI, 4), rho_B_power=rd(rP, 4),
                     dbar_minus1=rd(dbar-1, 4), gap_dbar=rd((rI-(dbar-1))/rI, 4), deff_minus1=rd(deff-1, 4), gap_deff=rd((rI-(deff-1))/rI, 4)))
R['rhoB_table'] = rows
R['rhoB_methods_agree'] = bool(all(abs(r['rho_B']-r['rho_B_power']) < 1e-2 for r in rows))

R['all_pass'] = bool(R['gradVB_check_pass'] and R['flowB_monotone'] and R['flowB_below_bound'] and R['neumann1d_below_bound']
                     and R['knn_monotone'] and R['knn_connected'] and R['knn_Vt2_asymptote_ok'] and R['boule_plate_pass'] and R['rhoB_methods_agree'])
res = json.dumps(R, sort_keys=True, indent=1, ensure_ascii=True)
open('ehkscci_checks_v3_results.json', 'w').write(res)
env = dict(python=sys.version.split()[0], numpy=np.__version__, machine=platform.machine(), system=platform.platform())
open('ehkscci_checks_v3_env.json', 'w').write(json.dumps(env, sort_keys=True, indent=1))
sha = lambda path: hashlib.sha256(open(path, 'rb').read()).hexdigest()
lines = [f"{sha(p)}  {p}" for p in (os.path.basename(__file__), 'ehkscci_checks_v3_results.json', 'ehkscci_checks_v3_env.json')]
open('ehkscci_checks_v3.sha256', 'w').write("\n".join(lines)+"\n")
print(res); print("\n".join(lines))
sys.exit(0 if R['all_pass'] else 4)
