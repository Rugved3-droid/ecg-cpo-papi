"""Step 0.2a: trace-derived PA systolic/diastolic (cross-check only, per DECISIONS D3).

For each record with RHC_pressure, classify every beat of the pressure trace as PA-like or not, from
waveform shape only (no metadata values are used, so the later agreement check is not circular):
  - systolic peaks: scipy find_peaks on a 15 Hz low-passed trace (prominence >= 5 mmHg, >= 0.33 s apart)
  - per beat: end-diastole (ED) = start of the upstroke to peak k (dP/dt falls below 10% of its max when
    walking back from the peak). Diastole = peak k-1 -> ED. Features: ED pressure minus the diastolic
    minimum, and the slope over the last 60% of diastole.
    PA:  pressure falls all through diastole -> ED ~ minimum (<= 2 mmHg above) and slope < 5 mmHg/s
    RV:  early minimum then a rise to RVEDP -> ED well above the minimum, slope clearly positive
  - PA-like beat: those two, plus pulse pressure >= 10 (excludes wedge/RA a-v patterns, e.g. TRM160 at 6-7 mmHg), ED pressure >= 3, systolic <= 120 mmHg
  - reported PADP = median ED pressure (end-diastolic, as clinically measured)
Then 10-s windows (step 2 s) are PA-like if >= 60% of their beats (PA segments tested 0.54-0.96, RV 0.00-0.32) are PA-like. Contiguous PA-like windows form
"dwells". The baseline dwell is the one nearest the annotated baseline PA time (TBME PA_BL if available,
else JSON ChamEvents PA). The chamber time only chooses *which* dwell; it doesn't define the window.
The first 60 s of that dwell (clinical acquisition length) give the median per-beat systolic and diastolic.
Flags: no dwell found; dwell > 180 s from the annotated time; dwell shorter than 10 s; < 80% PA-like beats.
Every chosen window is plotted to qc_plots/pa_windows/ for review.

Output: outputs/pa_trace.csv
Usage: .venv/Scripts/python -I scripts/s02a_pa_trace.py data_raw/scg-rhc
"""
import json, sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import wfdb
from scipy.signal import butter, filtfilt, find_peaks

ROOT = Path(sys.argv[1]); PD = ROOT / "processed_data"; MI = ROOT / "meta_information"
OUT = Path("outputs"); OUT.mkdir(exist_ok=True)
PLOTS = Path("qc_plots/pa_windows"); PLOTS.mkdir(parents=True, exist_ok=True)
FS = 500
WIN, STEP, MAXLEN = 10.0, 2.0, 60.0

tbme = json.loads((MI / "PAM_PCWP_timestamp_in_TBME.json").read_text())

def rel_seconds(hms, mac_start):
    t0 = datetime.strptime(mac_start, "%d-%b-%Y %H:%M:%S")
    t = datetime.strptime(hms, "%H:%M:%S").replace(year=t0.year, month=t0.month, day=t0.day)
    return (t - t0).total_seconds()

def beats(p):
    b, a = butter(3, 15 / (FS / 2))
    x = filtfilt(b, a, p)
    dx = np.gradient(x) * FS
    pk, _ = find_peaks(x, prominence=5, distance=int(0.33 * FS))
    rows = []
    for k in range(1, len(pk)):
        s, e = pk[k - 1], pk[k]
        L = e - s
        if L < 0.33 * FS or L > 2.0 * FS:
            continue
        # end-diastole = start of the upstroke: walk back from the steepest upstroke point until dP/dt < 10% of that max
        up = dx[s:e]; h = int(0.4 * L); f = h + int(np.argmax(up[h:])); thr = 0.1 * up[f]
        while f > 0 and up[f] > thr:
            f -= 1
        f = s + f
        if f - s < 0.15 * FS:
            continue
        seg = x[s:f + 1]
        imin = int(np.argmin(seg))
        lo = int(0.4 * len(seg))
        slope = np.polyfit(np.arange(len(seg) - lo) / FS, seg[lo:], 1)[0]
        sysP, edP, minP = x[e], x[f], seg[imin]
        rows.append((e / FS, sysP, edP, minP, edP - minP, slope))
    df = pd.DataFrame(rows, columns=["t", "sys", "dia", "min_dia", "ed_minus_min", "late_slope"])
    # PA: pressure keeps falling to end-diastole (ED ~ minimum, slope <= 0); RV: early minimum then rise to RVEDP
    df["pa_like"] = ((df.ed_minus_min <= 2) & (df.late_slope < 5) & (df.sys - df.dia >= 10)
                     & (df.dia >= 3) & (df.sys <= 120))
    return x, df

def dwells(bt, dur):
    starts = np.arange(0, dur - WIN, STEP)
    ok = []
    for s in starts:
        w = bt[(bt.t >= s) & (bt.t < s + WIN)]
        ok.append(len(w) >= 4 and w.pa_like.mean() >= 0.6)
    ok = np.array(ok); runs, i = [], 0
    while i < len(ok):
        if ok[i]:
            j = i
            while j + 1 < len(ok) and ok[j + 1]:
                j += 1
            runs.append((starts[i], starts[j] + WIN)); i = j + 1
        else:
            i += 1
    return runs

