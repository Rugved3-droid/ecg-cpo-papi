"""Step 0.3: ECG segment selection, QC and features (DECISIONS D1, D2, D4, F1).

Cohort: each patient's first available procedure.
Pre-intervention period: whole record if the annotation has no post-baseline phase; otherwise the first
300 s only, flagged `first5min_no_start_time` (no record documents the vasodilator start, F1).
Leads: I, II, V1 (primary set) and II (sensitivity set). Signals are already 500 Hz, mV (from .hea); no resampling.
III/aVL/aVF are derived from I and II only for the frontal axis and are never stored as inputs.

Windows: consecutive non-overlapping 10-s windows in the pre-intervention period.
Beat detection: polarity-independent QRS energy (5-25 Hz band-passed |slope|, normalised per lead and summed
over the available leads of {I, II, V1}, 80 ms moving average, peaks >= 0.3 s apart and >= 35% of the 98th
percentile). This replaces neurokit's R-peak detector, which misses wide, negative complexes
(e.g. TRM152, CRT-D, lead II), and so would bias QC against paced/LBBB patients.
Per-lead QC (raw signal, mV) — a window passes for a lead only if all of these pass:
  flatline   std < 0.01 mV, or a constant run > 0.25 s
  clipping   >= 2% of samples sit at the window's max or min value (plateau), or |x| >= 10 mV
  wander     0.7 Hz low-pass baseline peak-to-peak > 1.0 mV
  beats      < 5 detected beats, or HR outside 30-180 bpm (shared across leads)
  SQI        mean beat-to-median-template Pearson r < 0.66 (Orphanidou et al., IEEE JBHI 2015 criterion)
  zhao2018   neurokit2 ecg_quality(method="zhao2018") is recorded but NOT used to exclude (it rates visually
             clean wide-QRS ECGs "Unacceptable"; see the report)
Selection: primary set = windows where I, II and V1 all pass; sensitivity set = windows where II passes.
Up to 3 windows per set, ranked by the minimum template r across the set's leads (ties -> earlier).
Features: computed per window on the median beat (template), then the median over the selected windows.
  QRS on/offset: multi-lead slope magnitude > floor + 15% of peak, searched within +-150 ms of the energy peak
  P (lead II): largest deflection 250-60 ms before QRS onset; PR from P onset (15% of P amplitude above a
     local pre-P baseline, <= 120 ms walk-back); no P if amplitude < 0.04 mV
  QT: QRS onset to T end (tangent at the steepest T down-slope meeting the isoelectric line); T searched up
     to min(0.65 RR, 550 ms) after QRS onset; QTc Bazett / Fridericia
  Axis: atan2(net QRS area aVF, net QRS area I), aVF = II - I/2
  Rhythm: paced = pacing spike in >= 50% of beats AND QRS >= 120 ms; AF = RR CV >= 0.10 and |P| < 0.05 mV
  BBB (QRS >= 120, not paced; V5/V6 unavailable, so pattern-level only): RBBB = V1 terminal 40 ms > +0.05 mV
     and lead I terminal < 0; LBBB = V1 net area < 0, lead I net > 0, lead I terminal >= 0; else IVCD
Primary-set features use the I/II/V1 windows; patients with only lead II get II-only features.

Outputs: ecg_features.csv, ecg_windows.csv (every window's QC), ecg_segments/<patient>.npz,
         exclusions.csv (appended, stage=ecg), qc_plots/ecg/*.png (10 random patients, seed 20261121),
         qc_plots/ecg_templates/*.png (marked median beat, every patient, for over-read)
Usage: .venv/Scripts/python -I scripts/s03_ecg.py data_raw/scg-rhc
"""
import sys, warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import neurokit2 as nk
import numpy as np
import pandas as pd
import wfdb
from scipy.signal import butter, filtfilt, find_peaks

warnings.filterwarnings("ignore")
ROOT = Path(sys.argv[1]); PD = ROOT / "processed_data"
FS, WIN, PRE_S = 500, 5000, 300
SEED = 20261121
LEADS = {"I": "ECG_lead_I", "II": "ECG_lead_II", "V1": "ECG_lead_V1"}
SEG_DIR = Path("ecg_segments"); SEG_DIR.mkdir(exist_ok=True)
PLOT_DIR = Path("qc_plots/ecg"); PLOT_DIR.mkdir(parents=True, exist_ok=True)
TMPL_DIR = Path("qc_plots/ecg_templates"); TMPL_DIR.mkdir(parents=True, exist_ok=True)
PRE, POST = int(0.40 * FS), int(0.60 * FS)  # template span around the beat fiducial
ms = lambda n: n / FS * 1000

