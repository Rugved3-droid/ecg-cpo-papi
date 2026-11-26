# Abstract

**Background** Artificial-intelligence analysis of the electrocardiogram (ECG) is proposed for hemodynamic estimation. Whether ECG waveform features carry information about cardiac output (CO), cardiac power output (CPO) or the pulmonary artery pulsatility index (PAPi) beyond heart rate (HR) is unknown.

**Methods** We used three open datasets: SCG-RHC (right-heart catheterization, {scg_p_n} patients), the MIMIC-III Waveform Matched Subset (intensive care, {mim_co_total_pat} patients; locked test set {mim_co_pat}) and VitalDB (continuous thermodilution CO, {vdb_co_cases} liver transplantations). ECG-feature models were compared with HR-based and elapsed-time comparators using patient-held-out validation. Analysis plans were frozen at version-control commits before outcomes were analysed, and smallest effects of interest (SESOI) were set for equivalence classification.

**Results** In SCG-RHC, neither prespecified hypothesis was supported (low cardiac index area under the curve {scg_lopo_ci22_E}). In the MIMIC-III test set, ECG features did not reduce CO error (improvement {mim_co_dmae_full} L/min), and a benefit at the SESOI was excluded for CO and PAPi. In VitalDB, the prespecified gain in within-patient CO trend correlation over HR ({vdb_co_dr_full}) was explained by elapsed surgical time (ECG plus time vs time alone: {vdb_co_ETvT_full}). With a past-only baseline, ECG features did not reduce error relative to time alone and changed 15-min direction accuracy by {k3_THRECGvT_dir} percentage points. Random splits ignoring patient identity inflated explained variance from {nd_vdb_co_ok} to {nd_vdb_co_leak}.

**Conclusions** Across three cohorts, ECG-derived features showed no consistent incremental value over HR or elapsed time for CO, CPO or PAPi. Apparent signals arose from comparator, centering and validation choices.

# Keywords

Electrocardiography; Cardiac output; Pulmonary artery pulsatility index; Machine learning; Validation; Hemodynamic monitoring

# Introduction

Cardiac output (CO), cardiac power output (CPO) and the pulmonary artery pulsatility index (PAPi) are central to the assessment of cardiogenic shock and right ventricular failure. CPO is the strongest hemodynamic correlate of mortality in cardiogenic shock [@fincke]. PAPi identifies right ventricular dysfunction after inferior myocardial infarction [@korabathina], predicts right ventricular failure after left ventricular assist device implantation [@kang] and carries prognostic information in advanced heart failure [@kochav]. All three require invasive measurement, which limits repeated or early assessment.

Artificial-intelligence analysis of the electrocardiogram (AI-ECG) has detected left ventricular systolic dysfunction [@attia] and elevated pulmonary capillary wedge pressure [@schlesinger;@raghu]. Wearable seismocardiography combined with a single-lead ECG has estimated CO in heart failure [@wang]. These results raise a narrower question that has not been tested directly: do ECG waveform features carry information about CO, CPO or PAPi beyond heart rate (HR), the one hemodynamic quantity the ECG measures directly? Physiological links exist, through the effect of ventricular blood volume on surface potentials [@brody], conduction and repolarisation changes with loading, and the electrolyte and temperature shifts that accompany hemodynamic change. Whether these links are strong enough to estimate hemodynamics is unknown.

The question is also methodologically exposed. Hemodynamic datasets contain many correlated measurements per patient. Random splits of such data leak patient identity into the test set [@saeb;@roberts;@kaufman;@kapoor]. Leave-one-out estimates of the area under the receiver operating characteristic curve (AUROC) are biased downward when signal is weak [@parker;@airola]. In perioperative and intensive care recordings, a variable that drifts with time can track CO without carrying any physiological information about it. A positive AI-ECG result can therefore be produced by the validation design rather than by the ECG.

We tested whether ECG-derived features improve estimation of CO, CPO and PAPi beyond HR in three open datasets that differ in setting, ECG source and reference method. For each, the analysis was frozen before outcomes were analysed, the comparator was HR-based, and validation held out whole patients. We report the prespecified results, the post hoc analyses that explain them, and the specific design choices that produced apparent signals.

# Methods

## Design and reporting

