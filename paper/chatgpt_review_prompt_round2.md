You reviewed this study earlier (ECG → cardiac output/CI, CPO and PAPi across SCG-RHC, MIMIC-III and VitalDB). This is round 2. I acted on your critique: below is what I changed, what I didn't change and why, and every new number. Please re-review as a blunt senior editor. Tell me what still fails, whether the revised claim is now supported, and the realistic journal tier. Don't be encouraging for its own sake.

# 1. Process changes

- **Addendum protocol before any new analysis.** I wrote and froze an addendum protocol ("A2") at a git commit before running any new analysis. Everything in sections 3–7 is **post hoc** relative to the original protocols, but prespecified relative to A2. The original prespecified results are kept and reported unchanged.
- **Wording:** "prespecified and frozen at git commit hashes", no longer "pre-registered".
- **Smallest effects of interest (SESOI),** fixed in A2:
  - CO MAE improvement 0.10 L/min.
  - log(PAPi) MAE improvement 0.05.
  - Trend/change r improvement 0.10.
  - 15-min direction accuracy improvement 5 percentage points.
  - Disclosure: these were set after the MIMIC test intervals were known, so they were chosen small (conservative for claiming equivalence).
- **Classification rule:**
  - "Benefit shown" if the lower 95% CI bound of the improvement is > 0.
  - "Ruled out" if the upper bound is < SESOI.
  - Otherwise "inconclusive".
  - No SESOI was set for AUROC or Brier.
- **Your errata, all corrected:**
  - "About 3% on the PAPi scale" is deleted.
  - Contrasts are computed from unrounded predictions.
  - The MIMIC R² 0.025 vs 0.019 mismatch was a fold-seed difference. It is rerun, and the grouped rows now match exactly (CO 0.019, log(PAPi) −0.029).
  - The percentage error is defined as 1.96 × SD(pred − ref) / mean(ref) × 100.
  - The naive p-value is named (Spearman, events treated as independent).
  - The SCG-RHC published-model comparison is labelled context only.
  - The SCG-RHC ECG is described as three selected leads from a 12-lead recording.
  - MIMIC CO is called "monitor-reported CO".

# 2. Points I did not change, with reasons (please challenge them if you disagree)

- **VitalDB absolute-level R² 0.26:** it used undemeaned features and labels under leave-one-patient-out. No centering and no oracle offset were involved.
- **MIMIC test trend-r intervals:** these already resample patients (patient-cluster bootstrap).
- **SCG-RHC serial vasodilator analysis:** not feasible.
  - Post-challenge CO rows exist (115 measurement rows across 73 patients), but no record documents the vasodilator start time.
  - Only 20 records have any phase timing.
  - So ECG windows cannot be reliably aligned to post-challenge CO.
- **JCMC** is excluded. You were right that it goes fully OA in 2026.
- **ECG foundation model (ECG-FM):** deferred, not run. Weights, licence and compatibility with 2-lead 125 Hz monitor data were not verified.

# 3. MIMIC-III (A2.2): label audit and same-learner ladder (post hoc reanalysis of the already-unlocked test set)

**Label audit** of the CO numerics channel:

| | Dev | Test |
|---|---|---|
| Median gap between CO events | 124 min | 131 min |
| 10th–90th percentile gap | 39–286 min | 46–283 min |
| Events within 2 min of the previous | 0.5% | 0.4% |
| A→B→A value returns | 0.4% | 0.6% |
| Events per patient (median / 90th pct / max) | 8 / 19 / 63 | 8 / 20 / 65 |
| Share of events from the top 10% of patients | 28% | 33% |

The cadence is consistent with intermittent measurements, not a continuous-CO export. The modality is still not established, hence "monitor-reported CO".

**Same-learner ladder** (all gradient boosting, m06 hyperparameters, trained on all dev, evaluated on test):

| Model | CO MAE | CO equal-patient MAE | CO trend r | log(PAPi) MAE | log(PAPi) trend r |
|---|---|---|---|---|---|
| M0 mean only | 1.231 | 1.320 | 0 | 0.534 | 0 |
| L1 monitor HR | 1.197 | 1.297 | 0.265 | 0.529 | 0.115 |
| L2 HR from the same ECG window | 1.205 | 1.300 | 0.257 | 0.527 | 0.153 |
| L3 L2 + rhythm (RR CV, RMSSD, IQR) | 1.205 | 1.299 | 0.267 | 0.533 | 0.138 |
| L4 full ECG (adds morphology) | 1.225 | 1.328 | 0.185 | 0.516 | 0.141 |

