"""VitalDB within-patient trending analysis, per protocol_vitaldb.md §4-7.
Everything is expressed as deviations from each case's own mean over its valid anchors (features: nanmean over the case;
labels: used only for scoring). Leave-one-patient-out.
  B     : linear regression on hr_ecg deviation (baseline; D33)
  B_num : linear regression on monitor HR (Solar8000/HR) deviation (sensitivity)
  E     : GBM (m06 hyperparameters, fixed) on m06 ECG feature deviations
  E_II  : E without second-lead (V5) features (S2)
  A     : GBM on ECG + ABP feature deviations (comparison arm, S4; anchors with abp_ok)
S5: absolute levels, B vs E, undemeaned, LOPO, descriptive.
Primary: pooled within-patient Pearson r (trend r); delta r = r_E - r_B, patient-cluster bootstrap (2000), two-sided p,
Holm over CO and log(PAPi); H1 per target iff Holm p < 0.05 and delta r >= 0.10.
Usage: .venv/Scripts/python -I scripts/v02_vitaldb_models.py pilot|analysis
"""
import sys, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import LeaveOneGroupOut

warnings.filterwarnings("ignore")
SEED = 20261125; B_BOOT = 2000; MIN_ANCH = 12; DELTA_MIN = 0.10
ECG = ["hr_ecg", "rr_cv", "rr_rmssd_ms", "rr_iqr_ms", "tmpl_r_II", "tmpl_r_II_lo", "qrs_ms", "qrs_ptp_II", "qrs_net_II", "r_II", "s_II",
       "qrs_ptp_L2", "qrs_net_L2", "r_L2", "s_L2", "p_amp_II", "pr_ms", "t_amp_II", "qt_ms", "qtc_b", "qtc_f", "has_L2", "lead_is_II"]
L2 = ["qrs_ptp_L2", "qrs_net_L2", "r_L2", "s_L2", "has_L2"]
ABP = ["sbp", "dbp", "mbp", "pp", "hr_abp", "dpdt_max", "sys_dur_s", "pp_hr", "lilj", "pp_over_mbp"]
MODELS = {"B": (["hr_ecg"], "lin"), "B_num": (["hr_num"], "lin"), "E": (ECG, "gbm"),
          "E_II": ([c for c in ECG if c not in L2], "gbm"), "A": (ECG + ABP, "gbm")}


def gbm():
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40,
                                         l2_regularization=1.0, random_state=SEED)


def demean(df, cols):
    return df[cols] - df.groupby("caseid")[cols].transform("mean")


def lopo(df, cols, kind, y):
    X = demean(df, cols).values.astype(float); p = np.full(len(df), np.nan)
    for tr, te in LeaveOneGroupOut().split(X, y, df.caseid.values):
        Xtr, Xte = X[tr], X[te]
        if kind == "lin":
            Xtr, Xte = np.nan_to_num(Xtr), np.nan_to_num(Xte)  # deviation 0 = patient mean
            m = LinearRegression()
        else:
            m = gbm()
        m.fit(Xtr, y[tr]); p[te] = m.predict(Xte)
    return p


def suff(g, x, y):
    """per-patient sufficient statistics for a pooled Pearson r"""
    d = pd.DataFrame(dict(g=g, x=x, y=y, xx=x * x, yy=y * y, xy=x * y)).groupby("g").sum()
    d["n"] = pd.Series(g).value_counts().reindex(d.index).values
    return d[["n", "x", "y", "xx", "yy", "xy"]].values


def r_from(S):
    n, sx, sy, sxx, syy, sxy = S.sum(0) if S.ndim == 2 else S.sum(1).T
    return (n * sxy - sx * sy) / np.sqrt((n * sxx - sx ** 2) * (n * syy - sy ** 2))


def boot_r(Ss, rng):
    k = len(Ss[0]); idx = rng.integers(0, k, (B_BOOT, k))
    return [r_from(S[idx]) for S in Ss]


def concord(df, y, p, thr_frac=0.10, lag=3):
    """4-quadrant concordance of changes over `lag` anchors (15 min); exclusion zone thr_frac x patient mean label"""
    d = df[["caseid", "t_s"]].assign(y=y, p=p, lvl=df["_lvl"].values).sort_values(["caseid", "t_s"])
    g = d.groupby("caseid")
    dy = g.y.shift(-lag) - d.y; dp = g.p.shift(-lag) - d.p
    dt = g.t_s.shift(-lag) - d.t_s
    thr = thr_frac * g.lvl.transform("mean")
    m = (dt == lag * 300) & (dy.abs() > thr) & (dp.abs() > thr)
    return float((np.sign(dy[m]) == np.sign(dp[m])).mean()) if m.sum() else np.nan, int(m.sum())


