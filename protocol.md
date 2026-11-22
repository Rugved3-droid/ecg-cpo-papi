# Pre-registration protocol (DRAFT for investigator review)

**Status:** draft v0.1, written 2026-11-21 after Phase 0. **Not yet registered.** The investigator dates and freezes it below; nothing in Phase 1 may run before then.
**Registered on:** ____________ (date)  **By:** ____________  **Frozen commit:** ____________

Study: does a reduced-lead Mac-Lab ECG (I, II, V1) carry information about invasively measured right-heart function (PAPi) and cardiac output (CI), beyond heart rate, age and sex?
Data: SCG-RHC v1.0.0 (PhysioNet, doi:10.13026/133d-pk11). Phase 0 outputs (`labels.csv`, `ecg_features.csv`, `ecg_segments/`, `phase0_report.md`) and `DECISIONS.md` D1–D5 / F1–F4 are inputs to this protocol.

All choices below were made from label counts and data availability only. **No model has been fit on these data.**

---

## 1. Cohort and unit of analysis
- Unit: patient. Each patient's first available procedure (TRM153 → RHC2), baseline hemodynamics only.
- **Primary analytic cohort:** patients in the I + II + V1 set (Phase 0: **n = 39**).
- **Sensitivity cohort:** lead II set (Phase 0: **n = 63**; contains all 39).
- Kept and flagged, not excluded, in the primary analysis: baseline on inotrope (TRM163, TRM267 in the ECG cohorts), VAD (TRM137), OHT, device. They are removed in sensitivity analysis S4. *[Investigator: confirm, or move any of these to exclusion now.]*
- ECG: up to 3 QC-passing 10-s windows from the pre-intervention period (whole record, or the first 5 min if the procedure included a challenge; F1). Features are the median over windows.

## 2. Targets and thresholds (chosen from Phase 0 counts only)
Rule: a binary target needs ≥ 10 positives in the primary cohort; otherwise it is modelled as continuous.

| Role | Target | Form | Primary-cohort count | Reason |
|---|---|---|---|---|
| **Primary 1** | PAPi = (PASP − PADP)/RAP | **continuous**, modelled as log(PAPi) | PAPi < 1.85: 6/39; < 1.0: 1/39 | No threshold has ≥ 10 positives. The log handles right skew (RAP ≤ 3 in 11/73 makes PAPi large). |
| **Primary 2** | CI = TD CO / BSA (Mosteller) | **binary CI < 2.2** | 24/39 (15 negatives) | Meets the rule; a standard low-output threshold. |
| Secondary | CI | continuous | — | |
| Secondary | CI < 1.8 | binary | 14/39 | Meets the rule; reported, not tested for the primary hypothesis. |
| Secondary | CPO = MAP·CO/451 | continuous | CPO < 0.6: 10/38 (borderline) | MAP is a single intake BP, not simultaneous (D3, F2). |

*[Investigator decision pending: CI from Mosteller BSA (as above) or the dataset's `TDCIL/min/m^2`. The latter reproduces Wang et al.'s 36/15 exactly (phase0_report §4). If switched, the CI < 2.2 count in the primary cohort must be re-read from the labels before freezing.]*

## 3. Predictors
**Baseline model (B):** HR (ECG), age, sex.
**ECG-feature model (E):** B + PR, QRS duration, QTc (Bazett) and QTc (Fridericia), frontal axis, V1 R amplitude, V1 S amplitude, log(V1 R/S), P amplitude in II, QRS peak-to-peak in I, II and V1, rhythm (sinus/AF/paced, one-hot), BBB pattern (none/RBBB/LBBB/IVCD, one-hot).
- Feature definitions are fixed by `scripts/s03_ecg.py` at the frozen commit.
- PR is missing when no P wave is detected: median-imputed inside the training fold, plus a "P absent" indicator.
- Continuous predictors are standardised inside each training fold.
- *Optional, decide before freezing:* clinician over-read of `qc_plots/ecg_templates/` may correct automated intervals, blinded to labels. If used, the over-read values replace the automated ones for all patients.

**Lead-II-only model (E2):** B + the lead-II-computable subset (PR, QRS, QTc ×2, P amplitude II, QRS ptp II, rhythm).

## 4. Models and validation
- Binary targets: L2-penalised logistic regression. Continuous: ridge regression. No other model classes.
- **Outer loop:** leave-one-patient-out (LOPO) over the cohort.
- **Inner loop (nested):** LOPO on the training patients, choosing the regularisation strength from the fixed grid 10^k, k = −3 … 3 (13 values, half-decade steps). The criterion is log-loss (binary) or MSE (continuous).
- Fixed seed **20261121** for all resampling.

## 5. Metrics and inference
- Binary: **AUROC** with a 95% CI from 2,000 patient-level bootstrap resamples of the LOPO predictions. Brier score is also reported.
- Continuous: **MAE** (on the original PAPi scale after back-transforming, and on the log scale) and **Spearman ρ** between LOPO predictions and truth, each with a 95% bootstrap CI.
- **Permutation test:** 1,000 label shuffles, re-running the entire nested pipeline per shuffle. It is reported for B, E and E2.

