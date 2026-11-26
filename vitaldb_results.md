# VitalDB within-patient trending: results (protocol v1.0, frozen at b4920ab)

Run once, 2026-11-25. Analysis cohort: 62 cases. Dropped for fewer than 12 valid anchors: 8 cases for CO and 6 for log(PAPi), leaving CO 54 and log(PAPi) 56. ECG quality: 97.3% of windows pass. ABP quality: 91.9% pass. Raw output: outputs/vitaldb/analysis_run_log.txt.

## Pre-specified primary (§6)

| Target | r_B (HR from ECG) | r_E (ECG) | Δr [95% CI] | Holm p | H1 |
|---|---|---|---|---|---|
| CO | −0.130 | 0.389 | 0.519 [0.389, 0.638] | 0.002 | **supported** |
| log(PAPi) | 0.071 | 0.053 | −0.017 [−0.118, 0.080] | 0.726 | not supported |

- **CO secondary:**
  - Four-quadrant concordance of 15-min changes is 62% (436 pairs), close to chance (50%) and far below the roughly 90% expected of a trending monitor.
  - S1 (no lag): Δr 0.44.
  - S2 (lead II only): Δr 0.53.
  - S6 (monitor HR baseline): Δr 0.54.
  - The ECG + ABP arm reaches r 0.54.
- **CPO (S3):** E 0.317 vs B 0.119.
- **S5 (absolute levels, descriptive):** for CO, E has R² 0.26 vs B 0.00.

## POST HOC confounder check (not pre-specified; required by §10 before interpretation): elapsed surgical time

| Target | r_T (time only) | r_E | r_E+T | Δ(E+T − T) [95% CI] |
|---|---|---|---|---|
| CO | 0.562 | 0.389 | 0.574 | 0.012 [−0.028, 0.052] |
| CPO | 0.392 | 0.317 | 0.403 | 0.011 [−0.041, 0.060] |

- Knowing only *when* in the operation a reading was taken predicts within-patient CO changes better than the ECG does.
- The ECG adds nothing beyond time.
- The pre-specified positive result for CO is therefore explained by the stereotyped course of liver transplantation (anhepatic phase, then reperfusion). Over that course, both the ECG (temperature, potassium, drugs) and CO change.
- **Conclusion:** no evidence that the ECG carries CO, CPO or PAPi information beyond heart rate and surgical phase.
- Baseline B is negative pooled because the within-patient relation between HR and CO is heterogeneous: r(HR, CO) is positive in only 56% of patients, with median 0.16.

## POST HOC, ILLUSTRATIVE: how naive designs manufacture a signal (v04)

| Dataset, target | Leaky random split R² | Correct patient-held-out R² |
|---|---|---|
| MIMIC-III dev, CO | 0.285 | 0.025 |
| MIMIC-III dev, log(PAPi) | 0.348 | −0.045 |
| VitalDB, CO | 0.756 | 0.258 |
| VitalDB, log(PAPi) | 0.587 | −0.175 |

Treating events as independent gives p ≤ 10⁻⁸ for every design, including those whose R² is below zero.

## POST HOC, EXPLANATORY: temperature, potassium, ionised calcium (v05)

- **Coverage** among valid CO anchors: temperature 98%, K 64%, iCa 63% (lab values interpolated only with a lab result within 60 min on each side).
- **Physiology does not explain the ECG model:**
  - E's predicted CO deviation correlates with surgical time at r 0.27, and with temperature, K and iCa at |r| ≤ 0.10.
  - Temperature, K and iCa together track CO at r 0.05.
- **E+P+T vs T:** 0.562 vs 0.562. The 0.09 gain over P+T reflects P+T being a degraded time model (lab variables are missing for about a third of anchors), not added ECG information.
- **ECG features over time:** HR (r 0.46) and QTc (r 0.34) drift with surgical time within patients.
- **T-wave amplitude:** within-patient r with CO is −0.30, falling to −0.12 after a per-patient time trend is removed (cubic −0.16, quintic −0.12). This is a small residual association and hypothesis-generating only. Possible explanations include volume or impedance (Brody-type) effects.

# Addendum A2 results (protocol_addendum_v2.md, frozen ffd29c0; all post hoc relative to the original protocols)

## A2.3 SCG-RHC leave-pair-out (LPO) repair (s09)

