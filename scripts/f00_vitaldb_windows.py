"""A4 (protocol_addendum_a4.md): cache the 120-s SNUADC/ECG_II windows at the existing VitalDB anchors (analysis cases).
Loads exactly the v01 track list and time grid, so window k is the same samples v01 used. Reads no labels.
Alignment check: hr_ecg recomputed from the cached window must match outputs/vitaldb/cases/<id>.csv (|diff| < 0.5 bpm)
on the first 3 ecg_ok anchors.
Output: data_raw/vitaldb_windows/<caseid>.npz  (t_s: (n,), ecg: (n, 60000) float16, lead II, mV)
Usage: .venv/Scripts/python -I scripts/f00_vitaldb_windows.py [n_procs]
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
from v01_vitaldb_extract import FS, ECG_S, WAVES, NUMS

OUT = Path("data_raw/vitaldb_windows")


def case(cid):
    warnings.filterwarnings("ignore")
    import vitaldb
    from mimic_ecg import ecg_features
    f = OUT / f"{cid}.npz"
    if f.exists():
        return f"skip {cid}"
    A = pd.read_csv(f"outputs/vitaldb/cases/{cid}.csv", usecols=["t_s", "ecg_ok", "hr_ecg"])
    A = A[A.ecg_ok == 1].reset_index(drop=True)
    for a in range(4):
        try:
            vf = vitaldb.VitalFile(int(cid), WAVES + NUMS + ["SNUADC/CVP"]); break
        except Exception as ex:
            err = repr(ex)[:120]; time.sleep(2 ** a)
    else:
        return f"fail {cid} {err}"
    W = vf.to_numpy(WAVES, 1 / FS).astype(np.float32)
    X = np.stack([W[(t - ECG_S) * FS:t * FS, 0] for t in A.t_s])
    for k in range(min(3, len(A))):
        t = int(A.t_s[k]); w = W[(t - ECG_S) * FS:t * FS]
        hr = ecg_features(w[:, :2], ["II", "V"], fs_in=FS).get("hr_ecg", np.nan)
        assert abs(hr - A.hr_ecg[k]) < 0.5, f"alignment check failed case {cid} t={t}: {hr} vs {A.hr_ecg[k]}"
    tmp = OUT / f"{cid}.tmp.npz"
    np.savez(tmp, t_s=A.t_s.values.astype(np.int64), ecg=np.nan_to_num(X).astype(np.float16)); tmp.replace(f)
    return f"ok {cid} windows={len(A)}"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = C.caseid[C.role == "analysis"].tolist()
    t0 = time.time()
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 3) as p:
        for i, msg in enumerate(p.imap_unordered(case, ids)):
            print(f"[{i + 1}/{len(ids)} {time.time() - t0:.0f}s] {msg}", flush=True)
