# Addendum protocol A5: prespecified ECG-phenotype scores from the foundation model's diagnosis outputs (v1.0, FROZEN)

R.P., 2026-11-26. This addendum is frozen at the git commit that adds it. That commit comes after the A4 results were read (D38) and before any A5 score has been computed or related to an outcome.

**Why.** In A4, 32 generic embedding PCs added noise, particularly in the SCG-RHC cohort (n = 37). A5 asks a narrower question, chosen from physiology rather than from data: do the encoder's own diagnosis outputs for left-ventricular disease and right-ventricular strain carry CPO or PAPi information beyond HR or elapsed time? Using two numbers instead of 32 removes most of the overfitting penalty.

**Status.** Post hoc relative to every earlier protocol, and post hoc relative to A4 (whose results are known). It is disclosed as such. The MIMIC-III test set is already unlocked.

## A5.1 Scores (label sets fixed here, before computation)

The encoder, crops and window averaging are the same as A4.0. The window-mean sigmoid outputs of the 150-label head are already saved by f01.

For each label:
- take the logit;
- z-score it using MIMIC-III development windows only.

Each score is the mean of the z-scored logits of its labels.

- **S_LV** (LV disease / low-output phenotype), 7 labels: LEFT ATRIAL ENLARGEMENT, LOW VOLTAGE QRS, ANTERIOR INFARCT, LEFT BUNDLE BRANCH BLOCK, LEFT VENTRICULAR HYPERTROPHY, PROLONGED QT, NONSPECIFIC INTRAVENTRICULAR CONDUCTION DELAY.
- **S_RV** (RV strain phenotype), 5 labels: RIGHT BUNDLE BRANCH BLOCK, RIGHT AXIS DEVIATION, RIGHT ATRIAL ENLARGEMENT, RIGHT VENTRICULAR HYPERTROPHY, PULMONARY DISEASE PATTERN.

Rhythm and rate labels are excluded on purpose, because HR is already the comparator. These are single-lead outputs of a model trained with lead augmentation. Axis and hypertrophy labels are therefore the model's single-lead estimate, not a 12-lead read.

## A5.2 Models, primaries, statistics

Everything is identical to A4, including amendment A4.0a, with `FM` replaced by the two scores `[S_LV, S_RV]` in every cohort:
- MIMIC-III: L2+LAB vs L2.
- VitalDB: T+HR+LAB vs T. The scores are centered past-only like every predictor.
- SCG-RHC: B+LAB vs B.

The same scripts are run: f02, f03, f04, f06 with `ECG_FMSET=LAB`. Outputs go to `outputs/fm_lab/`.

There are six primaries, P1–P6, with the same metrics, the same SESOIs, Holm adjustment across the six, and the same positivity rule (including the VitalDB 6-anchor and direction checks). No fine-tuning is done. The A4.1 encoder gate is reused because the encoder and inputs are unchanged.

## A5.3 Not done here (recorded for later)

- **Diagnosis-code transfer** (MIMIC-IV-ECG-Ext-ICD: cardiogenic shock, heart failure, pulmonary hypertension codes on about 800k ECGs). This needs PhysioNet credentialing, which is pending.
- **ECG→LVEF transfer.** The ECGFounder repository ships `csv/LVEF.csv`: 75,412 MIMIC-IV-ECG records from 19,486 patients, with echo LVEF. These labels are derived from credentialed MIMIC-IV data. Their use waits on credentialing and confirmation that this use is permitted under the PhysioNet DUA.