This was a retrospective analysis of three publicly available, de-identified datasets. It is reported following the TRIPOD+AI statement where applicable [@tripodai]. For each dataset, a written protocol was committed to a git repository and frozen at a recorded commit hash before any outcome was analysed: SCG-RHC on 22 November 2026, VitalDB on 25 November 2026, and the MIMIC-III locked test evaluation on 25 November 2026 before any test label was read. After an external methods critique, a protocol addendum covering repaired estimators, alternative comparators, equivalence margins and simulations was frozen on 25 November 2026 before those analyses were run. All analyses after the original protocols are labelled post hoc. The protocols were not registered in a public registry; the repository, including the commits at which each protocol was frozen, is public (see Code availability).

## Data sources

**SCG-RHC** [@scgrhc;@goldberger] contains clinical right-heart catheterization data, including thermodilution CO and cardiac index (CI), pulmonary artery and right atrial pressures, and Mac-Lab ECG recordings, from 73 adults undergoing clinically indicated right-heart catheterization. We analysed each patient's first procedure and excluded one patient with a ventricular assist device and one with a systemic right ventricle. The primary cohort comprised {scg_p_n} patients with leads I, II and V1 passing quality control; a lead II cohort of {scg_l_n} patients, containing all {scg_p_n}, was used for sensitivity analyses.

**MIMIC-III Waveform Database Matched Subset** [@mimic3wdb;@mimic3] contains bedside monitor waveforms (125 Hz) and numerics from intensive care patients. CO events were defined as each new valid CO value in the monitor numerics (plausible range 1–15 L/min). PAPi events (up to 12 per record) were sampled at least 60 min apart from pulmonary artery and central venous pressure numerics. Patients were split once, at random, into development (70%) and locked test (30%) sets.

**VitalDB** [@vitaldb] contains intraoperative recordings from a tertiary hospital, including 500 Hz ECG (leads II and V5), arterial and pulmonary artery pressures, and continuous thermodilution CO from a Vigilance monitor. From {vdb_screen} cases with these signals, identified from metadata alone, {vdb_pilot} were used to test the pipeline and {vdb_analysis} formed the analysis cohort. Cases with at least 12 valid anchors per target were analysed: {vdb_co_cases} for CO, all of them liver transplantations, and {vdb_papi_cases} for PAPi.

## Targets

CI below 2.2 and below 1.8 L/min/m² (thermodilution) were binary targets in SCG-RHC. PAPi was defined as (pulmonary artery systolic − diastolic pressure)/right atrial or central venous pressure and analysed on the log scale. CPO was mean arterial pressure × CO/451 (W). In MIMIC-III and VitalDB, CO and log(PAPi) were the primary targets and CPO was secondary.

In VitalDB, anchors were placed every 300 s. Each anchor had a 120 s ECG window ending at the anchor. The CO label was the median Vigilance CO from 60 to 360 s after the anchor, to allow for the monitor's averaging delay; a no-lag label was a sensitivity analysis. PAPi used median pressures within ±60 s.

## ECG features

We extracted interpretable features rather than training end-to-end networks, because the comparison of interest was between nested feature sets. In SCG-RHC, features were PR, QRS and corrected QT intervals, frontal axis, amplitudes in V1 and II, QRS peak-to-peak amplitudes in I, II and V1, and rhythm and pacing from a blinded over-read. In MIMIC-III and VitalDB, the same pipeline extracted HR, RR-interval variability, beat-template correlation, QRS duration and amplitudes in two leads, P and T amplitudes, PR, QT and corrected QT (Online Resource 1). In MIMIC-III, a one-dimensional convolutional network on raw ECG was explored in development and not carried forward because it did not outperform the feature model.

## Models and comparators

In SCG-RHC, the baseline model (B) included ECG-derived HR, age, sex and ventricular pacing. The ECG model (E) added the ECG features, and a lead-II-only model (E2) added the lead II subset. Models were L2-penalised logistic or ridge regression, with the penalty chosen by nested leave-one-patient-out cross-validation [@varma].

In MIMIC-III and VitalDB, ECG models used gradient-boosted trees with fixed hyperparameters. The prespecified comparator was linear regression on HR. Post hoc, we added a same-learner ladder (mean only; monitor HR; ECG-derived HR; HR plus rhythm features; full ECG) so that ECG content was not confounded with model flexibility. In VitalDB we added elapsed surgical time (T) as a comparator. Arterial pressure waveform features served as a positive reference arm.

## Validation

All validation held out whole patients. SCG-RHC used nested leave-one-patient-out cross-validation as prespecified. Leave-one-out AUROC is biased when a model has little signal; an intercept-only model scores 0 [@parker]. We therefore added leave-pair-out AUROC post hoc, which compares each case–non-case pair using a model trained without both [@airola], together with a permutation null (100 outcome permutations, rerunning the full nested procedure each time). MIMIC-III models were developed with patient-grouped five-fold cross-validation and evaluated once on the locked test set. VitalDB used leave-one-patient-out cross-validation.

