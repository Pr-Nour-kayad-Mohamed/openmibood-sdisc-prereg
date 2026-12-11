"""sdisc_scorer.py - logique numpy de S_disc (sans torch), au-dessus de sdisc_core.py. Amendement A-027."""
import numpy as np
try:
    from . import sdisc_core as C
except ImportError:
    import sdisc_core as C


def stratified_subsample(labels, n, rng):
    labels = np.asarray(labels)
    classes, inv = np.unique(labels, return_inverse=True)
    counts = np.bincount(inv)
    quota = counts * n / len(labels)
    take = np.floor(quota).astype(int)
    rem = n - int(take.sum())
    order = np.argsort(-(quota - take), kind="stable")
    take[order[:rem]] += 1
    idx = [rng.choice(np.flatnonzero(inv == c), int(take[c]), replace=False) for c in range(len(classes))]
    return np.sort(np.concatenate(idx))


class SDiscScorer:
    def __init__(self, k, n_ref, n_cal, alpha=0.5, seed=0):
        self.k, self.n_ref, self.n_cal, self.alpha, self.seed = int(k), int(n_ref), int(n_cal), alpha, seed
        self.ref = None
        self.reset_counters()

    def reset_counters(self):
        self.nan_phi_count = 0
        self.n_scored = 0

    def nan_ratio(self):
        return self.nan_phi_count / self.n_scored if self.n_scored else 0.0

    def fit(self, train_feats, val_feats, train_labels=None):
        rng = np.random.default_rng(self.seed)
        Z = C.unit(np.asarray(train_feats, float))
        n_ref = min(self.n_ref, len(Z))
        if n_ref > len(Z) or n_ref <= self.k:
            raise ValueError("n_ref must exceed k")
        if n_ref < len(Z):
            if train_labels is None:
                sel = rng.choice(len(Z), n_ref, replace=False)
            else:
                if len(train_labels) != len(Z):
                    raise ValueError("labels/features length mismatch")
                sel = stratified_subsample(train_labels, n_ref, rng)
            Z = Z[sel]
        self.n_ref_eff = len(Z)
        self.n_cal_eff = min(self.n_cal, self.n_ref_eff)
        self.ref = C.Reference(Z, self.k, self.alpha)
        self.kappa_ref = C.calibrate_kappa_ref(self.ref, rng.choice(self.n_ref_eff, self.n_cal_eff, replace=False))
        self.val_raw = self._raw(val_feats)
        if not np.isfinite(self.val_raw[:, 1]).any():
            raise ValueError("S_lambda undefined on all validation samples")
        self.reset_counters()
        return self

    def _raw(self, feats):
        out = C.raw_scores(C.unit(np.asarray(feats, float)), self.ref, self.kappa_ref)
        if not np.isfinite(out[:, 0]).all():
            raise ValueError("Non-finite S_kappa")
        return out

    def raw(self, feats):
        out = self._raw(feats)
        self.nan_phi_count += int((~np.isfinite(out[:, 1])).sum())
        self.n_scored += len(out)
        return out

    @staticmethod
    def _z(ref_col, x):
        f = ref_col[np.isfinite(ref_col)]
        z = np.zeros(len(x), float)
        m = np.isfinite(x)
        z[m] = C.rob(f, x[m])
        return z

    def combine(self, raw, r, sigma):
        zk = self._z(self.val_raw[:, 0], raw[:, 0]); zl = self._z(self.val_raw[:, 1], raw[:, 1])
        return C.combine(zk, zl, r, sigma)

    def anomaly(self, feats, r, sigma):
        return self.combine(self.raw(feats), r, sigma)