## 6. Primary hypothesis and test
**H1:** the ECG-feature model (E) outperforms the baseline (B) in the primary cohort.
- PAPi: ΔMAE(log scale) = MAE_B − MAE_E > 0.
- CI < 2.2: ΔAUROC = AUROC_E − AUROC_B > 0.
- Test: paired patient-level bootstrap (2,000 resamples) of the difference. One-sided p = proportion of resamples with Δ ≤ 0.
- **Holm correction across the 2 primary targets** at α = 0.05.
- Supporting evidence of signal, required alongside H1: E's permutation p < 0.05 for that target.

Note: this replaces the brief's original "ECG-FM vs baseline" primary hypothesis, per D2. Foundation models are exploratory only (§8).

**Precision expected at n = 39 (24/15)** (Hanley–McNeil): an AUROC of 0.70 has a 95% CI half-width of about ±0.16. Only large effects are detectable. Phase 1 is a feasibility estimate, not a definitive test.

## 7. Secondary and sensitivity analyses (reported in full, never used to choose the primary result)
- S1 Lead II only: E2 vs B in the lead II cohort (n = 63), and E2 vs E in the primary cohort (paired).
- S2 CI continuous; CI < 1.8; CPO continuous.
- S3 SQI: repeat the primary analysis requiring neurokit2 zhao2018 ≠ "Unacceptable" in addition (primary cohort becomes 35; phase0_report §7).
- S4 Exclude baseline-on-inotrope, VAD and OHT patients.
- S5 CI from metadata TDCI instead of Mosteller (if not adopted as primary).
- S6 ECG-only CI vs the published SCG + ECG result (Wang et al., Am J Cardiol 2025). **Descriptive comparison only**: different inputs, cohort definition and metrics. *[Investigator: insert their reported metric and cohort here, from the paper, before freezing.]*
- **Dropped:** vasodilator Δ-tracking (D5).

## 8. Exploratory: frozen foundation-model embeddings
Allowed only with a model that **natively** accepts the available leads. **Missing leads are never zero-filled or imputed** (D2).

| | ECG-FM (bowang-lab) | ECGFounder (PKUDigitalHealth) |
|---|---|---|
| Code / weights license | MIT / MIT (repo, HF card) | MIT / MIT (LICENSE, HF card) |
| Architecture | wav2vec 2.0, 90.9M params; fairseq_signals required | Net1D (CNN), `in_channels` argument |
| Pretraining | MIMIC-IV-ECG v1.0 + PhysioNet 2021 | "over 10 million recordings" (NEJM AI 2025) |
| Input spec | **not stated** in README/HF card (inference notebook unreadable when checked) | 500 Hz × 10 s (5,000 samples), band-pass + per-signal z-score (`dataset.py`) |
| Reduced-lead support | **not documented** (no single-lead checkpoint, no lead masking) | `dataset.py` has lead-I-only LVEF dataset classes, but **no documented single-lead checkpoint**; released checkpoint `in_channels` not stated |
| Embedding | linear-probe script mentioned; dimension not stated | `return_features=True` gives the mean-pooled final layer (1,024-d in the example config) |

**Pre-stated rule:** before Phase 1, verify (a) that a released checkpoint natively takes 1 lead (lead II or I) or 3 leads, and (b) its exact preprocessing. If neither model qualifies, the FM analysis is **not run**, and that is reported. If one qualifies: frozen embeddings → the same nested ridge/logistic pipeline → compared with B and E with the same metrics. All of this is labelled exploratory, with no Holm family membership.
Sources (checked 2026-11-21): github.com/bowang-lab/ECG-FM; huggingface.co/wanglab/ecg-fm; github.com/PKUDigitalHealth/ECGFounder (README, LICENSE, dataset.py, net1d.py); huggingface.co/PKUDigitalHealth/ECGFounder.

## 9. Null-result rule
If H1 is not supported for a target after Holm correction, **that is the result for that target**, and it is reported as such in the abstract. After seeing results we will not:
- change targets, thresholds, cohorts, features, model class, grid, CV scheme or metrics;
- add models or feature sets and promote them to primary;
- drop patients.
Any post-hoc analysis is labelled post-hoc and can't change the primary conclusion. Deviations from this protocol are logged in `DECISIONS.md` with a date and reason, before results are viewed where possible.

## 10. Known limitations stated in advance
1. Reduced leads (I, II, V1); no V2–V6; BBB criteria are pattern-level only.
2. CI includes HR arithmetically. Phase 0: ρ(HR, CI) = +0.09, ρ(HR, SV) = −0.45, so HR alone doesn't explain CI here. Model B controls for it.
3. CPO uses a non-simultaneous intake BP.
4. The ECG is from the pre-intervention period, not necessarily simultaneous with the PA measurement. ECG HR vs catheter HR: ρ = 0.88, median |Δ| = 1.8 bpm.
5. Automated intervals on a heavily filtered monitoring ECG; low-amplitude P/T make PR/QT the noisiest features.
6. Small n; a single centre; heterogeneous HF population (devices in 47/73).