_bb, _ab = butter(2, [5 / 250, 25 / 250], "band")
_bl, _al = butter(2, 0.7 / 250)

def detect_beats(X):
    e = np.zeros(X.shape[1])
    for x in X:
        g = np.abs(np.gradient(filtfilt(_bb, _ab, x)))
        e += g / (np.median(g) + 1e-9)
    w = int(0.08 * FS); e = np.convolve(e, np.ones(w) / w, "same")
    pk, _ = find_peaks(e, distance=int(0.3 * FS), height=0.35 * np.percentile(e, 98))
    return pk

def templates(C, pk):
    pk = pk[(pk >= PRE) & (pk < C.shape[1] - POST)]
    if len(pk) < 3:
        return None, None, pk
    beats = np.stack([C[:, p - PRE:p + POST] for p in pk], 1)  # leads x beats x samples
    T = np.median(beats, 1)
    r = np.array([[np.corrcoef(b, T[l])[0, 1] for b in beats[l]] for l in range(C.shape[0])])
    return T, r, pk

def lead_qc(x):
    f = []
    d = np.diff(x); runs = np.diff(np.flatnonzero(np.r_[True, d != 0, True]))
    if np.std(x) < 0.01 or runs.max() > 0.25 * FS: f.append("flatline")
    if np.mean(x == x.max()) >= 0.02 or np.mean(x == x.min()) >= 0.02 or np.abs(x).max() >= 10: f.append("clipping")
    if np.ptp(filtfilt(_bl, _al, x)) > 1.0: f.append("baseline_wander")
    return f

def delineate(T, names, rr_s):
    """Template delineation. T: leads x samples (cleaned median beats), fiducial at index PRE."""
    out = {}
    v = np.sqrt(sum(np.gradient(t) ** 2 for t in T))
    v = np.convolve(v, np.ones(5) / 5, "same")
    floor = np.percentile(v, 10)
    lo, hi = PRE - int(0.08 * FS), PRE + int(0.08 * FS)
    vmax = v[lo:hi].max(); thr = floor + 0.15 * (vmax - floor)
    pk = lo + int(np.argmax(v[lo:hi]))
    on = pk; lim_on = pk - int(0.15 * FS)
    while on > lim_on and not np.all(v[on - 5:on] < thr):
        on -= 1
    off = pk; lim_off = pk + int(0.15 * FS)
    while off < lim_off and not np.all(v[off:off + 8] < thr):
        off += 1
    on, off = on - 5 // 2, off + 8 // 2
    out["qrs_ms"] = ms(off - on)
    iso = {n: np.median(T[i, on - int(0.03 * FS):on - int(0.01 * FS)]) for i, n in enumerate(names)}
    for i, n in enumerate(names):
        q = T[i, on:off + 1] - iso[n]
        out[f"qrs_ptp_{n}_mV"] = float(np.ptp(q))
        out[f"qrs_net_{n}"] = float(q.sum() / FS)  # net QRS area, mV*s
        if n == "V1":
            out["v1_r_mV"] = float(max(q.max(), 0)); out["v1_s_mV"] = float(max(-q.min(), 0))
            out["v1_rs_ratio"] = out["v1_r_mV"] / out["v1_s_mV"] if out["v1_s_mV"] > 0.01 else np.nan
            tail = q[-int(0.04 * FS):]
            out["v1_terminal_mV"] = float(tail.mean())
        if n == "I":
            out["i_terminal_mV"] = float(q[-int(0.04 * FS):].mean())
    # P wave and PR (lead II)
    if "II" in names:
        t2 = T[names.index("II")] - iso["II"]
        # P search 250-60 ms before QRS onset (avoids the previous T wave and the QRS itself)
        a, b = max(on - int(0.25 * FS), int(0.17 * FS)), on - int(0.06 * FS)
        seg = t2[a:b]
        ip = int(np.argmax(np.abs(seg))); jp = a + ip
        lb = float(np.median(t2[jp - int(0.16 * FS):jp - int(0.10 * FS)]))  # local pre-P baseline
        pamp = float(t2[jp] - lb)
        out["p_amp_II_mV"] = float(seg[ip])  # relative to the PR-segment isoelectric level
        if abs(pamp) >= 0.04:
            j = jp
            while j > jp - int(0.12 * FS) and abs(t2[j] - lb) > 0.15 * abs(pamp):
                j -= 1
            out["pr_ms"] = ms(on - j)
        else:
            out["pr_ms"] = np.nan  # no discernible P wave
        # T end: tangent at the steepest down-slope after the T peak, crossing the isoelectric line
        ta, tb = off + int(0.08 * FS), min(T.shape[1] - 5, on + int(min(0.65 * rr_s, 0.55) * FS))
        ts = t2[ta:tb]
        it = int(np.argmax(np.abs(ts))); tp = ta + it; sgn = np.sign(t2[tp])
        g = np.gradient(t2)
        after = slice(tp, min(tp + int(0.20 * FS), tb))
        k = tp + int(np.argmax(-sgn * g[after])) if after.stop > after.start else tp
        if g[k] != 0 and sgn != 0:
            tend = k - t2[k] / g[k]
            out["qt_ms"] = ms(tend - on) if on < tend < on + rr_s * FS else np.nan
        else:
            out["qt_ms"] = np.nan
    return out, on, off

