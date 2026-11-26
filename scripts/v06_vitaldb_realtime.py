"""A2.1 (protocol_addendum_v2.md; POST HOC relative to protocol_vitaldb.md): VitalDB real-time (causal) analysis.
Causal centering: baseline = mean of each case's first 3 valid anchors (per target); later anchors are expressed as
change from baseline (predictors and label); baseline anchors are not scored. All models: same GBM learner, LOPO.
Usage: .venv/Scripts/python -I scripts/v06_vitaldb_realtime.py
"""
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneGroupOut
import v02_vitaldb_models as V

warnings.filterwarnings("ignore")
B_BOOT = 2000; NB = 3
ECG, ABP = V.ECG, V.ABP
MODELS = {"T": ["t_s"], "HR": ["hr_ecg"], "T+HR": ["t_s", "hr_ecg"], "T+HR+ECG": ["t_s"] + ECG,
          "T+HR+ABP": ["t_s", "hr_ecg"] + ABP, "T+HR+ECG+ABP": ["t_s"] + ECG + ABP}


def prep(D, col, abp):
    df = D[np.isfinite(D[col]) & (D.ecg_ok == 1)]
    if abp:
        df = df[df.abp_ok == 1]
    n = df.groupby("caseid").size(); df = df[df.caseid.isin(n[n >= V.MIN_ANCH].index)].sort_values(["caseid", "t_s"]).copy()
    df["_k"] = df.groupby("caseid").cumcount()
    feats = sorted(set(sum(MODELS.values(), [])) - {"t_s"})
    base = df[df._k < NB].groupby("caseid")[feats + [col]].mean()
    out = df[df._k >= NB].copy()
    b = base.reindex(out.caseid.values)
    for c in feats + [col]:
        out[c + "_chg"] = out[c].values - b[c].values
    out["_base_y"] = b[col].values
    return out


def lopo(df, cols):
    X = np.column_stack([df["t_s"].values if c == "t_s" else df[c + "_chg"].values for c in cols]).astype(float)
    y = df["_y"].values; p = np.full(len(df), np.nan)
    for tr, te in LeaveOneGroupOut().split(X, y, df.caseid.values):
        p[te] = V.gbm().fit(X[tr], y[tr]).predict(X[te])
    return p


def per_patient(g, y, p):
    d = pd.DataFrame(dict(g=g, y=y, p=p, ae=np.abs(p - y)))
    S = V.suff(g, p, y)
    s = d.groupby("g").agg(sae=("ae", "sum"), n=("ae", "size"), mae=("ae", "mean"))
    r = d.groupby("g").apply(lambda q: q.p.corr(q.y))
    return S, s[["sae", "n", "mae"]].values, r


def stats_from(S, A):
    return dict(change_r=V.r_from(S), MAE=A[..., 0].sum(-1) / A[..., 1].sum(-1), MAE_eq=A[..., 2].mean(-1))


def direction(df, p, lag=3, thr=0.10):
    d = df[["caseid", "t_s", "_y", "_base_y"]].assign(p=p)
    g = d.groupby("caseid")
    dy = g._y.shift(-lag) - d._y; dp = g.p.shift(-lag) - d.p; dt = g.t_s.shift(-lag) - d.t_s
    m = (dt == lag * 300) & (dy.abs() >= thr * d._base_y.abs())
    return pd.DataFrame(dict(caseid=d.caseid[m], hit=(np.sign(dp[m]) == np.sign(dy[m])).astype(float), up=(dy[m] > 0).astype(float)))


def run(D, name, col, models, rng, log=False, dirn=False):
    df = prep(D, col, abp=any("ABP" in m for m in models)); df["_y"] = df[col + "_chg"]
    g = df.caseid.values; ids = pd.unique(g); P, rows, SS, AA, DIR = {}, [], {}, {}, {}
    for m in models:
        P[m] = lopo(df, MODELS[m]); S, A, r = per_patient(g, df._y.values, P[m]); SS[m], AA[m] = S, A
        st = stats_from(S, A)
        rows.append(dict(target=name, model=m, n_cases=len(ids), n_anchors=len(df), **{k: float(v) for k, v in st.items()},
                         median_patient_r=float(r.median())))
        if dirn:
            DIR[m] = direction(df, P[m])
    k = len(ids); idx = rng.integers(0, k, (B_BOOT, k))
    BS = {m: stats_from(SS[m][idx], AA[m][idx]) for m in models}
    for r in rows:
        for s in ["change_r", "MAE", "MAE_eq"]:
            r[s + "_lo"], r[s + "_hi"] = np.percentile(BS[r["model"]][s], [2.5, 97.5])
    if dirn:
        ref = DIR[models[0]]; cid = pd.Index(sorted(ref.caseid.unique()))
        up = ref.up.mean(); rows.append(dict(target=name, model="majority direction", direction_acc=max(up, 1 - up), n_pairs=len(ref), share_up=up))
        for r in rows:
            if r["model"] in DIR:
                h = DIR[r["model"]]; r["direction_acc"] = h.hit.mean(); r["n_pairs"] = len(h)
                hs = h.groupby("caseid").hit.agg(["sum", "size"]).reindex(cid).fillna(0).values
                bi = rng.integers(0, len(cid), (B_BOOT, len(cid))); b = hs[bi]
                r["dir_lo"], r["dir_hi"] = np.percentile(b[..., 0].sum(1) / b[..., 1].sum(1), [2.5, 97.5])
    return rows, BS, P, df, DIR


