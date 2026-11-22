# ECG -> CPO / PAPi feasibility (SCG-RHC), Phase 0

Phase 0 only: data, labels, ECG extraction and counts. No model is trained here.

## Setup
```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

## Rerun (from the repo root)
| Step | Command | Output |
|---|---|---|
| 0.1a download | `python -I scripts/s00_download.py data_raw/scg-rhc` | `data_raw/scg-rhc/` (processed_data + meta_information, SHA256-verified) |
| 0.1b inventory | `.venv/Scripts/python -I scripts/s01_inventory.py data_raw/scg-rhc` | `inventory.md`, `outputs/inventory_*.csv` |
| 0.2a PA trace cross-check | `.venv/Scripts/python -I scripts/s02a_pa_trace.py data_raw/scg-rhc` | `outputs/pa_trace.csv`, `qc_plots/pa_windows/` |
| 0.2b labels | `.venv/Scripts/python -I scripts/s02b_labels.py data_raw/scg-rhc` | `labels.csv`, `exclusions.csv`, `outputs/annotation_phases.csv` |
| 0.3 ECG | `.venv/Scripts/python -I scripts/s03_ecg.py data_raw/scg-rhc` | `ecg_features.csv`, `ecg_windows.csv`, `ecg_segments/`, `qc_plots/ecg*/`, appends `exclusions.csv` |
| 0.4 report | `.venv/Scripts/python -I scripts/s04_report.py` | `phase0_report.md`, `report_figs/` |

Run the steps in this order. Decisions are logged in `DECISIONS.md`; `protocol.md` is the pre-registration draft (not yet frozen). The download step needs `raw_data/annotations/` too, which it now fetches.

`wget` is not available on this machine, and the PhysioNet `/files/` directory index returned 502 errors. So `s00_download.py` fetches each file listed in `SHA256SUMS.txt` and checks its hash. `raw_data/macLabData`, `raw_data/wearable_patch` and `signal_preview/` are not downloaded.

Dataset: Chan M, Klein L, Fan J, Inan O. SCG-RHC (v1.0.0). PhysioNet 2023. doi:10.13026/133d-pk11.
