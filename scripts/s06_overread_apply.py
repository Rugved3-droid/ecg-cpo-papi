"""Validate the completed blinded over-read and derive the model inputs (DECISIONS D10, D16, D22-D24).

Reads overread/overread_sheet.csv (filled) and overread_key/review_key.csv, and checks:
  - allowed values: rhythm {sinus, AF, flutter, other}; paced {none, atrial, ventricular, BiV, uncertain};
    bbb {none, RBBB, LBBB, IVCD, uncertain}; confidence {high, medium, low}
  - review IDs, plot_file, leads_shown and n_strips unchanged from the generated sheet (git HEAD~ version not needed:
    the values are regenerated from the key + ecg_segments)
Derives per patient (D22):
  vpaced         = paced in {ventricular, BiV}  OR  (paced == uncertain AND device history shows CRT)
                   device history = JSON `history of patient` OR annotation `Notes:` line, regex "CRT"
                   (CRT-D / CRT-P). No record mentions a BiV *device* by another name; "BiV HFrEF"
                   (biventricular failure, TRM267) is deliberately not matched.
  vpaced_sens    = paced in {ventricular, BiV, uncertain}   (sensitivity S5b, unchanged)
  rhythm_sinus   = rhythm == sinus   (non-sinus = AF / flutter / other)
  bbb_overread   = descriptive only (D23: removed as a model feature)
Outputs: overread_derived.csv (one row per patient; contains record IDs, so it's written outside overread/)
         outputs/overread_validation.txt
Usage: .venv/Scripts/python -I scripts/s06_overread_apply.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ALLOWED = {"rhythm": {"sinus", "AF", "flutter", "other"},
           "paced": {"none", "atrial", "ventricular", "BiV", "uncertain"},
           "bbb": {"none", "RBBB", "LBBB", "IVCD", "uncertain"},
           "confidence": {"high", "medium", "low"}}
s = pd.read_csv("overread/overread_sheet.csv", dtype=str).fillna("")
key = pd.read_csv("overread_key/review_key.csv")
lab = pd.read_csv("labels.csv"); ann = pd.read_csv("outputs/annotation_phases.csv")
log = []
viol = [(r.review_id, c, r[c]) for c, a in ALLOWED.items() if c in s for _, r in s[~s[c].isin(a)].iterrows()]
log.append(f"rows: {len(s)}; duplicate review IDs: {int(s.review_id.duplicated().sum())}")
log.append(f"allowed-value violations: {viol if viol else 'none'}")
missing = [c for c in ALLOWED if c not in s]
log.append(f"missing columns: {missing or 'none'}")
# structural check against the key + segments (what s05 generated)
gen = []
for _, k in key.iterrows():
    z = np.load(Path("ecg_segments") / f"{k.patient_id}.npz")
    gen.append(dict(review_id=k.review_id, plot_file=f"plots/{k.review_id}.png", leads_shown="+".join(z["leads"]), n_strips=str(z["windows"].shape[0])))
g = pd.DataFrame(gen).set_index("review_id")
chk = s.set_index("review_id")[["plot_file", "leads_shown", "n_strips"]]
log.append(f"generated columns unchanged: {bool((chk.loc[g.index] == g).all().all()) and set(chk.index) == set(g.index)}")

hist = lab[lab.is_primary_label_row][["record", "history"]].merge(ann[["record", "ann_notes"]], on="record", how="left").fillna("")
hist["device_text"] = hist.history + " | " + hist.ann_notes
hist["hx_crt"] = hist.device_text.str.contains(r"CRT", regex=True)
d = s.merge(key, on="review_id").merge(hist[["record", "hx_crt", "device_text"]], on="record", how="left")
d["vpaced"] = d.paced.isin(["ventricular", "BiV"]) | ((d.paced == "uncertain") & d.hx_crt)
d["vpaced_sens"] = d.paced.isin(["ventricular", "BiV", "uncertain"])
d["vpaced_source"] = np.where(d.paced.isin(["ventricular", "BiV"]), "overread_" + d.paced,
                      np.where((d.paced == "uncertain") & d.hx_crt, "uncertain+CRT_history", "not_paced"))
d["rhythm_sinus"] = d.rhythm == "sinus"
d = d.rename(columns={"rhythm": "rhythm_overread", "paced": "paced_overread", "bbb": "bbb_overread",
                      "confidence": "overread_confidence", "reason": "overread_reason"})
cols = ["patient_id", "record", "review_id", "rhythm_overread", "rhythm_sinus", "paced_overread", "hx_crt", "vpaced",
        "vpaced_source", "vpaced_sens", "bbb_overread", "overread_confidence", "overread_reason"]
d[cols].to_csv("overread_derived.csv", index=False)
log.append(f"device field: JSON 'history of patient' + annotation 'Notes:' (regex CRT); patients with CRT history: {int(d.hx_crt.sum())}/{len(d)}")
log.append(f"vpaced (all 63): {int(d.vpaced.sum())} = {d.vpaced_source.value_counts().to_dict()}; vpaced_sens: {int(d.vpaced_sens.sum())}")
Path("outputs/overread_validation.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
print("\n".join(log))
