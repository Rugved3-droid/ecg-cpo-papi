# Pre-registration protocol (v1.0, frozen)

**Status:** v1.0, **frozen**, dated 2026-11-22, after decisions D1–D31 (`DECISIONS.md`), with the over-read complete.
**Freeze:** Protocol frozen at git commit 8053e3681098e56b26562b3b68c3a4077c0a21c0, dated 2026-11-22, before any model was fit (D30).
**Gate:** no model is fit until the investigator (1) confirms the blinded over-read is complete and (2) dates and freezes this protocol at a git commit (D30).
**Dated on:** 2026-11-22  **By:** R.P.  **Frozen commit:** 8053e3681098e56b26562b3b68c3a4077c0a21c0  **Over-read completed on:** 2026-11-21

**Study question:** does a reduced-lead Mac-Lab ECG (I, II, V1) carry information about invasively measured cardiac index and right-heart function (PAPi), beyond heart rate, age, sex and ventricular pacing?
**Data:** SCG-RHC v1.0.0 (PhysioNet, doi:10.13026/133d-pk11).
**Inputs to this protocol:** the Phase 0 outputs (`labels.csv`, `ecg_features.csv`, `ecg_segments/`, `phase0_report.md`), the completed `overread/overread_sheet.csv`, and `DECISIONS.md` D1–D31 / F1–F4.

---

## 1. Cohort and unit of analysis
- **Unit:** patient. Each patient's first available procedure (TRM153 → RHC2), baseline hemodynamics only.
- **Excluded from all analyses** (structural, decided before any model fit):
  - TRM137: VAD; CO is not native cardiac output (D8).
  - Complex congenital heart disease with a systemic right ventricle or single-ventricle physiology (D26). This excludes TRM145 (d-TGA s/p Mustard atrial switch; the subpulmonary ventricle is the morphologic LV): excluded on anatomical grounds (systemic RV after Mustard repair), decided before any model fit; this patient's hemodynamic values were visible in the Phase 0 report. A history screen of all 73 patients found no other case. Simple repaired shunts (TRM127 VSD, TRM166 ASD/PFO, TRM248 VSD) don't meet the criterion.
- **Primary analytic cohort:** patients with leads I, II and V1 passing QC — **n = 37**.
- **Sensitivity cohort:** lead II set, **n = 61**. It contains all 37 and is used for sensitivity analyses only (D13).
- **Kept in the primary analysis, flagged:** baseline on inotrope (TRM163 in the primary cohort; TRM267 in the lead II cohort only), OHT, device history.
- **ECG input:** up to 3 QC-passing 10-s windows from the pre-intervention period. That is the whole record, or the first 5 min if the procedure included a challenge (F1). Features are the median over windows.
- **Primary SQI:** beat-to-template correlation ≥ 0.66 (D7, D15).
  - Rationale: exclusion operates per patient. At that level, 3 of the 4 patients that zhao2018 would exclude from the primary cohort have QRS ≥ 120 ms, and QRS width plausibly relates to output.
  - Note: at the window level, zhao2018 rejected narrow-QRS lead II windows more often (28% vs 17%).
  - zhao2018 is a sensitivity analysis (S3).

## 2. Targets
Rule: a binary target needs ≥ 10 positives in the primary cohort; otherwise it is modelled as continuous. Counts below are for the primary cohort (n = 37) after D6, D8, D11 and D26.

