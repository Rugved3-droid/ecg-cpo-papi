# Does the ECG add hemodynamic information beyond heart rate?

Analysis code, frozen protocols, decision log and aggregate results for:

> Parmar R, Fahim M, Budzikowski A. *Does the electrocardiogram add hemodynamic information beyond heart rate? A three-cohort study of cardiac output, cardiac power output and pulmonary artery pulsatility index.* (submitted)

**Bottom line:** in three open cohorts, ECG-derived features showed no consistent incremental value over heart rate or elapsed time for cardiac output (CO), cardiac power output (CPO) or the pulmonary artery pulsatility index (PAPi). The apparent signals came from four design choices:

- random (leaky) splits;
- leave-one-out AUROC;
- weak heart-rate comparators;
- baselines that use future data.

## Cohorts

| Cohort | Source | Setting | Scripts |
|---|---|---|---|
| SCG-RHC | PhysioNet, doi:10.13026/133d-pk11 (open, ODC-By 1.0) | Right-heart catheterization, 37 / 61 patients | `scripts/s00`–`s10`, `phase1_*` |
| MIMIC-III Waveform Database Matched Subset | PhysioNet, doi:10.13026/c2294b (open, ODbL 1.0) | ICU monitor ECG, locked patient-level test set | `scripts/m00`–`m09`, `mimic_ecg.py` |
| VitalDB | vitaldb.net, Lee et al. Sci Data 2022 | Liver transplantation, continuous thermodilution CO | `scripts/v00`–`v09` |

## Prespecification (verifiable in this history)

| Protocol | Frozen at commit | Date |
|---|---|---|
| SCG-RHC `protocol.md` v1.0 | `8053e36` (hash recorded in `696bb51`) | 2026-11-22 |
| VitalDB `protocol_vitaldb.md` v1.0 | `b4920ab` (hash recorded in `2ca03bf`) | 2026-11-25 |
| MIMIC-III locked test evaluation (D34) | `8d678c2`, before any test label was read | 2026-11-25 |
| Addendum A2 `protocol_addendum_v2.md` | `ffd29c0` | 2026-11-25 |
| Diagnostic pass A3 (D36) | `3dd19d8`, logged before running | 2026-11-25 |

Every deviation and decision is logged in `DECISIONS.md`. Analyses run after the original protocols are labelled post hoc throughout.

## Results

| Analysis | Results |
|---|---|
| SCG-RHC | `phase1_results.md`, `outputs/phase1/` |
| MIMIC-III | `outputs/mimic3/` (`test_*`, `a2_ladder_*`, `a3_L4_vs_L3*`) |
| VitalDB, A2/A3 and SCG-RHC leave-pair-out | `vitaldb_results.md`, `outputs/vitaldb/` |
| Equivalence summary | `outputs/a2_equivalence.csv` |
| Simulations | `outputs/simulation/` |

## Reproduce

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # plus: vitaldb
```

- Run the scripts in numeric order within each prefix. Each script's docstring gives its usage.
- Raw data are not included. Download them from the sources above:
  - SCG-RHC: `s00_download.py`.
  - MIMIC-III: `m00`–`m04` stream from PhysioNet.
  - VitalDB: the `vitaldb` package via `v00`/`v01`.
- Long jobs (permutations, leave-pair-out) take hours on a CPU.

## Licenses

- **Code:** MIT (see `LICENSE`).
- **Derived data files** remain under the source licenses:
  - SCG-RHC derivatives (`labels.csv`, `ecg_*`, `overread*`, `qc_plots/`): ODC-By 1.0. Cite Chan et al., PhysioNet 2023.
  - MIMIC-III derivatives under `outputs/mimic3*`: ODbL 1.0.
- Please also cite PhysioNet (Goldberger et al., Circulation 2000), MIMIC-III (Johnson et al., Sci Data 2016) and VitalDB (Lee et al., Sci Data 2022).

Analysis code was written with the assistance of Claude Code (Anthropic) under the direction of the first author. The authors reviewed all code and outputs.
