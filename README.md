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

`wget` is not available on this machine, and the PhysioNet `/files/` directory index returned 502 errors. So `s00_download.py` fetches each file listed in `SHA256SUMS.txt` and checks its hash. `raw_data/` and `signal_preview/` are not downloaded.

Dataset: Chan M, Klein L, Fan J, Inan O. SCG-RHC (v1.0.0). PhysioNet 2023. doi:10.13026/133d-pk11.
