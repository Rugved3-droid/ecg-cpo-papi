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