VitalDB trending was evaluated in two ways. The prespecified analysis centered predictors and labels on each case's mean, which uses future information. A post hoc past-only analysis centered each case on the mean of its first three valid anchors, with the first six anchors as a sensitivity analysis. Baseline anchors were not scored. Prediction inputs used only data available at each anchor; the baseline CO label was needed only to convert predicted change to absolute CO.

## Outcome metrics and statistics

Metrics were AUROC, Brier score and log loss for binary targets; mean absolute error (MAE) and Spearman correlation for absolute levels; and, for trending, the within-patient Pearson correlation of predicted and measured deviations (trend r). For past-only trending we also report 15-min direction accuracy, counting a change of at least 10% of baseline, with ties scored as misses, and four-quadrant concordance [@critchley2010]. The CO percentage error followed Critchley and Critchley [@critchley1999].

Contrasts are expressed as the improvement from adding ECG features (positive = ECG better). Confidence intervals were 95% patient-cluster bootstrap intervals (2,000 resamples) of paired differences; for leave-pair-out AUROC, the bootstrap resampled patients over a fixed matrix of pair scores without refitting. The two primary VitalDB contrasts were adjusted with the Holm method. Smallest effects of interest (SESOI) were set before the addendum analyses were run but after the MIMIC-III test intervals were known: 0.10 L/min for CO MAE, 0.05 for log(PAPi) MAE, 0.10 for trend r and 5 percentage points for direction accuracy. A benefit was classed as shown if the lower bound of the improvement interval exceeded 0, ruled out if the upper bound was below the SESOI, and inconclusive otherwise [@lakens]. No SESOI was set for AUROC. Because SCG-RHC was small, sample-size calculations for prediction models [@riley] could not be met; it was treated as a feasibility cohort able to detect only large effects.

## Simulations

To illustrate the two main mechanisms, we simulated (1) pure-noise predictors analysed with the SCG-RHC nested logistic pipeline under leave-one-out and leave-pair-out AUROC, and (2) 60 patients × 80 time points in which CO followed patient offsets plus a shared surgical trajectory and five "ECG" features drifted with time and patient identity but had no effect on CO conditional on time and patient (Online Resource 1).

## Software and use of AI tools

Analyses used Python 3 with NumPy, pandas, SciPy, scikit-learn, wfdb and the vitaldb package. Analysis code was written with the assistance of Claude Code (Anthropic), a large language model coding agent, under the direction of the first author. ChatGPT (OpenAI) was used for two rounds of external methods critique of the protocols and results. The authors reviewed all code, outputs and text and take full responsibility for the work.

# Results

## Cohorts

Cohort characteristics are shown in Table 1. In SCG-RHC, {scg_p_ci22} of {scg_p_n} primary-cohort patients had CI below 2.2 and {scg_p_ci18} had CI below 1.8. MIMIC-III contributed {mimdev_co_ev} development CO events from {mimdev_co_pat} patients and {mim_co_ev} test events from {mim_co_pat} patients. The median interval between consecutive CO values in the test set was {mim_gap_test} min, so these values are best regarded as monitor-reported CO rather than independent thermodilution measurements. VitalDB contributed {vdb_co_anch} CO anchors from {vdb_co_cases} cases and {vdb_papi_anch} PAPi anchors from {vdb_papi_cases} cases; {vdb_ecgok}% of ECG windows passed quality control.

## SCG-RHC: static estimation at catheterization

Neither prespecified hypothesis was supported (Table 2). For CI below 2.2, the ECG model's leave-one-out AUROC was {scg_lopo_ci22_E_full} (permutation p = {scg_perm_ci22_E}). The baseline model scored 0.00, the leave-one-out artifact expected of a model with no signal. For log(PAPi), MAE was {scg_papi_mae_E} with ECG features and {scg_papi_mae_B} without (improvement {scg_papi_dmae_full}; Holm-adjusted p = {scg_papi_holm}).

With leave-pair-out AUROC, the baseline artifact disappeared (B {lpo_primary_CIlt22_B}, E {lpo_primary_CIlt22_E}; improvement {lpoc_primary_CIlt22_EvsB_AUROC_LPO_full}). For the secondary target CI below 1.8, the ECG model ranked the {scg_p_ci18} events well in the primary cohort (leave-pair-out AUROC {lpo_primary_CIlt18_E_full}; Brier improvement {lpoc_primary_CIlt18_EvsB_Brier_full}). This did not carry over to the {scg_l_n}-patient lead II cohort, where the lead II model scored {lpo_leadII_CIlt18_E2_full} and its Brier score was worse than baseline ({lpoc_leadII_CIlt18_E2vsB_Brier_full}). The same lead II model scored {lpo_primary_CIlt18_E2} in the {scg_p_n} primary-cohort patients, which suggests that case mix rather than lead content explains the difference.

