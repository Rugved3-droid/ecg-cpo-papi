# VitalDB within-patient trending protocol (v1.0, FROZEN at b4920ab56a8fcbfcee8049457de95cce1046fea5)

By R.P. Drafted 2026-11-25. The cohort was built from metadata only (`scripts/v00_vitaldb_cohort.py`). No VitalDB signal or label values had been downloaded when this draft was written.

**Freeze:** dated 2026-11-25 and frozen at the git commit that sets this header, before any label value of an analysis case was read. Before the freeze, the pipeline was built and smoke-tested on the 3 pilot cases only (D33). `v01_vitaldb_extract.py` refuses to run on analysis cases unless this header says FROZEN. Code: `scripts/v00`–`v02`.

## 0. Question and why this dataset

Do within-patient changes in the ECG track within-patient changes in cardiac output (CO) and PAPi beyond what heart-rate changes explain?

Phase 1 (SCG-RHC, n=37) and the MIMIC-III development cross-validation (510 patients) found no ECG information beyond heart rate for absolute levels. MIMIC-III could barely test trending: its CO measurements are sparse and its ECG is monitor-grade at 125 Hz. VitalDB provides hours of continuous 500 Hz ECG recorded alongside continuous thermodilution CO (Vigilance), PA pressures, CVP and arterial pressure. The design is therefore within-patient.

## 1. Cohort

- **Source:** VitalDB (open access), case table and track list as of 2026-11-25.
- **Inclusion:** the case has both `Vigilance/CO` and `SNUADC/ECG_II`. That gives 65 cases from 65 patients: 59 liver transplants, mostly general surgery, median recording about 6.9 h.
- **Pilot:** 3 cases chosen at random (seed 20261125): 945, 2326 and 2700. They are used only to build and debug the pipeline (signal loading, QC, feature code, timing) and are **excluded from every analysis**.
- **Analysis cohort:** 62 cases for CO. 57 of these are PAPi-eligible (they have `Solar8000/PA_SBP`, `Solar8000/PA_DBP` and a CVP track).
- **Exclusion:** a case is dropped from a target if it has fewer than 12 valid anchors (§2) for that target. Exclusions are reported.

## 2. Anchors, labels and timing

- **Anchors:** one every 5 minutes from case start to case end. ECG windows therefore do not overlap.
- **ECG input:** the 2 minutes of `SNUADC/ECG_II` (and `ECG_V5` where present) ending at the anchor t.
- **CO label:** median of `Vigilance/CO` over [t+1, t+6] min.
  - Vigilance continuous CO is averaged over the preceding minutes and lags physiology by roughly 3–6 min. The label window is shifted later so it matches the ECG window.
  - The no-lag alternative is sensitivity analysis S1.
- **PAPi label:** (median PA_SBP − median PA_DBP) / median CVP, each over [t−1, t+1] min from the Solar8000 numerics. PA pressures respond instantly, so there is no lag. The target is log(PAPi).
- **CPO (secondary):** CO label × median `Solar8000/ART_MBP` over [t+1, t+6] / 451. Valid only if that MBP is 30–200 mmHg (D33).
- **Plausibility rules:** these are carried over unchanged from MIMIC-III (m03, set on MIMIC development labels) and are not re-tuned here. An anchor is invalid for a target if any rule fails.
  - CO 1–15 L/min.
  - PA systolic 10–120, PA diastolic 2–60, PA pulse pressure ≥ 5, CVP 1–30 mmHg.
- **ECG quality:** the `ecg_ok` rule of the existing feature code (`mimic_ecg.py` / m05), unchanged. An anchor is invalid if `ecg_ok` = 0. Electrocautery noise is expected to remove some windows, and the fraction removed is reported.

## 3. Predictors