def pacing_spikes(x_raw, pk, on_rel):
    """Fraction of beats with a sharp spike (|2nd difference| > 24 x MAD noise) 60-5 ms before QRS onset."""
    d2 = np.abs(np.diff(x_raw, 2)); noise = np.median(d2) / 0.6745 + 1e-9
    hits = 0
    for p in pk:
        s = p - PRE + on_rel
        w = d2[max(s - int(0.06 * FS), 0):max(s - int(0.005 * FS), 1)]
        hits += bool(len(w) and w.max() > 8 * noise * 3)
    return hits / max(len(pk), 1)

lab = pd.read_csv("labels.csv")
first = lab[lab.is_primary_label_row].set_index("record")
win_rows, feat_rows, excl = [], [], []
for rid, L in first.iterrows():
    hdr = wfdb.rdheader(str(PD / rid))
    avail = [k for k, ch in LEADS.items() if ch in hdr.sig_name]
    pre_end = PRE_S * FS if L.has_post_phase_annot else hdr.sig_len
    rule = "first5min_no_start_time" if L.has_post_phase_annot else "whole_record_no_intervention"
    base = dict(patient_id=L.patient_id, record=rid, ecg_window_rule=rule)
    if "II" not in avail:
        excl.append(dict(record=rid, stage="ecg", target="all", reason="lead II not in record"))
        feat_rows.append(base | dict(in_primary_set=False, in_leadII_set=False, ecg_status="no_lead_II")); continue
    rec = wfdb.rdrecord(str(PD / rid), sampto=min(pre_end, hdr.sig_len), channel_names=[LEADS[k] for k in avail])
    X = np.nan_to_num(rec.p_signal.T).astype(float)
    C = np.stack([nk.ecg_clean(x, sampling_rate=FS) for x in X])
    names = [k for k in avail]  # channel order as returned
    names = [k for k in LEADS if LEADS[k] in rec.sig_name]
    order = [rec.sig_name.index(LEADS[k]) for k in names]
    X, C = X[order], C[order]
    per_win = []
    for w0 in range(0, X.shape[1] - WIN + 1, WIN):
        xs, cs = X[:, w0:w0 + WIN], C[:, w0:w0 + WIN]
        # beat detection on the leads that are not flat in this window
        usable = [i for i in range(len(names)) if "flatline" not in lead_qc(xs[i])]
        pk = detect_beats(cs[usable]) if usable else np.array([], int)
        T, r, pkt = templates(cs, pk)
        hr = 60 / np.median(np.diff(pk) / FS) if len(pk) >= 2 else np.nan
        row = dict(record=rid, win_start_s=w0 / FS, n_beats=len(pk), hr=hr)
        beat_fail = len(pk) < 5 or not (30 <= hr <= 180)
        for i, n in enumerate(names):
            f = lead_qc(xs[i])
            if beat_fail: f.append("beats")
            rr_ = float(np.nanmean(r[i])) if r is not None else np.nan
            if not (rr_ >= 0.66): f.append("sqi_template_r")
            try:
                z = nk.ecg_quality(cs[i], rpeaks=pk, sampling_rate=FS, method="zhao2018") if len(pk) >= 3 else "n/a"
            except Exception:
                z = "error"
            row.update({f"{n}_pass": not f, f"{n}_fail": ";".join(f), f"{n}_tmpl_r": rr_, f"{n}_zhao2018": z})
        win_rows.append(row); per_win.append((row, xs, cs, pk))
    W = pd.DataFrame([p[0] for p in per_win])
    sets = {}
    if all(n in names for n in ["I", "II", "V1"]):
        ok = W[W.I_pass & W.II_pass & W.V1_pass].assign(score=lambda d: d[["I_tmpl_r", "II_tmpl_r", "V1_tmpl_r"]].min(1))
        sets["primary"] = ok.sort_values(["score", "win_start_s"], ascending=[False, True]).head(3)
    ok2 = W[W.II_pass].assign(score=lambda d: d.II_tmpl_r)
    sets["leadII"] = ok2.sort_values(["score", "win_start_s"], ascending=[False, True]).head(3)
    in_p = "primary" in sets and len(sets["primary"]) > 0
    in_2 = len(sets["leadII"]) > 0
    if not in_2:
        excl.append(dict(record=rid, stage="ecg", target="all", reason=f"no 10-s window with lead II passing QC ({len(W)} windows)"))
    if all(n in names for n in ["I", "II", "V1"]) and not in_p:
        excl.append(dict(record=rid, stage="ecg", target="primary_set", reason=f"no window with I, II and V1 all passing QC ({len(W)} windows)"))
    if not all(n in names for n in ["I", "II", "V1"]):
        excl.append(dict(record=rid, stage="ecg", target="primary_set", reason="missing lead(s): " + ",".join(n for n in ["I", "II", "V1"] if n not in names)))
    use = sets["primary"] if in_p else sets["leadII"]
    use_leads = ["I", "II", "V1"] if in_p else ["II"]
    if not len(use):
        feat_rows.append(base | dict(in_primary_set=False, in_leadII_set=False, ecg_status="no_clean_window", n_windows_total=len(W))); continue
    feats, segs = [], []
    for _, wr in use.iterrows():
        rowd, xs, cs, pk = next(p for p in per_win if p[0]["win_start_s"] == wr.win_start_s)
        li = [names.index(n) for n in use_leads]
        T, r, pkt = templates(cs[li], pk)
        rr = np.diff(pk) / FS
        f, on, off = delineate(T, use_leads, float(np.median(rr)))
        f["hr_bpm"] = 60 / np.median(rr); f["rr_cv"] = float(np.std(rr) / np.mean(rr))
        f["pacing_spike_frac"] = pacing_spikes(xs[names.index("II")], pkt, on)
        if "I" in use_leads:
            ni, n2 = f["qrs_net_I"], f["qrs_net_II"]
            f["axis_deg"] = float(np.degrees(np.arctan2(n2 - ni / 2, ni)))  # aVF = II - I/2 (derived, feature only)
        feats.append(f); segs.append(xs[li].astype(np.float32))
        if len(feats) == 1:  # marked median beat of the best window, for clinician over-read
            fig, ax = plt.subplots(figsize=(8, 1.2 + 1.1 * len(use_leads)))
            tt = (np.arange(T.shape[1]) - PRE) / FS * 1000
            for i, n_ in enumerate(use_leads):
                ax.plot(tt, T[i] - 1.2 * i, lw=0.9, label=n_)
            ax.axvline(tt[on], c="g", lw=0.8); ax.axvline(tt[off], c="r", lw=0.8)
            if np.isfinite(f.get("pr_ms", np.nan)): ax.axvline(tt[on] - f["pr_ms"], c="m", ls="--", lw=0.8)
            if np.isfinite(f.get("qt_ms", np.nan)): ax.axvline(tt[on] + f["qt_ms"], c="k", ls="--", lw=0.8)
            ax.set_title(f"{L.patient_id}: P-onset(m) QRS on(g)/off(r) T-end(k) | QRS {f['qrs_ms']:.0f} PR {f.get('pr_ms', np.nan):.0f} QT {f.get('qt_ms', np.nan):.0f} ms", fontsize=8)
            ax.set_xlabel("ms from beat fiducial"); ax.legend(fontsize=6, loc="upper right"); ax.set_yticks([])
            fig.tight_layout(); fig.savefig(TMPL_DIR / f"{L.patient_id}.png", dpi=80); plt.close(fig)
    F = pd.DataFrame(feats).median(numeric_only=True).to_dict()
    rr_ms = 60000 / F["hr_bpm"]
    F["qtc_bazett_ms"] = F["qt_ms"] / np.sqrt(rr_ms / 1000); F["qtc_fridericia_ms"] = F["qt_ms"] / np.cbrt(rr_ms / 1000)
    paced = F["pacing_spike_frac"] >= 0.5 and F["qrs_ms"] >= 120  # spike alone over-calls (narrow-QRS false positives)
    af = F["rr_cv"] >= 0.10 and abs(F.get("p_amp_II_mV", 0)) < 0.05
    F["rhythm"] = "paced" if paced else ("AF" if af else "sinus_or_other")
    bbb = "not_assessed"
    if "v1_terminal_mV" in F and not paced:
        if F["qrs_ms"] >= 120:
            if F["v1_terminal_mV"] > 0.05 and F.get("i_terminal_mV", 0) < 0:
                bbb = "RBBB_pattern"
            elif F["qrs_net_V1"] < 0 and F.get("qrs_net_I", 0) > 0 and F.get("i_terminal_mV", 0) >= 0:
                bbb = "LBBB_pattern"
            else:
                bbb = "IVCD_or_unclassified"
        else:
            bbb = "none"
    F["bbb"] = bbb
    feat_rows.append(base | dict(in_primary_set=in_p, in_leadII_set=in_2, ecg_status="ok", feature_leads="+".join(use_leads),
                                 n_windows_total=len(W), n_windows_used=len(use),
                                 windows_used_s=";".join(f"{s:.0f}" for s in use.win_start_s)) | F)
    np.savez_compressed(SEG_DIR / f"{L.patient_id}.npz", windows=np.stack(segs), leads=np.array(use_leads),
                        win_start_s=use.win_start_s.values, fs=FS, units="mV", record=rid)
    print(rid, "primary" if in_p else "leadII-only", f"{len(use)}/{len(W)} windows", f"HR {F['hr_bpm']:.0f} QRS {F['qrs_ms']:.0f} {F['rhythm']} {bbb}", flush=True)

