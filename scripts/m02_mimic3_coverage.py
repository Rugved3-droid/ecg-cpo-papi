"""MIMIC-III matched subset: coverage check of the numerics (1/min) for candidate records.
Counts only: minutes with valid PAPi inputs, CO measurement events, and their overlap with waveform (ECG) time.
Validity = finite and > 0 (PAPSys > PAPDias for PA). No value distributions are computed or printed.
Usage: .venv/Scripts/python -I scripts/m02_mimic3_coverage.py [n_threads]
"""
import sys, time, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import wfdb

BASE = "https://physionet.org/files/mimic3wdb-matched/1.0/"
RAW = Path("data_raw/mimic3_headers"); NUM = Path("data_raw/mimic3_numerics"); OUT = Path("outputs/mimic3")
UA = {"User-Agent": "coverage-scan/1.0 (research)"}


def fetch(rel, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + rel, headers=UA), timeout=120) as r:
                b = r.read()
            tmp = dest.with_suffix(dest.suffix + ".part"); tmp.write_bytes(b); tmp.replace(dest); return
        except Exception:
            time.sleep(2 ** a)
    raise RuntimeError(rel)


def wave_mask(master_hea, n_min, fs=125.0):
    """per-minute mask of non-gap waveform time, from the master header segment list"""
    mask = np.zeros(n_min, bool); pos = 0
    for l in master_hea.splitlines()[1:]:
        if not l.strip() or l.startswith("#"):
            continue
        name, ln = l.split()[:2]; ln = int(ln)
        if name != "~" and not name.endswith("_layout") and ln > 0:
            a, b = int(pos / fs / 60), int(np.ceil((pos + ln) / fs / 60))
            mask[a:min(b, n_min)] = True
        pos += ln
    return mask


def job(rec):
    d = rec.rsplit("/", 1)[0]
    NL = chr(10)
    if not (RAW / (rec + "n.hea")).exists():  # no numerics record (404 at scan time); PAP/CVP listed only as waveforms
        return dict(record=rec, no_numerics=True)
    nh =NL.join(l for l in (RAW / (rec + "n.hea")).read_text(encoding="utf-8").splitlines() if l.strip()) + NL
    datname = nh.splitlines()[1].split()[0]
    fetch(f"{d}/{datname}", NUM / d / datname)
    (NUM / (rec + "n.hea")).parent.mkdir(parents=True, exist_ok=True)
    (NUM / (rec + "n.hea")).write_text(nh, encoding="utf-8", newline=NL)
    names = [l.split()[-1] for l in nh.splitlines()[1:]]
    want = [k for k in ["PAPSys", "PAPDias", "CVP", "CO", "ABPMean"] if k in names]
    if not want:
        return dict(record=rec, no_needed_numerics=True)
    # only the needed channels, float32 (high-rate numerics files reach ~50 MB)
    r = wfdb.rdrecord(str(NUM / (rec + "n")), channel_names=want, return_res=32)
    S = dict(zip(r.sig_name, r.p_signal.T)); n = r.sig_len; fs = float(r.fs)
    per_min = round(fs * 60.0, 6)  # numerics samples per minute (1 for 1/min files; 60 for 1 Hz files); rounds 1.000000000002
    n_min = int(np.ceil(n / per_min - 1e-9)); mi = np.floor(np.arange(n) / per_min + 1e-9).astype(np.int64)
    ok = lambda k: (np.isfinite(S[k]) & (S[k] > 0)) if k in S else np.zeros(n, bool)
    to_min = lambda x: np.bincount(mi[x], minlength=n_min) > 0  # minute valid if any sample valid
    w = wave_mask((RAW / (rec + ".hea")).read_text(encoding="utf-8"), n_min)
    papi_s = ok("PAPSys") & ok("PAPDias") & ok("CVP")
    if papi_s.any():
        papi_s &= S["PAPSys"] > S["PAPDias"]
    papi = to_min(papi_s); co_s = ok("CO"); co = to_min(co_s); abp = to_min(ok("ABPMean"))
    # CO events: a valid sample whose value differs from the previous sample (held values count once)
    if co_s.any():
        v = np.where(co_s, S["CO"], np.nan)
        new = co_s & np.r_[True, v[1:] != v[:-1]]
        ev = int(new.sum()); ev_w = int(np.sum(new & w[mi]))
    else:
        ev = ev_w = 0
    cov = co & w
    return dict(record=rec, num_fs_per_min=per_min, minutes=n_min, wave_min=int(w.sum()), papi_min=int(papi.sum()),
                papi_wave_min=int((papi & w).sum()), co_min=int(co.sum()), co_events=ev, co_events_wave=ev_w,
                co_abp_wave_min=int((cov & abp).sum()), all_wave_min=int((papi & cov).sum()))


if __name__ == "__main__":
    f = pd.read_csv("outputs/mimic3_scan/records_flags.csv")
    recs = f[f.papi_ok | f.ci_ok].record.tolist()
    print(len(recs), "candidate records", flush=True)
    rows = []
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex:
        for i, row in enumerate(ex.map(job, recs)):
            rows.append(row)
            if i % 200 == 0:
                print(i, time.strftime("%H:%M:%S"), flush=True)
    c = pd.DataFrame(rows).merge(f[["record", "patient", "n_ecg", "ecg_leads", "leadII"]], on="record")
    c = c.merge(pd.read_csv("outputs/mimic3/patient_split.csv"), on="patient")
    c.to_csv(OUT / "coverage_records.csv", index=False)
    P = c.groupby(["patient", "split"]).agg(papi_wave_min=("papi_wave_min", "sum"), co_events_wave=("co_events_wave", "sum"),
                                            co_abp_wave_min=("co_abp_wave_min", "sum"), all_wave_min=("all_wave_min", "sum"),
                                            leadII=("leadII", "max")).reset_index()
    L = [f"Coverage of candidate records (counts only). Records: {len(c)}; patients: {P.patient.nunique()}.", "",
         "| Criterion (valid data overlapping waveform time) | dev patients | test patients |", "|---|---|---|"]
    for lab, m in [("PAPi inputs >= 10 min", P.papi_wave_min >= 10), ("PAPi inputs >= 60 min", P.papi_wave_min >= 60),
                   ("PAPi inputs >= 10 min, lead II", (P.papi_wave_min >= 10) & P.leadII),
                   (">= 1 CO event", P.co_events_wave >= 1), (">= 3 CO events", P.co_events_wave >= 3),
                   ("CO + ABP >= 10 min (CPO)", P.co_abp_wave_min >= 10), ("PAPi + CO >= 10 min", P.all_wave_min >= 10)]:
        L.append(f"| {lab} | {int((m & (P.split == 'dev')).sum())} | {int((m & (P.split == 'test')).sum())} |")
    L += ["", f"Total CO events overlapping waveform: dev {int(P[P.split == 'dev'].co_events_wave.sum())}, test {int(P[P.split == 'test'].co_events_wave.sum())}.",
          "CO events are counted as changes in the held CO numeric; this approximates distinct thermodilution measurements."]
    (OUT / "coverage_summary.txt").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