def run_target(D, name, col, models, rng, conc=False):
    df = D[np.isfinite(D[col]) & (D.ecg_ok == 1)].copy()
    if "A" in models:
        df = df[df.abp_ok == 1]
    n_c = df.groupby("caseid").size(); df = df[df.caseid.isin(n_c[n_c >= MIN_ANCH].index)].copy()
    df["_lvl"] = np.exp(df[col]) if name.startswith("log") else df[col]
    y = (df[col] - df.groupby("caseid")[col].transform("mean")).values
    rows, S = [], {}
    for mname in models:
        cols, kind = MODELS[mname]
        p = lopo(df, cols, kind, y)
        p = p - pd.Series(p).groupby(df.caseid.values).transform("mean").values  # score predicted deviations
        S[mname] = suff(df.caseid.values, p, y)
        per = pd.DataFrame(dict(g=df.caseid.values, p=p, y=y)).groupby("g").apply(lambda q: q.p.corr(q.y))
        r = dict(target=name, model=mname, n_cases=df.caseid.nunique(), n_anchors=len(df), trend_r=r_from(S[mname]),
                 median_patient_r=float(per.median()), MAE_dev=float(np.mean(np.abs(p - y))))
        if conc:
            r["concordance"], r["n_conc_pairs"] = concord(df, y, p)
        rows.append(r)
    names = list(S); bs = dict(zip(names, boot_r([S[m] for m in names], rng)))
    for r in rows:
        lo, hi = np.percentile(bs[r["model"]], [2.5, 97.5]); r["r_lo"], r["r_hi"] = lo, hi
    return rows, bs


def delta(bs, a, b, r_a, r_b):
    d = bs[a] - bs[b]; obs = r_a - r_b
    p = min(1.0, 2 * min((1 + np.sum(d <= 0)) / (B_BOOT + 1), (1 + np.sum(d >= 0)) / (B_BOOT + 1)))
    return obs, *np.percentile(d, [2.5, 97.5]), p


if __name__ == "__main__":
    role = sys.argv[1]; assert role in ("pilot", "analysis")
    C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = set(C.caseid[C.role == role])
    D = pd.concat([pd.read_csv(f) for f in Path("outputs/vitaldb/cases").glob("*.csv") if int(f.stem) in ids], ignore_index=True)
    D["log_papi"] = np.log(D.papi); D["cpo"] = D.co * D.mbp_lab / 451
    rng = np.random.default_rng(SEED); res, dl = [], []
    plan = [("CO", "co", ["B", "B_num", "E", "E_II"], True), ("log(PAPi)", "log_papi", ["B", "B_num", "E", "E_II"], False),
            ("CO_nolag (S1)", "co_nolag", ["B", "E"], True), ("CPO (S3)", "cpo", ["B", "E"], False),
            ("CO abp_ok (S4)", "co", ["B", "E", "A"], True), ("log(PAPi) abp_ok (S4)", "log_papi", ["B", "E", "A"], False)]
    for name, col, models, conc in plan:
        rows, bs = run_target(D, name, col, models, rng, conc); res += rows
        rr = {r["model"]: r["trend_r"] for r in rows}
        pairs = [("E", "B")] + ([("E_II", "B"), ("E", "B_num")] if "E_II" in models else []) + ([("A", "B"), ("A", "E")] if "A" in models else [])
        for a, b in pairs:
            o, lo, hi, p = delta(bs, a, b, rr[a], rr[b])
            dl.append(dict(target=name, contrast=f"{a}-{b}", delta_r=o, lo=lo, hi=hi, p=p))
    # S5: absolute levels (no demeaning), LOPO, descriptive only
    from scipy.stats import spearmanr
    for name, col in [("CO abs (S5)", "co"), ("log(PAPi) abs (S5)", "log_papi")]:
        df = D[np.isfinite(D[col]) & (D.ecg_ok == 1)]
        n_c = df.groupby("caseid").size(); df = df[df.caseid.isin(n_c[n_c >= MIN_ANCH].index)]
        y = df[col].values
        for mname in ["B", "E"]:
            cols, kind = MODELS[mname]; X = df[cols].values.astype(float); pr = np.full(len(df), np.nan)
            for tr, te in LeaveOneGroupOut().split(X, y, df.caseid.values):
                if kind == "lin":
                    med = np.nanmedian(X[tr], 0); Xtr = np.where(np.isnan(X[tr]), med, X[tr]); Xte = np.where(np.isnan(X[te]), med, X[te])
                    m = LinearRegression()
                else:
                    Xtr, Xte, m = X[tr], X[te], gbm()
                m.fit(Xtr, y[tr]); pr[te] = m.predict(Xte)
            res.append(dict(target=name, model=mname, n_cases=df.caseid.nunique(), n_anchors=len(df),
                            MAE_abs=float(np.mean(np.abs(pr - y))), R2_abs=float(1 - np.sum((pr - y) ** 2) / np.sum((y - y.mean()) ** 2)),
                            spearman_abs=float(spearmanr(pr, y)[0])))
    R = pd.DataFrame(res); L = pd.DataFrame(dl)
    prim = L[(L.contrast == "E-B") & L.target.isin(["CO", "log(PAPi)"])].sort_values("p")
    holm = np.minimum(1, np.maximum.accumulate(prim.p.values * np.arange(len(prim), 0, -1)))
    L.loc[prim.index, "p_holm"] = holm
    L.loc[prim.index, "H1_supported"] = (holm < 0.05) & (prim.delta_r.values >= DELTA_MIN)
    out = Path("outputs/vitaldb"); R.to_csv(out / f"{role}_results.csv", index=False); L.to_csv(out / f"{role}_contrasts.csv", index=False)
    pd.set_option("display.width", 220)
    print(R.round(3).to_string(index=False)); print(); print(L.round(4).to_string(index=False))
