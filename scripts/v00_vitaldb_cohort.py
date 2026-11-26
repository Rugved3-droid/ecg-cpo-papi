"""VitalDB cohort from METADATA ONLY (track lists + case table; no signal values are read).
Cohort: cases with Vigilance/CO (PA-catheter continuous thermodilution) and SNUADC/ECG_II (500 Hz).
Flags PAPi eligibility (Solar8000/PA_SBP + a CVP track) and picks 3 pilot cases (seed 20261125) that are used
only for pipeline engineering and are excluded from every analysis.
Usage: .venv/Scripts/python -I scripts/v00_vitaldb_cohort.py
"""
import urllib.request
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 20261125
RAW = Path("data_raw/vitaldb_meta"); RAW.mkdir(parents=True, exist_ok=True)
OUT = Path("outputs/vitaldb"); OUT.mkdir(parents=True, exist_ok=True)
for name in ("trks", "cases"):
    f = RAW / f"{name}.csv.gz"
    if not f.exists():
        urllib.request.urlretrieve(f"https://api.vitaldb.net/{name}", f)
t = pd.read_csv(RAW / "trks.csv.gz"); c = pd.read_csv(RAW / "cases.csv.gz")
has = lambda tn: set(t.caseid[t.tname == tn])
cohort = sorted(has("Vigilance/CO") & has("SNUADC/ECG_II"))
k = c[c.caseid.isin(cohort)][["caseid", "subjectid", "age", "sex", "height", "weight", "department", "optype", "opname",
                                "casestart", "caseend"]].copy()
assert k.subjectid.is_unique, "one case per patient assumed"
k["has_V5"] = k.caseid.isin(has("SNUADC/ECG_V5")).astype(int)
k["has_ART"] = k.caseid.isin(has("SNUADC/ART")).astype(int)
k["has_MBP"] = k.caseid.isin(has("Solar8000/ART_MBP")).astype(int)
k["has_PA"] = k.caseid.isin(has("Solar8000/PA_SBP") & has("Solar8000/PA_DBP")).astype(int)
k["has_CVP"] = k.caseid.isin(has("Solar8000/CVP") | has("SNUADC/CVP")).astype(int)
k["papi_eligible"] = k.has_PA & k.has_CVP
pilot = np.random.default_rng(SEED).choice(k.caseid.values, 3, replace=False)
k["role"] = np.where(k.caseid.isin(pilot), "pilot", "analysis")
k.to_csv(OUT / "cohort.csv", index=False)
a = k[k.role == "analysis"]
print(f"cohort {len(k)} cases / {k.subjectid.nunique()} patients; pilot {sorted(pilot.tolist())}")
print(f"analysis: CO {len(a)}, PAPi-eligible {int(a.papi_eligible.sum())}, V5 {int(a.has_V5.sum())}, ART {int(a.has_ART.sum())}")
