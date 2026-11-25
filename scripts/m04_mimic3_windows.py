"""MIMIC-III: pull the 120 s waveform window ending at each event (ECG leads + ABP only; PAP/CVP waveforms are
NOT kept because they would leak the PAPi label). One npz per event, resumable.
Usage: .venv/Scripts/python -I scripts/m04_mimic3_windows.py dev [n_threads]
  (the test split is extracted only after the final model is chosen: m04 ... test)
"""
import sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import wfdb

ECG = {"I", "II", "III", "AVR", "AVL", "AVF", "V", "V1", "V2", "V3", "V4", "V5", "V6", "MCL", "MCL1"}
KEEP = ECG | {"ABP", "ART"}
WIN = 15000  # 120 s at 125 Hz


def key(e):
    return f"{e.kind}_{e.record.replace('/', '_')}_{int(e.num_idx)}"


def job(args):
    e, out = args
    f = out / (key(e) + ".npz")
    if f.exists():
        return "skip"
    d, name = e.record.rsplit("/", 1)
    for a in range(4):
        try:
            r = wfdb.rdrecord(name, pn_dir="mimic3wdb-matched/1.0/" + d, sampfrom=int(e.wave_end - WIN), sampto=int(e.wave_end))
            break
        except Exception as ex:
            err = repr(ex)[:200]; time.sleep(2 ** a)
    else:
        return "fail " + key(e) + " " + err
    idx = [i for i, s in enumerate(r.sig_name) if s in KEEP]
    sig = r.p_signal[:, idx].astype(np.float16)
    tmp = f.with_name(f.stem + ".tmp.npz")
    np.savez_compressed(tmp, sig=sig, names=np.array([r.sig_name[i] for i in idx]), fs=r.fs)
    tmp.replace(f)
    return "ok"


if __name__ == "__main__":
    split = sys.argv[1]; assert split in ("dev", "test")
    E = pd.read_csv(f"outputs/mimic3/{split}_events.csv")
    out = Path(f"data_raw/mimic3_windows/{split}"); out.mkdir(parents=True, exist_ok=True)
    n_ok = n_fail = 0; t0 = time.time()
    with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
        for i, msg in enumerate(ex.map(job, [(e, out) for e in E.itertuples()])):
            if msg.startswith("fail"):
                n_fail += 1; print(msg, flush=True)
            if i % 250 == 0:
                print(f"{i}/{len(E)} {time.strftime('%H:%M:%S')} fails={n_fail}", flush=True)
    print(f"done {len(E)} events, fails={n_fail}, {time.time() - t0:.0f}s")
