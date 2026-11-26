"""A2.2 (protocol_addendum_v2.md; POST HOC reanalysis of the already-unlocked MIMIC-III test set).
Label audit (CO), same-learner ladder (all GBM; trained on all dev, evaluated on test), ABP vs ABP+ECG,
sensitivities (native lead II only; first 10 events per patient; PAPi by CVP stratum).
Usage: .venv/Scripts/python -I scripts/m09_mimic3_ladder.py
"""
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from m08_mimic3_test import ECG, ABP, gbm, trend_r, load

warnings.filterwarnings("ignore")
SEED = 20261124; B = 2000; OUT = Path("outputs/mimic3")
RR = ["rr_cv", "rr_rmssd_ms", "rr_iqr_ms"]
LADDER = {"M0 mean": None, "L1 HR monitor": ["hr_num"], "L2 HR ECG": ["hr_ecg"], "L3 +rhythm": ["hr_ecg"] + RR, "L4 full ECG": ECG,
          "ABP": ABP, "ABP+ECG": ABP + ECG}


def predict(tr, te, cols):
    if cols is None:
        return np.full(len(te), tr._y.mean())
    return gbm().fit(tr[cols].values.astype(float), tr._y.values).predict(te[cols].values.astype(float))


def pstats(pt, y, P):
    """per-patient pieces for MAE, equal-weight MAE; trend r computed directly"""
    d = pd.DataFrame(dict(pt=pt, ae=np.abs(P - y)))
    return d.groupby("pt").ae.agg(["sum", "size", "mean"])


def evaluate(te, P, names, pairs, label, rng):
    pt, y = te.patient.values, te._y.values
    rows, cons = [], []
    for n in names:
        rows.append(dict(analysis=label, model=n, n_events=len(y), n_patients=len(set(pt)), MAE=np.mean(np.abs(P[n] - y)),
                         MAE_eq=pstats(pt, y, P[n])["mean"].mean(), trend_r=trend_r(pt, y, P[n])))
    idx = pd.Series(np.arange(len(te))).groupby(pt).indices; pts = np.array(list(idx))
    draws = [np.concatenate([idx[k] for k in rng.choice(pts, len(pts))]) for _ in range(B)]
    for a, b in pairs:
        ea, eb = np.abs(P[a] - y), np.abs(P[b] - y)
        obs = dict(dMAE=eb.mean() - ea.mean(),
                   dMAE_eq=pstats(pt, y, P[b])["mean"].mean() - pstats(pt, y, P[a])["mean"].mean(),
                   dtrend_r=trend_r(pt, y, P[a]) - trend_r(pt, y, P[b]))
        bs = {k: [] for k in obs}
        for s in draws:
            bs["dMAE"].append(eb[s].mean() - ea[s].mean())
            g = pt[s]
            bs["dMAE_eq"].append(pd.Series(eb[s]).groupby(g).mean().mean() - pd.Series(ea[s]).groupby(g).mean().mean())
            bs["dtrend_r"].append(trend_r(g, y[s], P[a][s]) - trend_r(g, y[s], P[b][s]))
        r = dict(analysis=label, contrast=f"{a} vs {b}")
        for k, v in obs.items():
            r[k], r[k + "_lo"], r[k + "_hi"] = v, np.nanpercentile(bs[k], 2.5), np.nanpercentile(bs[k], 97.5)
        cons.append(r)
    return rows, cons


def audit(E):
    co = E[E.kind == "CO"].sort_values(["record", "wave_end"])
    g = co.groupby("record")
    gap_min = (g.wave_end.diff() / 125 / 60).dropna()
    back = (g.y.shift(2) == co.y)  # value returns to the one two events earlier (A-B-A)
    epp = co.groupby("patient").size()
    return dict(n_events=len(co), n_patients=co.patient.nunique(), channel="CO (numerics)",
                gap_min_median=gap_min.median(), gap_min_p10=gap_min.quantile(.1), gap_min_p90=gap_min.quantile(.9),
                share_gap_le_2min=(gap_min <= 2).mean(), share_ABA_return=back.mean(),
                events_per_patient_median=epp.median(), events_per_patient_p90=epp.quantile(.9), events_per_patient_max=epp.max(),
                share_events_from_top10pct_patients=epp.sort_values(ascending=False).head(max(1, len(epp) // 10)).sum() / len(co))


if __name__ == "__main__":
    dev, test = load("dev"), load("test")
    rng = np.random.default_rng(SEED)
    A = pd.DataFrame([dict(split=s, **audit(e)) for s, e in [("dev", dev), ("test", test)]])
    R, K = [], []
    for target, kind, f in [("CO", "CO", lambda v: v), ("log(PAPi)", "PAPi", np.log)]:
        tr = dev[(dev.kind == kind) & dev.hr_num.notna()].copy(); te = test[(test.kind == kind) & test.hr_num.notna()].copy()
        tr["_y"] = f(tr.y.values); te["_y"] = f(te.y.values)
        lad = ["M0 mean", "L1 HR monitor", "L2 HR ECG", "L3 +rhythm", "L4 full ECG"]
        P = {n: predict(tr, te, LADDER[n]) for n in lad}
        pairs = [("L4 full ECG", "L2 HR ECG"), ("L4 full ECG", "L1 HR monitor"), ("L3 +rhythm", "L2 HR ECG"), ("L2 HR ECG", "L1 HR monitor"), ("L1 HR monitor", "M0 mean")]
        r, c = evaluate(te, P, lad, pairs, f"{target} ladder", rng); R += r; K += c
        # sensitivities on the key contrast
        for lab, mtr, mte in [("native lead II", tr.lead_src == "II", te.lead_src == "II"),
                              ("first 10 events/patient", tr.groupby("patient").cumcount() < 10, te.groupby("patient").cumcount() < 10)]:
            t2, e2 = tr[mtr], te[mte]
            P2 = {n: predict(t2, e2, LADDER[n]) for n in ["L2 HR ECG", "L4 full ECG"]}
            r, c = evaluate(e2, P2, list(P2), [("L4 full ECG", "L2 HR ECG")], f"{target} {lab}", rng); R += r; K += c
        if kind == "PAPi":
            for lab, m in [("CVP<5", te.cvp < 5), ("CVP>=5", te.cvp >= 5)]:
                e2 = te[m]; P2 = {n: predict(tr, e2, LADDER[n]) for n in ["L2 HR ECG", "L4 full ECG"]}
                r, c = evaluate(e2, P2, list(P2), [("L4 full ECG", "L2 HR ECG")], f"{target} {lab} (descriptive)", rng); R += r; K += c
        # arterial subset, identical windows
        ta, ea = tr[tr.abp_ok == 1], te[te.abp_ok == 1]
        P3 = {n: predict(ta, ea, LADDER[n]) for n in ["L2 HR ECG", "ABP", "ABP+ECG"]}
        r, c = evaluate(ea, P3, list(P3), [("ABP+ECG", "ABP")], f"{target} abp_ok", rng); R += r; K += c
    R, K = pd.DataFrame(R), pd.DataFrame(K)
    A.to_csv(OUT / "a2_label_audit.csv", index=False); R.to_csv(OUT / "a2_ladder_results.csv", index=False); K.to_csv(OUT / "a2_ladder_contrasts.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print("A2.2 POST HOC: MIMIC-III label audit, same-learner ladder (test set reanalysis)")
    print(A.round(3).T.to_string()); print(); print(R.round(3).to_string(index=False)); print(); print(K.round(4).to_string(index=False))