In the lead II cohort the baseline model scored {lpo_leadII_CIlt18_B_full} for CI below 1.8. A permutation analysis showed this to be compatible with chance. Across {perm_n} outcome permutations, the full nested leave-pair-out procedure gave a mean AUROC of {perm_mean} with a 2.5th–97.5th percentile range of {perm_lo}–{perm_hi}, giving a one-sided permutation p of {perm_p} for the observed value (Fig. 3c). With 13 events, chance alone therefore spans most of the AUROC scale.

## MIMIC-III: absolute level in intensive care

On the locked test set, ECG features did not improve CO estimation over HR (Table 2). MAE was {mim_co_ECG_mae} L/min with ECG features and {mim_co_HR_lin_mae} L/min with HR (improvement {mim_co_dmae_full}), and the percentage error was {mim_co_ECG_pe}% and {mim_co_HR_lin_pe}%, respectively. Within-patient trend r was worse with ECG features ({mim_co_dtr_full}). For log(PAPi), the MAE improvement was {mim_papi_dmae_full}. For both targets, an improvement as large as the SESOI was excluded for MAE and trend r (Fig. 2).

The same-learner ladder gave the same answer. The MAE improvement from adding the full ECG to ECG-derived HR was {lad_co_dmae_full} L/min for CO and {lad_papi_dmae_full} for log(PAPi). From adding the morphology block to HR and rhythm features it was {l43_co_dmae_full} L/min and {l43_papi_dmae_full}, respectively.

## VitalDB: intraoperative trending

The prespecified primary hypothesis was met for CO. With full-case centering, ECG features tracked within-patient CO changes better than HR (trend r {vdb_co_E_r} vs {vdb_co_B_r}; Δr {vdb_co_dr_full}; Holm p = {vdb_co_holm}), but not for log(PAPi) (Δr {vdb_papi_dr_full}; Holm p = {vdb_papi_holm}). Four-quadrant concordance of 15-min CO changes was {vdb_conc}% ({vdb_conc_n} pairs).

Elapsed surgical time explained this result (Fig. 1a). Time alone tracked CO better than ECG features (trend r {vdb_co_T_r_full}), and adding ECG features to time did not help (Δr {vdb_co_ETvT_full}). The same held for CPO (Δr {vdb_cpo_ETvT_full}).

In the post hoc past-only analysis (Fig. 1b), ECG features improved change r over time plus HR (Δr {k3_THRECGvTHR_r_full}) and MAE (improvement {k3_THRECGvTHR_mae_full} L/min). Against time alone, change r was still higher (Δr {k3_THRECGvT_r_full}), but the MAE improvement was not shown ({k3_THRECGvT_mae_full} L/min), 15-min direction accuracy changed by {k3_THRECGvT_dir_full} percentage points, and the error of 15-min CO changes increased (improvement {k3_THRECGvT_c15_full} L/min). With a six-anchor baseline, even the gain over time plus HR was not shown (Δr {k6_THRECGvTHR_r_full}). Direction accuracy was {rt3_THRECG_dir}% with ECG features, {rt3_T_dir}% with time alone, and {rt3_maj}% when predicting the majority direction learned in training folds. Calibration to a baseline CO completed at a median of {tl_calib} min after recording start (IQR {tl_calib_iqr}).

## How design choices produced apparent signal

Random splits that ignored patient identity inflated R² for absolute levels in both datasets (Fig. 3a): MIMIC-III CO {nd_mim_co_leak} vs {nd_mim_co_ok} with patients held out, and VitalDB CO {nd_vdb_co_leak} vs {nd_vdb_co_ok}. In simulation, features with no conditional effect on CO reached a random-split R² of {sim2_R2_random_split} but {sim2_R2_patient_heldout} with patients held out. They also reached a trend r of {sim2_trend_r_ECG} through their correlation with time, against {sim2_trend_r_time} for time alone and {sim2_trend_r_ECG_time} for both. With pure-noise predictors, leave-one-out AUROC averaged {sim1_lopo_lo}–{sim1_lopo_hi} and leave-pair-out AUROC {sim1_lpo} (Fig. 3b).

