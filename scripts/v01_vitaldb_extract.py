"""VitalDB: per-case anchors (every 5 min), labels and ECG/ABP window features, per protocol_vitaldb.md §2-3.
  ECG  : 2 min of SNUADC/ECG_II (+ECG_V5 as second lead) ending at anchor t, native 500 Hz, mimic_ecg.ecg_features
  ABP  : SNUADC/ART over the same window, mimic_ecg.abp_features (fs=500)
  HR   : median Solar8000/HR over the ECG window (baseline B)
  CO   : median Vigilance/CO over [t+60, t+360] s (lagged); co_nolag over [t-120, t+180] s (S1)
  MBP  : median Solar8000/ART_MBP over [t+60, t+360] s (for CPO = CO*MBP/451)
  PAPi : (median PA_SBP - median PA_DBP) / median CVP over [t-60, t+60] s
Plausibility rules (from m03, unchanged) are applied here; invalid labels become NaN.
Analysis cases run only once protocol_vitaldb.md is frozen (header guard). Resumable: one CSV per case.
Usage: .venv/Scripts/python -I scripts/v01_vitaldb_extract.py pilot|analysis [n_procs]
"""
import os
for v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[v] = "1"
import sys, time, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from multiprocessing import Pool
import numpy as np
import pandas as pd

FS = 500; STEP = 300; ECG_S = 120
WAVES = ["SNUADC/ECG_II", "SNUADC/ECG_V5", "SNUADC/ART"]
NUMS = ["Solar8000/HR", "Vigilance/CO", "Solar8000/ART_MBP", "Solar8000/PA_SBP", "Solar8000/PA_DBP", "Solar8000/CVP"]
OUT = Path("outputs/vitaldb/cases")


def med(x, a, b):
    s = x[max(a, 0):max(b, 0)]
    return float(np.nanmedian(s)) if np.isfinite(s).any() else np.nan


def case(cid):
    warnings.filterwarnings("ignore")
    import vitaldb
    from mimic_ecg import ecg_features, abp_features
    f = OUT / f"{cid}.csv"
    if f.exists():
        return f"skip {cid}"
    for a in range(4):
        try:
            vf = vitaldb.VitalFile(int(cid), WAVES + NUMS + ["SNUADC/CVP"]); break
        except Exception as ex:
            err = repr(ex)[:120]; time.sleep(2 ** a)
    else:
        return f"fail {cid} {err}"
    W = vf.to_numpy(WAVES, 1 / FS).astype(np.float32)
    N = {n: vf.to_numpy([n], 1)[:, 0].astype(np.float64) for n in NUMS}
    if not np.isfinite(N["Solar8000/CVP"]).any():  # fallback: mean of the CVP waveform per second
        cw = vf.to_numpy(["SNUADC/CVP"], 1 / FS)[:, 0]
        m = len(cw) // FS
        with np.errstate(all="ignore"):
            N["Solar8000/CVP"] = np.nanmean(cw[:m * FS].reshape(m, FS), 1)
        N["cvp_src"] = "SNUADC"
    T = min(len(W) // FS, len(N["Solar8000/HR"]))
    rows = []
    for t in range(ECG_S, T - 360, STEP):
        w = W[(t - ECG_S) * FS:t * FS]
        r = {"caseid": cid, "t_s": t}
        try:
            r.update(ecg_features(w[:, :2], ["II", "V"], fs_in=FS))
        except Exception as e:
            r.update(ecg_ok=0, ecg_err=repr(e)[:80])
        art = w[:, 2].astype(np.float64)
        if np.isfinite(art).mean() > 0.95:
            try:
                r.update(abp_features(pd.Series(art).interpolate(limit_direction="both").values, fs=FS))
            except Exception:
                r["abp_ok"] = 0
            if r.get("abp_ok") and not (20 <= r.get("mbp", np.nan) <= 200 and r.get("sbp", np.nan) < 300):
                r["abp_ok"] = 0  # signal-QC rule set on pilot cases (flush/zeroing artifacts), D33
        else:
            r["abp_ok"] = 0
        r["hr_num"] = med(N["Solar8000/HR"], t - ECG_S, t)
        co = med(N["Vigilance/CO"], t + 60, t + 360); co0 = med(N["Vigilance/CO"], t - 120, t + 180)
        r["co"] = co if 1 <= co <= 15 else np.nan
        r["co_nolag"] = co0 if 1 <= co0 <= 15 else np.nan
        mb = med(N["Solar8000/ART_MBP"], t + 60, t + 360); r["mbp_lab"] = mb if 30 <= mb <= 200 else np.nan  # D33
        ps, pd_, cv = (med(N[k], t - 60, t + 60) for k in ("Solar8000/PA_SBP", "Solar8000/PA_DBP", "Solar8000/CVP"))
        ok = (10 <= ps <= 120) and (2 <= pd_ <= 60) and (ps - pd_ >= 5) and (1 <= cv <= 30)
        r["papi"] = (ps - pd_) / cv if ok else np.nan
        r["cvp_src"] = N.get("cvp_src", "Solar8000")
        rows.append(r)
    tmp = f.with_suffix(".tmp")
    pd.DataFrame(rows).to_csv(tmp, index=False); tmp.replace(f)
    return f"ok {cid} anchors={len(rows)}"


if __name__ == "__main__":
    role = sys.argv[1]; assert role in ("pilot", "analysis")
    if role == "analysis":
        hdr = Path("protocol_vitaldb.md").read_text(encoding="utf-8").splitlines()[0]
        assert "FROZEN" in hdr, "protocol_vitaldb.md is not frozen: analysis-case labels may not be read yet"
    OUT.mkdir(parents=True, exist_ok=True)
    C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = C.caseid[C.role == role].tolist()
    t0 = time.time()
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 3) as p:
        for i, msg in enumerate(p.imap_unordered(case, ids)):
            print(f"[{i + 1}/{len(ids)} {time.time() - t0:.0f}s] {msg}", flush=True)
