"""Validate the completed blinded over-read and derive the model inputs (DECISIONS D10, D16, D22-D27).

Reads overread/overread_sheet.csv (filled) and overread_key/review_key.csv, and checks:
  - allowed values: rhythm {sinus, AF, flutter, other}; paced {none, atrial, ventricular, BiV, uncertain};
    bbb {none, RBBB, LBBB, IVCD, uncertain}; confidence {high, medium, low}
  - review IDs, plot_file, leads_shown and n_strips unchanged from the generated sheet (git HEAD~ version not needed:
    the values are regenerated from the key + ecg_segments)
Derives per patient (D22):
  vpaced         = paced in {ventricular, BiV}  OR  (paced == uncertain AND device history shows CRT or PPM)   (D27)
                   device history = JSON `history of patient` OR annotation `Notes:` line,
                   regex  CRT | PPM | PM  (CRT-D / CRT-P / permanent pacemaker). ICD-only stays not paced.
                   "BiV HFrEF" (biventricular failure, TRM267) is deliberately not matched.
  Corrections (investigator, before any model fit; the filled sheet itself is left as read):
                   R55 paced BiV -> ventricular (ICD only, no CRT; D27). Still paced, so vpaced is unchanged.
  Excluded patients (labels.csv excluded_all: D8 TRM137 = R25, D26 TRM145 = R42) are kept in
  overread_derived.csv with excluded_all = True and must be dropped by every analysis.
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
hist["hx_ppm"] = hist.device_text.str.contains(r"PPM|PM", regex=True)
hist["hx_pacer"] = hist.hx_crt | hist.hx_ppm
CORRECTIONS = {("R55", "paced"): ("BiV", "ventricular", "ICD only, no CRT in device history; D27")}
for (rid, col), (was, now, why) in CORRECTIONS.items():
    assert s.loc[s.review_id == rid, col].iloc[0] == was, (rid, col)
    s.loc[s.review_id == rid, col] = now
    log.append(f"correction: {rid} {col} {was} -> {now} ({why})")
d = s.merge(key, on="review_id").merge(hist[["record", "hx_crt", "hx_ppm", "hx_pacer", "device_text"]], on="record", how="left")
d["vpaced"] = d.paced.isin(["ventricular", "BiV"]) | ((d.paced == "uncertain") & d.hx_pacer)
d["vpaced_sens"] = d.paced.isin(["ventricular", "BiV", "uncertain"])
d["vpaced_source"] = np.where(d.paced.isin(["ventricular", "BiV"]), "overread_" + d.paced,
                      np.where((d.paced == "uncertain") & d.hx_crt, "uncertain+CRT_history",
                      np.where((d.paced == "uncertain") & d.hx_ppm, "uncertain+PPM_history", "not_paced")))
d["rhythm_sinus"] = d.rhythm == "sinus"
d = d.rename(columns={"rhythm": "rhythm_overread", "paced": "paced_overread", "bbb": "bbb_overread",
                      "confidence": "overread_confidence", "reason": "overread_reason"})
d = d.merge(lab[lab.is_primary_label_row][["record", "excluded_all"]], on="record", how="left")
cols = ["patient_id", "record", "review_id", "excluded_all", "rhythm_overread", "rhythm_sinus", "paced_overread", "hx_crt", "hx_ppm", "vpaced",
        "vpaced_source", "vpaced_sens", "bbb_overread", "overread_confidence", "overread_reason"]
d[cols].to_csv("overread_derived.csv", index=False)
log.append(f"device field: JSON 'history of patient' + annotation 'Notes:' (regex CRT|PPM|\bPM\b); CRT {int(d.hx_crt.sum())}/{len(d)}, PPM {int(d.hx_ppm.sum())}/{len(d)}")
log.append(f"vpaced (all 63): {int(d.vpaced.sum())} = {d.vpaced_source.value_counts().to_dict()}; vpaced_sens: {int(d.vpaced_sens.sum())}")
# ---- cohort counts (excluded_all dropped) ----
feat = pd.read_csv("ecg_features.csv")
C = lab[lab.is_primary_label_row & ~lab.excluded_all].merge(feat[["record", "in_primary_set", "in_leadII_set"]], on="record", how="left").merge(d.drop(columns="excluded_all"), on=["patient_id", "record"], how="left")
for nm, m in [("primary I+II+V1", C.in_primary_set.fillna(False).astype(bool)), ("lead II", C.in_leadII_set.fillna(False).astype(bool))]:
    c = C[m]
    log.append(f"[{nm}] n={len(c)}; vpaced {int(c.vpaced.sum())} {c[c.vpaced].vpaced_source.value_counts().to_dict()}; vpaced_sens {int(c.vpaced_sens.sum())}; "
               f"S5a read V/BiV {int(c.paced_overread.isin(['ventricular','BiV']).sum())}; rhythm {c.rhythm_overread.value_counts().to_dict()}; bbb {c.bbb_overread.value_counts().to_dict()}; "
               f"CI<2.2 {int((c.CI<2.2).sum())}/{int(c.CI.notna().sum())}; CI<1.8 {int((c.CI<1.8).sum())}/{int(c.CI.notna().sum())}; "
               f"CPO<0.8 {int((c.CPO_W<0.8).sum())}/{int(c.CPO_W.notna().sum())}; PAPi n {int(c.log_PAPi.notna().sum())}, PAPi<1.85 {int((c.PAPi<1.85).sum())}; "
               f"CI_wang<2.2 {int((c.CI_wang_ref<2.2).sum())}/{int(c.CI_wang_ref.notna().sum())}; CI_wang<1.8 {int((c.CI_wang_ref<1.8).sum())}; CO_wang<6 {int((c.CO_wang_ref<6).sum())}/{int(c.CO_wang_ref.notna().sum())}; "
               f"inotrope {c[c.baseline_on_inotrope==True].patient_id.tolist()}")
Path("outputs/overread_validation.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
print("\n".join(log))