**Key contrasts:** L4 vs L2, patient-cluster bootstrap with 2,000 resamples. Improvement > 0 means the ECG is better.

| Target | Metric | Δ (95% CI) |
|---|---|---|
| CO | ΔMAE | −0.020 (−0.085 to 0.037) |
| CO | Δ equal-weight MAE | −0.028 (−0.079 to 0.026) |
| CO | Δtrend r | −0.072 (−0.140 to −0.003) |
| log(PAPi) | ΔMAE | 0.012 (−0.007 to 0.032) |
| log(PAPi) | Δtrend r | −0.012 (−0.076 to 0.050) |

**Sensitivity analyses** (L4 vs L2):

| Analysis | CO ΔMAE | log(PAPi) ΔMAE |
|---|---|---|
| Native lead II windows only | −0.033 (−0.095 to 0.032) | 0.003 (−0.022 to 0.028) |
| First 10 events per patient | −0.055 (−0.127 to 0.012) | 0.002 (−0.023 to 0.027) |

- **PAPi by CVP (descriptive):** CVP < 5 has n = 150 events / 44 patients and log-MAE 1.43–1.49, versus 0.43–0.44 for CVP ≥ 5. So the denominator problem is concentrated in low CVP.
- **ABP vs ABP+ECG on identical windows:**
  - CO ΔMAE 0.003 (−0.057 to 0.058).
  - log(PAPi) ΔMAE 0.024 (−0.002 to 0.049).

# 4. VitalDB (A2.1): real-time causal analysis

**Cohort:** all 54 CO cases are liver transplants.

**Design:**
- Each case's baseline is the mean of its first 3 valid anchors (15 min). Predictors and labels at later anchors are changes from that baseline. Baseline anchors are not scored, and nothing from the future is used.
- Elapsed time is included raw.
- Every model uses the same GBM learner, with leave-one-patient-out.

**CO:**

| Model | Change r (95% CI) | MAE | Equal-patient MAE | Median per-patient r | 15-min direction accuracy (95% CI) |
|---|---|---|---|---|---|
| T (time) | 0.212 (0.095–0.354) | 1.565 | 1.528 | 0.531 | 0.603 (0.574–0.631) |
| HR | 0.151 | 1.639 | 1.645 | 0.151 | 0.490 |
| T+HR | 0.179 (0.033–0.336) | 1.634 | 1.651 | 0.358 | 0.551 (0.512–0.589) |
| T+HR+ECG | 0.409 (0.311–0.499) | 1.484 | 1.448 | 0.405 | 0.539 (0.506–0.572) |
| Always predict the majority direction | — | — | — | — | 0.536 (53.6% of 1,121 qualifying pairs are increases) |

Direction pairs are anchors 15 min apart with |ΔCO| ≥ 10% of baseline CO.

**T+HR+ECG vs T+HR (CO):**

| Metric | Δ (95% CI) |
|---|---|
| Change r | 0.230 (0.083 to 0.364) |
| MAE improvement | 0.150 (0.023 to 0.288) L/min |
| Equal-weight MAE improvement | 0.203 (0.056 to 0.385) |
| Direction accuracy | −0.012 (−0.058 to 0.034) |

- **Influence check (5 longest cases removed):** Δr 0.174 (0.053 to 0.291); ΔMAE 0.129 (0.026 to 0.240).
- **Adding HR to time makes CO prediction worse:** T+HR vs T equal-weight MAE −0.123 (−0.251 to −0.004); direction −0.052 (−0.097 to −0.009).
- **CPO:** T+HR+ECG vs T+HR Δ change r 0.258 (0.110 to 0.409). MAE improvement 0.025 W (−0.003 to 0.056); equal-weight 0.037 (0.004 to 0.079).
- **log(PAPi):** T+HR+ECG vs T+HR Δr −0.011 (−0.184 to 0.147); MAE improvement −0.035 (−0.082 to 0.008).
- **Arterial subset (53 cases):**
  - T+HR+ABP: change r 0.426; direction 0.641.
  - T+HR+ECG+ABP vs T+HR+ABP: Δr 0.088 (−0.001 to 0.175); MAE improvement 0.131 (0.026 to 0.246); direction −0.031 (−0.061 to −0.002).
