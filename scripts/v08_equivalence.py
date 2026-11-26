"""A2.4 (protocol_addendum_v2.md): equivalence summary of key contrasts against the SESOI (A2.0).
Classification (95% two-sided CI of the improvement, positive = ECG better):
  benefit shown  : lower bound > 0
  benefit ruled out (at SESOI): upper bound < SESOI
  inconclusive   : otherwise.   No SESOI was prespecified for AUROC / Brier: those are classed 'shown' or 'not shown'.
All values are read from the committed result CSVs (no transcription).
Usage: .venv/Scripts/python -I scripts/v08_equivalence.py
"""
import numpy as np
import pandas as pd

SESOI = {"CO MAE (L/min)": 0.10, "log(PAPi) MAE": 0.05, "trend/change r": 0.10, "direction accuracy": 0.05}
rows = []


def add(study, status, contrast, metric, d, lo, hi):
    s = SESOI.get(metric)
    if lo > 0:
        cls = "benefit shown"
    elif s is not None and hi < s:
        cls = "benefit ruled out"
    else:
        cls = "inconclusive" if s is not None else "not shown (no SESOI)"
    rows.append(dict(study=study, status=status, contrast=contrast, metric=metric, delta=d, lo=lo, hi=hi, SESOI=s, classification=cls))


# SCG-RHC
P = pd.read_csv("outputs/phase1/deltas.csv")
q = P[(P.analysis == "main") & (P.target == "log(PAPi)") & (P.contrast == "E vs B") & (P.metric == "MAE")].iloc[0]
add("SCG-RHC", "prespecified primary", "E vs B", "log(PAPi) MAE", q.delta, q.lo, q.hi)
L = pd.read_csv("outputs/phase1/a2_lpo_contrasts.csv")
for _, r in L[(L.contrast == "E vs B") | ((L.cohort == "leadII") & (L.contrast == "E2 vs B"))].iterrows():
    if r.metric in ("AUROC_LPO", "Brier improvement"):
        add("SCG-RHC", f"post hoc A2.3 ({r.cohort})", f"{r.contrast} {r.target}", r.metric, r.delta, r.lo, r.hi)
# MIMIC-III
T = pd.read_csv("outputs/mimic3/test_contrasts.csv")
for _, r in T[T.primary].iterrows():
    add("MIMIC-III test", "prespecified (D34)", f"ECG vs HR_lin", f"{'CO MAE (L/min)' if r.target == 'CO' else 'log(PAPi) MAE'}", r.dMAE, r.dMAE_lo, r.dMAE_hi)
    add("MIMIC-III test", "prespecified (D34)", f"ECG vs HR_lin ({r.target})", "trend/change r", r.d_trend_r, r.dtr_lo, r.dtr_hi)
Lad = pd.read_csv("outputs/mimic3/a2_ladder_contrasts.csv")
for _, r in Lad[Lad.contrast == "L4 full ECG vs L2 HR ECG"].iterrows():
    if r.analysis in ("CO ladder", "log(PAPi) ladder"):
        tgt = r.analysis.split()[0]
        add("MIMIC-III test", "post hoc A2.2", f"full ECG vs ECG-HR, same learner", "CO MAE (L/min)" if tgt == "CO" else "log(PAPi) MAE", r.dMAE, r.dMAE_lo, r.dMAE_hi)
        add("MIMIC-III test", "post hoc A2.2", f"full ECG vs ECG-HR, same learner ({tgt})", "trend/change r", r.dtrend_r, r.dtrend_r_lo, r.dtrend_r_hi)
# VitalDB
A = pd.read_csv("outputs/vitaldb/analysis_contrasts.csv")
for t in ["CO", "log(PAPi)"]:
    r = A[(A.target == t) & (A.contrast == "E-B")].iloc[0]
    add("VitalDB", "prespecified primary (retrospective)", f"E vs B ({t})", "trend/change r", r.delta_r, r.lo, r.hi)
H = pd.read_csv("outputs/vitaldb/posthoc_time_contrasts.csv")
r = H[(H.target == "CO") & (H.contrast == "E+T-T")].iloc[0]
add("VitalDB", "post hoc (retrospective)", "E+T vs T (CO)", "trend/change r", r.delta_r, r.lo, r.hi)
R = pd.read_csv("outputs/vitaldb/a2_realtime_contrasts.csv")
mm = {"change_r": "trend/change r", "MAE (improvement)": None, "direction_acc": "direction accuracy"}
for _, r in R[(R.contrast == "T+HR+ECG vs T+HR") & R.target.isin(["CO", "log(PAPi)", "CPO"])].iterrows():
    if r.metric == "MAE_eq (improvement)":
        continue
    m = mm[r.metric] or ("CO MAE (L/min)" if r.target == "CO" else "log(PAPi) MAE" if r.target == "log(PAPi)" else "CPO MAE (W)")
    add("VitalDB", "post hoc A2.1 (real-time)", f"T+HR+ECG vs T+HR ({r.target})", m, r.delta, r.lo, r.hi)
E = pd.DataFrame(rows)
E.to_csv("outputs/a2_equivalence.csv", index=False)
pd.set_option("display.width", 240); pd.set_option("display.max_colwidth", 60)
print("A2.4 equivalence summary (improvement, positive = ECG better)")
print(E.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
