"""Phase 1 model library: nested LOPO with L2-logistic / ridge, exactly per protocol v1.0 (§3-§5, D31.8).

Conventions (D31.8):
  - objective = summed loss + penalty; lambda from GRID multiplies the penalty:
      logistic: sum logloss + (lambda/2)||w||^2   (== sklearn LogisticRegression(C=1/lambda), intercept unpenalised)
      ridge:    sum sq.err + lambda ||w||^2        (== sklearn Ridge(alpha=lambda), intercept unpenalised)
  - preprocessing is fit on the training rows of every (outer, inner) fold: median imputation of predictors
    with missing values (missing indicators are fixed per row and built once), then z-scoring of continuous predictors.
    Binary predictors are not standardised.
  - inner criterion: pooled inner-LOPO log-loss (binary) / MSE (continuous); ties go to the larger lambda.
Everything is vectorised over label vectors so that the permutation test re-runs the whole nested pipeline.
"""
import numpy as np

GRID = 10.0 ** np.arange(-3, 3.01, 0.5)  # 13 values
SEED = 20261121


def _preproc(X, cont, rows):
    """Fit imputation + scaling on `rows`, return transformed copy of all rows."""
    Z = X.copy()
    for c in range(X.shape[1]):
        col = Z[:, c]
        if np.isnan(col).any():
            col[np.isnan(col)] = np.nanmedian(X[rows, c])
        if cont[c]:
            m, s = col[rows].mean(), col[rows].std()
            col[:] = (col - m) / s if s > 0 else 0.0
    return Z


class Design:
    """Pre-computed fold designs for one (cohort, feature set). Labels enter only at fit time."""

    def __init__(self, X, cont):
        X = np.asarray(X, float); self.n, self.p = X.shape
        n = self.n
        self.inner_X, self.inner_tr, self.inner_te = [], [], []  # per outer i: arrays over inner j
        self.outer_X, self.outer_tr = [], []
        for i in range(n):
            Ti = np.array([k for k in range(n) if k != i])
            Zi = _preproc(X, cont, Ti)
            self.outer_X.append(np.c_[np.ones(n), Zi]); self.outer_tr.append(Ti)
            Xs, trs, tes = [], [], []
            for j in Ti:
                Tij = Ti[Ti != j]
                Zij = _preproc(X, cont, Tij)
                Xs.append(np.c_[np.ones(n), Zij]); trs.append(Tij); tes.append(j)
            self.inner_X.append(np.stack(Xs)); self.inner_tr.append(np.stack(trs)); self.inner_te.append(np.array(tes))
        # flatten inner problems: K = n*(n-1)
        self.K_X = np.concatenate(self.inner_X)              # (K, n, p+1)  all rows transformed with that fold's stats
        self.K_tr = np.concatenate(self.inner_tr)            # (K, n-2)
        self.K_te = np.concatenate(self.inner_te)            # (K,)
        self.K_outer = np.repeat(np.arange(n), n - 1)        # (K,)
        self.O_X = np.stack(self.outer_X); self.O_tr = np.stack(self.outer_tr)  # (n, n, p+1), (n, n-1)
        self._ridge_cache = None