- **Retrospective full-case centering, same learner:** T+HR 0.564, T+HR+ECG 0.574, Δ 0.010 (−0.025 to 0.044). Versus GBM-HR, E's Δr is 0.252 (0.163 to 0.345); the original prespecified result versus linear HR was 0.519.

**My interpretation:** under real-time start-of-case calibration, the ECG adds modest information about *slow drift* of CO/CPO beyond time and HR. It adds nothing for short-term direction, and absolute errors stay about 1.5 L/min. Under retrospective full-case centering, time absorbs everything.

**Question for you:** is the causal-vs-retrospective discrepancy plausibly explained by the baseline period (the first 15 min after valid CO, around early dissection) differing per patient in a way that ECG changes from baseline capture but raw time cannot? Or is there a flaw?

# 5. SCG-RHC (A2.3): leave-pair-out repair

**Method:** for every (event, non-event) pair, the full nested pipeline (inner LOPO λ selection, preprocessing inside training) is fit without both patients. AUROC is the share of pairs ranked correctly, with a within-class patient bootstrap.

| Cohort | Target | B | E | E2 | E (or E2) vs B Δ (95% CI) |
|---|---|---|---|---|---|
| Primary n = 37 | CI < 2.2 (23 events) | 0.503 | 0.640 | 0.478 | 0.137 (−0.087 to 0.373) |
| Primary | CI < 1.8 (11 events) | 0.378 | 0.885 (0.759–0.979) | 0.825 | 0.507 (0.252 to 0.724) |
| Primary | CPO < 0.8 (26 events) | 0.646 | 0.738 | 0.635 | 0.092 (−0.150 to 0.315) |
| Lead II n = 61 | CI < 2.2 (30 events) | 0.461 | — | 0.384 | −0.077 (−0.253 to 0.099) |
| Lead II | CI < 1.8 (13 events) | 0.204 (0.072–0.362) | — | 0.571 (0.394–0.739) | 0.367 (0.159 to 0.559) |
| Lead II | CPO < 0.8 (32 events) | 0.511 | — | 0.425 | −0.086 (−0.200 to 0.030) |

**Brier improvement (E vs B, LOPO predictions):**
- CI < 2.2: 0.011 (−0.029 to 0.041).
- CI < 1.8 primary: 0.109 (0.037 to 0.182).
- CI < 1.8 lead II (E2): −0.007 (−0.014 to −0.001), i.e. E2 is worse.

**My reading:**
- LPO removes the B = 0.000 artifact.
- CI < 2.2 is still not shown.
- CI < 1.8 is strong in the 37-patient primary cohort but **does not replicate** in lead II: E2 is near chance with a worse Brier. The lead II "significant" Δ comes from B scoring 0.204, below chance.
- Our simulation shows that LPO under no signal averages 0.53, so B = 0.204 is not the intercept artifact. I report it as unexplained.

**Question for you:** what else could make a penalised baseline (HR, age, sex, pacing) score significantly below 0.5 under LPO?

# 6. Simulations (A2.5, illustrative)

**Sim 1: no signal, the Phase 1 nested L2-logistic pipeline on 5 pure-noise predictors** (40 reps per setting):

| Setting | LOPO AUROC mean | Share of runs < 0.3 | LPO AUROC mean |
|---|---|---|---|
| n = 20, 60% events | 0.146 | 78% | — |
| n = 37, 60% events | 0.170 | 73% | 0.531 (10 reps) |
| n = 60, 60% events | 0.117 | 80% | — |
| n = 37, 30% events | 0.124 | 78% | — |

An intercept-only model gives LOPO AUROC exactly 0.000 at every n and event rate, and exactly 0.5 under LPO.

**Sim 2: zero conditional ECG effect**
- **Setup:** 60 patients × 80 anchors. CO = patient offset + patient-specific gain × a reperfusion-like sigmoid in time + noise. Five "ECG" features = independent patient offsets + slow time drift + noise. Patient-grouped 5-fold CV; 20 reps.
- **Results (mean, with min–max over reps):**

