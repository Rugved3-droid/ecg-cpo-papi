"""Phase 1, observed analyses (protocol v1.0, frozen at 8053e36): primary, S1-S8 except permutation tests.
Outputs (outputs/phase1/): predictions.csv, metrics.csv, deltas.csv, s7_wang.csv, calibration.csv, cohorts.csv
Usage: .venv/Scripts/python -I scripts/s07_phase1.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from phase1_lib import Design, nested_logistic, nested_ridge, auroc, spearman, pearson, boot_idx, pct_ci, calib, GRID
from phase1_data import load, zhao_fail_primary, design_matrix, target, TARGETS, PRIMARY

OUT = Path("outputs/phase1"); OUT.mkdir(parents=True, exist_ok=True)
d = load()
prim = d[d.in_primary_set].reset_index(drop=True); l2 = d[d.in_leadII_set].reset_index(drop=True)
assert len(prim) == 37 and len(l2) == 61, (len(prim), len(l2))
zfail = zhao_fail_primary(d); assert zfail == ["TRM152", "TRM223", "TRM255", "TRM274"], zfail
s5a = sorted(prim[prim.paced_overread.isin(["ventricular", "BiV"])].patient_id)
assert s5a == ["TRM195", "TRM208", "TRM222"], s5a

preds, metrics, deltas, cohorts = [], [], [], []


def fit(df, tname, model, vcol="vpaced", col=None):
    keep, y, binary = target(df, tname, col)
    sub = df[keep].reset_index(drop=True); y = y[keep]
    X, cont, names = design_matrix(sub, model, vcol)
    D = Design(X, cont)
    p, li = (nested_logistic if binary else nested_ridge)(D, y)
    return sub, y, p[0], li[0], binary, names


def metric_block(y, p, binary, tname, B):
    """point estimate + bootstrap distribution for each metric"""
    out = {}
    if binary:
        out["AUROC"] = (auroc(y, p), auroc(y[B], p[B]))
        out["Brier"] = (np.mean((p - y) ** 2), ((p[B] - y[B]) ** 2).mean(1))
    else:
        out["MAE"] = (np.mean(np.abs(p - y)), np.abs(p[B] - y[B]).mean(1))
        out["rho"] = (spearman(y, p), spearman(y[B], p[B]))
        if tname.startswith("log(PAPi)"):
            P, Q = np.exp(y), np.exp(p)
            out["MAE_PAPi_scale"] = (np.mean(np.abs(Q - P)), np.abs(Q[B] - P[B]).mean(1))
    return out


def run(analysis, df, tname, models, vcol="vpaced", col=None, pairs=(("E", "B"),), cohort=""):
    res = {}
    for m in models:
        sub, y, p, li, binary, names = fit(df, tname, m, vcol, col)
        res[m] = (sub, y, p, binary)
        for pid, yy, pp, l_ in zip(sub.patient_id, y, p, li):
            preds.append(dict(analysis=analysis, target=tname, model=m, patient_id=pid, y=yy, pred=pp, lam=GRID[l_]))
    sub, y, _, binary = res[models[0]]
    B = boot_idx(len(y), 2000, y if binary else None)
    cohorts.append(dict(analysis=analysis, cohort=cohort, target=tname, n=len(y), positives=int(y.sum()) if binary else None,
                        patients=";".join(sub.patient_id)))
    blocks = {m: metric_block(res[m][1], res[m][2], binary, tname, B) for m in models}
    for m in models:
        for k, (est, dist) in blocks[m].items():
            lo, hi = pct_ci(dist)
            metrics.append(dict(analysis=analysis, cohort=cohort, target=tname, model=m, n=len(y), metric=k, est=est, lo=lo, hi=hi))
    for a, b in pairs:
        for k in blocks[a]:
            if k == "Brier":
                continue
            ea, da = blocks[a][k]; eb, db = blocks[b][k]
            # sign: positive = `a` better. AUROC/rho: a - b; MAE: b - a
            if k.startswith("MAE"):
                est, dist = eb - ea, db - da
            else:
                est, dist = ea - eb, da - db
            lo, hi = pct_ci(dist)
            deltas.append(dict(analysis=analysis, cohort=cohort, target=tname, contrast=f"{a} vs {b}", metric=k, delta=est,
                               lo=lo, hi=hi, p_one_sided=float(np.mean(dist <= 0)), n=len(y)))
    return res


main = {}
for t in TARGETS:  # primary cohort, B / E / E2 (E2 vs E is S1b)
    main[t] = run("main", prim, t, ["B", "E", "E2"], pairs=(("E", "B"), ("E2", "E"), ("E2", "B")), cohort="primary n=37")
for t in TARGETS:  # S1 lead II cohort
    run("S1_leadII", l2, t, ["B", "E2"], pairs=(("E2", "B"),), cohort="lead II n=61")
for t in PRIMARY:
    run("S3_zhao2018", prim[~prim.patient_id.isin(zfail)].reset_index(drop=True), t, ["B", "E"], cohort="primary minus zhao2018 fails")
    run("S4_no_inotrope", prim[~prim.patient_id.eq("TRM163")].reset_index(drop=True), t, ["B", "E"], cohort="primary minus TRM163")
    run("S5a_no_VBiV_read", prim[~prim.patient_id.isin(s5a)].reset_index(drop=True), t, ["B", "E"], cohort="primary minus read V/BiV")
    run("S5b_uncertain_paced", prim, t, ["B", "E"], vcol="vpaced_sens", cohort="primary, vpaced_sens")
for t in ["CI<2.2", "CI<1.8", "CI"]:
    run("S6_mosteller", prim, t, ["B", "E"], col="CI_mosteller", cohort="primary, Mosteller CI")
run("S8_TRM246_raw", prim, "log(PAPi)", ["B", "E"], col="log_PAPi_S8", cohort="primary, TRM246 raw PA")

# ---- S7: Wang contextual comparison (E ridge only)
s7 = []
for ref in ["CI_wang_ref", "CO_wang_ref"]:
    sub, y, p, li, _, _ = fit(prim, "CI", "E", col=ref)
    for pid, yy, pp, l_ in zip(sub.patient_id, y, p, li):
        preds.append(dict(analysis="S7_wang", target=ref, model="E", patient_id=pid, y=yy, pred=pp, lam=GRID[l_]))
    groups = {"All": np.ones(len(sub), bool), "CO < 6": sub.CO_wang_ref.values < 6,
              "CI < 2.2": sub.CI_wang_ref.values < 2.2, "CI < 1.8": sub.CI_wang_ref.values < 1.8}
    for g, m in groups.items():
        yy, pp = y[m], p[m]; diff = pp - yy; Bg = boot_idx(len(yy), 2000)
        rmse = np.sqrt(np.mean(diff ** 2)); rmse_b = np.sqrt(((pp[Bg] - yy[Bg]) ** 2).mean(1))
        r = pearson(yy, pp); r_b = pearson(yy[Bg], pp[Bg])
        s7.append(dict(target=ref, subgroup=g, n=int(m.sum()), RMSE=rmse, RMSE_lo=pct_ci(rmse_b)[0], RMSE_hi=pct_ci(rmse_b)[1],
                       RMSE_pct=100 * rmse / yy.mean(), PCC=r, PCC_lo=pct_ci(r_b)[0], PCC_hi=pct_ci(r_b)[1],
                       bias=diff.mean(), LoA_lo=diff.mean() - 1.96 * diff.std(ddof=1), LoA_hi=diff.mean() + 1.96 * diff.std(ddof=1),
                       ref_mean=yy.mean(), pred_sd=pp.std(ddof=1), ref_sd=yy.std(ddof=1)))

# ---- calibration (D31.7, descriptive): main analysis, binary targets
cal = []
for t in ["CI<2.2", "CPO<0.8", "CI<1.8"]:
    for m in ["B", "E", "E2"]:
        sub, y, p, _ = main[t][m]
        a, s = calib(y, p)
        order = np.argsort(np.argsort(p, kind="stable"), kind="stable"); tert = (order * 3) // len(p)
        row = dict(target=t, model=m, n=len(y), cal_intercept=a, cal_slope=s, mean_pred=p.mean(), obs_rate=y.mean())
        for k in range(3):
            row[f"bin{k+1}_n"] = int((tert == k).sum()); row[f"bin{k+1}_pred"] = p[tert == k].mean(); row[f"bin{k+1}_obs"] = y[tert == k].mean()
        cal.append(row)

pd.DataFrame(preds).to_csv(OUT / "predictions.csv", index=False)
pd.DataFrame(metrics).to_csv(OUT / "metrics.csv", index=False)
pd.DataFrame(deltas).to_csv(OUT / "deltas.csv", index=False)
pd.DataFrame(s7).to_csv(OUT / "s7_wang.csv", index=False)
pd.DataFrame(cal).to_csv(OUT / "calibration.csv", index=False)
pd.DataFrame(cohorts).to_csv(OUT / "cohorts.csv", index=False)
print(pd.DataFrame(cohorts)[["analysis", "target", "n", "positives"]].to_string())
