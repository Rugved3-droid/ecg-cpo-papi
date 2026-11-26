"""Online Resource 1 (ESM_1) for the CRC manuscript: methods detail, protocol timeline, and full result tables
read from the committed outputs.   python -I paper/crc/build/build_esm.py  ->  paper/crc/ESM_1.docx (PDF via Word)
"""
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Mm, Pt

B = Path(__file__).resolve().parent; OUT = B.parent; R = B.parents[2]; O = R / "outputs"
N = json.load(open(B / "numbers.json", encoding="utf-8"))
TITLE = ("Does the electrocardiogram add hemodynamic information beyond heart rate? A three-cohort study of cardiac "
         "output, cardiac power output and pulmonary artery pulsatility index")
doc = Document(); st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(9.5)
sec = doc.sections[0]; sec.orientation = WD_ORIENT.LANDSCAPE; sec.page_width, sec.page_height = Mm(297), Mm(210)
for s in ["left_margin", "right_margin", "top_margin", "bottom_margin"]:
    setattr(sec, s, Mm(18))


def P(t, bold=False, size=None, italic=False):
    p = doc.add_paragraph(); r = p.add_run(t); r.bold = bold; r.italic = italic
    if size:
        r.font.size = Pt(size)
    return p


def H(t):
    P(t, bold=True, size=11.5)


def tab(df, size=7.5, fmt=3):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else f"{v:.{fmt}f}".replace("-", "−"))
    t = doc.add_table(rows=len(df) + 1, cols=len(df.columns)); t.style = "Table Grid"
    for j, c in enumerate(df.columns):
        r = t.cell(0, j).paragraphs[0].add_run(str(c)); r.bold = True; r.font.size = Pt(size)
    for i, row in enumerate(df.itertuples(index=False), 1):
        for j, v in enumerate(row):
            r = t.cell(i, j).paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
    doc.add_paragraph()


P("Online Resource 1", bold=True, size=14)
P(TITLE, bold=True, size=11)
P("Clinical Research in Cardiology. Rugved Parmar, Md Fahim, Adam Budzikowski. Corresponding author: Rugved Parmar, "
  "Department of Internal Medicine, SUNY Downstate Health Sciences University, Brooklyn, NY, USA; parmarrugved@gmail.com")
P("Contents: S1 Protocol timeline. S2 ECG and arterial pressure features. S3 Model settings. S4 Simulation settings. "
  "S5 SCG-RHC results. S6 MIMIC-III results. S7 VitalDB results. S8 Equivalence classification of all contrasts. "
  "S9 Diagnostics for the lead II baseline AUROC. All tables are generated from the committed result files; "
  "values are unrounded estimates shown to three decimals.")

H("S1 Protocol timeline (git commits)")
tab(pd.DataFrame([
    ["2026-11-22", "8053e36", "SCG-RHC protocol v1.0 frozen before any model was fit (blinded over-read complete 2026-11-21)"],
    ["2026-11-24", "1702990", "SCG-RHC results per protocol"],
    ["2026-11-25", "b4920ab", "VitalDB protocol v1.0 frozen; extractor and models tested on 3 pilot cases only"],
    ["2026-11-25", "e81d048", "VitalDB results per protocol; post hoc elapsed-time comparator"],
    ["2026-11-25", "8d678c2", "MIMIC-III locked-test evaluation prespecified before any test label was read"],
    ["2026-11-25", "b50e97e", "MIMIC-III locked test evaluated once"],
    ["2026-11-25", "ffd29c0", "Addendum A2 frozen after external methods critique (post hoc analyses, SESOI, simulations)"],
    ["2026-11-25/26", "e819063, 120f580", "Diagnostic pass A3 after second critique (logged before running): time-only comparator, "
                                           "6-anchor baseline, morphology block, lead II baseline AUROC diagnostics"],
], columns=["Date", "Commit", "Event"]), size=8)
P("All commits are public at https://github.com/Rugved3-droid/ecg-cpo-papi.")
P("Development choices in MIMIC-III (feature set, hyperparameters, a 1-D convolutional network that was not carried forward) "
  "were made on development patients only. No model was refit after the test set was read.")