feat = pd.DataFrame(feat_rows); feat.to_csv("ecg_features.csv", index=False)
pd.DataFrame(win_rows).to_csv("ecg_windows.csv", index=False)
ex = pd.read_csv("exclusions.csv"); ex = ex[ex.stage != "ecg"]
pd.concat([ex, pd.DataFrame(excl)]).to_csv("exclusions.csv", index=False)

# QC plots: representative (best) window for 10 random patients with segments
rng = np.random.default_rng(SEED)
have = sorted(p.stem for p in SEG_DIR.glob("*.npz"))
for pid in rng.choice(have, size=min(10, len(have)), replace=False):
    z = np.load(SEG_DIR / f"{pid}.npz")
    w, leads = z["windows"][0], list(z["leads"])
    fr = feat[feat.patient_id == pid].iloc[0]
    fig, ax = plt.subplots(len(leads), 1, figsize=(12, 1.8 * len(leads) + 0.6), sharex=True, squeeze=False)
    t = np.arange(w.shape[1]) / FS
    for i, n in enumerate(leads):
        ax[i, 0].plot(t, w[i], lw=0.6, color="k"); ax[i, 0].set_ylabel(f"{n} (mV)")
        ax[i, 0].grid(alpha=0.3)
    ax[0, 0].set_title(f"{pid} ({z['record']}) window @ {z['win_start_s'][0]:.0f} s | HR {fr.hr_bpm:.0f}, QRS {fr.qrs_ms:.0f} ms, "
                       f"QTc(F) {fr.qtc_fridericia_ms:.0f}, PR {fr.pr_ms:.0f}, axis {fr.get('axis_deg', np.nan):.0f}, {fr.rhythm}, {fr.bbb}", fontsize=8)
    ax[-1, 0].set_xlabel("s"); fig.tight_layout(); fig.savefig(PLOT_DIR / f"{pid}.png", dpi=90); plt.close(fig)
print("primary set:", int(feat.in_primary_set.sum()), "| lead II set:", int(feat.in_leadII_set.sum()))