rows = []
for hea in sorted(PD.glob("*.hea")):
    rid = hea.stem
    j = json.loads((PD / f"{rid}.json").read_text())
    cev = j["ChamEvents_in_s"] if isinstance(j["ChamEvents_in_s"], dict) else {}
    tb = tbme.get(rid, {}).get("PA_BL", {}).get("datetime", "")
    if tb:
        t_ann, ann_src = rel_seconds(tb, j["MacStTime"]), "TBME_PA_BL"
    elif "PA" in cev:
        t_ann, ann_src = cev["PA"], "ChamEvents_PA"
    elif "PA_trial0" in cev:
        t_ann, ann_src = cev["PA_trial0"], "ChamEvents_PA_trial0"
    else:
        t_ann, ann_src = np.nan, "none"
    r = dict(record=rid, pa_time_annot_s=t_ann, pa_time_source=ann_src)
    hdr = wfdb.rdheader(str(PD / rid))
    if "RHC_pressure" not in hdr.sig_name:
        rows.append(r | dict(pa_trace_status="no_RHC_channel")); continue
    rec = wfdb.rdrecord(str(PD / rid), channel_names=["RHC_pressure"] + (["ART"] if "ART" in hdr.sig_name else []))
    p = np.nan_to_num(rec.p_signal[:, 0])
    if np.std(p) < 0.5:
        rows.append(r | dict(pa_trace_status="flat_RHC_channel")); continue
    x, bt = beats(p)
    runs = dwells(bt, len(p) / FS)
    r["n_pa_dwells"] = len(runs)
    if not runs:
        rows.append(r | dict(pa_trace_status="no_PA_dwell_found")); continue
    ref = t_ann if np.isfinite(t_ann) else 0.0
    dist = [0 if a <= ref <= b else min(abs(ref - a), abs(ref - b)) for a, b in runs]
    a, b = runs[int(np.argmin(dist))]
    b = min(b, a + MAXLEN)
    w = bt[(bt.t >= a) & (bt.t < b) & bt.pa_like]
    flags = []
    if np.isfinite(t_ann) and min(dist) > 180: flags.append("dwell_far_from_annotation")
    if not np.isfinite(t_ann): flags.append("no_annotated_PA_time")
    if b - a < WIN: flags.append("short_dwell")
    allw = bt[(bt.t >= a) & (bt.t < b)]
    if len(allw) and allw.pa_like.mean() < 0.8: flags.append("mixed_beats_lt80pct_PA_like")
    r.update(pa_trace_status="ok", pa_win_start_s=a, pa_win_end_s=b, pa_win_dist_from_annot_s=min(dist),
             pa_n_beats=len(w), pasp_trace=float(w.sys.median()), padp_trace=float(w.dia.median()),
             pamp_trace=float(np.mean(x[int(a * FS):int(b * FS)])),
             pa_trace_flags=";".join(flags))
    if rec.n_sig > 1:
        art = rec.p_signal[int(a * FS):int(b * FS), 1]
        r["map_art_trace"] = float(np.nanmean(art))
    rows.append(r)
    # plot: overview of the whole trace with dwells, plus a zoom of the chosen window
    fig, ax = plt.subplots(2, 1, figsize=(12, 5.5))
    tt = np.arange(len(x)) / FS
    ax[0].plot(tt, x, lw=0.3, color="0.3")
    for ra, rb in runs:
        ax[0].axvspan(ra, rb, color="tab:blue", alpha=0.15)
    ax[0].axvspan(a, b, color="tab:orange", alpha=0.4)
    if np.isfinite(t_ann): ax[0].axvline(t_ann, color="red", ls="--", lw=1, label=f"annotated PA ({ann_src})")
    ax[0].set_ylim(-5, max(60, np.percentile(x, 99.5) + 5)); ax[0].legend(loc="upper right", fontsize=7)
    ax[0].set_title(f"{rid}: blue = PA-like dwells, orange = chosen window; flags: {';'.join(flags) or 'none'}", fontsize=9)
    z0, z1 = int(a * FS), int(min(b, a + 10) * FS)
    ax[1].plot(tt[z0:z1], x[z0:z1], lw=0.8)
    ww = bt[(bt.t >= a) & (bt.t < a + 10)]
    ax[1].plot(ww.t, ww.sys, "v", ms=4, color="tab:red")
    ax[1].set_title(f"first 10 s of window: PASP {r['pasp_trace']:.0f} / PADP {r['padp_trace']:.0f} mmHg (median of {len(w)} PA-like beats)", fontsize=9)
    ax[1].set_xlabel("s"); ax[0].set_ylabel("mmHg"); ax[1].set_ylabel("mmHg")
    fig.tight_layout(); fig.savefig(PLOTS / f"{rid}.png", dpi=90); plt.close(fig)
    print(rid, r["pa_trace_status"], f"{r['pasp_trace']:.0f}/{r['padp_trace']:.0f}", flags, flush=True)

pd.DataFrame(rows).to_csv(OUT / "pa_trace.csv", index=False)
print("wrote outputs/pa_trace.csv")