- **B (baseline):** heart rate measured from the same ECG window (`hr_ecg`, from the median RR). The monitor HR (`Solar8000/HR`) showed electrocautery artifacts on the pilot cases (up to 222 bpm while the ECG showed at most 152). A noisy baseline would favour E, so it is used only as sensitivity analysis S6 (`B_num`) (D33).
- **E (main model):** the ECG feature set exactly as in m06 `ECG` (hr_ecg, RR variability, QRS, PR, QT/QTc, amplitudes, T wave, lead flags), computed from lead II at its native 500 Hz with the existing feature code. No new features are added.
- **A (comparison arm, secondary):** E plus the m06 `ABP` features from `SNUADC/ART` over the same window. ABP signal QC (set on the pilot cases, D33): a window counts as `abp_ok` only if the waveform is ≥95% present, features compute, MAP is 20–200 mmHg and SBP is < 300 mmHg.
- **Within-patient transform:** every predictor and every label is expressed as a deviation from that patient's own mean over the patient's valid anchors.
  - For a held-out patient, this uses its own feature means, which need no labels.
  - Its label mean is used only to score predictions, never to make them.

## 4. Models and validation

- **B:** linear regression on the HR deviation.
- **E and A:** HistGradientBoosting with the m06 hyperparameters, fixed and not tuned (300 iterations, learning rate 0.05, 15 leaves, minimum leaf 40, L2 1.0, seed 20261125).
- **Validation:** leave-one-patient-out over the analysis cohort. Each target is evaluated once.
- **No CNN** in the confirmatory analysis. On MIMIC-III development data it underperformed gradient boosting.

## 5. Metrics

- **Primary:** within-patient trend r. This is the Pearson r between predicted and observed deviations, pooled over all valid anchors of all patients (the same as m06 `trend_r`).
- **Secondary:**
  - The median of per-patient r.
  - Four-quadrant concordance of 15-minute changes, for CO only. The exclusion zone is 10% of the patient's mean CO and applies to both observed and predicted changes.
  - MAE of deviations.
  - Per-patient r distribution plots.
- **Uncertainty:** patient-cluster bootstrap, 2,000 resamples, percentile intervals.

## 6. Primary hypothesis and test

H1, tested separately for CO and log(PAPi): E tracks changes better than B.

- The statistic is Δr = r_E − r_B, with a two-sided patient-cluster bootstrap p-value and Holm correction across the 2 targets.
- **H1 is supported for a target only if** its Holm-adjusted p < 0.05 **and** Δr ≥ 0.10. The 0.10 is a pre-stated minimum meaningful improvement.

## 7. Secondary and sensitivity analyses (no multiplicity correction; reported as secondary)

- **S1. No-lag labels:** CO label over [t−2, t+3] min.
- **S2. Lead II only:** V5-derived features removed, and anchors where lead II was substituted are excluded.
- **S3. CPO:** E vs B on CPO deviations. CPO depends on MAP, which the ECG does not contain, so this is expected to be weak.
- **S4. Comparison arm:** A vs B and A vs E, on CO and log(PAPi).
- **S5. Absolute levels:** E vs B on undemeaned labels under leave-one-patient-out. This is descriptive only, since 62 patients is too few for between-patient claims.
- **S6. Monitor HR baseline:** E vs B_num.

## 8. Null-result rule

If H1 fails, the result is reported as negative. Models, features, windows, lags and rules are not changed after any analysis label has been seen. Any later analysis is labelled post hoc.

## 9. Deviations and disclosures

- Deviations are logged in DECISIONS.md with dates.
- The investigator has seen VitalDB metadata only (track availability, case table) and the MIMIC-III development results. No VitalDB signal values had been seen at drafting.

## 10. Known limitations, stated in advance

- **Population:** 59 of 65 cases are liver transplants, so the results may not carry over to heart failure or shock.
- **Confounding with a plausible ECG-hemodynamic link that isn't about cardiac mechanics:**
  - Hyperkalemia at graft reperfusion (peaked T waves) coincides with large swings in CO.
  - Temperature changes affect both QT and CO.
  - Vasoactive drugs affect both.
  - A positive result would need these explanations ruled out before any mechanistic claim.
- **Label smoothing:** continuous CO is a smoothed, lagging measure, so it cannot resolve beat-to-beat changes.
- **Leads:** only lead II and V5 are available; there is no 12-lead ECG.
- **Autocorrelation:** anchors within a patient are correlated. Inference therefore uses the patient-cluster bootstrap, but the pooled r should not be read as having independent observations.
- **Power:** 62 patients (57 for PAPi) with many anchors each gives reasonable power for within-patient trending but little for between-patient effects.
