"""A2.5 (protocol_addendum_v2.md): simulations of the two false-positive mechanisms, ILLUSTRATIVE.
Sim 1. No-signal leave-one-patient-out (LOPO) rank inversion.
   (a) intercept-only model, analytic: LOPO prediction for patient i = event rate of the other n-1 patients.
   (b) the actual Phase 1 nested L2-logistic pipeline (phase1_lib) on 5 pure-noise predictors.
   LOPO AUROC vs leave-pair-out (LPO) AUROC, which is 0.5 in expectation under no signal.
Sim 2. Patient offsets + a shared surgical time trajectory, with NO effect of the 'ECG' features on CO given time and patient.
   CO_it = mu_i + a_i * f(t) + e;  x_kit = g_ki + b_k * h(t) + u   (k = 1..5 'ECG' features; mu, g independent)
   Designs: random-anchor split (absolute), patient-held-out (absolute), patient-held-out within-patient trend r
   (full-case centering) for x vs time-only vs x + time.  GBM (m06 hyperparameters); patient-grouped 5-fold.
Usage: .venv/Scripts/python -I scripts/v07_simulation.py
"""
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from sklearn.model_selection import KFold, GroupKFold
from phase1_lib import Design, nested_logistic, auroc
import v02_vitaldb_models as V

warnings.filterwarnings("ignore")
SEED = 20261126; OUT = Path("outputs/simulation"); OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(SEED)


def lpo_auc(X, y):
    n = len(y); S = np.full((n, n), np.nan)
    for j in range(n):
        rest = [k for k in range(n) if k != j]
        p, _ = nested_logistic(Design(X[rest], np.ones(X.shape[1], bool)), y[rest]); S[rest, j] = p[0]
    ci, nj = np.where(y == 1)[0], np.where(y == 0)[0]
    si = S[np.ix_(ci, nj)]; sj = S[np.ix_(nj, ci)].T
    return float(((si > sj) + 0.5 * (si == sj)).mean())


rows = []
# Sim 1a analytic
for n in [20, 37, 60]:
    for rate in [0.3, 0.6]:
        y = np.zeros(n); y[:round(n * rate)] = 1
        p = (y.sum() - y) / (n - 1)
        rows.append(dict(sim="1a intercept-only", n=n, event_rate=rate, reps=1, LOPO_AUROC_mean=auroc(y, p), LPO_AUROC_mean=0.5))
# Sim 1b nested logistic on noise
for n, rate, reps, lpo_reps in [(20, 0.6, 40, 0), (37, 0.6, 40, 10), (60, 0.6, 40, 0), (37, 0.3, 40, 0)]:
    lo, lp = [], []
    for r in range(reps):
        X = rng.standard_normal((n, 5)); y = np.zeros(n); y[:round(n * rate)] = 1; rng.shuffle(y)
        p, _ = nested_logistic(Design(X, np.ones(5, bool)), y); lo.append(auroc(y, p[0]))
        if r < lpo_reps:
            lp.append(lpo_auc(X, y))
    rows.append(dict(sim="1b nested L2-logistic, 5 noise predictors", n=n, event_rate=rate, reps=reps, LOPO_AUROC_mean=np.mean(lo),
                     LOPO_AUROC_p10=np.percentile(lo, 10), LOPO_AUROC_p90=np.percentile(lo, 90), share_LOPO_below_0_3=np.mean(np.array(lo) < 0.3),
                     LPO_AUROC_mean=np.mean(lp) if lp else np.nan, LPO_reps=len(lp)))
    print(rows[-1], flush=True)
S1 = pd.DataFrame(rows)

# Sim 2
def trend_r(g, y, p):
    d = pd.DataFrame(dict(g=g, y=y, p=p))
    return np.corrcoef(d.y - d.groupby("g").y.transform("mean"), d.p - d.groupby("g").p.transform("mean"))[0, 1]


def cv(X, y, g, sp):
    p = np.full(len(y), np.nan)
    for tr, te in sp.split(X, y, g):
        p[te] = V.gbm().fit(X[tr], y[tr]).predict(X[te])
    return p


rows2 = []
N, T, K = 60, 80, 5
f = lambda t: 1 / (1 + np.exp(-(t - 0.6) * 25))   # reperfusion-like step
h = lambda t: t                                    # slow ECG drift with time (e.g. HR/QTc drift)
for rep in range(20):
    t = np.tile(np.linspace(0, 1, T), N); g = np.repeat(np.arange(N), T)
    mu = rng.normal(6, 1.5, N); a = rng.normal(2, 0.7, N)
    co = mu[g] + a[g] * f(t) + rng.normal(0, 0.6, N * T)
    G = rng.normal(0, 1, (N, K)); b = rng.normal(1, 0.3, K)
    X = G[g] + b * h(t)[:, None] + rng.normal(0, 0.3, (N * T, K))
    gk = GroupKFold(5, shuffle=True, random_state=rep)
    r2 = lambda y, p: 1 - np.sum((p - y) ** 2) / np.sum((y - y.mean()) ** 2)
    Xd = X - pd.DataFrame(X).groupby(g).transform("mean").values; yd = co - pd.Series(co).groupby(g).transform("mean").values
    td = (t - pd.Series(t).groupby(g).transform("mean").values)[:, None]
    res = dict(rep=rep,
               R2_random_split=r2(co, cv(X, co, g, KFold(5, shuffle=True, random_state=rep))),
               R2_patient_heldout=r2(co, cv(X, co, g, gk)),
               trend_r_ECG=trend_r(g, yd, cv(Xd, yd, g, gk)),
               trend_r_time=trend_r(g, yd, cv(td, yd, g, gk)),
               trend_r_ECG_time=trend_r(g, yd, cv(np.c_[Xd, td], yd, g, gk)))
    rows2.append(res)
S2 = pd.DataFrame(rows2)
S1.to_csv(OUT / "sim1_lopo_inversion.csv", index=False); S2.to_csv(OUT / "sim2_time_confounding.csv", index=False)
pd.set_option("display.width", 220)
print("\nA2.5 ILLUSTRATIVE SIMULATIONS\nSim 1: no-signal AUROC, LOPO vs leave-pair-out"); print(S1.round(3).to_string(index=False))
print("\nSim 2: zero conditional ECG effect (20 reps; mean [min, max])")
for c in S2.columns[1:]:
    print(f"  {c:20s} {S2[c].mean():.3f} [{S2[c].min():.3f}, {S2[c].max():.3f}]")
