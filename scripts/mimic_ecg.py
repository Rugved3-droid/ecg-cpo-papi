"""ECG + ABP window features for the MIMIC-III windows (125 Hz monitor leads).
ECG: upsampled 125 -> 500 Hz, then the Phase 0 (s03_ecg.py) beat detection / template / delineation logic,
copied here unchanged in substance so it can be imported (s03 runs on import). Lead II is the primary lead;
a second lead (first of V, MCL1, AVF, I, III, ...) adds QRS amplitude/area only.
ABP (comparison arm only): beat-wise systolic/diastolic/mean, pulse pressure, max dP/dt, systolic duration,
pulse-contour proxies (PP*HR, Liljestrand PP/(SBP+DBP)*HR).
"""
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks, resample_poly

FS = 500
PRE, POST = int(0.40 * FS), int(0.60 * FS)
ms = lambda n: n / FS * 1000
_bb, _ab = butter(2, [5 / 250, 25 / 250], "band")
_bl, _al = butter(2, 0.7 / 250)
_bh, _ah = butter(2, 0.5 / 250, "high")
_lp, _alp = butter(3, 40 / 250)
SECOND = ["V", "MCL1", "MCL", "V1", "V2", "V5", "AVF", "I", "III", "AVL", "AVR"]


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
    beats = np.stack([C[:, p - PRE:p + POST] for p in pk], 1)
    T = np.median(beats, 1)
    r = np.array([[np.corrcoef(b, T[l])[0, 1] for b in beats[l]] for l in range(C.shape[0])])
    return T, r, pk


def delineate(T, names, rr_s):
    out = {}
    v = np.sqrt(sum(np.gradient(t) ** 2 for t in T)); v = np.convolve(v, np.ones(5) / 5, "same")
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
    on, off = on - 2, off + 4
    out["qrs_ms"] = ms(off - on)
    iso = {n: np.median(T[i, on - int(0.03 * FS):on - int(0.01 * FS)]) for i, n in enumerate(names)}
    for i, n in enumerate(names):
        q = T[i, on:off + 1] - iso[n]
        tag = "II" if n == "II" else "L2"
        out[f"qrs_ptp_{tag}"] = float(np.ptp(q)); out[f"qrs_net_{tag}"] = float(q.sum() / FS)
        out[f"r_{tag}"] = float(max(q.max(), 0)); out[f"s_{tag}"] = float(max(-q.min(), 0))
    t2 = T[names.index("II")] - iso["II"]
    a, b = max(on - int(0.25 * FS), int(0.17 * FS)), on - int(0.06 * FS)
    seg = t2[a:b]; ip = int(np.argmax(np.abs(seg))); jp = a + ip
    lb = float(np.median(t2[jp - int(0.16 * FS):jp - int(0.10 * FS)]))
    pamp = float(t2[jp] - lb); out["p_amp_II"] = float(seg[ip])
    if abs(pamp) >= 0.04:
        j = jp
        while j > jp - int(0.12 * FS) and abs(t2[j] - lb) > 0.15 * abs(pamp):
            j -= 1
        out["pr_ms"] = ms(on - j)
    else:
        out["pr_ms"] = np.nan
    ta, tb = off + int(0.08 * FS), min(T.shape[1] - 5, on + int(min(0.65 * rr_s, 0.55) * FS))
    ts = t2[ta:tb]
    if len(ts) > 5:
        it = int(np.argmax(np.abs(ts))); tp = ta + it; sgn = np.sign(t2[tp]); out["t_amp_II"] = float(t2[tp])
        g = np.gradient(t2); after = slice(tp, min(tp + int(0.20 * FS), tb))
        k = tp + int(np.argmax(-sgn * g[after])) if after.stop > after.start else tp
        tend = k - t2[k] / g[k] if (g[k] != 0 and sgn != 0) else np.nan
        out["qt_ms"] = ms(tend - on) if np.isfinite(tend) and on < tend < on + rr_s * FS else np.nan
    else:
        out["qt_ms"] = np.nan; out["t_amp_II"] = np.nan
    return out