| Cohort | Target | B | E | E2 | E vs B Δ [95% CI] |
|---|---|---|---|---|---|
| primary n=37 | CI<2.2 (23 ev) | 0.503 | 0.640 | 0.478 | 0.137 [−0.087, 0.373] |
| primary | CI<1.8 (11 ev) | 0.378 | 0.885 | 0.825 | 0.507 [0.252, 0.724] |
| primary | CPO<0.8 (26 ev) | 0.646 | 0.738 | 0.635 | 0.092 [−0.150, 0.315] |
| lead II n=61 | CI<2.2 (30 ev) | 0.461 | — | 0.384 | E2: −0.077 [−0.253, 0.099] |
| lead II | CI<1.8 (13 ev) | 0.204 | — | 0.571 | E2: 0.367 [0.159, 0.559] |
| lead II | CPO<0.8 (32 ev) | 0.511 | — | 0.425 | E2: −0.086 [−0.200, 0.030] |

**CI<2.2:**
- The LPO repair removes the B = 0.000 artifact (B is now 0.503).
- E (0.640) is not shown to beat B.
- Brier and log loss show no gain.

**CI<1.8, primary cohort:**
- E is strong: LPO AUROC 0.885 [0.759, 0.979], Brier improvement 0.109 [0.037, 0.182].
- It stays exploratory: 11 events, a secondary threshold, post hoc repair.

**CI<1.8, lead II cohort:**
- **It does not replicate.** E2 alone is 0.571 [0.394, 0.739], close to chance, and its Brier score is worse than B (−0.007 [−0.014, −0.001]).
- The "significant" E2 vs B Δ comes from B scoring 0.204 [0.072, 0.362], significantly below 0.5.
- B's low score is not the intercept artifact, which LPO cancels (simulation: no-signal LPO 0.53). It is unexplained: either a chance inverse association of baseline covariates or residual estimator bias. It is reported as such.

## A2.4 Equivalence summary (v08 → outputs/a2_equivalence.csv)

| Classification | Contrasts |
|---|---|
| **Benefit ruled out** (CI upper bound below the SESOI) | All 8 MIMIC-III test contrasts: CO and log(PAPi) MAE and trend r, both the prespecified D34 contrasts and the same-learner morphology ladder |
| | VitalDB retrospective E+T vs T |
| | VitalDB log(PAPi), retrospective and real-time MAE |
| | VitalDB real-time 15-min direction accuracy for CO |
| **Benefit shown** | VitalDB prespecified E vs B (CO), which is fully explained by time in the retrospective design |
| | VitalDB real-time T+HR+ECG vs T+HR for CO (change r 0.23 [0.08, 0.36]; MAE 0.15 [0.02, 0.29] L/min) and CPO (change r 0.26) |
| | SCG-RHC CI<1.8, primary cohort only (does not replicate in lead II) |
| **Inconclusive** | SCG-RHC log(PAPi) MAE |
| | VitalDB real-time log(PAPi) change r |
| | SCG-RHC CI<2.2 and CPO<0.8 (no AUROC SESOI prespecified; not shown) |

## Revised overall conclusion

- **Absolute levels:** a clinically meaningful incremental benefit of the ECG over HR is excluded in the MIMIC-III locked test, for both CO and PAPi.
- **Short-term trending:** a gain of 5 percentage points or more in 15-min direction accuracy is excluded (VitalDB).
- **Slow drift:** with a real-time start-of-case calibration, the ECG adds modest information beyond time and HR about slow drift of CO and CPO. This was seen post hoc, in liver transplantation only, and errors remain large (MAE about 1.5 L/min).
- **PAPi:** no evidence of ECG information in any design.
- **Design dependence:** the apparent value of the ECG depends strongly on the comparator and the validation design, as reproduced by the A2.5 simulations.

# A3 diagnostic pass (D36; post hoc, after the round-2 external critique)

## A3.1 VitalDB past-only: direct comparison with time alone, and baseline sensitivity

