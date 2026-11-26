"""POST HOC (not in protocol_vitaldb.md v1.0): is the E trending signal for CO explained by elapsed surgical time?
Protocol §10 requires confounders be ruled out before any mechanistic reading of a positive result; this is that check.
  T    : GBM on elapsed time (t_s) deviation only (a 'clock' model)
  E+T  : E features + elapsed time
Also: per-patient correlation of HR with CO (to explain the negative pooled r of baseline B).
Same LOPO / demeaning / bootstrap as v02. Usage: .venv/Scripts/python -I scripts/v03_vitaldb_posthoc_time.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import v02_vitaldb_models as V

V.MODELS["T"] = (["t_s"], "gbm"); V.MODELS["E+T"] = (V.ECG + ["t_s"], "gbm")
C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = set(C.caseid[C.role == "analysis"])
D = pd.concat([pd.read_csv(f) for f in Path("outputs/vitaldb/cases").glob("*.csv") if int(f.stem) in ids], ignore_index=True)
D["log_papi"] = np.log(D.papi); D["cpo"] = D.co * D.mbp_lab / 451
rng = np.random.default_rng(V.SEED); res, dl = [], []
for name, col in [("CO", "co"), ("CPO", "cpo")]:
    rows, bs = V.run_target(D, name, col, ["B", "E", "T", "E+T"], rng); res += rows
    rr = {r["model"]: r["trend_r"] for r in rows}
    for a, b in [("E", "T"), ("E+T", "T"), ("T", "B")]:
        o, lo, hi, p = V.delta(bs, a, b, rr[a], rr[b]); dl.append(dict(target=name, contrast=f"{a}-{b}", delta_r=o, lo=lo, hi=hi, p=p))
df = D[np.isfinite(D.co) & (D.ecg_ok == 1)]
n = df.groupby("caseid").size(); df = df[df.caseid.isin(n[n >= V.MIN_ANCH].index)]
hc = df.groupby("caseid").apply(lambda q: q.hr_ecg.corr(q.co))
pd.set_option("display.width", 220)
print("POST HOC"); print(pd.DataFrame(res).round(3).to_string(index=False)); print(); print(pd.DataFrame(dl).round(4).to_string(index=False))
print(f"\nper-patient r(HR, CO): median {hc.median():.3f}, IQR {hc.quantile(.25):.3f} to {hc.quantile(.75):.3f}, positive in {(hc > 0).mean():.0%}")
pd.DataFrame(res).to_csv("outputs/vitaldb/posthoc_time_results.csv", index=False)
pd.DataFrame(dl).to_csv("outputs/vitaldb/posthoc_time_contrasts.csv", index=False)
