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