H("S2 Features")
P("Monitor/intraoperative ECG (MIMIC-III 125 Hz; VitalDB 500 Hz, resampled to the same pipeline), 120-s window ending at the "
  "anchor or event. Lead II, or I + III when II was absent; a second lead when available. Window accepted when median "
  "beat-to-template correlation >= 0.66.")
tab(pd.DataFrame([
    ["hr_ecg", "Heart rate from R-R intervals (bpm)"], ["rr_cv, rr_rmssd_ms, rr_iqr_ms", "R-R variability: coefficient of variation, RMSSD, interquartile range"],
    ["tmpl_r_II, tmpl_r_II_lo", "Median and 10th percentile beat-to-template correlation"], ["qrs_ms", "QRS duration"],
    ["qrs_ptp, qrs_net, r, s (II and second lead)", "QRS peak-to-peak and net area, R and S amplitudes"],
    ["p_amp_II, pr_ms", "P amplitude and PR interval"], ["t_amp_II, qt_ms, qtc_b, qtc_f", "T amplitude, QT, Bazett- and Fridericia-corrected QT"],
    ["has_L2, lead_is_II", "Second lead present; primary lead is native or derived lead II"],
    ["ABP arm", "Systolic, diastolic, mean and pulse pressure; HR from ABP; max dP/dt; systolic duration; pulse pressure x HR; "
                "Liljestrand estimate; pulse pressure / mean pressure"],
], columns=["Feature", "Definition"]), size=8)
P("SCG-RHC (Mac-Lab, leads I, II, V1; median of up to three 10-s windows): PR, QRS, QTc (Bazett, Fridericia), frontal axis, "
  "V1 R and S amplitudes and log(R/S), P amplitude in II, QRS peak-to-peak in I, II and V1, and rhythm from the blinded over-read. "
  "Missing PR or R/S handled by training-fold median imputation with a missing indicator.")

H("S3 Model settings")
P("Gradient-boosted trees (scikit-learn HistGradientBoostingRegressor): max_iter 300, learning rate 0.05, max_leaf_nodes 15, "
  "min_samples_leaf 40, l2_regularization 1.0; fixed before the MIMIC-III test set and reused unchanged in VitalDB. "
  "SCG-RHC: L2-penalised logistic and ridge regression; penalty grid 10^k, k = -3 to 3 in steps of 0.5; inner leave-one-patient-out "
  "selection by log loss (binary) or mean squared error (continuous); predictors standardised within training folds. "
  "VitalDB anchors: every 300 s; CO label median Vigilance CO over [t+60, t+360] s; PAPi from median pressures over [t-60, t+60] s; "
  "arterial pressure quality rule MAP 20-200 mmHg and SBP < 300 mmHg; at least 12 valid anchors per case and target. "
  "Bootstrap: 2,000 patient-cluster resamples, paired. 15-min direction: change >= 10% of baseline CO, ties counted as misses, "
  "overlapping pairs retained.")

H("S4 Simulation settings")
P("Sim 1: n in {20, 37, 60}, event rate 0.3 or 0.6, 5 standard-normal noise predictors, nested L2-logistic pipeline as in SCG-RHC; "
  "40 replicates for leave-one-out AUROC; 10 replicates (n = 37, rate 0.6) for leave-pair-out AUROC. An intercept-only model's "
  "leave-one-out AUROC is 0 analytically. Sim 2: 60 patients x 80 time points; CO_it = mu_i + a_i f(t) + e, with f a logistic step "
  "at t = 0.6 (slope 25), mu ~ N(6, 1.5), a ~ N(2, 0.7), e ~ N(0, 0.6); five features x_kit = g_ki + b_k t + u, g ~ N(0, 1), "
  "b ~ N(1, 0.3), u ~ N(0, 0.3), independent of mu and a. Gradient-boosted trees as in S3; 5-fold random or patient-grouped "
  "splits; 20 replicates.")