def contrast(BS, a, b, rows, name, DIR=None, rng=None):
    obs = {r["model"]: r for r in rows if r["target"] == name}
    out = []
    for s, sign in [("change_r", 1), ("MAE", -1), ("MAE_eq", -1)]:
        d = sign * (BS[a][s] - BS[b][s]); o = sign * (obs[a][s] - obs[b][s])
        out.append(dict(target=name, contrast=f"{a} vs {b}", metric=s + (" (improvement)" if sign < 0 else ""), delta=o,
                        lo=np.percentile(d, 2.5), hi=np.percentile(d, 97.5)))
    if DIR is not None and a in DIR:
        ha, hb = DIR[a], DIR[b]  # same pairs (same df, same thresholds)
        assert (ha.caseid.values == hb.caseid.values).all()
        dd = (ha.hit.values - hb.hit.values); cid = ha.caseid.values; ids = pd.unique(cid)
        grp = pd.DataFrame(dict(c=cid, d=dd)).groupby("c").d.agg(["sum", "size"]).reindex(ids).values
        bi = rng.integers(0, len(ids), (B_BOOT, len(ids))); gb = grp[bi]
        bd = gb[..., 0].sum(1) / gb[..., 1].sum(1)
        out.append(dict(target=name, contrast=f"{a} vs {b}", metric="direction_acc", delta=dd.mean(), lo=np.percentile(bd, 2.5), hi=np.percentile(bd, 97.5)))
    return out


if __name__ == "__main__":
    C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = set(C.caseid[C.role == "analysis"])
    D = pd.concat([pd.read_csv(f) for f in Path("outputs/vitaldb/cases").glob("*.csv") if int(f.stem) in ids], ignore_index=True)
    D["log_papi"] = np.log(D.papi); D["cpo"] = D.co * D.mbp_lab / 451
    rng = np.random.default_rng(V.SEED); R, K = [], []
    base4 = ["T", "HR", "T+HR", "T+HR+ECG"]
    for name, col, models, dirn in [("CO", "co", base4, True), ("log(PAPi)", "log_papi", base4, False), ("CPO", "cpo", base4, False),
                                    ("CO abp_ok", "co", ["T+HR", "T+HR+ECG", "T+HR+ABP", "T+HR+ECG+ABP"], True)]:
        rows, BS, P, df, DIR = run(D, name, col, models, rng, dirn=dirn); R += rows
        pairs = [("T+HR+ECG", "T+HR"), ("T+HR", "T")] if "T" in models else [("T+HR+ECG", "T+HR"), ("T+HR+ECG+ABP", "T+HR+ABP")]
        for a, b in pairs:
            K += contrast(BS, a, b, rows, name, DIR if dirn else None, rng)
        if name == "CO":
            co_cases = df.caseid.unique()
            # influence: drop the 5 longest cases
            dur = C.set_index("caseid").reindex(co_cases); longest = (dur.caseend - dur.casestart).nlargest(5).index
            rI, BSI, *_ = run(D[~D.caseid.isin(longest)], "CO (5 longest removed)", "co", ["T+HR", "T+HR+ECG"], rng); R += rI
            K += contrast(BSI, "T+HR+ECG", "T+HR", rI, "CO (5 longest removed)")
    # retrospective (full-case centering, v02 machinery) with same-learner HR
    V.MODELS.update({"B_gbm": (["hr_ecg"], "gbm"), "T": (["t_s"], "gbm"), "T+HR": (["t_s", "hr_ecg"], "gbm"), "T+HR+ECG": (["t_s"] + ECG, "gbm")})
    rows, bs = V.run_target(D, "CO retrospective", "co", ["B_gbm", "E", "T+HR", "T+HR+ECG"], rng)
    rr = {r["model"]: r["trend_r"] for r in rows}
    for a, b in [("E", "B_gbm"), ("T+HR+ECG", "T+HR")]:
        o, lo, hi, p = V.delta(bs, a, b, rr[a], rr[b]); K.append(dict(target="CO retrospective", contrast=f"{a} vs {b}", metric="trend_r", delta=o, lo=lo, hi=hi))
    R += [dict(target=r["target"], model=r["model"], n_cases=r["n_cases"], n_anchors=r["n_anchors"], change_r=r["trend_r"],
               change_r_lo=r["r_lo"], change_r_hi=r["r_hi"], median_patient_r=r["median_patient_r"]) for r in rows]
    R, K = pd.DataFrame(R), pd.DataFrame(K)
    tx = C[C.caseid.isin(co_cases)].optype.value_counts().to_dict()
    out = Path("outputs/vitaldb"); R.to_csv(out / "a2_realtime_results.csv", index=False); K.to_csv(out / "a2_realtime_contrasts.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print("A2.1 POST HOC: VitalDB real-time (causal baseline) analysis")
    print(f"CO cases by optype: {tx}")
    show = ["target", "model", "n_cases", "n_anchors", "change_r", "change_r_lo", "change_r_hi", "MAE", "MAE_eq", "median_patient_r", "direction_acc", "dir_lo", "dir_hi", "n_pairs", "share_up"]
    print(R[[c for c in show if c in R]].round(3).to_string(index=False)); print(); print(K.round(4).to_string(index=False))