# ---------------------------------------------------------------- logistic (batched damped Newton)
def _logit_fit(Xtr, Ytr, lam, iters=100, tol=1e-9, block=4000):
    """Xtr (K, r, q) ; Ytr (K, M, r) ; lam (L,) -> beta (K, M, L, q). Penalty on all but column 0.
    Damped Newton with backtracking, run on the flattened (k, m, l) problems; converged problems leave the active set."""
    K, r, q = Xtr.shape; M = Ytr.shape[1]; L = len(lam)
    kk, mm, ll = [a.ravel() for a in np.meshgrid(np.arange(K), np.arange(M), np.arange(L), indexing="ij")]
    pen = np.ones(q); pen[0] = 0.0
    out = np.zeros((K * M * L, q)); maxit = 0
    for s0 in range(0, len(kk), block):
        idx = np.arange(s0, min(s0 + block, len(kk)))
        X = Xtr[kk[idx]]; y = Ytr[kk[idx], mm[idx]]; P = lam[ll[idx]][:, None] * pen
        yb = y.mean(-1).clip(1e-3, 1 - 1e-3)
        b = np.zeros((len(idx), q)); b[:, 0] = np.log(yb / (1 - yb))
        obj = lambda X_, y_, P_, b_: (np.logaddexp(0, eta := np.einsum("nrq,nq->nr", X_, b_)) - y_ * eta).sum(-1) + 0.5 * (P_ * b_ * b_).sum(-1)
        f = obj(X, y, P, b); act = np.arange(len(idx))
        for it in range(iters):
            Xa, ya, Pa, ba = X[act], y[act], P[act], b[act]
            pr = 1 / (1 + np.exp(-np.einsum("nrq,nq->nr", Xa, ba)))
            g = np.einsum("nrq,nr->nq", Xa, pr - ya) + Pa * ba
            H = np.matmul(Xa.transpose(0, 2, 1) * (pr * (1 - pr))[:, None, :], Xa) + Pa[:, :, None] * np.eye(q) + 1e-10 * np.eye(q)
            st = np.linalg.solve(H, g[..., None])[..., 0]
            t = np.ones(len(act)); fa = f[act]; fn = obj(Xa, ya, Pa, ba - st)
            for _ in range(30):
                bad = fn > fa + 1e-12
                if not bad.any(): break
                t = np.where(bad, t / 2, t)
                fn[bad] = obj(Xa[bad], ya[bad], Pa[bad], ba[bad] - t[bad, None] * st[bad])
            dlt = t[:, None] * st
            b[act] = ba - dlt; f[act] = fn
            act = act[np.abs(dlt).max(1) >= tol]
            if not len(act): break
        maxit = max(maxit, it)
        out[idx] = b
    return out.reshape(K, M, L, q), maxit


def _logit_predict(Xte, beta):
    """Xte (K, q); beta (K, M, L, q) -> prob (K, M, L)"""
    return 1 / (1 + np.exp(-np.einsum("kq,kmlq->kml", Xte, beta)))


def _ll(y, p):
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _choose(crit):
    """crit (..., L) -> index of min; ties to the larger lambda (last index)."""
    L = crit.shape[-1]
    return L - 1 - np.argmin(crit[..., ::-1], axis=-1)


def nested_logistic(D, Y, chunk=None):
    """Y (M, n) binary -> LOPO probabilities (M, n), chosen lambda index (M, n)."""
    Y = np.atleast_2d(np.asarray(Y, float)); M, n = Y.shape
    chunk = chunk or M
    out_p = np.zeros((M, n)); out_l = np.zeros((M, n), int)
    rows = np.arange(D.K_X.shape[0])
    for s in range(0, M, chunk):
        Yc = Y[s:s + chunk]; m = len(Yc)
        Xtr = D.K_X[rows[:, None], D.K_tr]                                 # (K, n-2, q)
        Ytr = Yc[:, D.K_tr].transpose(1, 0, 2)                             # (K, m, n-2)
        beta, _ = _logit_fit(Xtr, Ytr, GRID)
        pin = _logit_predict(D.K_X[rows, D.K_te], beta)                     # (K, m, L)
        loss = _ll(Yc[:, D.K_te].T[:, :, None], pin)                       # (K, m, L)
        crit = loss.reshape(n, n - 1, m, -1).mean(1)                        # (n, m, L)
        li = _choose(crit)                                                  # (n, m)
        oi = np.arange(n)
        XtrO = D.O_X[oi[:, None], D.O_tr]                                   # (n, n-1, q)
        YtrO = Yc[:, D.O_tr].transpose(1, 0, 2)                             # (n, m, n-1)
        betaO, _ = _logit_fit(XtrO, YtrO, GRID)
        pO = _logit_predict(D.O_X[oi, oi], betaO)                           # (n, m, L)
        sel = np.take_along_axis(pO, li[:, :, None], 2)[..., 0]             # (n, m)
        out_p[s:s + m] = sel.T; out_l[s:s + m] = li.T
    return out_p, out_l


