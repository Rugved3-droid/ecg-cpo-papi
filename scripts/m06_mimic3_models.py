"""MIMIC-III DEV only: patient-grouped 5-fold CV of feature models for CO and log(PAPi).
Models (HistGradientBoosting unless noted):
  HR_lin   : linear regression on numerics HR (baseline)
  HR_gbm   : GBM on numerics HR
  ECG      : GBM on lead-II/second-lead ECG features (incl. ECG HR, RR variability)
  ABP      : GBM on ABP waveform features only (comparison arm)
  ECG+ABP  : GBM on both (comparison arm)
Metrics on out-of-fold predictions: MAE, RMSE, R2, Spearman (pooled), patient-mean Spearman, CO percentage error
(1.96*SD(pred-ref)/mean(ref)*100; Critchley & Critchley 30% benchmark), within-patient trend r (deviations from
each patient's own mean, patients with >= 3 events). Bootstrap 95% CIs over patients (1000 resamples).
Usage: .venv/Scripts/python -I scripts/m06_mimic3_models.py
"""
import sys, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold

warnings.filterwarnings("ignore")
SEED = 20261124; OUT = Path("outputs/mimic3")
E = pd.read_csv(OUT / "dev_events.csv"); F = pd.read_csv(OUT / "dev_features.csv")
D = E.merge(F, on="event_id")
ECG = ["hr_ecg", "rr_cv", "rr_rmssd_ms", "rr_iqr_ms", "tmpl_r_II", "tmpl_r_II_lo", "qrs_ms", "qrs_ptp_II", "qrs_net_II", "r_II", "s_II",
       "qrs_ptp_L2", "qrs_net_L2", "r_L2", "s_L2", "p_amp_II", "pr_ms", "t_amp_II", "qt_ms", "qtc_b", "qtc_f", "has_L2", "lead_is_II"]
ABP = ["sbp", "dbp", "mbp", "pp", "hr_abp", "dpdt_max", "sys_dur_s", "pp_hr", "lilj", "pp_over_mbp"]
SETS = {"HR_lin": ["hr_num"], "HR_gbm": ["hr_num"], "ECG": ECG, "ABP": ABP, "ECG+ABP": ECG + ABP}


def gbm():
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40,
                                         l2_regularization=1.0, random_state=SEED)


def oof(df, cols, y, model):
    p = np.full(len(df), np.nan); g = df.patient.values
    for tr, te in GroupKFold(5, shuffle=True, random_state=SEED).split(df, y, g):
        Xtr, Xte = df.iloc[tr][cols].values.astype(float), df.iloc[te][cols].values.astype(float)
        if model == "lin":
            med = np.nanmedian(Xtr, 0); Xtr = np.where(np.isnan(Xtr), med, Xtr); Xte = np.where(np.isnan(Xte), med, Xte)
            m = LinearRegression()
        else:
            m = gbm()
        m.fit(Xtr, y[tr]); p[te] = m.predict(Xte)
    return p


def metrics(df, y, p, co):
    d = p - y
    r = dict(n_events=len(y), n_patients=df.patient.nunique(), MAE=np.mean(np.abs(d)), RMSE=np.sqrt(np.mean(d ** 2)),
             R2=1 - np.sum(d ** 2) / np.sum((y - y.mean()) ** 2), spearman=spearmanr(y, p)[0])
    pm = pd.DataFrame(dict(pt=df.patient.values, y=y, p=p)).groupby("pt").mean()
    r["pt_spearman"] = spearmanr(pm.y, pm.p)[0]
    if co:
        r["pct_error"] = 196 * np.std(d, ddof=1) / np.mean(y)
    t = pd.DataFrame(dict(pt=df.patient.values, y=y, p=p))
    t = t[t.groupby("pt").y.transform("size") >= 3]
    dy = t.y - t.groupby("pt").y.transform("mean"); dp = t.p - t.groupby("pt").p.transform("mean")
    r["trend_r"] = pearsonr(dy, dp)[0] if len(t) > 10 else np.nan
    return r


def boot(df, y, p, co, B=1000):
    rng = np.random.default_rng(SEED); pts = df.patient.unique(); idx = df.groupby("patient").indices
    out = []
    for _ in range(B):
        s = np.concatenate([idx[k] for k in rng.choice(pts, len(pts))])
        out.append(metrics(df.iloc[s], y[s], p[s], co))
    return pd.DataFrame(out)


rows, preds = [], []
for target, kind, transform in [("CO", "CO", lambda v: v), ("log(PAPi)", "PAPi", np.log)]:
    df = D[(D.kind == kind)].reset_index(drop=True)
    df = df[df.hr_num.notna()].reset_index(drop=True)
    y = transform(df.y.values)
    cohorts = {"all": df, "abp_ok": df[df.abp_ok == 1].reset_index(drop=True)}
    for coh, name, cols in [(c, n, SETS[n]) for c in cohorts for n in SETS if c == "abp_ok" or n in ("HR_lin", "HR_gbm", "ECG")]:
        sub = cohorts[coh]
        yy = transform(sub.y.values)
        p = oof(sub, cols, yy, "lin" if name == "HR_lin" else "gbm")
        m = metrics(sub, yy, p, kind == "CO")
        bs = boot(sub, yy, p, kind == "CO", B=300)
        for k in ["MAE", "R2", "spearman", "trend_r"] + (["pct_error"] if kind == "CO" else []):
            m[k + "_lo"], m[k + "_hi"] = np.nanpercentile(bs[k], [2.5, 97.5])
        rows.append(dict(target=target, model=name, cohort=coh, **m))
        preds.append(pd.DataFrame(dict(target=target, model=name, cohort=coh, event_id=sub.event_id, patient=sub.patient, y=yy, pred=p)))
R = pd.DataFrame(rows)
R.to_csv(OUT / "dev_cv_results.csv", index=False); pd.concat(preds).to_csv(OUT / "dev_cv_predictions.csv", index=False)
pd.set_option("display.width", 250)
show = ["target", "model", "cohort", "n_events", "n_patients", "MAE", "MAE_lo", "MAE_hi", "R2", "spearman", "pt_spearman", "trend_r", "pct_error"]
print(R[[c for c in show if c in R]].round(3).to_string(index=False))
