"""A2.3 (protocol_addendum_v2.md; POST HOC relative to protocol.md v1.0): SCG-RHC discrimination repair.
Leave-pair-out AUROC: for every (event, non-event) pair (i, j), both are scored by the full nested pipeline
(phase1_lib.nested_logistic: inner LOPO lambda selection, preprocessing within training) fit WITHOUT i and j.
Implementation: for each patient j, run nested_logistic on the cohort without j; its LOPO prediction for i is then fit
on all-but-{i, j}. Score of i in pair (i, j) = run(-j) prediction for i.
AUROC_LPO = share of pairs with s_i > s_j (ties 1/2). Bootstrap: patients resampled within class (2000).
Also LOPO Brier and log loss from outputs/phase1/predictions.csv with paired bootstrap.
Usage: .venv/Scripts/python -I scripts/s09_phase1_lpo.py
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from phase1_lib import Design, nested_logistic
from phase1_data import load, design_matrix, target

SEED = 20261125; B = 2000; OUT = Path("outputs/phase1")


def lpo_scores(df, tname, model):
    keep, y, binary = target(df, tname); sub = df[keep].reset_index(drop=True); y = y[keep].astype(float)
    n = len(sub); S = np.full((n, n), np.nan)  # S[i, j] = score of i when j is also left out
    for j in range(n):
        rest = [k for k in range(n) if k != j]
        X, cont, _ = design_matrix(sub.iloc[rest].reset_index(drop=True), model)
        p, _ = nested_logistic(Design(X, cont), y[rest])
        S[rest, j] = p[0]
    return sub, y, S


def pair_matrix(y, S):
    ci, nj = np.where(y == 1)[0], np.where(y == 0)[0]
    si = S[np.ix_(ci, nj)]; sj = S[np.ix_(nj, ci)].T  # score of case i (without j), of non-case j (without i)
    return ci, nj, (si > sj) + 0.5 * (si == sj)


if __name__ == "__main__":
    d = load(); rng = np.random.default_rng(SEED)
    cohorts = {"primary": (d[d.in_primary_set].reset_index(drop=True), ["B", "E", "E2"]),
               "leadII": (d[d.in_leadII_set].reset_index(drop=True), ["B", "E2"])}
    rows, cons = [], []
    for coh, (df, models) in cohorts.items():
        for tname in ["CI<2.2", "CI<1.8", "CPO<0.8"]:
            W = {}
            for m in models:
                t0 = time.time(); sub, y, S = lpo_scores(df, tname, m); ci, nj, W[m] = pair_matrix(y, S)
                print(f"{coh} {tname} {m}: n={len(y)} events={int(y.sum())} LPO AUROC={W[m].mean():.3f} ({time.time() - t0:.0f}s)", flush=True)
            bi = rng.integers(0, len(ci), (B, len(ci))); bj = rng.integers(0, len(nj), (B, len(nj)))
            bs = {m: np.array([W[m][a][:, b].mean() for a, b in zip(bi, bj)]) for m in models}
            for m in models:
                rows.append(dict(cohort=coh, target=tname, model=m, n=len(y), events=int(y.sum()), AUROC_LPO=W[m].mean(),
                                 lo=np.percentile(bs[m], 2.5), hi=np.percentile(bs[m], 97.5)))
            for m in [x for x in models if x != "B"]:
                dd = bs[m] - bs["B"]
                cons.append(dict(cohort=coh, target=tname, contrast=f"{m} vs B", metric="AUROC_LPO", delta=W[m].mean() - W["B"].mean(),
                                 lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5)))
    # LOPO Brier / log loss from the frozen Phase 1 predictions
    P = pd.read_csv(OUT / "predictions.csv")
    for an, coh in [("main", "primary"), ("S1_leadII", "leadII")]:
        for tname in ["CI<2.2", "CI<1.8", "CPO<0.8"]:
            q = P[(P.analysis == an) & (P.target == tname)]
            wide = q.pivot(index="patient_id", columns="model", values="pred"); y = q.groupby("patient_id").y.first().reindex(wide.index).values
            pc = np.clip(wide.values, 1e-15, 1 - 1e-15)
            br = (pc - y[:, None]) ** 2; ll = -(y[:, None] * np.log(pc) + (1 - y[:, None]) * np.log(1 - pc))
            idx = rng.integers(0, len(y), (B, len(y)))
            for k, mat in [("Brier", br), ("logloss", ll)]:
                for mi, m in enumerate(wide.columns):
                    rows.append(dict(cohort=coh, target=tname, model=m, n=len(y), **{k: mat[:, mi].mean()}))
                    if m != "B":
                        bcol = list(wide.columns).index("B")
                        dd = mat[idx, bcol].mean(1) - mat[idx, mi].mean(1)
                        cons.append(dict(cohort=coh, target=tname, contrast=f"{m} vs B", metric=f"{k} improvement",
                                         delta=mat[:, bcol].mean() - mat[:, mi].mean(), lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5)))
    R, K = pd.DataFrame(rows), pd.DataFrame(cons)
    R.to_csv(OUT / "a2_lpo_results.csv", index=False); K.to_csv(OUT / "a2_lpo_contrasts.csv", index=False)
    pd.set_option("display.width", 220)
    print("\nA2.3 POST HOC: SCG-RHC leave-pair-out AUROC, Brier, log loss"); print(R.round(3).to_string(index=False)); print(); print(K.round(4).to_string(index=False))
