"""A4.2-A4.4 SCG-RHC (protocol_addendum_a4.md; POST HOC). B vs B+FM (B + FM8, the first 8 MIMIC-dev PCs of the lead II
ECGFounder embedding), same nested L2 pipeline (phase1_lib), primary cohort (n=37).
Amendment A4.0a: P5 = CPO<0.8 W leave-pair-out AUROC; P6 = log(PAPi) MAE improvement (nested ridge, LOPO).
Secondary: CI<2.2, CI<1.8 (exploratory), lead II cohort (n=61), permutation null for P5.
Usage: .venv/Scripts/python -I scripts/f04_fm_scg.py [n_perm] [perm_target]   (default P5 CPO<0.8; CI<1.8 = exploratory D38; resumable)
"""
import sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import fm_lib as L
import phase1_data as PD
from phase1_lib import Design, nested_ridge, boot_idx
from s09_phase1_lpo import lpo_scores, pair_matrix

SEED = 20261126; NB = 2000
PD.FEATS["B+FM"] = PD.FEATS["B"] + L.FM8


def data():
    d = PD.load(); z = pd.read_csv(L.OUT / "scg_fm32.csv").rename(columns={"id": "patient_id"})[["patient_id"] + L.FM8]
    d = d.merge(z, on="patient_id", how="left")
    for coh in ["in_primary_set", "in_leadII_set"]:
        assert d.loc[d[coh], L.FM8[0]].notna().all(), f"FM missing in {coh}"
    return d


def lpo_block(df, tname, rng, coh):
    W = {}
    for m in ["B", "B+FM"]:
        sub, y, S = lpo_scores(df, tname, m); ci, nj, W[m] = pair_matrix(y, S)
    bi = rng.integers(0, len(ci), (NB, len(ci))); bj = rng.integers(0, len(nj), (NB, len(nj)))
    bs = {m: np.array([W[m][a][:, b].mean() for a, b in zip(bi, bj)]) for m in W}
    rows = [dict(cohort=coh, target=tname, model=m, n=len(y), events=int(y.sum()), AUROC_LPO=W[m].mean(),
                 lo=np.percentile(bs[m], 2.5), hi=np.percentile(bs[m], 97.5)) for m in W]
    dd = bs["B+FM"] - bs["B"]
    con = dict(cohort=coh, target=tname, contrast="B+FM vs B", metric="AUROC_LPO", delta=W["B+FM"].mean() - W["B"].mean(),
               lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5), p_boot=L.boot_p(dd))
    return rows, con


def papi_block(df, coh):
    res = {}
    for m in ["B", "B+FM"]:
        keep, y, _ = PD.target(df, "log(PAPi)"); sub = df[keep].reset_index(drop=True); y = y[keep]
        X, cont, _ = PD.design_matrix(sub, m); p, _ = nested_ridge(Design(X, cont), y); res[m] = (y, p[0])
    y = res["B"][0]; B = boot_idx(len(y), NB, None)
    e = {m: np.abs(res[m][1] - y) for m in res}
    dd = e["B"][B].mean(1) - e["B+FM"][B].mean(1)
    rows = [dict(cohort=coh, target="log(PAPi)", model=m, n=len(y), MAE=e[m].mean()) for m in e]
    con = dict(cohort=coh, target="log(PAPi)", contrast="B+FM vs B", metric="MAE improvement", delta=e["B"].mean() - e["B+FM"].mean(),
               lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5), p_boot=L.boot_p(dd))
    return rows, con


if __name__ == "__main__":
    L.require_gate()
    n_perm = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    d = data(); rng = np.random.default_rng(SEED); R, K = [], []
    cohorts = {"primary": d[d.in_primary_set].reset_index(drop=True), "leadII": d[d.in_leadII_set].reset_index(drop=True)}
    for coh, df in cohorts.items():
        for tname in ["CPO<0.8", "CI<2.2", "CI<1.8"]:
            t0 = time.time(); r, c = lpo_block(df, tname, rng, coh); R += r; K.append(c)
            print(f"{coh} {tname}: B {r[0]['AUROC_LPO']:.3f}  B+FM {r[1]['AUROC_LPO']:.3f}  ({time.time() - t0:.0f}s)", flush=True)
        r, c = papi_block(df, coh); R += r; K.append(c)
    R, K = pd.DataFrame(R), pd.DataFrame(K)
    R.to_csv(L.OUT / "scg_results.csv", index=False); K.to_csv(L.OUT / "scg_contrasts.csv", index=False)
    fl = lambda r: {k: (float(v) if isinstance(v, (float, np.floating, int, np.integer)) else v) for k, v in r.items()}
    p5 = K[(K.cohort == "primary") & (K.target == "CPO<0.8")].iloc[0].to_dict()
    p6 = K[(K.cohort == "primary") & (K.target == "log(PAPi)")].iloc[0].to_dict()
    json.dump(dict(P5=fl(p5), P6=fl(p6)), open(L.OUT / "scg_primary.json", "w"), indent=1)
    print(); print(R.round(3).to_string(index=False)); print(); print(K.round(4).to_string(index=False))
    # permutation null for the B+FM LPO AUROC (full nested LPO per permutation). Default target = P5 (CPO<0.8).
    # D38 (post hoc, decided after reading f04 output): CI<1.8 may be passed as argv[2]; labelled exploratory.
    ptgt = sys.argv[2] if len(sys.argv) > 2 else "CPO<0.8"; pcol = PD.TARGETS[ptgt][0]
    for coh in (["primary"] if ptgt == "CPO<0.8" else ["primary", "leadII"]):
        if not n_perm:
            break
        df = cohorts[coh]; keep, y, _ = PD.target(df, ptgt); sub = df[keep].reset_index(drop=True)
        tag = "P5" if ptgt == "CPO<0.8" else ptgt.replace("<", "lt").replace(".", "")
        f = L.OUT / f"scg_perm_{tag}_{coh}.csv"; done = len(pd.read_csv(f)) if f.exists() else 0
        prng = np.random.default_rng(SEED + 7)
        perms = [prng.permutation(len(sub)) for _ in range(n_perm)]
        for r in range(done, n_perm):
            t0 = time.time(); sp = sub.copy(); sp[pcol] = sub[pcol].values[perms[r]]
            _, yp, S = lpo_scores(sp, ptgt, "B+FM"); a = pair_matrix(yp, S)[2].mean()
            pd.DataFrame([dict(perm=r, auroc=a)]).to_csv(f, mode="a", header=not f.exists(), index=False)
            print(f"{coh} {ptgt} perm {r + 1}/{n_perm}: AUROC {a:.3f} ({time.time() - t0:.0f}s)", flush=True)
        P = pd.read_csv(f); obs = R[(R.cohort == coh) & (R.target == ptgt) & (R.model == "B+FM")].AUROC_LPO.iloc[0]
        print(f"{coh} {ptgt} permutation null (n={len(P)}): mean {P.auroc.mean():.3f}, 2.5-97.5% {P.auroc.quantile(.025):.3f}-{P.auroc.quantile(.975):.3f}; "
              f"observed B+FM {obs:.3f}, one-sided p = {(1 + (P.auroc >= obs).sum()) / (len(P) + 1):.3f}")
