"""A3.1 (D36; diagnostic, post hoc): VitalDB past-only analysis checks.
  - direct contrasts against time alone: T+HR+ECG vs T, T+ECG(no HR) vs T, and T+HR+ECG vs T+HR (reference)
  - metrics: change r, MAE, equal-patient MAE, 15-min direction accuracy (|dCO| >= 10% baseline; ties = miss;
    overlapping pairs kept), continuous 15-min change MAE (all 15-min pairs), majority-direction comparator learned in
    training folds (LOPO)
  - prediction timeline: baseline span, time from case start to calibration completion (3rd baseline anchor + 6 min)
  - alternative past-only baseline: first 6 valid anchors
Usage: .venv/Scripts/python -I scripts/v09_vitaldb_a3.py
"""
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import v06_vitaldb_realtime as R6
import v02_vitaldb_models as V

warnings.filterwarnings("ignore")
B = 2000
R6.MODELS["T+ECG"] = ["t_s"] + [c for c in V.ECG if c != "hr_ecg"]


def chg15(df, p, lag=3):
    d = df[["caseid", "t_s", "_y"]].assign(p=p); g = d.groupby("caseid")
    dy = g._y.shift(-lag) - d._y; dp = g.p.shift(-lag) - d.p; dt = g.t_s.shift(-lag) - d.t_s
    m = dt == lag * 300
    return pd.DataFrame(dict(caseid=d.caseid[m], err=(dp[m] - dy[m]).abs()))


def boot_pair(ids, va, vb, rng):
    """paired patient bootstrap of a per-patient (sum, n) difference; va/vb: DataFrame caseid,value"""
    A = va.groupby("caseid").agg(s=("v", "sum"), n=("v", "size")).reindex(ids).fillna(0).values
    Bm = vb.groupby("caseid").agg(s=("v", "sum"), n=("v", "size")).reindex(ids).fillna(0).values
    idx = rng.integers(0, len(ids), (B, len(ids)))
    a = A[idx]; b = Bm[idx]
    return a[..., 0].sum(1) / a[..., 1].sum(1) - b[..., 0].sum(1) / b[..., 1].sum(1)


def analysis(D, label, nb, rng):
    R6.NB = nb
    models = ["T", "T+HR", "T+ECG", "T+HR+ECG"]
    rows, BS, P, df, DIR = R6.run(D, label, "co", models, rng, dirn=True)
    ids = pd.unique(df.caseid)
    # majority direction learned in training folds
    ref = DIR["T"]; maj = []
    for c in ref.caseid.unique():
        up_tr = ref.up[ref.caseid != c].mean(); s = 1.0 if up_tr >= 0.5 else 0.0
        h = ref[ref.caseid == c]; maj.append(pd.DataFrame(dict(caseid=c, hit=(h.up == s).astype(float))))
    maj = pd.concat(maj); rows.append(dict(target=label, model="majority (training folds)", direction_acc=maj.hit.mean(), n_pairs=len(maj)))
    C15 = {m: chg15(df, P[m]) for m in models}
    for r in rows:
        if r["model"] in C15:
            r["chg15_MAE"] = C15[r["model"]].err.mean()
    out = []
    for a, b in [("T+HR+ECG", "T"), ("T+ECG", "T"), ("T+HR+ECG", "T+HR")]:
        for s, sign in [("change_r", 1), ("MAE", -1), ("MAE_eq", -1)]:
            dd = sign * (BS[a][s] - BS[b][s]); o = sign * (next(r[s] for r in rows if r["model"] == a) - next(r[s] for r in rows if r["model"] == b))
            out.append(dict(analysis=label, contrast=f"{a} vs {b}", metric=s + (" improvement" if sign < 0 else ""), delta=o,
                            lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5)))
        ha, hb = DIR[a].rename(columns={"hit": "v"}), DIR[b].rename(columns={"hit": "v"})
        bd = boot_pair(ids, ha, hb, rng)
        out.append(dict(analysis=label, contrast=f"{a} vs {b}", metric="direction_acc", delta=ha.v.mean() - hb.v.mean(),
                        lo=np.percentile(bd, 2.5), hi=np.percentile(bd, 97.5)))
        ea, eb = C15[a].rename(columns={"err": "v"}), C15[b].rename(columns={"err": "v"})
        bd = -boot_pair(ids, ea, eb, rng)
        out.append(dict(analysis=label, contrast=f"{a} vs {b}", metric="chg15_MAE improvement", delta=eb.v.mean() - ea.v.mean(),
                        lo=np.percentile(bd, 2.5), hi=np.percentile(bd, 97.5)))
    return rows, out, df


if __name__ == "__main__":
    C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = set(C.caseid[C.role == "analysis"])
    D = pd.concat([pd.read_csv(f) for f in Path("outputs/vitaldb/cases").glob("*.csv") if int(f.stem) in ids], ignore_index=True)
    rng = np.random.default_rng(V.SEED)
    # timeline (baseline = first 3 valid CO anchors)
    v = D[np.isfinite(D.co) & (D.ecg_ok == 1)].sort_values(["caseid", "t_s"])
    n = v.groupby("caseid").size(); v = v[v.caseid.isin(n[n >= V.MIN_ANCH].index)]
    k = v.groupby("caseid").cumcount(); g = v.groupby("caseid")
    t1 = v[k == 0].set_index("caseid").t_s; t3 = v[k == 2].set_index("caseid").t_s; t4 = v[k == 3].set_index("caseid").t_s
    TL = pd.DataFrame(dict(first_valid_min=t1 / 60, baseline_span_min=(t3 - t1) / 60, calib_complete_min=(t3 + 360) / 60,
                           first_scored_min=t4 / 60, first_scored_before_calib=(t4 < t3 + 360)))
    rows, cons = [], []
    for label, nb in [("CO baseline=3", 3), ("CO baseline=6", 6)]:
        r, c, _ = analysis(D, label, nb, rng); rows += r; cons += c
    Rr, Kk = pd.DataFrame(rows), pd.DataFrame(cons)
    out = Path("outputs/vitaldb"); Rr.to_csv(out / "a3_results.csv", index=False); Kk.to_csv(out / "a3_contrasts.csv", index=False); TL.to_csv(out / "a3_timeline.csv")
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print("A3.1 DIAGNOSTIC (post hoc): VitalDB past-only checks")
    print("\nTimeline (minutes from recording start), 54 CO cases:"); print(TL.describe().round(1).loc[["min", "25%", "50%", "75%", "max"]].to_string())
    print(f"first scored anchor before calibration completes: {TL.first_scored_before_calib.mean():.0%} of cases (affects only absolute-CO conversion, not prediction inputs)")
    show = ["target", "model", "n_cases", "n_anchors", "change_r", "MAE", "MAE_eq", "direction_acc", "dir_lo", "dir_hi", "n_pairs", "chg15_MAE"]
    print(); print(Rr[[c for c in show if c in Rr]].round(3).to_string(index=False)); print(); print(Kk.round(4).to_string(index=False))
