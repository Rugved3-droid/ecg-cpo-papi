# Pre-registration protocol (DRAFT for investigator review)

**Status:** draft v0.2, regenerated 2026-11-21 after decisions D6–D14 (`DECISIONS.md`). **Not yet registered.**
**Gate:** no model is fit until the investigator (1) confirms the blinded over-read is complete and (2) dates the protocol below.
**Registered on:** ____________ (date)  **By:** ____________  **Frozen commit:** ____________  **Over-read completed on:** ____________

**Study question:** does a reduced-lead Mac-Lab ECG (I, II, V1) carry information about invasively measured cardiac index and right-heart function (PAPi), beyond heart rate, age, sex and ventricular pacing?
**Data:** SCG-RHC v1.0.0 (PhysioNet, doi:10.13026/133d-pk11).
**Inputs to this protocol:** the Phase 0 outputs (`labels.csv`, `ecg_features.csv`, `ecg_segments/`, `phase0_report.md`), the completed `overread/overread_sheet.csv`, and `DECISIONS.md` D1–D14 / F1–F4.

---

## 1. Cohort and unit of analysis
- **Unit:** patient. Each patient's first available procedure (TRM153 → RHC2), baseline hemodynamics only.
- **Excluded from all analyses:** TRM137 (VAD; CO is not native cardiac output) (D8).
- **Primary analytic cohort:** patients with leads I, II and V1 passing QC — **n = 38**.
- **Sensitivity cohort:** lead II set, **n = 62**. It contains all 38 and is used for sensitivity analyses only (D13).
- **Kept in the primary analysis, flagged:** baseline on inotrope (TRM163 in the primary cohort; TRM267 in the lead II cohort only), OHT, device history.
- **ECG input:** up to 3 QC-passing 10-s windows from the pre-intervention period. That is the whole record, or the first 5 min if the procedure included a challenge (F1). Features are the median over windows.
- **Primary SQI:** beat-to-template correlation ≥ 0.66 (D7).

## 2. Targets
Rule: a binary target needs ≥ 10 positives in the primary cohort; otherwise it is modelled as continuous. Counts below are for the primary cohort (n = 38) after D6, D8 and D11.

| Role | Target | Definition | Form / metric | Primary-cohort count |
|---|---|---|---|---|
| **Primary 1** | CI < 2.2 | dataset thermodilution CI, `TDCIL/min/m^2` (D6) | binary; **AUROC** | **23 / 38** (15 negatives) |
| **Primary 2** | log(PAPi) | PAPi = (PASP − PADP)/RAP; PA pressures under plausibility rule D11 | continuous; **Spearman ρ + MAE** | all 38 (no threshold reaches 10 positives: < 1.85 = 6) |
| Secondary | CPO < 0.8 | CPO = MAP × CO / 451; MAP = (SBP + 2·DBP)/3 from the intake BP | binary; AUROC | 26 / 37 |
| Secondary | CPO | as above | continuous; Spearman ρ + MAE | 37 |
| Secondary | CI < 1.8 | TDCI | binary; AUROC | 11 / 38 |
| Secondary | CI | TDCI | continuous; Spearman ρ + MAE | 38 |

CPO limitation, stated in advance: MAP comes from a single intake BP reading. Its method and time are unrecorded (likely cuff), and it is not simultaneous with CO. CPO is therefore secondary only (D3, D14).

D11 PA plausibility rule:
- Metadata PASP/PADP are primary unless PASP < 15 mmHg or PADP ≤ RAP.
- Then trace values are used if the trace window passed shape QC; otherwise the patient is excluded from PAPi.
- It affects TRM246 (trace used, in the primary cohort) and TRM254 (trace used, no ECG). Nobody is excluded.

