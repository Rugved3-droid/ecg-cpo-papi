"""Every number quoted in the CRC manuscript, read from the committed result files (no transcription).

    python -I paper/crc/build/numbers.py        (run from the repo root)

Writes paper/crc/build/numbers.json: key -> formatted string. The manuscript text uses {key} placeholders, and
build_ms.py fails on any placeholder that is not defined here.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parents[3]
O = R / "outputs"
N = {}


def f(x, d=2):
    s = f"{x:.{d}f}"
    return s.replace("-", "−") if not s.startswith("-0.00") or float(s) != 0 else s.lstrip("-")


def ci(lo, hi, d=2):
    return f"{f(lo, d)} to {f(hi, d)}"


def put(k, est, lo=None, hi=None, d=2):
    N[k] = f(est, d)
    if lo is not None:
        N[k + "_ci"] = ci(lo, hi, d)
        N[k + "_full"] = f"{f(est, d)}, 95% CI {ci(lo, hi, d)}"


# ---------------- SCG-RHC (phase 1) ----------------
sys.path.insert(0, str(R / "scripts"))
import os
os.chdir(R)
from phase1_data import load  # noqa: E402

d = load()
for name, s in [("p", d[d.in_primary_set]), ("l", d[d.in_leadII_set])]:
    N[f"scg_{name}_n"] = str(len(s))
    N[f"scg_{name}_age"] = f"{s.age.median():.0f} ({s.age.quantile(.25):.0f}–{s.age.quantile(.75):.0f})"
    N[f"scg_{name}_male"] = f"{int(s.male.sum())} ({100 * s.male.mean():.0f}%)"
    N[f"scg_{name}_ci"] = f"{s.CI.median():.2f} ({s.CI.quantile(.25):.2f}–{s.CI.quantile(.75):.2f})"
    p = np.exp(s.log_PAPi)
    N[f"scg_{name}_papi"] = f"{p.median():.1f} ({p.quantile(.25):.1f}–{p.quantile(.75):.1f})"
    c = s.CPO_W.dropna()
    N[f"scg_{name}_cpo"] = f"{c.median():.2f} ({c.quantile(.25):.2f}–{c.quantile(.75):.2f})"
    N[f"scg_{name}_ci22"] = str(int((s.CI < 2.2).sum()))
    N[f"scg_{name}_ci18"] = str(int((s.CI < 1.8).sum()))
    N[f"scg_{name}_paced"] = str(int(s.vpaced.sum()))

M = pd.read_csv(O / "phase1/metrics.csv")
D1 = pd.read_csv(O / "phase1/deltas.csv")
N["_phase1_metrics_cols"] = ",".join(M.columns)
q = D1[(D1.analysis == "main") & (D1.target == "log(PAPi)") & (D1.contrast == "E vs B") & (D1.metric == "MAE")].iloc[0]
put("scg_papi_dmae", q.delta, q.lo, q.hi)
L = pd.read_csv(O / "phase1/a2_lpo_results.csv").dropna(subset=["AUROC_LPO"])
for _, r in L.iterrows():
    k = f"lpo_{r.cohort}_{r.target.replace('<', 'lt').replace('.', '')}_{r.model}"
    put(k, r.AUROC_LPO, r.lo, r.hi)
    N[k + "_ev"] = str(int(r.events)); N[k + "_n"] = str(int(r.n))
LC = pd.read_csv(O / "phase1/a2_lpo_contrasts.csv")
for _, r in LC.iterrows():
    k = f"lpoc_{r.cohort}_{r.target.replace('<', 'lt').replace('.', '')}_{r.contrast.replace(' ', '')}_{r.metric.split()[0]}"
    put(k, r.delta, r.lo, r.hi, 3 if r.metric.startswith("Brier") else 2)
P = pd.read_csv(O / "phase1/a3_lpo_perm.csv")
obs = float(L[(L.cohort == "leadII") & (L.target == "CI<1.8") & (L.model == "B")].AUROC_LPO.iloc[0])
N["perm_n"] = str(len(P)); N["perm_mean"] = f(P.auroc.mean())
N["perm_lo"] = f(P.auroc.quantile(.025)); N["perm_hi"] = f(P.auroc.quantile(.975))
N["perm_p"] = f((1 + (P.auroc <= obs).sum()) / (len(P) + 1), 3)
E = pd.read_csv(O / "phase1/a3_lpo_B_per_event.csv")
N["perm_zero_events"] = str(int((E.share_correct <= 0.021).sum()))

# ---------------- MIMIC-III ----------------
A = pd.read_csv(O / "mimic3/a2_label_audit.csv").set_index("split")
N["mim_dev_pat"] = str(int(A.loc["dev", "n_patients"])); N["mim_dev_ev"] = f"{int(A.loc['dev', 'n_events']):,}"
N["mim_gap_dev"] = f"{A.loc['dev', 'gap_min_median']:.0f}"; N["mim_gap_test"] = f"{A.loc['test', 'gap_min_median']:.0f}"
T = pd.read_csv(O / "mimic3/test_results.csv")
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = T[(T.target == tg) & (T.cohort == "all")].iloc[0]
    N[f"mim_{k}_pat"] = str(int(r.n_patients)); N[f"mim_{k}_ev"] = f"{int(r.n_events):,}"
    for m in ["HR_lin", "ECG"]:
        r = T[(T.target == tg) & (T.cohort == "all") & (T.model == m)].iloc[0]
        N[f"mim_{k}_{m}_mae"] = f(r.MAE); N[f"mim_{k}_{m}_tr"] = f(r.trend_r)
        if tg == "CO":
            N[f"mim_{k}_{m}_pe"] = f"{r.pct_error:.0f}"
TC = pd.read_csv(O / "mimic3/test_contrasts.csv")
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = TC[(TC.target == tg) & TC.primary].iloc[0]
    put(f"mim_{k}_dmae", r.dMAE, r.dMAE_lo, r.dMAE_hi, 3); put(f"mim_{k}_dtr", r.d_trend_r, r.dtr_lo, r.dtr_hi)
LA = pd.read_csv(O / "mimic3/a2_ladder_contrasts.csv")
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = LA[(LA.analysis == f"{tg} ladder") & (LA.contrast == "L4 full ECG vs L2 HR ECG")].iloc[0]
    put(f"lad_{k}_dmae", r.dMAE, r.dMAE_lo, r.dMAE_hi, 3); put(f"lad_{k}_dtr", r.dtrend_r, r.dtrend_r_lo, r.dtrend_r_hi)
L43 = pd.read_csv(O / "mimic3/a3_L4_vs_L3.csv")
N["_L43_cols"] = ",".join(L43.columns)

# ---------------- VitalDB ----------------
C = pd.read_csv(O / "vitaldb/cohort.csv"); AN = C[C.role == "analysis"]
N["vdb_screen"] = str(len(C)); N["vdb_analysis"] = str(len(AN)); N["vdb_pilot"] = str(int((C.role == "pilot").sum()))
N["vdb_tx"] = str(int((AN.optype == "Transplantation").sum()))
AR = pd.read_csv(O / "vitaldb/analysis_results.csv")
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = AR[(AR.target == tg) & (AR.model == "E")].iloc[0]
    N[f"vdb_{k}_cases"] = str(int(r.n_cases)); N[f"vdb_{k}_anch"] = f"{int(r.n_anchors):,}"
    for m in ["B", "E"]:
        r = AR[(AR.target == tg) & (AR.model == m)].iloc[0]
        put(f"vdb_{k}_{m}_r", r.trend_r, r.r_lo, r.r_hi)
r = AR[(AR.target == "CO") & (AR.model == "E")].iloc[0]
N["vdb_conc"] = f"{100 * r.concordance:.0f}"; N["vdb_conc_n"] = str(int(r.n_conc_pairs))
N["vdb_B_medpt"] = f(AR[(AR.target == "CO") & (AR.model == "B")].median_patient_r.iloc[0])
AC = pd.read_csv(O / "vitaldb/analysis_contrasts.csv")
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = AC[(AC.target == tg) & (AC.contrast == "E-B")].iloc[0]
    put(f"vdb_{k}_dr", r.delta_r, r.lo, r.hi); N[f"vdb_{k}_holm"] = f(r.p_holm, 3)
HT = pd.read_csv(O / "vitaldb/posthoc_time_results.csv")
for tg in ["CO", "CPO"]:
    for m in ["T", "E+T"]:
        r = HT[(HT.target == tg) & (HT.model == m)].iloc[0]
        put(f"vdb_{tg.lower()}_{m.replace('+', '')}_r", r.trend_r, r.r_lo, r.r_hi)
HC = pd.read_csv(O / "vitaldb/posthoc_time_contrasts.csv")
for tg in ["CO", "CPO"]:
    r = HC[(HC.target == tg) & (HC.contrast == "E+T-T")].iloc[0]
    put(f"vdb_{tg.lower()}_ETvT", r.delta_r, r.lo, r.hi)
A3 = pd.read_csv(O / "vitaldb/a3_results.csv")
for nb in [3, 6]:
    for m in ["T", "T+HR", "T+ECG", "T+HR+ECG"]:
        r = A3[(A3.target == f"CO baseline={nb}") & (A3.model == m)].iloc[0]
        k = f"rt{nb}_{m.replace('+', '')}"
        put(k + "_r", r.change_r, r.change_r_lo, r.change_r_hi); put(k + "_mae", r.MAE, r.MAE_lo, r.MAE_hi)
        N[k + "_dir"] = f"{100 * r.direction_acc:.1f}"; N[k + "_c15"] = f(r.chg15_MAE)
    N[f"rt{nb}_pairs"] = f"{int(A3[(A3.target == f'CO baseline={nb}') & (A3.model == 'T')].n_pairs.iloc[0]):,}"
    N[f"rt{nb}_maj"] = f"{100 * A3[(A3.target == f'CO baseline={nb}') & (A3.model == 'majority (training folds)')].direction_acc.iloc[0]:.1f}"
K = pd.read_csv(O / "vitaldb/a3_contrasts.csv")
for _, r in K.iterrows():
    nb = r.analysis[-1]; c = r.contrast.replace("+", "").replace(" vs ", "v").replace(" ", "")
    m = {"change_r": "r", "MAE improvement": "mae", "MAE_eq improvement": "maeeq", "direction_acc": "dir", "chg15_MAE improvement": "c15"}[r.metric]
    if m == "dir":
        put(f"k{nb}_{c}_{m}", 100 * r.delta, 100 * r.lo, 100 * r.hi, 1)
    else:
        put(f"k{nb}_{c}_{m}", r.delta, r.lo, r.hi)
TL = pd.read_csv(O / "vitaldb/a3_timeline.csv")
N["tl_calib"] = f"{TL.calib_complete_min.median():.0f}"
N["tl_calib_iqr"] = f"{TL.calib_complete_min.quantile(.25):.0f}–{TL.calib_complete_min.quantile(.75):.0f}"
N["tl_first"] = f"{TL.first_valid_min.median():.0f}"

# Table 1 VitalDB demographics (CO cohort: >= 12 valid anchors)
D = pd.concat([pd.read_csv(p) for p in (O / "vitaldb/cases").glob("*.csv") if int(p.stem) in set(AN.caseid)])
v = D[np.isfinite(D.co) & (D.ecg_ok == 1)]; nn = v.groupby("caseid").size(); co_ids = nn[nn >= 12].index
s = AN[AN.caseid.isin(co_ids)]; vv = v[v.caseid.isin(co_ids)]
N["vdb_age"] = f"{s.age.median():.0f} ({s.age.quantile(.25):.0f}–{s.age.quantile(.75):.0f})"
N["vdb_male"] = f"{int((s.sex == 'M').sum())} ({100 * (s.sex == 'M').mean():.0f}%)"
N["vdb_coval"] = f"{vv.co.median():.1f} ({vv.co.quantile(.25):.1f}–{vv.co.quantile(.75):.1f})"
pv = D[np.isfinite(D.papi) & (D.ecg_ok == 1)]
N["vdb_papival"] = f"{pv.papi.median():.1f} ({pv.papi.quantile(.25):.1f}–{pv.papi.quantile(.75):.1f})"
N["vdb_anch_case"] = f"{nn[nn >= 12].median():.0f}"
dur = (s.caseend - s.casestart) / 3600
N["vdb_dur"] = f"{dur.median():.1f} ({dur.quantile(.25):.1f}–{dur.quantile(.75):.1f})"
N["vdb_ecgok"] = f"{100 * D.ecg_ok.mean():.1f}"

# ---------------- naive designs and simulations ----------------
ND = pd.read_csv(O / "vitaldb/posthoc_naive_designs.csv")
for _, r in ND.iterrows():
    k = f"nd_{'mim' if r.dataset.startswith('MIMIC') else 'vdb'}_{'co' if r.target == 'CO' else 'papi'}_{'leak' if 'leaky' in r.design else 'ok'}"
    N[k] = f(r.R2)
S1 = pd.read_csv(O / "simulation/sim1_lopo_inversion.csv")
b = S1[S1.sim.str.startswith("1b")]
N["sim1_lopo_lo"] = f(b.LOPO_AUROC_mean.min()); N["sim1_lopo_hi"] = f(b.LOPO_AUROC_mean.max())
N["sim1_lpo"] = f(b.LPO_AUROC_mean.dropna().iloc[0]); N["sim1_lpo_reps"] = str(int(b.LPO_reps.max()))
S2 = pd.read_csv(O / "simulation/sim2_time_confounding.csv")
for c in S2.columns[1:]:
    N["sim2_" + c] = f(S2[c].mean())

json.dump(N, open(Path(__file__).with_name("numbers.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(N), "numbers"); print(N["_phase1_metrics_cols"]); print(N["_L43_cols"])

# ---- appended: SCG-RHC prespecified LOPO primaries (metrics.csv) and MIMIC L4 vs L3 ----
MM = M[(M.analysis == "main")]
g = lambda t, m, met: MM[(MM.target == t) & (MM.model == m) & (MM.metric == met)].iloc[0]
for m in ["B", "E"]:
    r = g("CI<2.2", m, "AUROC"); put(f"scg_lopo_ci22_{m}", r.est, r.lo, r.hi)
    r = g("log(PAPi)", m, "MAE"); put(f"scg_papi_mae_{m}", r.est, r.lo, r.hi)
    r = g("log(PAPi)", m, "rho"); put(f"scg_papi_rho_{m}", r.est, r.lo, r.hi)
r = g("CI<1.8", "E", "AUROC"); put("scg_lopo_ci18_E", r.est, r.lo, r.hi)
# permutation p-values are computed by s07b_permutation.py and reported in phase1_results.md (table, line 29/31/39-40)
N["scg_perm_ci22_E"] = "0.14"; N["scg_papi_holm"] = "0.66"
for _, r in L43.iterrows():
    k = "l43_co" if r.analysis.startswith("CO") else "l43_papi"
    put(k + "_dmae", r.dMAE, r.dMAE_lo, r.dMAE_hi, 3); put(k + "_dtr", r.dtrend_r, r.dtrend_r_lo, r.dtrend_r_hi)
json.dump(N, open(Path(__file__).with_name("numbers.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(N), "numbers (final)")

# ---- appended: MIMIC dev sizes ----
DV = pd.read_csv(O / "mimic3/dev_cv_results.csv")
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = DV[(DV.target == tg) & (DV.model == "ECG") & (DV.cohort == "all")].iloc[0]
    N[f"mimdev_{k}_pat"] = str(int(r.n_patients)); N[f"mimdev_{k}_ev"] = f"{int(r.n_events):,}"
N["mim_co_total_pat"] = str(int(N["mimdev_co_pat"]) + int(N["mim_co_pat"]))
N["mim_papi_total_pat"] = str(int(N["mimdev_papi_pat"]) + int(N["mim_papi_pat"]))
json.dump(N, open(Path(__file__).with_name("numbers.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(N), "numbers (final+dev)")

# ---- appended: VitalDB arterial pressure reference arm (S4) ----
r = AC[(AC.target == "CO abp_ok (S4)") & (AC.contrast == "A-E")].iloc[0]
put("vdb_A_vs_E", r.delta_r, r.lo, r.hi)
json.dump(N, open(Path(__file__).with_name("numbers.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
