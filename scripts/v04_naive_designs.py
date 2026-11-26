"""POST HOC, ILLUSTRATIVE: how common shortcuts in AI-ECG validation manufacture an apparent hemodynamic signal.
Same ECG features and GBM hyperparameters as the pre-specified analyses; only the evaluation design changes.
  MIMIC-III dev : event-level random 5-fold CV (same patient in train and test) vs patient-grouped 5-fold CV
  VitalDB       : anchor-level random 5-fold CV vs leave-one-patient-out, absolute CO and log(PAPi)
  Naive inference: Spearman of ECG-model predictions with the label and its p-value treating events as independent,
                   vs the pre-specified comparison against a heart-rate model
Usage: .venv/Scripts/python -I scripts/v04_naive_designs.py
"""
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.model_selection import KFold, GroupKFold, LeaveOneGroupOut
import v02_vitaldb_models as V

warnings.filterwarnings("ignore")
SEED = 20261125
SEED_M = 20261124  # A2.2: MIMIC folds use the m06 seed so the grouped row matches m06 (D35)


def cv(X, y, g, splitter):
    p = np.full(len(y), np.nan)
    for tr, te in splitter.split(X, y, g):
        p[te] = V.gbm().fit(X[tr], y[tr]).predict(X[te])
    return p


def score(y, p, label):
    rho, pv = spearmanr(y, p)
    return dict(design=label, n=len(y), R2=1 - np.sum((p - y) ** 2) / np.sum((y - y.mean()) ** 2), MAE=np.mean(np.abs(p - y)),
                spearman=rho, naive_p=pv)


rows = []
# MIMIC-III dev
E = pd.read_csv("outputs/mimic3/dev_events.csv").merge(pd.read_csv("outputs/mimic3/dev_features.csv"), on="event_id")
for tgt, kind, f in [("CO", "CO", lambda v: v), ("log(PAPi)", "PAPi", np.log)]:
    d = E[(E.kind == kind) & E.hr_num.notna()].reset_index(drop=True)
    X, y, g = d[V.ECG].values.astype(float), f(d.y.values), d.patient.values
    for lab, sp in [("random event split (leaky)", KFold(5, shuffle=True, random_state=SEED_M)),
                    ("patient-grouped (correct)", GroupKFold(5, shuffle=True, random_state=SEED_M))]:
        rows.append(dict(dataset="MIMIC-III dev", target=tgt, **score(y, cv(X, y, g, sp), lab)))
# VitalDB analysis cases, absolute levels
C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = set(C.caseid[C.role == "analysis"])
D = pd.concat([pd.read_csv(f) for f in Path("outputs/vitaldb/cases").glob("*.csv") if int(f.stem) in ids], ignore_index=True)
D["log_papi"] = np.log(D.papi)
for tgt, col in [("CO", "co"), ("log(PAPi)", "log_papi")]:
    d = D[np.isfinite(D[col]) & (D.ecg_ok == 1)]
    n = d.groupby("caseid").size(); d = d[d.caseid.isin(n[n >= V.MIN_ANCH].index)].reset_index(drop=True)
    X, y, g = d[V.ECG].values.astype(float), d[col].values, d.caseid.values
    for lab, sp in [("random anchor split (leaky)", KFold(5, shuffle=True, random_state=SEED)),
                    ("leave-one-patient-out (correct)", LeaveOneGroupOut())]:
        rows.append(dict(dataset="VitalDB", target=tgt, **score(y, cv(X, y, g, sp), lab)))
R = pd.DataFrame(rows)
R.to_csv("outputs/vitaldb/posthoc_naive_designs.csv", index=False)
pd.set_option("display.width", 200)
print("POST HOC, ILLUSTRATIVE"); print(R.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
