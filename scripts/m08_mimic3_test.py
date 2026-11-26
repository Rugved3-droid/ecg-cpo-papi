"""MIMIC-III LOCKED TEST SET: single evaluation, pre-specified in DECISIONS.md D34 before any test label was read.
Models are trained on ALL dev events (m06 feature sets and hyperparameters, unchanged) and applied once to the test set.
  HR_lin (baseline), ECG, ABP, ECG+ABP   (abp models on the abp_ok cohort, as in m06)
Metrics: m06 metrics (MAE, RMSE, R2, Spearman, patient-mean Spearman, CO % error, within-patient trend r).
Primary contrasts (paired patient-cluster bootstrap over test patients, 2000 resamples, percentile 95% CI):
  ECG vs HR_lin, on CO and log(PAPi):  dMAE = MAE_HR - MAE_ECG (> 0 favours ECG) and d trend_r = r_ECG - r_HR
  "ECG adds value" for a target only if the dMAE CI excludes 0 in favour of ECG.
Secondary: ECG+ABP vs HR_lin, ECG+ABP vs ABP (abp_ok cohort).
Usage: .venv/Scripts/python -I scripts/m08_mimic3_test.py
"""
import warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

warnings.filterwarnings("ignore")
SEED = 20261124; OUT = Path("outputs/mimic3"); B = 2000
ECG = ["hr_ecg", "rr_cv", "rr_rmssd_ms", "rr_iqr_ms", "tmpl_r_II", "tmpl_r_II_lo", "qrs_ms", "qrs_ptp_II", "qrs_net_II", "r_II", "s_II",
       "qrs_ptp_L2", "qrs_net_L2", "r_L2", "s_L2", "p_amp_II", "pr_ms", "t_amp_II", "qt_ms", "qtc_b", "qtc_f", "has_L2", "lead_is_II"]
ABP = ["sbp", "dbp", "mbp", "pp", "hr_abp", "dpdt_max", "sys_dur_s", "pp_hr", "lilj", "pp_over_mbp"]
SETS = {"HR_lin": ["hr_num"], "ECG": ECG, "ABP": ABP, "ECG+ABP": ECG + ABP}


def gbm():
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40,
                                         l2_regularization=1.0, random_state=SEED)


def fit_predict(tr, te, cols, lin):
    Xtr, Xte = tr[cols].values.astype(float), te[cols].values.astype(float)
    if lin:
        med = np.nanmedian(Xtr, 0); Xtr = np.where(np.isnan(Xtr), med, Xtr); Xte = np.where(np.isnan(Xte), med, Xte)
        m = LinearRegression()
    else:
        m = gbm()
    return m.fit(Xtr, tr._y.values).predict(Xte)


def trend_r(pt, y, p):
    t = pd.DataFrame(dict(pt=pt, y=y, p=p)); t = t[t.groupby("pt").y.transform("size") >= 3]
    if len(t) <= 10:
        return np.nan
    return pearsonr(t.y - t.groupby("pt").y.transform("mean"), t.p - t.groupby("pt").p.transform("mean"))[0]


def metrics(pt, y, p, co):
    d = p - y
    r = dict(n_events=len(y), n_patients=len(set(pt)), MAE=np.mean(np.abs(d)), RMSE=np.sqrt(np.mean(d ** 2)),
             R2=1 - np.sum(d ** 2) / np.sum((y - y.mean()) ** 2), spearman=spearmanr(y, p)[0])
    pm = pd.DataFrame(dict(pt=pt, y=y, p=p)).groupby("pt").mean(); r["pt_spearman"] = spearmanr(pm.y, pm.p)[0]
    if co:
        r["pct_error"] = 196 * np.std(d, ddof=1) / np.mean(y)
    r["trend_r"] = trend_r(pt, y, p)
    return r


def load(split):
    E = pd.read_csv(OUT / f"{split}_events.csv"); F = pd.read_csv(OUT / f"{split}_features.csv")
    return E.merge(F, on="event_id")


if __name__ == "__main__":
    dev, test = load("dev"), load("test")
    assert not set(dev.patient) & set(test.patient), "patient overlap between dev and test"
    rows, cons, preds = [], [], []
    rng = np.random.default_rng(SEED)
    for target, kind, f in [("CO", "CO", lambda v: v), ("log(PAPi)", "PAPi", np.log)]:
        tr = dev[(dev.kind == kind) & dev.hr_num.notna()].copy(); te = test[(test.kind == kind) & test.hr_num.notna()].copy()
        tr["_y"] = f(tr.y.values); te["_y"] = f(te.y.values)
        for coh in ["all", "abp_ok"]:
            a, b = (tr, te) if coh == "all" else (tr[tr.abp_ok == 1], te[te.abp_ok == 1])
            names = ["HR_lin", "ECG"] if coh == "all" else list(SETS)
            P = {n: fit_predict(a, b, SETS[n], n == "HR_lin") for n in names}
            pt, y = b.patient.values, b._y.values
            for n in names:
                rows.append(dict(target=target, cohort=coh, model=n, **metrics(pt, y, P[n], kind == "CO")))
                preds.append(pd.DataFrame(dict(target=target, cohort=coh, model=n, event_id=b.event_id, patient=pt, y=y, pred=P[n])))
            idx = pd.Series(np.arange(len(b))).groupby(pt).indices; pts = np.array(list(idx))
            pairs = [("ECG", "HR_lin")] if coh == "all" else [("ECG+ABP", "HR_lin"), ("ECG+ABP", "ABP")]
            for m1, m0 in pairs:
                obs_mae = np.mean(np.abs(P[m0] - y)) - np.mean(np.abs(P[m1] - y))
                obs_tr = trend_r(pt, y, P[m1]) - trend_r(pt, y, P[m0])
                bm, bt = [], []
                for _ in range(B):
                    s = np.concatenate([idx[k] for k in rng.choice(pts, len(pts))])
                    bm.append(np.mean(np.abs(P[m0][s] - y[s])) - np.mean(np.abs(P[m1][s] - y[s])))
                    bt.append(trend_r(pt[s], y[s], P[m1][s]) - trend_r(pt[s], y[s], P[m0][s]))
                cons.append(dict(target=target, cohort=coh, contrast=f"{m1} vs {m0}", dMAE=obs_mae, dMAE_lo=np.percentile(bm, 2.5),
                                 dMAE_hi=np.percentile(bm, 97.5), d_trend_r=obs_tr, dtr_lo=np.nanpercentile(bt, 2.5), dtr_hi=np.nanpercentile(bt, 97.5),
                                 primary=(m1, m0, coh) == ("ECG", "HR_lin", "all")))
    R, K = pd.DataFrame(rows), pd.DataFrame(cons)
    K["ECG_adds_value"] = np.where(K.primary, K.dMAE_lo > 0, np.nan)
    R.to_csv(OUT / "test_results.csv", index=False); K.to_csv(OUT / "test_contrasts.csv", index=False)
    pd.concat(preds).to_csv(OUT / "test_predictions.csv", index=False)
    pd.set_option("display.width", 250)
    print("MIMIC-III LOCKED TEST SET (single evaluation, D34)")
    print(R.round(3).to_string(index=False)); print(); print(K.round(4).to_string(index=False))