## 3. Predictors
**Over-read inputs (D10)**, from the investigator's blinded over-read:
- **V-paced** = paced ∈ {ventricular, BiV}. "Uncertain" counts as not paced in the primary analysis, and the number of uncertain patients is reported. *[Investigator: confirm the handling of "uncertain".]*
- **Rhythm:** sinus vs non-sinus (AF/flutter/other), binary.
- **BBB:** none / RBBB / LBBB / IVCD. "Uncertain" is coded as its own level. Any level with fewer than 3 patients in the cohort is merged into "other conduction". This merge depends on predictor counts only, never on outcomes.

**Baseline model (B):** HR (ECG), age, sex, V-paced.
**ECG-feature model (E):** B + the D2 features, frozen as specified (D13):
- intervals: PR, QRS duration, QTc (Bazett), QTc (Fridericia)
- frontal axis
- V1 R amplitude, V1 S amplitude, log(V1 R/S)
- P amplitude in II
- QRS peak-to-peak in I, II and V1
- rhythm and BBB, taken from the over-read rather than the automated calls (D10)

Automated interval definitions are fixed by `scripts/s03_ecg.py` at the frozen commit. The over-read covers rhythm, pacing and BBB only, not intervals.

**Lead-II-only model (E2), sensitivity:** B + the lead-II-computable subset: PR, QRS, QTc ×2, P amplitude II, QRS ptp II, rhythm. BBB isn't assessable from lead II alone.

**Handling:**
- PR is missing when no P wave is detected. It is median-imputed inside the training fold, with a "P absent" indicator.
- log(V1 R/S) is missing when S < 0.01 mV and is handled the same way.
- Continuous predictors are standardised inside each training fold.

## 4. Models and validation
- Binary targets use L2-penalised logistic regression. Continuous targets use ridge regression. No other model classes are allowed.
- **Outer loop:** leave-one-patient-out (LOPO).
- **Inner loop (nested):** LOPO on the training patients, choosing the penalty from the fixed grid 10^k, k = −3, −2.5, …, 3 (13 values). The criterion is log-loss for binary targets and MSE for continuous ones.
- Seed **20261121** for all resampling.

## 5. Metrics and inference
- **Binary targets:** AUROC with a 95% CI from 2,000 patient-level bootstrap resamples of the LOPO predictions. Brier score is also reported.
- **Continuous targets:** Spearman ρ and MAE between LOPO predictions and truth, each with a 95% bootstrap CI. log(PAPi) MAE is reported on the log scale (primary) and on the PAPi scale after back-transformation.
- **Permutation test:** 1,000 label shuffles, re-running the entire nested pipeline each time. It is reported for B, E and E2.

## 6. Primary hypothesis and test
**H1:** the ECG-feature model E outperforms the baseline B in the primary cohort, for each primary target.
- **CI < 2.2:** ΔAUROC = AUROC_E − AUROC_B > 0.
- **log(PAPi):** ΔMAE = MAE_B − MAE_E > 0 is the decision metric. Δρ is reported alongside.
- **Test:** paired patient-level bootstrap of Δ (2,000 resamples). One-sided p = proportion of resamples with Δ ≤ 0.
- **Holm correction across the 2 primary targets**, at α = 0.05.
- **Required alongside H1:** E's permutation p < 0.05 for that target.

Expected precision at n = 38 (23/15), by Hanley–McNeil: an AUROC of 0.70 has a 95% CI half-width of about ±0.17. Only large effects are detectable. This is a feasibility study.

