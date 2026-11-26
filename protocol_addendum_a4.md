# Addendum protocol A4: pretrained ECG foundation-model (black-box) arm (v1.0, FROZEN)

R.P., 2026-11-26. This addendum is frozen at the git commit that adds it. That commit comes before any script below has computed an embedding, fit a model or touched an outcome label. The model weights were downloaded and their hash recorded; no forward pass was run.

**Why.** The published analyses (protocols v1.0, A2, A3) tested hand-crafted, interpretable ECG features. A small 1-D CNN was tried only in MIMIC-III development. They do not test whether a black-box representation learned from millions of ECGs carries information on CO, CPO or PAPi beyond heart rate (HR) and elapsed time. This arm tests that question as directly as these three cohorts allow.

**Status.** Everything here is **post hoc** relative to the original protocols.
- The MIMIC-III test set is already unlocked (D34; A2 reanalysis). A4 test results are a *disclosed reanalysis of an unlocked test set*. All A4 development (representation choice, head, fine-tuning schedule) uses development patients only, and the test set is scored once per prespecified model.
- The original, A2 and A3 results stand as reported.

## A4.0 Encoder

- **Model.** ECGFounder single-lead (Li et al., NEJM AI 2025; arXiv 2410.04133).
  - Net1D: 7 stages, filters [64, 160, 160, 400, 400, 1024, 1024], blocks [2, 2, 2, 3, 3, 4, 4].
  - Pretrained on more than 10 million ECGs (Harvard-Emory ECG Database, 150 labels) with lead augmentation for single-lead use.
- **Weights and code.**
  - Weights: `1_lead_ECGFounder.pth` from huggingface.co/PKUDigitalHealth/ECGFounder (MIT licence), sha256 `f863a38897fb49a27fec7e44008ea3c7bdbd29c77fa4a02ecbb8c56df4f37603`.
  - Code: github.com/PKUDigitalHealth/ECGFounder at commit 04edac7. Both are stored outside the repo in `D:\ecg-fm-models`.
- **Input.** 10 s at 500 Hz (5,000 samples), one lead, prepared as follows:
  - Resample if needed (MIMIC-III 125 Hz: polyphase ×4).
  - Apply the authors' `filter_bandpass` exactly: 50 Hz notch, 0.67–40 Hz Butterworth, 0.4 s median baseline removal.
  - z-score each crop.
