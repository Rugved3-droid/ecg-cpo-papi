"""MIMIC-III Waveform Database Matched Subset (open access, ODbL) -- header-only availability scan.

Downloads ONLY .hea header files (signal names, sampling, durations). No signal samples, no clinical data.
For each waveform record: master header -> layout header (all waveform signal names) ; numerics header (numeric names).
Raw headers are kept under data_raw/mimic3_headers/ (untrusted downloads; parsed as text only).
Usage: .venv/Scripts/python -I scripts/m00_mimic3_header_scan.py [n_threads]
Output: outputs/mimic3_scan/records.csv, outputs/mimic3_scan/summary.txt
"""
import sys, re, time, urllib.request, urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

BASE = "https://physionet.org/files/mimic3wdb-matched/1.0/"
RAW = Path("data_raw/mimic3_headers"); OUT = Path("outputs/mimic3_scan")
UA = {"User-Agent": "header-scan/1.0 (research)"}


def get(rel):
    f = RAW / rel
    if f.exists():
        return f.read_text(encoding="utf-8", errors="replace")
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + rel, headers=UA), timeout=60) as r:
                t = r.read().decode("utf-8", errors="replace")
            f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t, encoding="utf-8")
            return t
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** attempt)
        except Exception:
            time.sleep(2 ** attempt)
    raise RuntimeError("failed " + rel)


def sig_names(hea):
    """signal names from a WFDB header (last token of each signal line); comments kept separately"""
    lines = [l for l in hea.splitlines() if l.strip()]
    comments = [l[1:].strip() for l in lines if l.startswith("#")]
    lines = [l for l in lines if not l.startswith("#")]
    head = lines[0].split(); nsig = int(head[1])
    return head, [l.split()[-1] for l in lines[1:1 + nsig]], comments


def scan(rec):  # rec = p00/p000020/p000020-2183-04-28-17-47
    d, name = rec.rsplit("/", 1)
    row = dict(record=rec, patient=d.split("/")[1])
    m = get(rec + ".hea")
    if m is None:
        row["error"] = "no master"; return row
    head, _, comments = sig_names(m)
    fs = float(re.split("[/(]", head[2])[0]); nsamp = int(head[3]) if len(head) > 3 else 0
    row.update(fs=fs, wave_hours=nsamp / fs / 3600, comments=" | ".join(comments))
    segs = [l.split()[0] for l in m.splitlines()[1:] if l.strip() and not l.startswith("#")]
    lay = next((s for s in segs if s.endswith("_layout")), None)
    if lay:
        L = get(f"{d}/{lay}.hea")
        row["wave_signals"] = ";".join(sig_names(L)[1]) if L else ""
    n = get(rec + "n.hea")
    if n is not None:
        nh, nn, _ = sig_names(n)
        nfs = float(re.split("[/(]", nh[2])[0]); row.update(num_signals=";".join(nn), num_hours=int(nh[3]) / nfs / 3600 if len(nh) > 3 else None)
    return row


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    recs = get("RECORDS-waveforms").split()
    print(len(recs), "waveform records", flush=True)
    rows = []
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex:
        for i, r in enumerate(ex.map(scan, recs)):
            rows.append(r)
            if i % 1000 == 0:
                print(i, time.strftime("%H:%M:%S"), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "records.csv", index=False)
    print("wrote", OUT / "records.csv")
