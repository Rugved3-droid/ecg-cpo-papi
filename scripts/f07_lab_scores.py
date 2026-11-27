"""A5 (protocol_addendum_a5.md; POST HOC): two prespecified ECG-phenotype scores from ECGFounder's own 150 diagnosis outputs.
S_LV (LV disease / low-output phenotype) and S_RV (RV strain phenotype) = mean of per-label z-scored logits; z-scoring
uses MIMIC-III development windows only. Writes outputs/fm_lab/<cohort>_fm32.csv (columns s_lv, s_rv) so f02-f04/f06
run unchanged with ECG_FMSET=LAB. Reads no outcome label.
Usage: .venv/Scripts/python -I scripts/f07_lab_scores.py
"""
import sys, json, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import fm_lib as L

TASKS = [t.strip() for t in open(L.FM_DIR / "src" / "tasks.txt", encoding="utf-8")]
SETS = {"s_lv": ["LEFT ATRIAL ENLARGEMENT", "LOW VOLTAGE QRS", "ANTERIOR INFARCT", "LEFT BUNDLE BRANCH BLOCK",
                 "LEFT VENTRICULAR HYPERTROPHY", "PROLONGED QT", "NONSPECIFIC INTRAVENTRICULAR CONDUCTION DELAY"],
        "s_rv": ["RIGHT BUNDLE BRANCH BLOCK", "RIGHT AXIS DEVIATION", "RIGHT ATRIAL ENLARGEMENT",
                 "RIGHT VENTRICULAR HYPERTROPHY", "PULMONARY DISEASE PATTERN"]}

if __name__ == "__main__":
    assert L.A5, "run with ECG_FMSET=LAB"
    L.OUT.mkdir(parents=True, exist_ok=True)
    idx = {k: [TASKS.index(t) for t in v] for k, v in SETS.items()}
    lg = lambda P: np.log(np.clip(P, 1e-6, 1 - 1e-6) / (1 - np.clip(P, 1e-6, 1 - 1e-6)))
    Pd = lg(np.load(L.RAW / "mimic_dev_probs.npy")); ok = np.isfinite(Pd).all(1)
    mu, sd = Pd[ok].mean(0), Pd[ok].std(0) + 1e-8
    for name in ["mimic_dev", "mimic_test", "vitaldb", "scg"]:
        Z = (lg(np.load(L.RAW / f"{name}_probs.npy")) - mu) / sd
        D = pd.read_csv(L.RAW / f"{name}_ids.csv")
        for k, ii in idx.items():
            D[k] = Z[:, ii].mean(1)
        D.to_csv(L.OUT / f"{name}_fm32.csv", index=False)
        print(f"{name}: {len(D)} rows, {D.s_lv.notna().sum()} scored; s_lv sd {D.s_lv.std():.2f}, s_rv sd {D.s_rv.std():.2f}, r(s_lv,s_rv) {D.s_lv.corr(D.s_rv):.2f}")
    g = json.load(open(Path("outputs/fm/sanity_gate.json"))); g["note"] = "A5 reuses the A4.1 encoder gate (same encoder, same inputs)"
    json.dump(g, open(L.OUT / "sanity_gate.json", "w"), indent=1)
    json.dump({"labels": SETS, "indices": idx, "z_from": "mimic_dev windows"}, open(L.OUT / "label_sets.json", "w"), indent=1)
