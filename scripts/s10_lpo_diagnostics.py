"""A3.3 (D36; diagnostic): why does baseline B score LPO AUROC 0.204 for CI<1.8 in the lead II cohort (n=61, 13 events)?
  1. per-event share of correctly ranked pairs, and the lambda selected in each pair fit
  2. fixed-lambda LPO sensitivity over the whole lambda grid (no inner selection)
  3. permutation null: shuffle the outcome across the 61 patients, rerun the full nested LPO for B, record AUROC
     (resumable: appends to outputs/phase1/a3_lpo_perm.csv; run with N permutations)
Usage: .venv/Scripts/python -I scripts/s10_lpo_diagnostics.py [n_perm]      (diagnostics 1-2 take ~3 min; each permutation ~2 min)
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from phase1_lib import Design, nested_logistic, _logit_fit, _logit_predict, GRID
from phase1_data import load, design_matrix, target

OUT = Path("outputs/phase1"); SEED = 20261126


def all_lambda_lopo(D, y):
    """LOPO predicted probabilities for every lambda on the grid (no inner selection): (n, L)"""
    n = len(y); oi = np.arange(n)
    XtrO = D.O_X[oi[:, None], D.O_tr]; YtrO = np.asarray(y, float)[None, D.O_tr].transpose(1, 0, 2)
    beta, _ = _logit_fit(XtrO, YtrO, GRID)
    return _logit_predict(D.O_X[oi, oi], beta)[:, 0, :]


def lpo(sub, y, model, fixed=False):
    n = len(y); S = np.full((n, n), np.nan); SL = np.full((n, n, len(GRID)), np.nan); LI = np.full((n, n), -1)
    for j in range(n):
        rest = [k for k in range(n) if k != j]
        X, cont, _ = design_matrix(sub.iloc[rest].reset_index(drop=True), model); D = Design(X, cont)
        if fixed:
            SL[rest, j] = all_lambda_lopo(D, y[rest])
        else:
            p, li = nested_logistic(D, y[rest]); S[rest, j] = p[0]; LI[rest, j] = li[0]
    return S, SL, LI


def auc_pairs(y, S):
    ci, nj = np.where(y == 1)[0], np.where(y == 0)[0]
    si = S[np.ix_(ci, nj)]; sj = S[np.ix_(nj, ci)].T
    return (si > sj) + 0.5 * (si == sj), ci, nj


if __name__ == "__main__":
    n_perm = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    d = load(); df = d[d.in_leadII_set].reset_index(drop=True)
    keep, y, _ = target(df, "CI<1.8"); sub = df[keep].reset_index(drop=True); y = y[keep].astype(float)
    print(f"lead II CI<1.8: n={len(y)}, events={int(y.sum())}", flush=True)
    t0 = time.time(); S, _, LI = lpo(sub, y, "B"); W, ci, nj = auc_pairs(y, S)
    print(f"1. LPO AUROC (nested) = {W.mean():.3f} ({time.time() - t0:.0f}s)")
    per = pd.DataFrame(dict(patient_id=sub.patient_id.values[ci], CI=sub.CI.values[ci], share_correct=W.mean(1)))
    print("   per-event share of correctly ranked pairs:"); print(per.sort_values("share_correct").round(3).to_string(index=False))
    lam = pd.Series(GRID[LI[LI >= 0]]).value_counts().sort_index()
    print("   selected lambda across pair fits (value: count):", {f"{k:.3g}": int(v) for k, v in lam.items()})
    _, SL, _ = lpo(sub, y, "B", fixed=True)
    print("2. fixed-lambda LPO AUROC:", {f"{GRID[l]:.3g}": round(auc_pairs(y, SL[:, :, l])[0].mean(), 3) for l in range(len(GRID))})
    per.to_csv(OUT / "a3_lpo_B_per_event.csv", index=False)
    if n_perm:
        f = OUT / "a3_lpo_perm.csv"; done = len(pd.read_csv(f)) if f.exists() else 0
        rng = np.random.default_rng(SEED + done)
        for r in range(done, n_perm):
            t0 = time.time(); yp = rng.permutation(y); Sp, _, _ = lpo(sub, yp, "B"); a = auc_pairs(yp, Sp)[0].mean()
            pd.DataFrame([dict(perm=r, auroc=a)]).to_csv(f, mode="a", header=not f.exists(), index=False)
            print(f"   perm {r + 1}/{n_perm}: AUROC {a:.3f} ({time.time() - t0:.0f}s)", flush=True)
        P = pd.read_csv(f)
        print(f"3. permutation null (n={len(P)}): mean {P.auroc.mean():.3f}, 2.5-97.5% {P.auroc.quantile(.025):.3f}-{P.auroc.quantile(.975):.3f}; "
              f"share <= observed {W.mean():.3f}: {(1 + (P.auroc <= W.mean()).sum()) / (len(P) + 1):.3f}")
