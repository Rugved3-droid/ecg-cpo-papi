"""MIMIC-III (one split: dev, or test once D34 is committed): build the event/label table from the already-downloaded numerics.
Events:
  CO   : each new valid CO numeric sample (value change) inside waveform time -> label CO (L/min)
  PAPi : per record, up to 12 time points >= 60 min apart where PAPSys>PAPDias>0 and CVP>0 inside waveform time
         -> label PAPi = (PAPSys - PAPDias) / CVP from the numerics at that minute
Each event also carries numerics HR (median of the preceding 5 min) for the HR-only baseline, and ABPMean.
Event time is expressed in waveform samples (125 Hz) from the start of the master waveform record, using the base
times in the master and numerics headers. ECG window = the 120 s ending at the event (pulled by m04).
Usage: .venv/Scripts/python -I scripts/m03_mimic3_events.py [dev|test]   (default dev)
"""
import datetime as dt
from pathlib import Path
import numpy as np
import pandas as pd
import wfdb
import warnings
warnings.filterwarnings("ignore", "All-NaN slice")

RAW = Path("data_raw/mimic3_headers"); NUM = Path("data_raw/mimic3_numerics"); OUT = Path("outputs/mimic3")
FS = 125.0; WIN_S = 120


def lines(p):
    return [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]


def base_time(head):
    """datetime from a WFDB record line: name nsig fs nsamp HH:MM:SS.sss DD/MM/YYYY"""
    t, d = head[4], head[5]
    return dt.datetime.strptime(d + " " + t, "%d/%m/%Y %H:%M:%S.%f" if "." in t else "%d/%m/%Y %H:%M:%S")


def gaps(master):
    """list of (start, end) waveform-sample intervals that hold real (non-gap) segments"""
    iv, pos = [], 0
    for l in master[1:]:
        name, ln = l.split()[:2]; ln = int(ln)
        if name != "~" and not name.endswith("_layout") and ln > 0:
            if iv and iv[-1][1] == pos:  # merge back-to-back segments
                iv[-1] = (iv[-1][0], pos + ln)
            else:
                iv.append((pos, pos + ln))
        pos += ln
    return iv


def inside(iv, a, b):
    return any(s <= a and b <= e for s, e in iv)


def record_events(rec, patient):
    m = lines(RAW / (rec + ".hea")); n = lines(NUM / (rec + "n.hea"))
    t_wave, t_num = base_time(m[0].split()), base_time(n[0].split())
    off_s = (t_num - t_wave).total_seconds()
    iv = gaps(m)
    names = [l.split()[-1] for l in n[1:]]
    want = [k for k in ["HR", "PAPSys", "PAPDias", "CVP", "CO", "ABPMean"] if k in names]
    r = wfdb.rdrecord(str(NUM / (rec + "n")), channel_names=want, return_res=32)
    S = dict(zip(r.sig_name, r.p_signal.T)); N = r.sig_len; per_s = float(r.fs)
    ok = lambda k: (np.isfinite(S[k]) & (S[k] > 0)) if k in S else np.zeros(N, bool)
    to_wave = lambda i: int(round((off_s + i / per_s) * FS))  # numerics sample -> waveform sample
    hr5 = lambda i: float(np.nanmedian(np.where(ok("HR"), S.get("HR", np.full(N, np.nan)), np.nan)[max(0, i - int(300 * per_s)):i + 1])) if "HR" in S else np.nan
    abp = lambda i: float(S["ABPMean"][i]) if "ABPMean" in S and ok("ABPMean")[i] else np.nan
    ev = []
    if "CO" in S:
        co = ok("CO"); v = np.where(co, S["CO"], np.nan)
        co_plaus = co & (S["CO"] >= 1) & (S["CO"] <= 15)  # plausibility rule (set on dev labels, 2026-11-24)
        new = np.flatnonzero(co & np.r_[True, v[1:] != v[:-1]])
        for i in new[co_plaus[new]]:
            e = to_wave(i)
            if e - WIN_S * FS >= 0 and inside(iv, e - int(WIN_S * FS), e):
                ev.append(dict(kind="CO", y=float(S["CO"][i]), num_idx=int(i), wave_end=e))
    if all(k in S for k in ["PAPSys", "PAPDias", "CVP"]):
        ps, pd_, cv = S["PAPSys"], S["PAPDias"], S["CVP"]
        # plausibility rule (set on dev labels, 2026-11-24): PAS 10-120, PAD 2-60, PA pulse pressure >= 5, CVP 1-30 mmHg
        p = ok("PAPSys") & ok("PAPDias") & ok("CVP") & (ps >= 10) & (ps <= 120) & (pd_ >= 2) & (pd_ <= 60) & (ps - pd_ >= 5) & (cv >= 1) & (cv <= 30)
        last = -np.inf
        for i in np.flatnonzero(p):
            if (i - last) / per_s < 3600:
                continue
            e = to_wave(i)
            if e - WIN_S * FS >= 0 and inside(iv, e - int(WIN_S * FS), e):
                ev.append(dict(kind="PAPi", y=float((ps[i] - pd_[i]) / cv[i]), num_idx=int(i), wave_end=e,
                               pas=float(ps[i]), pad=float(pd_[i]), cvp=float(cv[i])))
                last = i
                if sum(x["kind"] == "PAPi" for x in ev) >= 12:
                    break
    for x in ev:
        x.update(record=rec, patient=patient, hr_num=hr5(x["num_idx"]), abp_mean=abp(x["num_idx"]), offset_s=off_s)
    return ev


if __name__ == "__main__":
    import sys
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"; assert split in ("dev", "test")
    c = pd.read_csv(OUT / "coverage_records.csv")
    c = c[(c.split == split) & c.no_numerics.isna() & c.no_needed_numerics.isna() & ((c.co_events_wave > 0) | (c.papi_wave_min >= 10))]
    rows, bad = [], []
    for rec, pat in zip(c.record, c.patient):
        try:
            rows += record_events(rec, pat)
        except Exception as e:
            bad.append((rec, repr(e)[:120]))
    E = pd.DataFrame(rows)
    E.insert(0, "event_id", np.arange(len(E)))
    E.to_csv(OUT / f"{split}_events.csv", index=False)
    print(f"{split} records used {len(c)}, failed {len(bad)}")
    print(E.groupby("kind").agg(events=("y", "size"), patients=("patient", "nunique")).to_string())
    for b in bad[:10]:
        print("FAIL", b)