S1 = pd.read_csv(O / "simulation/sim1_lopo_inversion.csv"); tab(S1)
S2 = pd.read_csv(O / "simulation/sim2_time_confounding.csv"); tab(S2.describe().loc[["mean", "min", "max"]].drop(columns="rep").reset_index())

H("S5 SCG-RHC results")
P("Prespecified leave-one-patient-out metrics (main analysis):")
M = pd.read_csv(O / "phase1/metrics.csv"); tab(M[M.analysis == "main"].drop(columns=["analysis"]))
P("Post hoc leave-pair-out AUROC, Brier score and log loss:")
L = pd.read_csv(O / "phase1/a2_lpo_results.csv"); tab(L)
tab(pd.read_csv(O / "phase1/a2_lpo_contrasts.csv"))

H("S6 MIMIC-III results")
P("Label audit (CO values from monitor numerics):"); tab(pd.read_csv(O / "mimic3/a2_label_audit.csv"))
P("Locked test set, all models:"); tab(pd.read_csv(O / "mimic3/test_results.csv"))
tab(pd.read_csv(O / "mimic3/test_contrasts.csv"))
P("Same-learner ladder (post hoc):"); tab(pd.read_csv(O / "mimic3/a2_ladder_results.csv"))
tab(pd.read_csv(O / "mimic3/a2_ladder_contrasts.csv")); tab(pd.read_csv(O / "mimic3/a3_L4_vs_L3.csv"))

H("S7 VitalDB results")
P("Prespecified analysis (full-case centering) and sensitivity analyses S1-S5:")
tab(pd.read_csv(O / "vitaldb/analysis_results.csv")); tab(pd.read_csv(O / "vitaldb/analysis_contrasts.csv"))
P("Post hoc elapsed-time comparator:"); tab(pd.read_csv(O / "vitaldb/posthoc_time_results.csv")); tab(pd.read_csv(O / "vitaldb/posthoc_time_contrasts.csv"))
P("Post hoc past-only analysis, all targets (first 3 anchors as baseline):")
tab(pd.read_csv(O / "vitaldb/a2_realtime_results.csv")); tab(pd.read_csv(O / "vitaldb/a2_realtime_contrasts.csv"))
P("Post hoc past-only analysis, time-only comparator and 6-anchor baseline (CO):")
tab(pd.read_csv(O / "vitaldb/a3_results.csv")); tab(pd.read_csv(O / "vitaldb/a3_contrasts.csv"))
P("Temperature, potassium and ionised calcium (post hoc, explanatory):")
tab(pd.read_csv(O / "vitaldb/posthoc_physiology_models.csv"))
P("Naive (leaky) vs patient-held-out designs:"); tab(pd.read_csv(O / "vitaldb/posthoc_naive_designs.csv"))

H("S8 Equivalence classification")
tab(pd.read_csv(O / "a2_equivalence.csv"))

H("S9 Lead II CI < 1.8 baseline AUROC diagnostics")
P(f"The inner loop selected the largest penalty (1000) in 3,658 of 3,660 pair fits. Fixed-penalty leave-pair-out AUROC ranged from "
  f"0.361 (penalty <= 0.03) to 0.204 (penalty 1000). Permutation null ({N['perm_n']} permutations, full nested procedure): mean "
  f"{N['perm_mean']}, 2.5-97.5th percentile {N['perm_lo']}-{N['perm_hi']}; one-sided p = {N['perm_p']}.")
tab(pd.read_csv(O / "phase1/a3_lpo_B_per_event.csv"))

doc.save(OUT / "ESM_1.docx"); print("ESM_1.docx written")