Across all prespecified and post hoc contrasts (Fig. 2), every MIMIC-III contrast excluded a benefit at the SESOI. The two VitalDB benefits were not robust: one was explained by elapsed time; the other, against time alone, improved change correlation but not error, worsened 15-min direction accuracy, and was not shown with a six-anchor baseline.

# Discussion

In three open cohorts that differed in setting, ECG source and reference method, ECG-derived features showed no consistent incremental value over HR or elapsed time for estimating CO, CPO or PAPi. In the largest held-out evaluation, an ICU test set of {mim_co_pat} patients, a clinically relevant gain was excluded for both CO and PAPi. Two VitalDB results looked positive. Neither survived a stronger comparator: the prespecified gain was explained by elapsed time, and the past-only gain in error depended on a weak comparator and on one baseline definition, with a residual gain in change correlation that was not accompanied by lower error or better direction of change. The only exploratory signal at catheterization did not replicate in the overlapping cohort.

The main contribution of this study is to show which design choices produce an apparent ECG signal in hemodynamic data. Four choices mattered.

1. **Validation split.** Random splits that ignore patient identity raised R² for CO three- to fifteen-fold. This is a known form of leakage [@saeb;@roberts;@kaufman;@kapoor]. It is easy to miss when each patient contributes hundreds of correlated windows.
2. **AUROC estimator.** Leave-one-out AUROC drove a no-signal baseline to 0, which made a chance-level ECG model look significantly better. Leave-pair-out estimation removed the artifact [@parker;@airola]. Even then, a permutation null showed that with about a dozen events, single AUROCs between roughly 0.2 and 0.7 are compatible with chance.
3. **Comparator.** A linear HR comparator is weak in surgery. HR and CO were positively correlated within only about half of VitalDB patients (median within-patient r {vdb_B_medpt}). A flexible ECG model can then outperform HR simply by learning the stereotyped course of the operation. In liver transplantation that course includes the anhepatic phase and reperfusion [@hilmi], during which temperature, potassium, drugs and loading all change.
4. **Baseline definition.** Full-case centering uses future information. Past-only centering is closer to clinical use but depends on how the baseline is defined: a three-anchor baseline showed a gain that a six-anchor baseline did not.

A model that partly encodes time can still look useful at the bedside. It cannot be said to read hemodynamics from the ECG, however, and it would be expected to fail when the course of care differs from the training cohort.

These findings do not contradict AI-ECG detection of structural disease such as left ventricular dysfunction [@attia] or elevated filling pressure [@schlesinger;@raghu]. Those conditions leave lasting electrical signatures and are labelled per patient. Our question was narrower: whether the ECG adds information about flow and right ventricular pulsatility beyond rate, in the same patients over time and across patients at one time. For that question, our results agree with the established view that CO monitoring requires a flow-related signal, such as pressure waveform analysis [@saugel]. In VitalDB, adding arterial pressure features to the ECG model improved CO tracking (Δr {vdb_A_vs_E_full}), whereas adding ECG features to time did not. Wearable approaches that combine the ECG with a mechanical signal, such as seismocardiography [@wang], remain promising, but our results suggest that the mechanical signal is doing the work.

For investigators, our results support four practical steps. Hold out patients, not samples. Report leave-pair-out AUROC or a permutation null in small cohorts. Include elapsed time and a flexible HR model as comparators in perioperative or ICU data. State whether trending metrics use future information. Equivalence classification against a SESOI allowed us to state what was excluded, not only what was not shown [@lakens].

## Limitations

The three cohorts are small or specialised. SCG-RHC is a feasibility cohort that can detect only large effects. All VitalDB CO cases were liver transplantations, so time effects may be stronger than in other surgery. MIMIC-III CO values are monitor-reported and infrequently updated, which limits trending analyses, and their measurement method is not recorded. We used interpretable features rather than deep learning on raw signals. A convolutional network did not outperform features in MIMIC-III development, but larger end-to-end models trained on far larger labelled cohorts might still find signal we could not. Many analyses were post hoc, prompted in part by external critique. We have labelled them as such and report all of them, including those that favoured the ECG. Finally, the SESOI were set after the MIMIC-III test intervals were known, although they were deliberately small, which makes it harder rather than easier to exclude a benefit.

# Conclusions

In three open cohorts, ECG-derived features did not consistently improve estimation of cardiac output, cardiac power output or PAPi beyond heart rate or elapsed time. Apparent improvements came from validation design, weak comparators and baseline definitions. Claims that the ECG encodes hemodynamics should be tested against these alternatives before clinical use.