| Role | Target | Definition | Form / metric | Primary-cohort count |
|---|---|---|---|---|
| **Primary 1** | CI < 2.2 | dataset thermodilution CI, `TDCIL/min/m^2` (D6/D21: single method, clinical standard, avoids Fick's assumed VO2) | binary; **AUROC** | **23 / 37** (14 negatives) |
| **Primary 2** | log(PAPi) | PAPi = (PASP − PADP)/RAP; PA pressures under plausibility rule D11 | continuous; **Spearman ρ + MAE** | all 37 (no threshold reaches 10 positives: < 1.85 = 6) |
| Secondary | CPO < 0.8 | CPO = MAP × CO / 451; MAP = (SBP + 2·DBP)/3 from the intake BP | binary; AUROC | 26 / 36 |
| Secondary | CPO | as above | continuous; Spearman ρ + MAE | 36 |
| Secondary | CI < 1.8 | TDCI | binary; AUROC | 11 / 37 |
| Secondary | CI | TDCI | continuous; Spearman ρ + MAE | 37 |

CPO limitation, stated in advance: MAP comes from a single intake BP reading. Its method and time are unrecorded (likely cuff), and it is not simultaneous with CO. CPO is therefore secondary only (D3, D14).

D11 PA plausibility rule:
- Metadata PASP/PADP are primary unless PASP < 15 mmHg or PADP ≤ RAP.
- Then trace values are used if the trace window passed shape QC; otherwise the patient is excluded from PAPi.
- It affects TRM246 (trace used, in the primary cohort) and TRM254 (trace used, no ECG). Nobody is excluded.

## 3. Predictors
**Over-read inputs (D10, D22–D27, D29)**, from the blinded over-read (reader process disclosed in §9(f)). They are validated and derived by `scripts/s06_overread_apply.py` into `overread_derived.csv`.
- **V-paced** (D22 as updated by D27; pre-registration changes based on read quality) = over-read ventricular/BiV **or** (over-read "uncertain" **and** device history shows CRT **or** PPM). ICD-only "uncertain" cases are not paced.
  - Device field: JSON `history of patient` plus the annotation `Notes:` line, regex `CRT|PPM|PM` (CRT-D / CRT-P / permanent pacemaker). The two fields agree for every patient.
  - R55 is corrected from BiV to ventricular (ICD only, no CRT; D27). It is still paced. The correction is applied in `s06_overread_apply.py`; the filled sheet is left as read.
  - Counts: primary cohort **7/37** (2 BiV + 1 ventricular + 4 uncertain-with-CRT); lead II cohort **14/61** (2 BiV + 2 ventricular + 9 uncertain-with-CRT + 1 uncertain-with-PPM).
  - Sensitivity S5b (D16, kept): every "uncertain" counts as paced. Primary 11/37; lead II 21/61.
- **Rhythm:** sinus vs non-sinus (AF/flutter/other), binary. All 8 "other" reads stay non-sinus (D29). Primary cohort: sinus 27, AF 6, other 4.
- **BBB:** **descriptive only; not a model feature** (D23). In the primary cohort: none 22, uncertain 14, RBBB 1. With only I/II/V1, 26/63 reads were "uncertain". QRS duration stays in the model.

**Baseline model (B):** HR (ECG), age, sex, V-paced.
**ECG-feature model (E):** B + the D2 features, frozen as specified (D13):
- intervals: PR, QRS duration, QTc (Bazett), QTc (Fridericia)
- frontal axis
- V1 R amplitude, V1 S amplitude, log(V1 R/S)
- P amplitude in II
- QRS peak-to-peak in I, II and V1
- rhythm, taken from the over-read rather than the automated call (D10)
- *(BBB pattern removed as a feature: D23)*

Automated interval definitions are fixed by `scripts/s03_ecg.py` at the frozen commit. The over-read covers rhythm, pacing and BBB only, not intervals.

**Lead-II-only model (E2), sensitivity:** B + the lead-II-computable subset: PR, QRS, QTc ×2, P amplitude II, QRS ptp II, rhythm.

**Handling:**
- PR is missing when no P wave is detected. It is median-imputed inside the training fold, with a "P absent" indicator.
- log(V1 R/S) is missing when S < 0.01 mV and is handled the same way.
- Any other missing predictor gets the same treatment: training-fold median plus a missing indicator (D31.1; in practice, TRM170's QTc in the lead II cohort).
- Continuous predictors are standardised inside each training fold.

## 4. Models and validation
- Binary targets use L2-penalised logistic regression. Continuous targets use ridge regression. No other model classes are allowed.
- **Outer loop:** leave-one-patient-out (LOPO).
- **Inner loop (nested):** LOPO on the training patients, choosing the penalty from the fixed grid 10^k, k = −3, −2.5, …, 3 (13 values). The criterion is log-loss for binary targets and MSE for continuous ones.
- Seed **20261121** for all resampling.
- **Fitting conventions (D31.8):**
  - λ from the grid multiplies the penalty on the *summed* loss (sklearn convention: C = 1/λ for logistic, alpha = λ for ridge).
  - The intercept is unpenalised.
  - Binary predictors are not standardised.
  - Ties in the inner criterion go to the larger λ.

## 5. Metrics and inference
- **Binary targets:** AUROC with a 95% CI from 2,000 patient-level bootstrap resamples of the LOPO predictions. Brier score is also reported.
- **Continuous targets:** Spearman ρ and MAE between LOPO predictions and truth, each with a 95% bootstrap CI. log(PAPi) MAE is reported on the log scale (primary) and on the PAPi scale after back-transformation.
- **Bootstrap CIs** are percentile intervals. A resample containing only one class is redrawn (D31.8).
- **Permutation test:** 1,000 label shuffles, re-running the entire nested pipeline each time (D31.2).
  - Statistic: the target's decision metric, AUROC for binary targets and MAE for continuous ones. ρ is reported from the same shuffles.
  - Scope: B, E and E2 on all 6 targets in the primary cohort, and B and E2 in the lead II cohort. It is not run for S3–S8.
  - p = (1 + number of shuffles at least as extreme as observed) / 1001.
- **Calibration (D31.7; descriptive, not pre-specified before D31):** for binary targets, the calibration intercept and slope (logistic recalibration of the LOPO predictions) and a 3-bin reliability plot.

## 6. Primary hypothesis and test
**H1:** the ECG-feature model E outperforms the baseline B in the primary cohort, for each primary target.
- **CI < 2.2:** ΔAUROC = AUROC_E − AUROC_B > 0.
- **log(PAPi):** ΔMAE = MAE_B − MAE_E > 0 is the decision metric. Δρ is reported alongside.
- **Test:** paired patient-level bootstrap of Δ (2,000 resamples). One-sided p = proportion of resamples with Δ ≤ 0.
- **Holm correction across the 2 primary targets**, at α = 0.05.
- **Required alongside H1:** E's permutation p < 0.05 for that target.

Expected precision at n = 37 (23/14), by Hanley–McNeil: an AUROC of 0.70 has a 95% CI half-width of about ±0.17. Only large effects are detectable. This is a feasibility study.

## 7. Secondary and sensitivity analyses
All of these are reported in full. None can change the primary conclusion.

**Setup for S3, S4, S5a, S5b and S8 (D31.5):** E vs B on both primary targets (S8: log(PAPi) only), reported as Δ with a bootstrap CI. No permutation test and no Holm correction.
- **S1 Lead II only:** E2 vs B in the lead II cohort (n = 61), and E2 vs E in the primary cohort (paired).
- **S2 Secondary targets:** CPO < 0.8, CPO continuous, CI continuous, CI < 1.8.
- **S3 SQI:** additionally require zhao2018 ≠ "Unacceptable" at the patient level, as D7 defines it (D31.3). Patients with no window passing all of the template-r QC *and* zhao2018 are excluded; the remaining patients keep their frozen features unchanged, with no recomputation. The primary cohort becomes 33 (TRM152, TRM223, TRM255 and TRM274 lost; TRM137 and TRM145 already excluded).
- **S4 Inotropes:** exclude baseline-on-inotrope patients (TRM163 from the primary cohort; TRM163 and TRM267 from the lead II cohort).
- **S5a Pacing exclusion:** exclude any patient over-read as ventricular- or BiV-paced (D10; 3 in the primary cohort, 4 in lead II, after the R55 correction). The definition is the over-read call, not the D27 rule.
- **S5b Pacing coding:** count every over-read "uncertain" as V-paced in the B and E covariate, regardless of device history (D16).
- **S8 PA override:** rerun the log(PAPi) analysis using TRM246's raw metadata PA values, with no D11 override (PAPi 1.00 instead of 1.11) (D18). TRM254 has no ECG, so it isn't affected.
- **S6 CI definition:** use Mosteller CI (TD CO / Mosteller BSA) instead of dataset TDCI (D6), for all three CI targets: CI < 2.2, CI < 1.8 and continuous CI (D31.4).
- **S7 Contextual comparison with Wang et al. (D9):**
  - **Reference definition, used only within S7 (D21):** Wang et al.'s. CO = mean(Fick, TD) when both exist, else whichever exists (`CO_wang_ref`). CI = that CO / Mosteller BSA (`CI_wang_ref`; their BSA formula is unstated). Everywhere else in this protocol, CI is the dataset TDCI.
  - Fit E as ridge regressions for continuous `CI_wang_ref` and continuous `CO_wang_ref` with the same nested LOPO pipeline. Report Bland–Altman (bias, 95% LoA) of the LOPO predictions vs those reference values:
    - (a) over the full range
    - (b) in the subgroup with reference CO < 6 L/min (primary cohort: 32/37)
    - (c) in the subgroup with reference CI < 2.2 L/min/m² (24/37)
  - Our results are also reported for the subgroup with reference CI < 1.8, matching their Table 2.
  - Present these next to the published values (Wang et al., Table 2, verbatim; units L/min for CO, L/min/m² for CI):

    | Target | Subgroup (n) | RMSE (95% CInt) | RMSE% | PCC (95% CInt) | Mean bias (95% LoA) |
    |---|---|---|---|---|---|
    | CO | All (64) | 1.00 (0.69–1.30) | 22% | 0.75 (0.61–0.84) | −0.35 (−2.21 to 1.51) |
    | CO | CO < 6 (53) | 0.44 (0.34–0.54) | 12% | 0.80 (0.68–0.88) | −0.01 (−0.88 to 0.87) |
    | CO | CI < 2.2 (36) | 0.42 (0.30–0.54) | 11% | 0.76 (0.58–0.87) | 0.12 (−0.68 to 0.92) |
    | CO | CI < 1.8 (15) | 0.41 (0.25–0.59) | 12% | 0.77 (0.42–0.92) | 0.19 (−0.55 to 0.93) |
    | CI | All (64) | 0.46 (0.32–0.58) | 20% | 0.71 (0.56–0.81) | −0.15 (−1.01 to 0.70) |
    | CI | CO < 6 (53) | 0.23 (0.17–0.29) | 11% | 0.81 (0.70–0.88) | 1.0 × 10⁻³ (−0.45 to 0.45) |
    | CI | CI < 2.2 (36) | 0.22 (0.14–0.29) | 12% | 0.73 (0.53–0.85) | 0.07 (−0.35 to 0.48) |
    | CI | CI < 1.8 (15) | 0.20 (0.12–0.28) | 12% | 0.73 (0.34–0.90) | 0.09 (−0.26 to 0.44) |

    Source: Wang J, Nouraie SM, Kelly NJ, Chan SY. *Deep Learning Predicts Cardiac Output from Seismocardiographic Signals in Heart Failure.* Am J Cardiol 2026;259:97–104, doi:10.1016/j.amjcard.2025.09.037. Taken from Table 2 of the PMC author manuscript.
  - To match their table, we also report RMSE, RMSE% and Pearson r.
  - S7 details (D31.6):
    - RMSE% = RMSE / mean reference × 100.
    - 95% CIs by patient-level bootstrap.
    - Subgroups are defined by the reference value and use predictions from the full-cohort fit, with no refitting.
    - Model E only.
  - **This comparison is contextual, not head-to-head.**
    - Cohort and unit: theirs is 64 validation-test *encounters* from 83, with 19 training-only encounters including both VAD encounters and 4 of 6 OHTx. Ours is 37 patients, first procedure only.
    - CV: theirs is encounter-level, target-matched, nested leave-pair-out, so repeat encounters of one patient can fall on both sides of a split. Ours is patient-level LOPO.
    - Inputs: triaxial SCG + single-lead patch ECG + BMI vs Mac-Lab I/II/V1 + age/sex.
    - Model class: a deep CNN on 30-s segments, averaged per encounter, vs ridge on ECG features.
    - Reference values: S7 uses their definition (D21), but their BSA formula is unstated (we use Mosteller), and their reference values are computed on a different encounter set.
    - Ridge predictions shrink toward the cohort mean, so a positive bias in the low-output subgroups is expected by construction.
    - These caveats are reported with the numbers.
- **Dropped:** vasodilator Δ-tracking (D5); foundation-model embeddings (D12).

## 8. Null-result rule
If H1 is not supported for a target after Holm correction, **that is the result for that target**, and the abstract reports it as such. After seeing results we will not:
- change targets, thresholds, cohorts, features, model class, grid, CV scheme or metrics;
- add models or feature sets and promote them to primary;
- drop or re-include patients.
Any post-hoc analysis is labelled post-hoc and can't alter the primary conclusion. Protocol deviations are logged in `DECISIONS.md` with a date and reason.

## 9. Deviations and disclosures
**(a) Correlations seen before dating.** The Phase 0 report (`phase0_report.md` §5, generated 2026-11-21) included exploratory, uncorrected Spearman correlations between ECG features and outcomes. The investigator saw them before dating this protocol. Notable ones:
- V1 QRS voltage vs CI: ρ = −0.41 (Mosteller CI, n = 39, before the TRM137 exclusion)
- V1 S amplitude vs CPO: ρ = −0.48 (n = 38)

**(b) The feature set is frozen.** It is exactly as specified in D2, on 2026-11-21, before these correlations were generated in the report. It won't be changed, reweighted or pruned because of them. Changes to D2 features, all decided for measurement validity and independent of any outcome:
- rhythm comes from the blinded over-read instead of the automated call (D10);
- the BBB pattern is removed as a feature (D23; 26/63 reads "uncertain" with leads I/II/V1 only).

**(c) Cohort roles are fixed.** The primary cohort stays I + II + V1 (n = 37 after the TRM137 and TRM145 exclusions; 39 before them). The lead II set (n = 61) is sensitivity only.

**(d) Other pre-dating knowledge:**
- Phase 0 showed ρ(HR, CI) ≈ +0.09 and ρ(HR, SV) ≈ −0.45.
- The CI < 2.2 counts were known when the threshold was chosen. The threshold was set by the ≥ 10-positives rule and clinical convention, not by any model result.
- D6 (dataset TDCI as primary CI) was originally chosen partly because TDCI on our 73 first procedures gave the same counts (36 / 15) as Wang et al. Their full text (read afterwards) shows those counts are from their 64-encounter validation set, with an averaged-Fick/TD-CO CI, so the match was coincidental (D19).
- D6 was then reconfirmed with a new rationale, which supersedes the original: a single measurement method; thermodilution is the clinical standard; Fick typically uses an assumed VO2 (D21). Both rationales are logged.
- Under Wang's definition, the primary-cohort CI < 2.2 count would be 24/37 instead of 23/37 (phase0_report §3b). That definition is used only in S7.
- The D11 PA rule was set before the investigator reviewed the 6 trace/metadata disagreement plots.

**(f) Over-read: reader process and pre-registration changes** (D22–D27, D29)
- **Reader disclosure:** Rhythm, pacing and BBB were read by an isolated AI session with access only to the blinded plots (no IDs, hemodynamics or automated calls). All 63 calls were then reviewed and accepted by the investigator (R.P.), who was also blinded to hemodynamics. The review was not independent of the AI calls, so no inter-rater agreement is reported.
- **Results (all 63):**
  - rhythm: 47 sinus / 8 AF / 8 other
  - paced: 40 none / 18 uncertain / 4 BiV (R28, R42, R53, R55) / 1 ventricular (R44)
  - BBB: 36 none / 26 uncertain / 1 RBBB (R43)
  - reader confidence: 14 high / 25 medium / 24 low
- **Validation:** the sheet passed allowed-value validation with no violations (`outputs/overread_validation.txt`).
- **Pre-registration change 1 (pacing rule, D22, updated by D27):** V-paced = over-read ventricular/BiV OR (uncertain AND CRT or PPM in device history). ICD-only uncertain cases stay not paced. Made because of read quality (18/63 uncertain) and device plausibility, not outcomes. The "all uncertain = paced" sensitivity analysis (S5b) is kept. The PPM addition makes R16 (lead II cohort only) paced.
- **Correction to one read (D27):** R55 paced BiV → ventricular, because the device history shows an ICD only, with no CRT. It's still paced, so the model is unaffected.
- **Pre-registration change 2 (BBB, D23):** BBB is removed as a model feature and kept as descriptive only, because of read quality (26/63 uncertain). QRS duration stays in E.
- **Pre-registration change 3 (exclusion, D26):** new criterion "complex congenital heart disease with a systemic right ventricle or single-ventricle physiology", which excludes TRM145 (R42; d-TGA s/p Mustard). This patient was excluded on anatomical grounds (systemic RV after Mustard repair), decided before any model fit; this patient's hemodynamic values were visible in the Phase 0 report. The exclusion reduces the primary cohort 38 → 37 and the lead II cohort 62 → 61. TRM145 was CI-negative (CI ≥ 2.2), so the primary CI < 2.2 count goes 23/38 → 23/37. TRM145 was also CPO-negative, so CPO < 0.8 goes 26/37 → 26/36. The criterion was prompted by the v0.5 check of over-read pacing against device history, where R42's BiV read didn't match its pacemaker history and the history showed the Mustard repair.
- **Rhythm (D29):** all 8 "other" reads stay non-sinus; none was reclassified.
- All of these changes were made before any model was fit, and the investigator hadn't seen any model result.

**(e) Methods departures from the original brief:**
- neurokit2 R-peak detection and DWT delineation were replaced by a polarity-independent detector and template delineation (`s03_ecg.py`). neurokit2 failed on wide, negative QRS complexes.
- The SQI choice is D7.
- No ECG resampling was needed (the source is already 500 Hz).

## 10. Known limitations, stated in advance
1. Reduced leads (I, II, V1). No V2–V6. BBB couldn't be read reliably and is descriptive only.
2. CI includes HR arithmetically. Model B controls for HR.
3. CPO uses a non-simultaneous intake BP.
4. The ECG is from the pre-intervention period, not necessarily simultaneous with the hemodynamic measurement. ECG HR vs catheter HR: ρ = 0.88, median |Δ| = 1.8 bpm.
5. Automated intervals come from a heavily filtered monitoring ECG. PR and QT are the noisiest features.
6. Small n; a single centre; heterogeneous HF population, with device history in most patients.
7. The D11 rule may replace true values where PADP ≤ RAP reflects real physiology (TRM246, TRM254).