- **Representation `FM`.**
  - The 1,024-d global-average-pooled output of the last stage (the model's `deep_features`), averaged over all non-overlapping 10-s crops of the analysis window.
  - Windows: 12 crops for the 120-s MIMIC-III and VitalDB windows; the 3 stored lead II windows for SCG-RHC.
  - Lead: lead II (MIMIC-III follows the existing `m07.leads` rule: II, else I+III, else best available; VitalDB SNUADC/ECG_II; SCG-RHC lead II).
- **Dimension reduction.** Standardise and fit a PCA with 32 components on **MIMIC-III development embeddings only**. The same fitted transform is applied to every cohort, so no test patient and no VitalDB or SCG-RHC data enter it.
  - `FM32` = first 32 PCs (MIMIC-III, VitalDB).
  - `FM8` = first 8 PCs (SCG-RHC, n = 37–61).

## A4.1 Label-free sanity gate (run before any outcome model)

The encoder must "see" our ECGs. Ridge regression of `hr_ecg` on `FM32` is fit as follows:
- MIMIC-III development: patient-grouped 5-fold, seed 20261124.
- VitalDB: leave-one-case-out.

**Gate:** held-out R² ≥ 0.50 in both. HR is a predictor, not an outcome, so this step reads no CO, CPO or PAPi label.

If the gate fails, only the input pipeline may change: polarity, resampling method, crop alignment, or use of the authors' filter. Each change is logged in DECISIONS.md, and the gate is rerun. Outcome scripts refuse to run until `outputs/fm/sanity_gate.json` reports PASS.

## A4.2 Models

All gradient-boosted models use the m06 hyperparameters (the same learner as the A2 ladder and A2.1).

**MIMIC-III** (trained on all development events, scored once on the test set):
- `L2` HR ECG (reference, as in A2.2)
- `L2+FM` = hr_ecg + FM32
- `L4+FM` = full ECG features + FM32
- `FT` (secondary): partial fine-tuning, described below.

**VitalDB** (leave-one-case-out; past-only centering as in A2.1, with predictors and labels expressed as change from the mean of the first 3 valid anchors; FM PCs are centered like every other predictor):
- `T`, `T+HR` (references)
- `T+HR+FM`
- `T+FM`

**SCG-RHC:**
- `B` (reference)
- `B+FM` = B + FM8
- Same nested L2-logistic/ridge pipeline (`phase1_lib`), with FM8 columns treated as continuous.

**FT: partial fine-tuning (MIMIC-III, secondary).**
- Stages 0–4 are frozen. Their output for every crop is cached once.
- Stages 5–6 (the 1,024-filter stages) and a new head are trained on development patients. The head sees the pooled features concatenated with standardised hr_ecg.
- Loss and optimiser: Huber loss, AdamW at lr 1e-4 (stages) and 1e-3 (head), weight decay 0.01, batch 32.
- Each epoch uses one random crop per event; evaluation uses the mean prediction over all 12 crops.
- Early stopping on a fixed 10% of development patients (patience 4, at most 30 epochs). The model is then refit on all development patients for the selected number of epochs and scored once on test.
- Targets (CO, log PAPi) are standardised on development.

## A4.3 Primary contrasts (three; Holm across them)

| | Cohort | Contrast | Metric |
|---|---|---|---|
| P1 | MIMIC-III test | L2+FM vs L2 | CO MAE improvement |
| P2 | VitalDB past-only (3-anchor) | T+HR+FM vs T | CO change MAE improvement |
| P3 | SCG-RHC primary (n = 37) | B+FM vs B | CI < 2.2 leave-pair-out AUROC |

- Uncertainty: 95% patient-cluster bootstrap with 2,000 resamples. For leave-pair-out, use the A2.3 fixed-score-matrix bootstrap.
- Two-sided bootstrap p: twice the smaller share of draws on either side of 0. Holm-adjusted across P1–P3.

**Equivalence.** Use the A2 SESOIs: CO MAE 0.10 L/min, log(PAPi) MAE 0.05, change/trend r 0.10, direction 5 pp. The A2 classes apply: benefit shown, benefit ruled out, or inconclusive.

**What counts as a positive FM result:**
- **P1 or P3:** benefit shown (lower bound > 0) and Holm p < 0.05.
- **P2:** the same, and additionally
  - the gain must also be shown with the 6-anchor baseline (lower bound > 0), and
  - 15-min direction accuracy versus T must not be worse (upper bound of its interval ≥ 0).
  These are the two checks that removed the A3 hand-crafted signal.

## A4.4 Secondary (all reported)

- **MIMIC-III:**
  - log(PAPi) for every model.
  - L4+FM vs L4; L2+FM vs L1.
  - FT vs L2 for CO and log(PAPi).
  - Trend r.
- **VitalDB:**
  - T+HR+FM vs T+HR.
  - T+FM vs T.
  - Change r, equal-weight MAE, 15-min direction accuracy, 15-min change MAE.
  - 6-anchor baseline.
  - Full-case centering (prespecified-style; uses future information, labelled as such).
  - log(PAPi) and CPO.
  - The A2.1 positive reference arm, T+HR+ABP, shown alongside.
- **SCG-RHC:**
  - log(PAPi) MAE (nested ridge).
  - CI < 1.8 (exploratory).
  - Lead II cohort (n = 61).
  - Permutation null for B+FM CI < 2.2 leave-pair-out AUROC: 100 outcome permutations, full nested procedure.
- **Leakage illustration:** the A2 naive random-split R² for FM32, for comparison with A2.5.

## A4.5 If any primary is positive: interpretation (descriptive)

The model is not changed. For the positive cohort and target, the following are reported:
- **Occlusion by cardiac-cycle segment.** Beat-aligned masking of the P wave, QRS, ST-T and diastole, each replaced by the crop median; report the change in prediction.
- **Correlation of FM32 PCs with the hand-crafted features and with t_s.** This tests whether FM is acting as a clock or as an HR or interval proxy.
- **Integrated gradients** on representative windows.

This follows the user's stated plan: find the signal first, then explain it.

## A4.6 Not done

- The 12-lead ECGFounder cannot be used, because no cohort has 12 leads at the analysis times (SCG-RHC stores I, II, V1).
- ECG-FM (wav2vec 2.0, fairseq-signals) is not run.
- End-to-end fine-tuning of all stages is not done (CPU only; 4 GB GPU without a CUDA build of torch).
- Larger-cohort training (MIMIC-IV-ECG linked to MIMIC-IV hemodynamics) is a separate future study.

## A4.7 Scripts and order

1. `f00_vitaldb_windows.py`: re-download SNUADC/ECG_II and cache the 120-s windows at existing anchors (62 analysis cases). Reads no labels.
2. `f01_fm_embed.py`: embeddings for all cohorts, MIMIC-dev PCA, and the stage-4 cache for FT. Then the A4.1 sanity gate.
3. `f02_fm_mimic.py`, `f03_fm_vitaldb.py`, `f04_fm_scg.py`: outcome analyses. Each refuses to run unless the gate passed.
4. `f05_fm_finetune.py`: FT, secondary.
5. `f06_fm_summary.py`: Holm adjustment, equivalence table, `fm_results.md`.

## Amendment A4.0a: CPO and PAPi become the primary targets (2026-11-26)

Made at the user's request, before any outcome script (f02–f05) had run or any outcome label had been read by A4 code. Only the label-free embedding step (f01) was running. This amendment replaces A4.3. CO becomes secondary everywhere.

**Six primaries, Holm-adjusted across all six:**

| | Cohort | Contrast | Metric |
|---|---|---|---|
| P1 | MIMIC-III test | L2+FM vs L2 | CPO MAE improvement (W) |
| P2 | MIMIC-III test | L2+FM vs L2 | log(PAPi) MAE improvement |
| P3 | VitalDB past-only (3-anchor) | T+HR+FM vs T | CPO change-MAE improvement (W) |
| P4 | VitalDB past-only (3-anchor) | T+HR+FM vs T | log(PAPi) change-MAE improvement |
| P5 | SCG-RHC primary (n = 37) | B+FM vs B | CPO < 0.8 W leave-pair-out AUROC |
| P6 | SCG-RHC primary (n = 37) | B+FM vs B | log(PAPi) MAE improvement (nested ridge, LOPO) |

**CPO definitions:**
- MIMIC-III: CO (monitor numerics) × monitor mean arterial pressure / 451, restricted to CO events with ABP mean between 30 and 200 mmHg.
- VitalDB: as in protocol_vitaldb.md S3.
- SCG-RHC: CPO_W, as in protocol.md.

**CPO SESOI: 0.02 W.** This is the CO SESOI (0.10 L/min) at a mean arterial pressure of about 90 mmHg (0.10 × 90 / 451 = 0.020).

**Positivity rule:** unchanged from A4.3. P3 and P4 must also show the gain with the 6-anchor baseline, and their 15-min direction accuracy versus T must not be worse.

**Direction of change for log targets:** a change counts when |Δ| ≥ 0.10 log units (about 10% relative change), replacing "10% of the log-scale baseline".

**Other changes:**
- The SCG-RHC permutation null (100 permutations) moves to P5.
- FT (fine-tuning) is trained for CPO, log(PAPi) and CO, in that order.