| Baseline | Contrast | Δ change r | Δ MAE improvement (L/min) | Δ 15-min direction | Δ 15-min change MAE improvement |
|---|---|---|---|---|---|
| first 3 anchors | T+HR+ECG vs T+HR | 0.230 [0.083, 0.364] | 0.150 [0.023, 0.288] | −0.013 [−0.057, 0.034] | 0.023 [−0.035, 0.079] |
| first 3 anchors | **T+HR+ECG vs T** | 0.197 [0.043, 0.321] | **0.081 [−0.026, 0.185]** | **−0.064 [−0.106, −0.023]** | **−0.204 [−0.246, −0.162]** |
| first 3 anchors | T+ECG vs T | 0.187 [0.021, 0.321] | 0.094 [−0.025, 0.204] | −0.069 [−0.113, −0.025] | −0.212 [−0.258, −0.167] |
| first 6 anchors | T+HR+ECG vs T+HR | 0.098 [−0.005, 0.201] | 0.036 [−0.082, 0.157] | −0.013 [−0.058, 0.036] | −0.004 [−0.066, 0.053] |
| first 6 anchors | T+HR+ECG vs T | 0.097 [−0.030, 0.209] | −0.027 [−0.130, 0.071] | −0.069 [−0.120, −0.017] | −0.229 [−0.282, −0.180] |

- **The A2.1 "benefit shown" for CO does not survive:**
  - Against time alone, there is no MAE gain, and direction and 15-min change error are significantly worse.
  - With a 30-min baseline, even the gain over T+HR disappears.
- **Explanation:** the A2.1 gain came from a weak comparator (adding HR degraded the time model) and from one baseline definition.
- **Timeline:**
  - Calibration (3rd baseline anchor + 6 min label window) completes at a median of 83 min from recording start (IQR 78–98), because valid Vigilance CO starts late.
  - The baseline span is 10–15 min.
  - Predictions use only past ECG. The baseline CO label is needed only to convert predicted change to absolute CO. In 96% of cases the first scored anchor precedes that conversion being available.
- **Majority direction** learned in training folds: 0.536 (same as observed). Ties count as misses; overlapping pairs are kept.

## A3.2 MIMIC morphology block (L4 vs L3)

| Target | Δ MAE improvement | Δ trend r |
|---|---|---|
| CO | −0.021 [−0.079, 0.035] | −0.082 [−0.149, −0.011] |
| log(PAPi) | 0.018 [−0.003, 0.040] | 0.003 [−0.055, 0.069] |

## Revised overall conclusion (supersedes the A2 "slow drift" statement)

- Across three cohorts, ECG-derived models showed **no consistent incremental value** over HR or elapsed time for CO, CPO or PAPi.
- The two apparent positive VitalDB results disappear against a stronger comparator or a different baseline:
  - the prespecified E vs linear-HR result, under retrospective centering;
  - the A2.1 real-time result.
- The estimated value of the ECG depended on four design choices: validation split, LOO estimator, comparator and baseline definition.
- **SCG-RHC CI<1.8:** an exploratory signal in 37 patients (LPO 0.885) whose performance did not carry over to the overlapping lead II cohort. E2 scored 0.825 in the 37 patients vs 0.571 in the 61, which points to case mix.

## A3.3 SCG-RHC lead II CI<1.8: why baseline B scores LPO AUROC 0.204 (s10)

- **λ selection:** the inner loop chose the strongest penalty on the grid (λ = 1000) in 3,658 of 3,660 pair fits. B is therefore close to an intercept-only model.
- **Per-event ranking:** 6 of the 13 events have 0–2% of pairs ranked correctly (TRM170, TRM223, TRM273, TRM198, TRM278, TRM235).
- **Fixed-λ LPO (no inner selection):** AUROC rises from 0.204 (λ = 1000) to 0.361 (λ ≤ 0.03). The inner selection pushes B to its lowest value. Even unpenalised, B ranks below chance.
- **Permutation null** (100 outcome shuffles, full nested LPO rerun each time):
  - mean 0.487; 2.5–97.5% range 0.161–0.727.
  - Share of permutations at or below the observed value: 0.069 (one-sided).
- **Interpretation:** B = 0.204 is compatible with no signal. Under the nested LPO procedure with 13 events, chance alone spans 0.16–0.73.
  - The "significant" E2 vs B difference (0.367) therefore reflects B's chance-low score, not E2 information. This agrees with E2's worse Brier score.
  - It also means that single LPO AUROCs in this cohort size carry a chance spread of about ±0.28. E's 0.885 in the 37-patient cohort sits above this lead II null range (not formally tested in that cohort).
- Outputs: outputs/phase1/a3_lpo_B_per_event.csv, outputs/phase1/a3_lpo_perm.csv.