| Design | Result |
|---|---|
| Random-anchor-split R² | 0.504 (0.420–0.560) |
| Patient-held-out R² | −0.371 (−0.820 to −0.149) |
| Within-patient trend r, ECG only | 0.676 |
| Time only | 0.790 |
| ECG + time | 0.780 |

**Leaky vs patient-held-out on real data** (rerun, matched seeds):

| Dataset, target | Leaky R² | Patient-held-out R² |
|---|---|---|
| MIMIC dev, CO | 0.288 | 0.019 |
| MIMIC dev, log(PAPi) | 0.348 | −0.029 |
| VitalDB, CO | 0.756 | 0.258 |
| VitalDB, log(PAPi) | 0.587 | −0.175 |

# 7. Equivalence summary (A2.4)

| Classification | Contrasts |
|---|---|
| **Benefit ruled out** | All 8 MIMIC test contrasts (prespecified D34 and the same-learner morphology ladder; CO and log(PAPi); MAE and trend r) |
| | VitalDB retrospective E+T vs T |
| | VitalDB log(PAPi): prespecified retrospective and real-time MAE |
| | VitalDB real-time CO direction accuracy |
| **Benefit shown** | VitalDB prespecified E vs B for CO (absorbed by time retrospectively) |
| | VitalDB real-time T+HR+ECG vs T+HR for CO (change r and MAE) and CPO (change r) |
| | SCG-RHC CI < 1.8, primary only (not replicated) |
| **Inconclusive** | SCG-RHC log(PAPi) MAE: −0.024 (−0.143 to 0.090) |
| | VitalDB real-time log(PAPi) change r |
| | SCG-RHC CI < 2.2 and CPO < 0.8 AUROC (no SESOI) |

# 8. Revised claim

ECG-derived models did not show consistent incremental value over heart rate for hemodynamic estimation across three cohorts.

- **Absolute levels:** a clinically meaningful benefit for CO and PAPi is excluded in a locked ICU test, including in a same-learner comparison against same-window heart rate.
- **Short-term trending:** a gain of 5 points or more in 15-min direction accuracy is excluded intra-operatively.
- **Slow drift:** under real-time start-of-case calibration, the ECG added modest information beyond time and heart rate about slow CO/CPO drift. This was post hoc, in liver transplantation only, with large absolute errors.
- **PAPi:** no evidence of ECG information in any design.
- **Design dependence:** apparent ECG value depended strongly on comparator and validation design, which the simulations reproduce.

**Working title:** *Can ECG Waveforms Improve Hemodynamic Estimation Beyond Heart Rate? A Three-Cohort Study of Cardiac Output, Cardiac Power and Pulmonary Artery Pulsatility.*

**Primary target:** EHJ – Acute Cardiovascular Care (IF 7.8, subscription route, free). Fallbacks: Anesthesia & Analgesia, then Physiological Measurement.

# 9. What I want from you now

1. Which of your round-1 objections are now **resolved**, **partly resolved** or **still open**? Be specific.
2. Is the **real-time VitalDB drift finding** sound? Answer my question in section 4, and say whether it should be in the abstract or kept as a secondary/exploratory finding.
3. **SCG-RHC CI < 1.8 and the lead II B = 0.204:** how should these be presented? Answer my question in section 5.
4. **SESOI disclosure:** is it acceptable that the SESOIs were set after the MIMIC test CIs were known? How should it be written so a reviewer doesn't treat it as goalpost-moving?
5. **New flaws:** anything new in the A2 analyses (label baseline noise, the direction-accuracy definition, multiplicity across the many post hoc contrasts, the simulation's realism)?
6. **Realistic venue now:** is EHJ-ACVC realistic, or is Anesthesia & Analgesia the better first choice given that the most novel finding is intra-operative? Any free-to-publish venue I'm missing?
7. **Abstract structure:** propose the abstract structure (what goes in Results, in what order) and the 3 key figures.
8. **Before submission:** is anything else (still within the constraints: open data only, CPU, no MIMIC-IV) worth doing, or is it time to write?
