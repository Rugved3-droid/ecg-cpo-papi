# Decisions log

Entries are dated. "User" = decision by the investigator. "Data" = a fact about the dataset that constrains the decision, found during inspection.

## 2026-11-21: after Step 0.1 inventory (before Step 0.2)

### D1. Leads (User)
- **Primary lead set: I, II, V1.** Patients whose first procedure has all three non-flat.
- III/aVR/aVL/aVF are derived from I and II **only for feature computation** (e.g. frontal axis). They are not independent leads and are never model inputs.
- **Sensitivity set: lead II only.** Patients whose first procedure has lead II.
- The report gives the exact N for each set and their overlap.

### D2. Model roles (User; for protocol.md, no modelling now)
- **Primary:** an interpretable ECG-feature model vs a baseline of HR + age + sex.
  Features: HR, PR, QRS duration, QTc (Bazett and Fridericia), frontal axis, V1 R amplitude, V1 S amplitude, V1 R/S ratio, P amplitude in II, QRS voltage in I/II/V1, rhythm (sinus/AF/paced), RBBB/LBBB pattern where detectable.
- **Exploratory only:** frozen foundation-model embeddings, and only from a model that natively supports single or reduced leads. **Never zero-fill missing leads.** ECG-FM's lead-masking support and alternatives (e.g. ECGFounder's single-lead variant) are to be checked for license, input format and lead requirements.

### D3. Labels (User)
- PASP, PADP, RAP and CO: **metadata values are primary** (JSON `maclabMeas`, cross-checked against `RHC_values.csv`). Trace-derived values are a cross-check only (Bland–Altman where a usable window exists).
- CO: thermodilution primary, Fick fallback; `co_method` recorded.
- CI = CO / BSA (Mosteller). PAPi = (PASP − PADP) / RAP; `papi_unstable` flag when RAP ≤ 1.
- **CPO is secondary.** MAP = (SBP + 2·DBP)/3 from JSON `sbp`/`dbp`. This is a single, likely non-invasive, non-simultaneous reading per procedure.
- **Primary targets: PAPi and CI.** Unit = patient, first available procedure (TRM153 → RHC2), baseline values only.

### D4. ECG segment selection (User)
- Use only data **before any vasodilator**. Where the vasodilator start can't be determined, use only the first 5 min of the record and flag it.
- Within that period, take up to 3 clean 10-s windows (QC: flatline, clipping, wander, SQI), compute features on each, and store the **median per patient**. Save one representative 10-s segment per patient for plotting.
- **Chamber timestamps are not used for ECG windowing.** The 12 records with the PA time before the RA time are logged.

### D5. Scope (User)
- **The vasodilator Δ-tracking analysis is dropped** from this paper. Post-challenge rows stay in `labels.csv`, flagged (`condition != baseline`), for possible future use.

### Data facts found while applying D3–D4 (2026-11-21)
- **F1. No record documents the vasodilator start time.** `raw_data/annotations/*.txt` (downloaded for this purpose) gives each phase's drug/dose and the chamber entry times *during* the challenge, but no start time. So, per D4, **every record with a post-baseline phase uses only its first 5 min**, flagged `ecg_window_rule = first5min_no_start_time`. The set of "intervention" records is taken from the annotation phases (any phase other than BASELINE: vasodilator, NO, fluid, dobutamine, exercise, legs up, CardioMEMS) and compared against JSON `IsChallenge`. Using all intervention phases rather than vasodilators only is a conservative extension.
- **F2. BP provenance.** The only BP source is the line `BP (mmHg): S/D` in the annotation's intake header (copied to JSON `sbp`/`dbp`). No method or time is given, so it's treated as an intake (likely cuff) reading. JSON uses **−1 as a missing code** (TRM137-RHC1, TRM201-RHC1, TRM265-RHC1). TRM137-RHC1's annotation instead gives `MAP (mmHg): 90`. That value is used directly with `map_source = annotation_MAP`, since a MAP is what CPO needs and the annotation states it.
- **F3. Some "baseline" phases were on inotropes.** TRM158-RHC2 (milrinone 0.4), TRM163-RHC1 (dobutamine 2), TRM267-RHC1 (dobutamine 1), TRM175-RHC1 (no Mac-Lab data), plus any others found by the label script. These are **kept, flagged `baseline_on_inotrope`**, and counted in the report. Whether to exclude them is left to you at protocol review.
- **F4. Device/VAD/transplant status** (`Classification` = VAD/OHT; "s/p VAD", "CRT-D", "PPM", "ICD" in history) is **flagged, not excluded**. It affects CO (VAD) and rhythm (pacing).