# ---------------------------------------------------------------- ridge (closed form, linear in y)
def _ridge_operator(Xtr, Xte, lam):
    """Xtr (K, r, q) incl. intercept col; Xte (K, q) -> A (K, L, r) with pred = ybar + A @ (y - ybar)."""
    Xc = Xtr[:, :, 1:] - Xtr[:, :, 1:].mean(1, keepdims=True)
    xt = Xte[:, 1:] - Xtr[:, :, 1:].mean(1)
    G = np.einsum("kra,krb->kab", Xc, Xc); p = G.shape[-1]
    A = []
    for l in lam:
        w = np.linalg.solve(G + l * np.eye(p), xt[..., None])[..., 0]      # (K, p) = (G+lI)^-1 xt
        A.append(np.einsum("kra,ka->kr", Xc, w))
    return np.stack(A, 1)


def nested_ridge(D, Y):
    Y = np.atleast_2d(np.asarray(Y, float)); M, n = Y.shape
    if D._ridge_cache is None:
        rows = np.arange(D.K_X.shape[0]); oi = np.arange(n)
        D._ridge_cache = (_ridge_operator(D.K_X[rows[:, None], D.K_tr], D.K_X[rows, D.K_te], GRID),
                          _ridge_operator(D.O_X[oi[:, None], D.O_tr], D.O_X[oi, oi], GRID))
    Ain, Aout = D._ridge_cache
    Ytr = Y[:, D.K_tr]                                                       # (M, K, r)
    yb = Ytr.mean(-1, keepdims=True)
    pin = yb + np.einsum("klr,mkr->mkl", Ain, Ytr - yb)                       # (M, K, L)
    err = (Y[:, D.K_te][:, :, None] - pin) ** 2
    crit = err.reshape(M, n, n - 1, -1).mean(2)                              # (M, n, L)
    li = _choose(crit)
    YtrO = Y[:, D.O_tr]; ybO = YtrO.mean(-1, keepdims=True)
    pO = ybO + np.einsum("nlr,mnr->mnl", Aout, YtrO - ybO)                    # (M, n, L)
    return np.take_along_axis(pO, li[..., None], 2)[..., 0], li


# ---------------------------------------------------------------- metrics (vectorised over rows)
def _rank(a):
    from scipy.stats import rankdata
    return rankdata(a, axis=-1)


def auroc(y, p):
    """y (..., n) binary, p (..., n) -> AUROC via Mann-Whitney with average ranks."""
    y = np.asarray(y, float); r = _rank(p)
    n1 = y.sum(-1); n0 = y.shape[-1] - n1
    return ((r * y).sum(-1) - n1 * (n1 + 1) / 2) / (n1 * n0)


def spearman(y, p):
    a, b = _rank(y), _rank(p)
    a = a - a.mean(-1, keepdims=True); b = b - b.mean(-1, keepdims=True)
    return (a * b).sum(-1) / np.sqrt((a * a).sum(-1) * (b * b).sum(-1))


def pearson(y, p):
    a = y - y.mean(-1, keepdims=True); b = p - p.mean(-1, keepdims=True)
    return (a * b).sum(-1) / np.sqrt((a * a).sum(-1) * (b * b).sum(-1))


def boot_idx(n, B=2000, y=None, seed=SEED):
    """Patient-level bootstrap indices; for binary y, single-class resamples are redrawn (D31.8)."""
    rng = np.random.default_rng(seed); out = []
    while len(out) < B:
        ix = rng.integers(0, n, n)
        if y is not None and (y[ix].min() == y[ix].max()):
            continue
        out.append(ix)
    return np.array(out)


def pct_ci(x):
    return np.nanpercentile(x, [2.5, 97.5])


def calib(y, p):
    """Calibration intercept (calibration-in-the-large, slope fixed at 1) and slope, by unpenalised logistic recalibration."""
    lp = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    def newton(X, off):
        b = np.zeros(X.shape[1])
        for _ in range(100):
            pr = 1 / (1 + np.exp(-(X @ b + off)))
            H = X.T @ (X * (pr * (1 - pr))[:, None]) + 1e-12 * np.eye(X.shape[1])
            st = np.linalg.solve(H, X.T @ (y - pr)); b = b + st
            if np.abs(st).max() < 1e-10: break
        return b
    a = newton(np.ones((len(y), 1)), lp)[0]
    s = newton(np.c_[np.ones(len(y)), lp], np.zeros(len(y)))[1]
    return a, s
