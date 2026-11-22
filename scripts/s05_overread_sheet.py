"""Blinded clinician over-read sheet (DECISIONS D10).

For every patient with an ECG segment (n = 63), writes one plot showing the selected 10-s rhythm strips (up to 3,
all available leads among I/II/V1) and the median beat per lead. Plots are labelled by a random review ID only.
No record/patient ID, no hemodynamic value, no label and no automated rhythm/BBB/interval call is shown.

Outputs:
  overread/overread_sheet.csv   review_id, plot_file, leads_shown, n_strips + blank columns to fill:
                                rhythm (sinus/AF/flutter/other), paced (none/atrial/ventricular/BiV/uncertain),
                                bbb (none/RBBB/LBBB/IVCD/uncertain), reviewer_comment
  overread/index.md             plot index
  overread/plots/R##.png
  overread_key/review_key.csv   review_id -> patient_id/record. Kept OUTSIDE overread/ so the reviewer
                                folder contains nothing identifying. Don't open it before the sheet is complete.
Usage: .venv/Scripts/python -I scripts/s05_overread_sheet.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import neurokit2 as nk
import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt, find_peaks

SEED = 20261121; FS = 500
OUT = Path("overread"); PL = OUT / "plots"; PL.mkdir(parents=True, exist_ok=True)
KEY = Path("overread_key"); KEY.mkdir(exist_ok=True)
_bb, _ab = butter(2, [5 / 250, 25 / 250], "band")

def beats(X):
    e = np.zeros(X.shape[1])
    for x in X:
        g = np.abs(np.gradient(filtfilt(_bb, _ab, x))); e += g / (np.median(g) + 1e-9)
    e = np.convolve(e, np.ones(40) / 40, "same")
    return find_peaks(e, distance=int(0.3 * FS), height=0.35 * np.percentile(e, 98))[0]

pids = sorted(p.stem for p in Path("ecg_segments").glob("*.npz"))
rng = np.random.default_rng(SEED)
order = rng.permutation(len(pids))
rows, keyrows = [], []
for k, idx in enumerate(order, start=1):
    pid = pids[idx]; rid = f"R{k:02d}"
    z = np.load(Path("ecg_segments") / f"{pid}.npz")
    W, leads = z["windows"], list(z["leads"])
    nW, nL = W.shape[0], len(leads)
    fig = plt.figure(figsize=(14, 1.3 * nW * nL + 2.6))
    gs = fig.add_gridspec(nW * nL + 1, 4)
    t = np.arange(W.shape[2]) / FS
    for w in range(nW):
        for i, n in enumerate(leads):
            ax = fig.add_subplot(gs[w * nL + i, :3])
            ax.plot(t, W[w, i], lw=0.6, color="k"); ax.set_ylabel(n, rotation=0, labelpad=12)
            ax.set_xlim(0, 10); ax.set_xticks(np.arange(0, 10.01, 0.2), minor=True); ax.grid(which="both", alpha=0.25)
            if i == 0: ax.set_title(f"strip {w + 1} of {nW} (10 s, mV)", fontsize=8, loc="left")
            if not (w == nW - 1 and i == nL - 1): ax.set_xticklabels([])
    # median beat from all strips, per lead
    axm = fig.add_subplot(gs[:, 3])
    for i, n in enumerate(leads):
        segs = []
        for w in range(nW):
            c = nk.ecg_clean(W[w, i], sampling_rate=FS)
            for p in beats(np.stack([nk.ecg_clean(W[w, j], sampling_rate=FS) for j in range(nL)])):
                if p >= 200 and p + 300 <= W.shape[2]:
                    segs.append(c[p - 200:p + 300])
        if segs:
            m = np.median(segs, 0)
            axm.plot((np.arange(500) - 200) / FS * 1000, m - 1.5 * i, lw=1, label=n)
    axm.set_title("median beat (offset per lead)", fontsize=8); axm.set_xlabel("ms"); axm.set_yticks([]); axm.legend(fontsize=7)
    fig.suptitle(f"Review ID {rid}", fontsize=11, x=0.02, ha="left")
    fig.tight_layout(); fig.savefig(PL / f"{rid}.png", dpi=85); plt.close(fig)
    rows.append(dict(review_id=rid, plot_file=f"plots/{rid}.png", leads_shown="+".join(leads), n_strips=nW,
                     rhythm="", paced="", bbb="", reviewer_comment=""))
    keyrows.append(dict(review_id=rid, patient_id=pid, record=str(z["record"])))

pd.DataFrame(rows).to_csv(OUT / "overread_sheet.csv", index=False)
pd.DataFrame(keyrows).to_csv(KEY / "review_key.csv", index=False)
with open(OUT / "index.md", "w", encoding="utf-8") as f:
    f.write("# Blinded ECG over-read\n\n")
    f.write("Fill in `overread_sheet.csv`, one row per review ID. Allowed values:\n\n")
    f.write("- **rhythm**: sinus / AF / flutter / other\n- **paced**: none / atrial / ventricular / BiV / uncertain\n"
            "- **bbb**: none / RBBB / LBBB / IVCD / uncertain\n\n")
    f.write("Only leads I, II and V1 exist (some patients have lead II only), so mark `uncertain` when the available leads "
            "can't support a call. Strips are 10 s each, already selected for signal quality; the median beat is on the right. "
            "No clinical or hemodynamic information is included.\n\n| Review ID | Leads | Strips | Plot |\n|---|---|---|---|\n")
    for r in rows:
        f.write(f"| {r['review_id']} | {r['leads_shown']} | {r['n_strips']} | [{r['plot_file']}]({r['plot_file']}) |\n")
print(f"wrote {len(rows)} plots, overread/overread_sheet.csv, overread/index.md, overread_key/review_key.csv")