## 2026-11-21: after the Phase 0 report (before protocol dating)

### D6. CI definition (User)
**Primary CI = the dataset's thermodilution CI (`TDCIL/min/m^2`) as provided.** It reproduces Wang et al.'s 36 (CI < 2.2) and 15 (CI < 1.8) on the 73 first procedures. Mosteller CI (TD CO / Mosteller BSA) is a sensitivity analysis. `labels.csv`: `CI` = TDCI, `CI_mosteller` = sensitivity.

### D7. ECG signal-quality filter (User)
The primary SQI is beat-to-template correlation ≥ 0.66. zhao2018 ≠ "Unacceptable" is a sensitivity analysis.
- User rationale: zhao2018 preferentially excludes wide-QRS patients, and QRS width plausibly relates to output.
- Data note: at the window level, zhao2018 rejected narrow-QRS windows *more* often (28% vs 17% of lead II windows). At the patient level, adding it would remove 4 of the primary cohort, 3 of whom have QRS ≥ 120 ms (TRM152, TRM223, TRM255; plus TRM274, QRS 92 ms). The evidence for preferential exclusion is therefore weak and patient-level only.

### D8. Exclusions (User)
- **TRM137 (VAD) is excluded from all analyses** (CO isn't native cardiac output). Logged in `exclusions.csv`; `labels.csv` has `excluded_all`.
- Primary cohort: 39 → **38**. TRM137 was in the I + II + V1 set.
- TRM163 and TRM267 (baseline on inotrope) are kept in the primary analysis, with a pre-specified sensitivity analysis excluding them. Note: TRM267 has lead II only, so in the primary cohort this sensitivity removes only TRM163.

### D9. Comparison with Wang et al. (User)
- Report CO and CI Bland–Altman (bias, 95% LoA) over the full range and in their subgroups (reference CO < 6 L/min; CI < 2.2).
- This is contextual, not head-to-head: cohorts and CV schemes differ (theirs n = 64, nested leave-pair-out, SCG + ECG + BMI; ours LOPO, ECG + age/sex).
- Published numbers (abstract only; full text paywalled) from Wang J, Nouraie SM, Kelly NJ, Chan SY. *Deep Learning Predicts Cardiac Output from Seismocardiographic Signals in Heart Failure.* Am J Cardiol 2026;259:97–104 (online 2025), doi:10.1016/j.amjcard.2025.09.037:
  - CO < 6 L/min: bias −0.01 L/min, LoA −0.88 to 0.87.
  - CI < 2.2: bias 0.07 L/min/m², LoA −0.35 to 0.48.
  - Full-range CO and CI: **placeholder** (not in the abstract).
- Our model predicts CI < 2.2 (binary) and log PAPi. To give a Bland–Altman for CO/CI, a continuous CI (and CO) prediction from the same pipeline is needed; protocol S6 adds it.

### D10. Blinded over-read (User)
- `scripts/s05_overread_sheet.py` produces `overread/overread_sheet.csv` (rhythm, paced, bbb, comment), `overread/index.md` and `overread/plots/R##.png`, for all 63 ECG patients. Each plot shows up to 3 × 10-s strips + median beats.
- Random review IDs, seed 20261121. The key is in `overread_key/review_key.csv`, outside the reviewer folder. No hemodynamics, labels, record IDs or automated calls are shown.
- Pre-specified uses of the over-read:
  - Paced status is a covariate in the primary model.
  - Sensitivity analysis excludes any ventricular/BiV-paced patient.
  - The over-read rhythm and BBB replace the automated calls as model features (automated calls are less reliable; phase0_report §5).

### D11. PA plausibility rule (User, set before the investigator reviewed the 6 disagreement plots)
Metadata PASP/PADP are primary unless PASP < 15 mmHg or PADP ≤ RAP. Then the trace values are used if the trace PA window passed shape QC; otherwise the patient is excluded from PAPi analyses.
- "Passed shape QC" = `pa_trace_status == ok` (dwell found with ≥ 60% PA-like beats) and not `dwell_far_from_annotation`. This operationalisation is mine.
- Result on primary rows:
  - **TRM246-RHC1:** PADP 20 ≤ RAP 21. Trace 40.8/17.4 is used; PAPi 1.00 → 1.11. In the primary ECG cohort.
  - **TRM254-RHC1:** PADP 27 = RAP 27. Trace 49.0/33.2 is used; PAPi 0.74 → 0.58. Not in any ECG cohort (no clean lead II window).
  - No patient is excluded from PAPi by this rule.
- **TRM259-RHC2 (metadata PA 16/5) isn't anyone's primary record** (TRM259's first procedure is RHC1), and it doesn't trigger the rule (16 ≥ 15; PADP 5 > RAP).
- Note for the investigator: PADP ≤ RAP can be real (e.g. severe RV failure, pressure equalisation), so the rule may replace true values. Here the trace values are close to the metadata values in both cases.

### D12. Foundation-model arm (User)
**Dropped entirely.** It is removed from protocol.md.

### D13. Disclosures (User)
protocol.md gets a "Deviations and disclosures" section:
- The exploratory correlations were seen before dating.
- The D2 feature set is frozen.
- The primary cohort is I + II + V1 (n = 38 after D8; the user's instruction said 39, but the exclusion of TRM137 makes it 38). The lead II set is sensitivity only.

### D14. Targets (User)
- Primary: **CI < 2.2** (binary, AUROC; 23/38 positives with TDCI) and **log(PAPi)** (continuous, Spearman ρ + MAE).
- Secondary: **CPO < 0.8** (binary; 26/37) and CPO continuous, with the non-simultaneous-MAP limitation stated.

**Gate:** no model is fit until the investigator confirms the over-read is complete and the protocol is dated.

## 2026-11-21: protocol v0.2 → v0.3

### D15. D7 rationale reworded (User)
zhao2018 exclusion operates per patient. At that level, 3 of the 4 patients it would exclude from the primary cohort have QRS ≥ 120 ms (TRM152, TRM223, TRM255; plus TRM274 at 92 ms).
Note, retained: at the window level, zhao2018 rejected 28% of narrow-QRS vs 17% of wide-QRS lead II windows.

### D16. Pacing (User, confirmed)
- V-paced status is a covariate in both the baseline (B) and ECG (E) models.
- "Uncertain" counts as not paced in the primary analysis.
- Added sensitivity analysis: "uncertain" counts as paced.

### D17. Rhythm/BBB from the over-read (User, confirmed)

### D18. D11 kept; sensitivity analysis added (User)
Rerun the PAPi analysis using the raw metadata PA values for TRM246, with no override (PAPi 1.00 instead of 1.11). TRM254 has no ECG, so it isn't affected.

### D19. Wang et al. full text (author manuscript PMC, read 2026-11-21, file supplied by the investigator)
- **Placeholders filled from Table 2.** Validation-test set n = 64; encounter-level, target-matched, nested leave-pair-out CV.
- **Their reference CO** = mean of Fick and TD when both are available (75 encounters), else TD (7) or Fick (1). **Their reference CI** = that CO / BSA.
- **Correction to D6's rationale.** The dataset TDCI giving 36 / 15 on our 73 first procedures does *not* reproduce Wang et al.'s definition. Their 36 (CI < 2.2) and 15 (CI < 1.8) are subgroups of their 64-encounter validation set, using averaged-CO CI. Applying their CO definition to our data reproduces their cohort descriptors exactly (83 encounters, CO source counts 75/7/1, CI 2.3 ± 0.9). But it gives 40 / 17 on the 73 first procedures and 44 / 19 on all 83 encounters, not 36 / 15.
- **So the earlier "exact reproduction" was coincidental.** D6 (dataset TDCI as primary) stands as the investigator's decision, but its stated justification ("reproduces the published counts") no longer holds. The investigator may want to revisit D6 before dating. Options:
  - keep TDCI (simplest, one measurement method);
  - use averaged Fick/TD CO / BSA (matches Wang's reference and so makes S7 like-for-like).
- Other facts from the paper relevant to S7:
  - Their evaluation is encounter-level, so patients with repeat encounters may contribute to both training and test.
  - The 19 training-only encounters include both VAD encounters, 4 of 6 OHTx and all 3 NYHA-not-reported.
  - Their rhythm table shows 24 paced encounters (V-paced 14, AV-paced 9, A-paced 1). Our automated ECG called only 4 patients paced, which supports the over-read.

### D20. OSF registration (User) — superseded by D30
The protocol will be registered on OSF (osf.io) before any model is fit, and the registration DOI cited in the manuscript.
**Gate (updated):** no modelling until (1) the over-read is complete, (2) the protocol is dated and (3) the OSF registration exists.

## 2026-11-21: protocol v0.3 → v0.4

### D21. CI definition, final (User; the investigator called this "D20", renumbered because D20 is already the OSF decision)
- **D6 stands: the dataset TDCI (`TDCIL/min/m^2`) is the primary CI.** New rationale: a single measurement method; thermodilution is the clinical standard; and Fick typically relies on an assumed VO2.
- **D6's original rationale ("reproduces Wang et al.'s 36 / 15") is superseded per D19.** Both are kept in this log.
- **Wang et al.'s reference definition is used ONLY within S7** (the contextual comparison), so that comparison matches their reference:
  - CO = mean(Fick, TD) when both > 0, else whichever exists
  - CI = that CO / BSA (Mosteller; their BSA formula is not stated)
  - `labels.csv` columns: `CO_wang_ref`, `CI_wang_ref`, `co_wang_ref_source`
- N and counts under both definitions are in `phase0_report.md` §3b. Primary cohort (n = 38):
  - CI < 2.2: TDCI 23 vs Wang reference 24 (3 patients change class)
  - CI < 1.8: 11 vs 12
  - Wang reference CO < 6 L/min: 33

## 2026-11-22: over-read complete; protocol v0.4 → v0.5

### D22. Pacing rule (User; a pre-registration change based on read quality, not outcomes)
- **V-paced** = over-read ventricular/BiV **or** (over-read "uncertain" **and** CRT in device history).
- **Device field:** JSON `history of patient` + annotation `Notes:`, regex "CRT" (CRT-D, CRT-P). The two fields agree for all 63. 19/63 patients have CRT. No record names a BiV device other than as CRT; "BiV HFrEF" (biventricular failure) is deliberately not matched.
- **Result (all 63):** 15 paced = 4 BiV + 1 ventricular + 10 uncertain-with-CRT. Primary cohort 8/38; lead II 14/62.
- **S5b kept** (all uncertain = paced): 23/63; primary 12/38; lead II 22/62.
- **Read-vs-history inconsistencies,** recorded for transparency (the rule is applied as written):
  - R42 (read BiV): history "SSS s/p PM" after a Mustard atrial switch, i.e. a pacemaker, no CRT. Counts as paced through the read.
  - R55 (read BiV): history shows ICD only, no CRT. Counts as paced through the read.
  - R16 (read uncertain): history "s/p PPM" (not CRT), so it's **not paced** under the rule, though it may be RV-paced.
  - R03 and R05 (read uncertain; the reader's text says LV/BiV- or RV-paced-like): ICD only, so **not paced** under the rule.
  - R25 (uncertain + CRT, and "s/p LVAD") is TRM137, already excluded (D8).

### D23. BBB (User; a pre-registration change based on read quality)
BBB is removed as a model feature and kept as descriptive only: 26/63 reads were "uncertain" with leads I/II/V1 only. QRS duration stays in E.

### D24. Reader disclosure and validation (User text; validation by `scripts/s06_overread_apply.py`)
- Disclosure text added to protocol §9(f) verbatim: an isolated AI session read the blinded plots; the investigator reviewed and accepted all 63 calls; the review wasn't independent, so no inter-rater agreement is reported.
- Validation: 63 rows, no duplicate IDs, **no allowed-value violations**, generated columns unchanged. The reader added `confidence` and `reason` columns.
- Counts verified against the investigator's message:
  - rhythm 47/8/8
  - paced 40/18/4/1
  - BBB 36/26/1
  - confidence 14/25/24

### D25. Rhythm "other": the 8 rows (resolved by D29: no reclassification)
| ID | leads | paced read | conf | reader's reason |
|---|---|---|---|---|
| R03 | I+II+V1 | uncertain | low | Regular ~80 wide-complex; negative I and II with tall R in V1 (LV/BiV-paced-like); P waves not consistently seen; no spikes |
| R05 | I+II+V1 | uncertain | low | Regular ~78 wide QRS; LBBB-like V1 with superior axis (RV-paced-like) and occasional narrow beats; P waves not discernible; no spikes |
| R16 | II | uncertain | low | Lead II only; regular ~60 wide negative QRS with baseline wander; no P waves identified |
| R29 | II | uncertain | low | Lead II only; alternating small narrow complex and large wide complex (~1.5 s cycle); ventricular bigeminy vs giant T wave unresolved |
| R36 | I+II+V1 | uncertain | low | Regular ~115 wide-ish complex; dominant R in V1 with superior axis; atrial activity not clearly identified |
| R42 | I+II+V1 | BiV | low | Sharp spikes in I ~180 ms before each QRS (atrial pacing) plus small spike at QRS onset; wide QRS with negative I, superior axis and tall R in V1 (BiV/LV-paced-like) |
| R50 | II | uncertain | low | Lead II only; sharp negative deflection ~100 ms before each narrow QRS (inverted ectopic P vs atrial pacing artifact) |
| R53 | I+II+V1 | BiV | low | Sharp negative spikes in lead I just before each wide QRS; tall R in V1 with negative II (BiV/LV-paced-like); no P waves seen |

The model uses rhythm only as sinus vs non-sinus, so reclassifying an "other" row changes the model only if it becomes "sinus".

### D26. Exclusion: complex CHD with a systemic RV or single ventricle (User, 2026-11-22; structural). Wording per D30: excluded on anatomical grounds (systemic RV after Mustard repair), decided before any model fit; this patient's hemodynamic values were visible in the Phase 0 report.
- New exclusion criterion: "complex congenital heart disease with a systemic right ventricle or single-ventricle physiology".
- **Excluded: TRM145 (R42).** History: "D-TGA s/p Blalock Hanlon & Mustard procedure, SSS s/p PM, aflutter s/p ablation, s/p atrial switch". After a Mustard switch the subpulmonary ventricle is the morphologic LV, so PAPi and RV-oriented ECG features aren't physiologically comparable.
- Screen: all 73 patients' JSON `history of patient` and annotation `Notes:` were searched for Mustard, Senning, Fontan, Glenn, TGA/transposition, single/univentricular, HLHS/hypoplastic, systemic RV, Norwood, heterotaxy, atresia, DORV, ccTGA, Eisenmenger, and broader terms (congenital, CHD, tetralogy, Ebstein, truncus, AVSD). **Only TRM145 meets the criterion.** The regex is in `s02b_labels.py` and asserts that it finds only TRM145.
- Simple shunt lesions were seen but **don't meet the criterion** and stay in: TRM127 (VSD repair), TRM166 (ASD/PFO closure), TRM248 (VSD).
- Implemented in `s02b_labels.py` (`excluded_all`, `exclusions.csv`). Cohorts: primary 38 → **37**, lead II 62 → **61**, all labelled patients 72 → 71.

### D27. Pacing rule update (User, 2026-11-22; supersedes D22's device criterion)
- V-paced = over-read ventricular/BiV **or** (over-read "uncertain" **and** device history shows CRT **or PPM**).
- Device field unchanged (JSON `history of patient` + annotation `Notes:`). Regex `CRT|PPM|\bPM\b`.
  - The only "PM" match is TRM145 ("s/p PM"), which is excluded.
  - PPM history: TRM198 (R15, read "none", stays not paced) and TRM278 (R16, read "uncertain", **now paced**; lead II cohort only).
- ICD-only "uncertain" cases (R03, R05, etc.) stay not paced. S5b (all uncertain = paced) still covers them.
- **R55 (TRM222) relabelled paced BiV → ventricular** (ICD only, no CRT). It's applied as a logged correction in `s06_overread_apply.py`; the filled sheet is left as read. Still paced, so V-paced is unchanged.
- Counts (excluded patients dropped):

  | | V-paced (D27) | S5b all-uncertain | S5a read V/BiV |
  |---|---|---|---|
  | primary (n = 37) | **7** (2 BiV R28/R53, 1 V R55, 4 uncertain+CRT) | 11 | 3 |
  | lead II (n = 61) | **14** (2 BiV, 2 V R44/R55, 9 uncertain+CRT, 1 uncertain+PPM R16) | 21 | 4 |
  | all 63 read | 16 (incl. R25/TRM137 and R42/TRM145, both excluded) | 23 | — |

### D28. Recomputed primary-cohort counts after D26 (n = 37)
- CI < 2.2 (TDCI): **23 / 37** (14 negatives). CI < 1.8: 11 / 37. TRM145 was CI-negative.
- CPO < 0.8: **26 / 36** (TRM201 has no BP).
- log(PAPi): 37; PAPi < 1.85 = 6.
- Rhythm (over-read): sinus 27, AF 6, other 4. BBB (descriptive): none 22, uncertain 14, RBBB 1.
- S3 (zhao2018): 37 → 33. S4: TRM163. S7 Wang reference: CI < 2.2 24/37, CI < 1.8 12/37, CO < 6 32/37.
- Lead II (n = 61): CI < 2.2 30/61, CPO < 0.8 32/60.
- Source: `outputs/overread_validation.txt`, `phase0_report.md`.

### D29. Rhythm "other" rows (User, 2026-11-22)
All 8 "other" rows stay non-sinus. No reclassification.

### D30. OSF dropped; git-commit freeze (User, 2026-11-22)
- No OSF registration. The OSF line and DOI field are removed from protocol.md and replaced by: "Protocol frozen at git commit [hash], dated 2026-11-22, before any model was fit." D20 is superseded.
- The gate is now (1) over-read complete and (2) protocol dated and frozen at a git commit.
- D26 wording: "blinded to outcomes" becomes "excluded on anatomical grounds (systemic RV after Mustard repair), decided before any model fit; this patient's hemodynamic values were visible in the Phase 0 report." §1 and §9(f) are updated to match.
- A commit can't contain its own hash. So v1.0 is the freeze commit, and a following header-only commit writes that hash into the header.

### D31. Pre-freeze clarifications (User approved 2026-11-22, before any model fit)
1. Any missing predictor not covered by §3 (TRM170 QTc, lead II cohort) is filled with the training-fold median, plus a missing indicator.
2. Permutation statistic: AUROC for binary targets, MAE for continuous ones; ρ from the same shuffles.
   - Run for B, E and E2 on all 6 targets in the primary cohort, and for B and E2 in the lead II cohort. Not for S3–S8.
   - p = (1 + number at least as extreme) / 1001.
3. **S3 (investigator's change to my proposal):** exclude the 4 patients who fail zhao2018 at the patient level (as in D7). Frozen features are used unchanged, with no recomputation.
4. S6 applies Mosteller CI to all three CI targets.
5. S3, S4, S5a, S5b and S8 compare E vs B on both primary targets (S8 on log(PAPi) only), reporting Δ with a bootstrap CI. No permutation test, no Holm correction.
6. S7 details:
   - RMSE% = RMSE / mean reference × 100.
   - Bootstrap CIs.
   - Subgroups are defined by the reference value, using the full-cohort LOPO predictions.
   - Model E only.
7. Calibration intercept/slope and a 3-bin reliability plot are added as descriptive, labelled as not pre-specified. Brier score stays pre-specified.
8. Fitting conventions:
   - λ is applied to the summed loss (C = 1/λ; ridge alpha = λ), with the intercept unpenalised.
   - Binary predictors are not standardised.
   - Ties in penalty choice go to the larger λ.
   - Bootstrap CIs are percentile intervals; single-class resamples are redrawn.
9. Header: By R.P.; over-read completed 2026-11-21; dated 2026-11-22.

### D32. VitalDB within-patient trending study (drafted 2026-11-25, pending user approval)
- Why: the MIMIC-III development CV (510 pts) showed no ECG information beyond HR for CO or log(PAPi). Its sparse CO and 125 Hz monitor ECG could not test trending. VitalDB is open access and has continuous 500 Hz ECG together with continuous thermodilution CO (Vigilance), PA pressures and CVP.
- Cohort (metadata only, v00): 65 cases/65 patients with Vigilance/CO and ECG_II. 3 pilot cases (945, 2326, 2700; seed 20261125) are for pipeline engineering only. Analysis cohort: CO 62, PAPi 57.
- No train/test split: with 62 patients, a single frozen leave-one-patient-out analysis replaces dev/test. All settings are carried over from MIMIC-III (features, GBM hyperparameters, plausibility rules) so that nothing is tuned on VitalDB.
- Protocol: protocol_vitaldb.md v0.1. It is frozen at a git commit before any analysis-case label is read.
- The MIMIC-III locked test set is still unopened. That decision is separate and still pending.

### D33. VitalDB pilot fixes and freeze (2026-11-25; user approved the protocol choices ("let's move forward"); the changes below were made on the 3 pilot cases only, before the freeze)
1. Baseline B uses heart rate from the ECG window (hr_ecg), not the monitor HR. On the pilots, Solar8000/HR read up to 222 bpm while the ECG showed at most 152 (electrocautery). A noisy baseline would favour E. The monitor HR becomes S6 (B_num).
2. ABP signal QC: abp_ok requires the waveform ≥95% present, MAP 20–200 and SBP < 300. On the pilots, flush and zeroing artifacts gave MAP from −21 to 32,132, which would corrupt the per-patient means.
3. CPO label: MBP must be 30–200 mmHg.
4. Concordance exclusion zone applies to both observed and predicted changes. S5 (absolute levels) is implemented in v02.
5. Pilot results (3 patients) are a smoke test only and are not reported as findings.

### D34. MIMIC-III locked test set: pre-specified single evaluation (2026-11-25, written before any test label was read; user chose Path 1)
- Pipeline unchanged from dev: m03 events (split=test; same plausibility rules), m04 windows, m05 features.
- m08 trains on ALL dev events with the m06 feature sets and hyperparameters, and is applied once to the test set. No refitting or tuning after that.
- Primary: ECG vs HR_lin, on CO and log(PAPi).
  - ΔMAE = MAE_HR − MAE_ECG and Δtrend_r, with a paired patient-cluster bootstrap over test patients (2000 resamples).
  - "ECG adds value" for a target only if the ΔMAE 95% CI excludes 0 in favour of ECG.
- Secondary: ECG+ABP vs HR_lin and ECG+ABP vs ABP (abp_ok cohort). CNN not evaluated: it underperformed on dev.
- Dev results (m06): ECG did not beat HR_lin on MAE for either target. The test set is a confirmation, not a model selection.

### D35. External methods critique → addendum protocol A2 (2026-11-25; user approved starting "can we start doing it")
- An LLM reviewer's critique was checked against the code and data. Accepted:
  - Wording: "prespecified and frozen at commit hashes", not "pre-registered".
  - The "about 3%" PAPi statement is removed.
  - The v04 seed mismatch with m06 is fixed.
  - The SCG-RHC permutation test is a global null (it shuffles the outcome and tests E's AUROC), not a conditional test.
  - Linear HR baseline vs GBM ECG is not a same-learner comparison.
  - VitalDB full-case centering is retrospective, not causal.
  - The claim is narrowed to "no consistent incremental value".
- Rejected:
  - VitalDB S5 R² 0.26 has no oracle offset (S5 is undemeaned).
  - The MIMIC trend-r bootstrap already resamples patients.
  - The SCG-RHC serial-challenge extension is infeasible (F1: no vasodilator start times).
- Journals: JCMC goes fully OA in 2026 and is removed. EHJ-ACVC IF 7.8 (2025, subscription) is confirmed.
- protocol_addendum_v2.md (A2) is frozen at the commit that adds it, before any A2 analysis runs. ECG-FM is deferred.

### D36. Round-2 external critique → bounded diagnostic pass A3 (2026-11-26, logged before running; all post hoc/diagnostic)
- **A3.1 VitalDB, past-only (no longer called "causal"):**
  - Direct contrasts with time alone (T+HR+ECG vs T; T+ECG vs T), using ΔMAE, Δ equal-weight MAE, Δ change r, Δ direction accuracy, and Δ continuous 15-min change MAE (paired patient bootstrap).
  - Prediction timeline (time to calibration, label availability).
  - Alternative baseline (first 6 valid anchors).
  - Majority-direction comparator learned in training folds.
  - Ties count as misses. Overlapping pairs are kept and disclosed.
- **A3.2 MIMIC:** L4 vs L3 contrast, to isolate the morphology block.
- **A3.3 SCG-RHC lead II CI<1.8 B = 0.204 diagnostics:**
  - Per-event share of correctly ranked pairs.
  - Distribution of selected λ.
  - Fixed-λ LPO sensitivity.
  - Permutation null for B's LPO AUROC at n = 61 / 13 events.
  - E2 primary (0.825) vs lead II (0.571) is reported as a case-mix change, not independent replication.
  - LPO bootstrap = fixed score matrix, no refit; disclosed.
- **Wording:**
  - Classification is split into "evidence of improvement" and "improvement ≥ SESOI excluded".
  - SESOIs are called exploratory precision benchmarks.
  - The PAPi claim becomes "no consistent incremental performance demonstrated".
  - M0 trend r is shown as "—".
- **Venue:** first choice Anesthesia & Analgesia (author charges to be verified); stretch J Clin Anesth; fallbacks JCVA, Physiol Meas.

### D37. Black-box foundation-model arm A4 (2026-11-26, logged and frozen before any embedding or outcome model is run)
- The user asked for a black-box model that can find any ECG signal for CO, CPO and PAPi, with interpretation after a positive result. The published analyses tested only hand-crafted features (plus a small dev-only CNN in MIMIC-III).
- The CRC submission is on hold until A4 is complete.
- Encoder: ECGFounder single-lead.
  - MIT licence; weights sha256 f863a388...; code 04edac7; stored in D:\ecg-fm-models.
  - Representation: frozen 1,024-d embeddings → PCA fit on MIMIC-III dev only (32 PCs; 8 for SCG-RHC).
  - Secondary arm: partial fine-tuning of stages 5-6 in MIMIC-III.
- Same learners, comparators and patient-held-out validation as A2/A3. Elapsed time is a comparator in VitalDB.
- Three primaries with Holm adjustment. The VitalDB positivity rule also requires the 6-anchor baseline and direction checks.
- A label-free HR sanity gate must pass before any outcome is read.
- Interpretation (occlusion, integrated gradients, PC–feature/time correlations) runs only if a primary is positive.
- Scripts f00–f06 run in the user's terminal.
- **D37a (2026-11-26, before any A4 outcome script ran):** at the user's request, CPO and PAPi become the six primaries across the three cohorts. CO becomes secondary. CPO SESOI = 0.02 W (the CO SESOI at MAP 90). See protocol_addendum_a4.md, A4.0a.

### D38. A4 primary outcome read; exploratory follow-ups (2026-11-26, after f02-f04 output was read)
- All six primaries point the wrong way: adding FM makes the error worse or the AUROC lower. P1, P2 and P4 are significantly worse; P3, P5 and P6 are inconclusive. No primary is positive, so the A4.5 interpretation step does not run.
- Secondary signals were noted. They are post hoc and hypothesis-generating only:
  - VitalDB CO change_r rises with FM; full-case trend_r +0.055 (0.020 to 0.089).
  - abp_ok direction accuracy, T+HR+FM vs T+HR: +0.065 (0.017 to 0.116).
  - MIMIC-III CO L4+FM vs L4: trend_r +0.106.
  - SCG-RHC CI<1.8: B+FM 0.699 and 0.636. The B reference is below chance (0.378 and 0.204), which inflates the contrast.
- Added (post hoc, exploratory): a permutation null for the absolute B+FM CI<1.8 LPO AUROC in both SCG-RHC cohorts (`f04_fm_scg.py 100 "CI<1.8"`). It tests B+FM against chance, not against the below-chance B.
- The P5 permutation is no longer informative because B+FM < B. It is not run.

### D39. A5: prespecified diagnosis-label scores (2026-11-26)
- Label sets were fixed in protocol_addendum_a5.md before any score was computed: S_LV has 7 labels and S_RV has 5, taken from the ECGFounder 150-label head.
- A5 is run through f02–f04 and f06 with ECG_FMSET=LAB.
- The diagnosis-code transfer and the LVEF transfer both wait on PhysioNet credentialing.

### D40. A5 result (2026-11-26): null
- None of the six primaries is positive. In P1–P4 the two-score model is significantly worse than its reference, with Holm p ≤ 0.009. In P5 and P6 the result is inconclusive or benefit is ruled out.
- On SCG-RHC CI<1.8, B+LAB beats the below-chance B again: primary 0.196 (−0.007 to 0.402), lead II 0.289 (0.111 to 0.465). But lead II CI<2.2 is significantly worse (−0.145). This mixed pattern is read as small-n noise, not signal.
- The ECG-phenotype route is closed for these cohorts. Outputs are in outputs/fm_lab/; fm_results.md carries the A4 template title, but the scores are A5.