def ecg_features(sig, names, fs_in=125):
    """sig: samples x channels (float), names: channel names. Returns dict (NaN-filled on failure)."""
    names = list(names)
    good = lambda n: n in names and np.isnan(sig[:, names.index(n)].astype(np.float64)).mean() < 0.2
    col = lambda n: np.nan_to_num(sig[:, names.index(n)].astype(np.float64))
    src = "II"
    if good("II"):
        x2 = col("II")
    elif good("I") and good("III"):
        x2 = col("I") + col("III"); src = "I+III"  # Einthoven: II = I + III
    else:
        alt = next((n for n in ["I", "III", "AVF", "V", "MCL1", "MCL", "AVL", "AVR"] if good(n)), None)
        if alt is None:
            return {"ecg_ok": 0, "lead_src": "none"}
        x2 = col(alt); src = alt  # stands in for II; flagged via lead_src
    l2 = next((n for n in SECOND if good(n) and n != src), None)
    use = ["II"] + ([l2] if l2 else [])
    X = np.stack([x2] + ([col(l2)] if l2 else []))
    X = resample_poly(X, FS // fs_in, 1, axis=1)
    X = filtfilt(_lp, _alp, filtfilt(_bh, _ah, X, axis=1), axis=1)
    out = {"ecg_ok": 0, "has_L2": int(l2 is not None), "lead_src": src, "lead_is_II": int(src in ("II", "I+III"))}
    if np.std(X[0]) < 0.01:
        return out
    pk = detect_beats(X)
    if len(pk) < 10:
        return out
    rr = np.diff(pk) / FS; rr = rr[(rr > 0.3) & (rr < 2.0)]
    if len(rr) < 8:
        return out
    hr = 60 / np.median(rr)
    out.update(hr_ecg=hr, rr_cv=float(np.std(rr) / np.mean(rr)), rr_rmssd_ms=float(np.sqrt(np.mean(np.diff(rr) ** 2)) * 1000),
               rr_iqr_ms=float(np.subtract(*np.percentile(rr, [75, 25])) * 1000), n_beats=len(pk))
    T, r, pk2 = templates(X, pk)
    if T is None:
        return out
    out["tmpl_r_II"] = float(np.median(r[0]))
    out["tmpl_r_II_lo"] = float(np.percentile(r[0], 10))
    try:
        d = delineate(T, use, float(np.median(rr)))
    except Exception:
        return out
    out.update(d)
    rr_s = float(np.median(rr))
    if np.isfinite(out.get("qt_ms", np.nan)):
        out["qtc_b"] = out["qt_ms"] / np.sqrt(rr_s); out["qtc_f"] = out["qt_ms"] / rr_s ** (1 / 3)
    out["ecg_ok"] = int(out["tmpl_r_II"] >= 0.66)
    return out


def abp_features(x, fs=125):
    x = np.asarray(x, np.float64)
    if np.isnan(x).mean() > 0.2:
        return {"abp_ok": 0}
    x = np.nan_to_num(x, nan=np.nanmedian(x))
    if np.std(x) < 2 or np.median(x) < 20:
        return {"abp_ok": 0}
    b, a = butter(3, 15 / (fs / 2)); xf = filtfilt(b, a, x)
    pk, _ = find_peaks(xf, distance=int(0.3 * fs), prominence=10)
    if len(pk) < 10:
        return {"abp_ok": 0}
    feet = [int(np.argmin(xf[p0:p1])) + p0 for p0, p1 in zip(pk[:-1], pk[1:])]
    sbp = np.median(xf[pk[1:]]); dbp = np.median(xf[feet]); mbp = float(np.mean(xf))
    rr = np.median(np.diff(pk)) / fs; hr = 60 / rr; pp = sbp - dbp
    dpdt = np.median([np.max(np.gradient(xf[f:p])) * fs for f, p in zip(feet, pk[1:]) if p - f > 2])
    # systolic duration: foot -> dicrotic minimum proxy (first local min of the down-slope after the peak)
    sd = []
    for f, p in zip(feet, pk[1:]):
        seg = xf[p:p + int(0.5 * fs)]; g = np.gradient(seg)
        j = np.flatnonzero((g[:-1] < 0) & (g[1:] >= 0))
        if len(j):
            sd.append((p - f + j[0]) / fs)
    sd = float(np.median(sd)) if sd else np.nan
    return {"abp_ok": 1, "sbp": sbp, "dbp": dbp, "mbp": mbp, "pp": pp, "hr_abp": hr, "dpdt_max": dpdt, "sys_dur_s": sd,
            "pp_hr": pp * hr, "lilj": pp / (sbp + dbp) * hr, "pp_over_mbp": pp / max(mbp, 1)}
