"""Compute ECG (+ABP) features for every extracted window of a split. Resumable per run (recomputes all; fast).
Usage: .venv/Scripts/python -I scripts/m05_mimic3_features.py dev [n_procs]
Output: outputs/mimic3/<split>_features.csv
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


def one(args):
    warnings.filterwarnings("ignore")
    from mimic_ecg import ecg_features, abp_features
    eid, f = args
    if not Path(f).exists():
        return None
    z = np.load(f); sig, names = z["sig"].astype(np.float32), list(z["names"])
    row = {"event_id": eid}
    try:
        row.update(ecg_features(sig, names))
    except Exception as e:
        row["ecg_err"] = repr(e)[:80]
    a = next((n for n in ["ABP", "ART"] if n in names), None)
    row.update(abp_features(sig[:, names.index(a)]) if a else {"abp_ok": 0})
    row["ecg_leads"] = ";".join(n for n in names if n not in ("ABP", "ART"))
    return row


if __name__ == "__main__":
    split = sys.argv[1]
    sys.path.insert(0, str(Path(__file__).parent))
    from m04_mimic3_windows import key
    E = pd.read_csv(f"outputs/mimic3/{split}_events.csv")
    jobs = [(e.event_id, f"data_raw/mimic3_windows/{split}/{key(e)}.npz") for e in E.itertuples()]
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 3) as p:
        rows = [r for r in p.imap(one, jobs, chunksize=20) if r is not None]
    F = pd.DataFrame(rows)
    F.to_csv(f"outputs/mimic3/{split}_features.csv", index=False)
    print(f"{len(F)} windows featurised of {len(E)} events; ecg_ok {F.ecg_ok.mean():.2f}; abp_ok {F.abp_ok.mean():.2f}")
