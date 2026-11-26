"""POST HOC, EXPLANATORY: what was the VitalDB ECG model tracking? Temperature, potassium, ionised calcium, surgical time.
Per anchor:
  temp : median Solar8000/BT over the ECG window, valid 30-42 C
  K, iCa : linear interpolation of the case's lab values (VitalDB labs, dt = s from case start), only when a lab value
           lies within 60 min on each side... (both neighbours within 60 min), else NaN; valid K 1.5-9 mmol/L, iCa 0.3-2 mmol/L
Analyses (CO, within-patient deviations, LOPO, same machinery as v02/v03):
  1. pooled within-patient r of ECG features (QTc, T amplitude, HR, QRS) with temp, K, iCa, time
  2. pooled within-patient r of the E model's predicted CO deviation with temp, K, iCa, time
  3. models: P (temp+K+iCa), P+T, E+P+T; contrast E+P+T vs P+T (does the ECG add beyond physiology and time?)
Usage: .venv/Scripts/python -I scripts/v05_vitaldb_posthoc_physiology.py [n_procs]
"""
import os
for v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[v] = "1"
import sys, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from multiprocessing import Pool
import numpy as np
import pandas as pd

TEMP_DIR = Path("outputs/vitaldb/temp")


def temp_case(cid):
    warnings.filterwarnings("ignore")
    import vitaldb
    f = TEMP_DIR / f"{cid}.csv"
    if f.exists():
        return
    x = vitaldb.VitalFile(int(cid), ["Solar8000/BT"]).to_numpy(["Solar8000/BT"], 1)[:, 0].astype(float)
    x[(x < 30) | (x > 42)] = np.nan
    A = pd.read_csv(f"outputs/vitaldb/cases/{cid}.csv", usecols=["t_s"])
    A["temp"] = [float(np.nanmedian(x[t - 120:t])) if np.isfinite(x[max(t - 120, 0):t]).any() else np.nan for t in A.t_s]
    A.to_csv(f, index=False)


def interp_lab(t, lt, lv, gap=3600):
    out = np.full(len(t), np.nan)
    if len(lt) == 0:
        return out
    o = np.argsort(lt); lt, lv = lt[o], lv[o]
    j = np.searchsorted(lt, t)
    for i, (tt, jj) in enumerate(zip(t, j)):
        if 0 < jj < len(lt) and tt - lt[jj - 1] <= gap and lt[jj] - tt <= gap:
            a, b = lt[jj - 1], lt[jj]
            out[i] = lv[jj - 1] + (lv[jj] - lv[jj - 1]) * ((tt - a) / (b - a) if b > a else 0)
        elif jj < len(lt) and lt[jj] == tt:
            out[i] = lv[jj]
    return out


def pooled_r(df, a, b):
    d = df[["caseid", a, b]].dropna()
    n = d.groupby("caseid")[a].transform("size"); d = d[n >= 5]
    x = d[a] - d.groupby("caseid")[a].transform("mean"); y = d[b] - d.groupby("caseid")[b].transform("mean")
    return float(np.corrcoef(x, y)[0, 1]), d.caseid.nunique(), len(d)


if __name__ == "__main__":
    import v02_vitaldb_models as V
    C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = sorted(C.caseid[C.role == "analysis"])
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p:
        list(p.imap_unordered(temp_case, ids))
    L = pd.read_csv("data_raw/vitaldb_meta/labs.csv.gz")
    parts = []
    for cid in ids:
        A = pd.read_csv(f"outputs/vitaldb/cases/{cid}.csv").merge(pd.read_csv(TEMP_DIR / f"{cid}.csv"), on="t_s")
        for lab, lo, hi in [("k", 1.5, 9), ("ica", 0.3, 2)]:
            l = L[(L.caseid == cid) & (L.name == lab) & L.result.between(lo, hi)]
            A[lab] = interp_lab(A.t_s.values, l.dt.values.astype(float), l.result.values.astype(float))
        parts.append(A)
    D = pd.concat(parts, ignore_index=True)
    D["log_papi"] = np.log(D.papi)
    print("POST HOC, EXPLANATORY")
    print(f"coverage among ecg_ok anchors with CO: temp {D.loc[D.ecg_ok.eq(1) & D.co.notna(), 'temp'].notna().mean():.2f}, "
          f"K {D.loc[D.ecg_ok.eq(1) & D.co.notna(), 'k'].notna().mean():.2f}, iCa {D.loc[D.ecg_ok.eq(1) & D.co.notna(), 'ica'].notna().mean():.2f}")
    ok = D[D.ecg_ok == 1]
    rows = []
    for feat in ["qtc_b", "qt_ms", "t_amp_II", "hr_ecg", "qrs_ms"]:
        for drv in ["temp", "k", "ica", "t_s", "co"]:
            r, nc, na = pooled_r(ok, feat, drv); rows.append(dict(ecg_feature=feat, driver=drv, within_r=r, n_cases=nc, n_anchors=na))
    F = pd.DataFrame(rows).pivot(index="ecg_feature", columns="driver", values="within_r")
    print("\n1. within-patient r, ECG feature vs driver"); print(F.round(3).to_string())
    # 2-3. CO models
    V.MODELS.update({"T": (["t_s"], "gbm"), "P": (["temp", "k", "ica"], "gbm"), "P+T": (["temp", "k", "ica", "t_s"], "gbm"),
                     "E+P+T": (V.ECG + ["temp", "k", "ica", "t_s"], "gbm")})
    df = D[np.isfinite(D.co) & (D.ecg_ok == 1)].copy()
    n = df.groupby("caseid").size(); df = df[df.caseid.isin(n[n >= V.MIN_ANCH].index)].copy()
    y = (df.co - df.groupby("caseid").co.transform("mean")).values
    pE = V.lopo(df, V.ECG, "gbm", y); df["pred_E"] = pE - pd.Series(pE).groupby(df.caseid.values).transform("mean").values
    print("\n2. within-patient r of E's predicted CO deviation with each driver")
    for drv in ["temp", "k", "ica", "t_s"]:
        r, nc, na = pooled_r(df, "pred_E", drv); print(f"   {drv:5s} r={r:.3f} (cases {nc}, anchors {na})")
    rng = np.random.default_rng(V.SEED)
    rws, bs = V.run_target(D, "CO", "co", ["E", "T", "P", "P+T", "E+P+T"], rng)
    rr = {r["model"]: r["trend_r"] for r in rws}
    print("\n3. CO trend r by model"); print(pd.DataFrame(rws)[["model", "n_cases", "n_anchors", "trend_r", "r_lo", "r_hi", "median_patient_r"]].round(3).to_string(index=False))
    for a, b in [("E+P+T", "P+T"), ("P", "B") if "B" in rr else ("P", "T"), ("E", "P")]:
        o, lo, hi, p = V.delta(bs, a, b, rr[a], rr[b]); print(f"   {a} - {b}: delta r {o:.3f} [{lo:.3f}, {hi:.3f}] p={p:.4f}")
    F.to_csv("outputs/vitaldb/posthoc_physiology_feature_r.csv"); pd.DataFrame(rws).to_csv("outputs/vitaldb/posthoc_physiology_models.csv", index=False)