## 7. Secondary and sensitivity analyses
All of these are reported in full. None can change the primary conclusion.
- **S1 Lead II only:** E2 vs B in the lead II cohort (n = 62), and E2 vs E in the primary cohort (paired).
- **S2 Secondary targets:** CPO < 0.8, CPO continuous, CI continuous, CI < 1.8.
- **S3 SQI:** additionally require zhao2018 ≠ "Unacceptable". The primary cohort becomes 34 (TRM152, TRM223, TRM255 and TRM274 lost; TRM137 already excluded).
- **S4 Inotropes:** exclude baseline-on-inotrope patients (TRM163 from the primary cohort; TRM163 and TRM267 from the lead II cohort).
- **S5 Pacing:** exclude any patient over-read as ventricular- or BiV-paced (D10).
- **S6 CI definition:** use Mosteller CI (TD CO / Mosteller BSA) instead of dataset TDCI (D6).
- **S7 Contextual comparison with Wang et al. (D9):**
  - Fit E as ridge regressions for continuous CI (TDCI) and continuous CO (thermodilution) with the same nested LOPO pipeline. Report Bland–Altman (bias, 95% LoA) of the LOPO predictions vs measured values:
    - (a) over the full range
    - (b) in the subgroup with reference CO < 6 L/min
    - (c) in the subgroup with reference CI < 2.2 L/min/m²
  - Present these next to the published values:

    | Wang et al. (SCG + patch ECG + BMI; n = 64; nested leave-pair-out) | bias | 95% LoA |
    |---|---|---|
    | CO, reference < 6 L/min | −0.01 L/min | −0.88 to 0.87 |
    | CI, reference < 2.2 L/min/m² | 0.07 L/min/m² | −0.35 to 0.48 |
    | CO, full range | **[placeholder: not in the abstract; full text paywalled]** | |
    | CI, full range | **[placeholder]** | |

    Source: Wang J, Nouraie SM, Kelly NJ, Chan SY. *Deep Learning Predicts Cardiac Output from Seismocardiographic Signals in Heart Failure.* Am J Cardiol 2026;259:97–104 (online 2025), doi:10.1016/j.amjcard.2025.09.037. Abstract values only.
  - **This comparison is contextual, not head-to-head.** Cohorts (n = 64 vs 38), inputs (SCG + single-lead patch ECG + BMI vs Mac-Lab I/II/V1 + age/sex), CV schemes (leave-pair-out vs LOPO) and model classes differ. Ridge predictions shrink toward the cohort mean, so a positive bias in the low-output subgroups is expected by construction. That caveat is reported with the numbers.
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

**(b) The feature set is frozen.** It is exactly as specified in D2, on 2026-11-21, before these correlations were generated in the report. It won't be changed, reweighted or pruned because of them. The only change to D2 features is their source: rhythm and BBB come from the blinded over-read instead of automated calls (D10). That decision was made for measurement validity and is independent of any outcome.

**(c) Cohort roles are fixed.** The primary cohort stays I + II + V1 (n = 38 after the TRM137 exclusion; 39 before it). The lead II set (n = 62) is sensitivity only.

**(d) Other pre-dating knowledge:**
- Phase 0 showed ρ(HR, CI) ≈ +0.09 and ρ(HR, SV) ≈ −0.45.
- The CI < 2.2 counts were known when the threshold was chosen. The threshold was set by the ≥ 10-positives rule and clinical convention, not by any model result.
- The D11 PA rule was set before the investigator reviewed the 6 trace/metadata disagreement plots.

**(e) Methods departures from the original brief:**
- neurokit2 R-peak detection and DWT delineation were replaced by a polarity-independent detector and template delineation (`s03_ecg.py`). neurokit2 failed on wide, negative QRS complexes.
- The SQI choice is D7.
- No ECG resampling was needed (the source is already 500 Hz).

## 10. Known limitations, stated in advance
1. Reduced leads (I, II, V1). No V2–V6. BBB calls are limited to what I, II and V1 show.
2. CI includes HR arithmetically. Model B controls for HR.
3. CPO uses a non-simultaneous intake BP.
4. The ECG is from the pre-intervention period, not necessarily simultaneous with the hemodynamic measurement. ECG HR vs catheter HR: ρ = 0.88, median |Δ| = 1.8 bpm.
5. Automated intervals come from a heavily filtered monitoring ECG. PR and QT are the noisiest features.
6. Small n; a single centre; heterogeneous HF population, with device history in most patients.
7. The D11 rule may replace true values where PADP ≤ RAP reflects real physiology (TRM246, TRM254).
