# Addendum protocol A2: methods repairs and real-time analyses (v1.0, FROZEN)

By R.P. Dated 2026-11-25. This addendum is frozen at the git commit that adds it, before any analysis it describes has been run. It follows an external methods critique (an LLM reviewer, summarised in D35).

**Status of the evidence.** Every analysis here is **post hoc** relative to the original protocols (`protocol.md` v1.0 at 8053e36; `protocol_vitaldb.md` v1.0 at b4920ab; MIMIC-III test rule D34). These analyses are prespecified only relative to this addendum.
- The original pre-specified results stay as reported and are not replaced.
- Where an A2 analysis re-uses the MIMIC-III test set, it is a disclosed reanalysis of an already-unlocked test set, not a fresh confirmation.

**Wording.** All protocols are described as *prespecified and frozen at git commit hashes*, not "pre-registered".

## A2.0 Smallest effects of interest (SESOI) and equivalence

| Quantity | SESOI |
|---|---|
| CO MAE improvement | 0.10 L/min |
| log(PAPi) MAE improvement | 0.05 |
| Trend r improvement | 0.10 (as in `protocol_vitaldb.md`) |
| 15-min direction accuracy improvement | 5 percentage points |

These were set after the MIMIC-III test intervals were known, so they are deliberately small (conservative for claiming equivalence).
- A **benefit is ruled out** at the SESOI if the upper bound of the two-sided 95% patient-cluster bootstrap interval of the improvement is below the SESOI.
- A **benefit is shown** if the lower bound is above 0.
- Otherwise the result is **inconclusive**.
- All contrasts are computed from unrounded predictions. Tables are rounded only at display.

## A2.1 VitalDB real-time (causal) analysis (`v06`)

- **Cohort and anchors:** as in `protocol_vitaldb.md` (same 62 analysis cases, labels, QC and ≥ 12 valid anchors per target).
- **Causal centering:** each case's baseline is the mean of its first 3 valid anchors for that target. Every predictor and label at a later anchor is expressed as the change from that baseline. Baseline anchors are not scored.
  - This uses no information from after the prediction time, apart from the label being scored.
  - It corresponds to a monitor calibrated once at the start.
- **Time:** elapsed time `t_s`, known in real time.
- **Models:** all HistGradientBoosting with the m06 hyperparameters, so every model uses the same learner. Leave-one-patient-out.
  - T: time only.
  - HR: hr_ecg only.
  - T+HR.
  - T+HR+ECG: the full ECG feature set.
  - T+HR+ABP and T+HR+ECG+ABP: comparison arm, anchors with abp_ok.
- **Targets:** CO (primary for A2.1), log(PAPi), CPO.
- **Metrics:**
  - Pooled change r (Pearson r of predicted vs observed change from baseline).
  - MAE of change.
  - Equal-patient-weight MAE (mean of per-patient MAE).
  - Median per-patient r.
- **Key contrast:** T+HR+ECG vs T+HR (Δr, ΔMAE, Δ equal-weight MAE), patient-cluster bootstrap with 2,000 resamples.
- **15-min direction accuracy (CO):**
  - Pairs of anchors 3 steps (15 min) apart where |observed ΔCO| ≥ 10% of the case's baseline CO.
  - Accuracy = sign(predicted Δ) == sign(observed Δ).
  - Reported for T, T+HR and T+HR+ECG with patient-cluster CIs, together with the share of increases. "Always predict the majority direction" is shown as a comparator.
- **Also reported:**
  - Retrospective (full-case-centered) analysis refit with **HR on the same learner** (B_gbm) and T+HR vs T+HR+ECG.
  - Number of liver transplants among the 54 CO cases.
  - Per-patient r distributions.
  - Influence: the contrast with the 5 longest cases removed.

## A2.2 MIMIC-III label audit and fair comparisons (`m09`)

- **Label audit (CO):**
  - Numerics channel name (`CO`) and sampling cadence.
  - Inter-event intervals.
  - Runs where the value returns to a previous value.
  - Events per patient.
  - Wording: "monitor-reported CO". The measurement modality is not established.
- **Same-learner ladder:** trained on all dev, evaluated on test, all GBM:
  - M0: mean only.
  - L1: HR (monitor numerics).
  - L2: HR from the ECG window.
  - L3: L2 + RR/rhythm features (rr_cv, rr_rmssd_ms, rr_iqr_ms).
  - L4: L3 + morphology (= full ECG set).
- **Key contrasts (CO and log(PAPi)):** L4 vs L2 (does morphology/rhythm add beyond same-window HR?) and L4 vs L1. Reported with ΔMAE, Δ equal-patient-weight MAE and Δtrend r.
- **Arterial subset:** ABP vs ABP+ECG on identical windows.
- **Sensitivity:**
  - Restricted to native lead II windows.
  - Each patient's events capped at their first 10.
  - PAPi stratified by CVP < 5 vs ≥ 5 mmHg (descriptive).
- **Reruns:** the v04 leaky-vs-grouped illustration is rerun with seed 20261124 (as m06), so its grouped row matches m06.

## A2.3 SCG-RHC discrimination repair (`s09`)

- **Method:** leave-pair-out AUROC for B, E and E2 on CI < 2.2, CI < 1.8 and CPO < 0.8, in the primary cohort and the lead II cohort.
  - For every (event, non-event) pair, the full nested pipeline (inner LOPO λ selection, preprocessing within training) is fit on the other patients, and both members of the pair are scored.
  - AUROC = the share of pairs ranked correctly (ties count ½).
- **Uncertainty:** patient-level bootstrap of pairs.
- **Also reported:**
  - LOPO Brier score and log loss.
  - ΔBrier E vs B with a paired bootstrap.
- **CI < 1.8** stays exploratory.

## A2.4 Equivalence summary

A table of every key contrast (A2.1–A2.3 and the original primaries) against its SESOI, classed as benefit shown, benefit ruled out, or inconclusive.

## A2.5 Simulation (`v07`), illustrative

1. **No-signal ridge/logistic LOPO:** vary the event rate and n, and show AUROC rank inversion versus leave-pair-out.
2. **Patient offsets plus a shared time trajectory, with no conditional ECG effect:** an "ECG" feature driven by time and patient identity. Random split vs patient holdout vs time-adjusted.

The simulation settings are reported in full.

## A2.6 Not done

- ECG-FM embeddings are deferred: weights, licence and lead compatibility must be verified first.
- The SCG-RHC serial-challenge analysis is not feasible, since no record documents the vasodilator start time (D3x, Phase 0 finding F1).
