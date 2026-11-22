"""Step 0.1b: inventory of SCG-RHC processed_data + meta_information.

Reads every .hea/.dat/.json and writes:
  outputs/inventory_channels.csv  one row per (record, channel): presence, flatness, amplitude
  outputs/inventory_records.csv   one row per record: lead coverage, derived-lead checks, JSON fields
  inventory.md                    human-readable summary

Usage: .venv/Scripts/python -I scripts/s01_inventory.py data_raw/scg-rhc
"""
import json, sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import wfdb

ROOT = Path(sys.argv[1]); PD = ROOT / "processed_data"; MI = ROOT / "meta_information"
OUT = Path("outputs"); OUT.mkdir(exist_ok=True)
STD12 = ["ECG_lead_I", "ECG_lead_II", "ECG_lead_III", "aVR", "aVL", "aVF",
         "ECG_lead_V1", "ECG_lead_V2", "ECG_lead_V3", "ECG_lead_V4", "ECG_lead_V5", "ECG_lead_V6"]
SHORT = dict(zip(STD12, ["I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6"]))
FLAT_STD = 1e-3  # mV (or native unit); below this a channel is treated as flat/absent

def asdict(v):
    """JSON fields are dicts, but TRM175/TRM220 store the string 'N/A' (no Mac-Lab data)."""
    return v if isinstance(v, dict) else {}

def lin_check(target, pred):
    """Return (pearson r, rms residual / rms target) for target vs a derived prediction."""
    m = np.isfinite(target) & np.isfinite(pred)
    t, p = target[m], pred[m]
    if t.size < 1000 or t.std() < FLAT_STD or p.std() < FLAT_STD:
        return np.nan, np.nan
    return float(np.corrcoef(t, p)[0, 1]), float(np.sqrt(np.mean((t - p) ** 2)) / np.sqrt(np.mean(t ** 2)))

recs = sorted(p.stem for p in PD.glob("*.hea"))
ch_rows, rec_rows, json_keys, cham_keys, mm_keys = [], [], Counter(), Counter(), Counter()
example_json = None
for rid in recs:
    rec = wfdb.rdrecord(str(PD / rid))
    sig = rec.p_signal
    j = json.loads((PD / f"{rid}.json").read_text())
    if example_json is None:
        example_json = (rid, j)
    json_keys.update(j.keys()); cham_keys.update(asdict(j.get("ChamEvents_in_s")).keys())
    mm_keys.update(k.strip() for k in asdict(j.get("maclabMeas")).keys())
    chans = {}
    for i, name in enumerate(rec.sig_name):
        x = sig[:, i]
        fin = np.isfinite(x)
        sd = float(np.nanstd(x)) if fin.any() else 0.0
        flat = (not fin.any()) or sd < FLAT_STD
        chans[name] = None if flat else x
        ch_rows.append(dict(record=rid, channel=name, unit=rec.units[i], fs=rec.fs,
                            n_samples=rec.sig_len, frac_nan=float(1 - fin.mean()),
                            frac_zero=float(np.mean(x[fin] == 0)) if fin.any() else 1.0,
                            std=sd, p1=float(np.nanpercentile(x, 1)) if fin.any() else np.nan,
                            p99=float(np.nanpercentile(x, 99)) if fin.any() else np.nan,
                            flat_or_absent=flat))
    g = lambda k: chans.get(k)
    checks = {}
    if g("ECG_lead_I") is not None and g("ECG_lead_II") is not None:
        I, II = g("ECG_lead_I"), g("ECG_lead_II")
        for k, pred in [("ECG_lead_III", II - I), ("aVR", -(I + II) / 2),
                        ("aVL", I - II / 2), ("aVF", II - I / 2)]:
            if g(k) is not None:
                checks[k] = lin_check(g(k), pred)
    present12 = [SHORT[k] for k in STD12 if g(k) is not None]
    in_hdr12 = [SHORT[k] for k in STD12 if k in rec.sig_name]
    cev = asdict(j.get("ChamEvents_in_s"))
    rec_rows.append(dict(
        record=rid, patient=rid.split("-")[0], procedure=int(rid.split("RHC")[1]),
        fs=rec.fs, duration_s=rec.sig_len / rec.fs, n_sig=rec.n_sig,
        ecg_leads_in_header=" ".join(in_hdr12), ecg_leads_nonflat=" ".join(present12),
        n_leads_nonflat=len(present12), has_all12=len(present12) == 12,
        has_ART=g("ART") is not None, has_RHC=g("RHC_pressure") is not None,
        has_patch_ECG=g("patch_ECG") is not None,
        III_vs_II_minus_I_r=checks.get("ECG_lead_III", (np.nan,))[0],
        III_vs_II_minus_I_relres=checks.get("ECG_lead_III", (np.nan, np.nan))[1],
        aVR_derived_r=checks.get("aVR", (np.nan,))[0], aVL_derived_r=checks.get("aVL", (np.nan,))[0],
        aVF_derived_r=checks.get("aVF", (np.nan,))[0],
        IsChallenge=j.get("IsChallenge"), Missing_MaclabRHC=j.get("Missing_MaclabRHC"),
        fine_alignment=j.get("fine_alignment"), outpatient=j.get("outpatient"),
        cham_RA_s=cev.get("RA"), cham_RV_s=cev.get("RV"), cham_PA_s=cev.get("PA"),
        cham_PCW_s=cev.get("PCW"), cham_TDCO_s=cev.get("TDCO", cev.get("tdco")),
        cham_keys=" ".join(cev.keys()), sbp=j.get("sbp"), dbp=j.get("dbp"),
        height=j.get("height"), weight=j.get("weight"), age=j.get("age"), gender=j.get("gender"),
    ))
    print(rid, len(present12), "leads", flush=True)

ch = pd.DataFrame(ch_rows); rr = pd.DataFrame(rec_rows)
ch.to_csv(OUT / "inventory_channels.csv", index=False); rr.to_csv(OUT / "inventory_records.csv", index=False)

# ---- meta_information ----
rhc = pd.read_csv(MI / "RHC_values.csv", encoding="utf-8-sig")
tbme = json.loads((MI / "PAM_PCWP_timestamp_in_TBME.json").read_text())
coarse = [l.strip() for l in (MI / "list_coarsely_aligned.txt").read_text().splitlines() if l.strip()]
exported = [l.strip() for l in (MI / "list_exported_recs.txt").read_text().splitlines() if l.strip()]

def md_table(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else (f"{v:.3f}" if isinstance(v, float) else str(v)) for v in r) + " |")
    return "\n".join(lines)

lead_cov = pd.Series({SHORT[k]: int(sum(SHORT[k] in s.split() for s in rr.ecg_leads_nonflat)) for k in STD12})
lead_hdr = pd.Series({SHORT[k]: int(sum(SHORT[k] in s.split() for s in rr.ecg_leads_in_header)) for k in STD12})
first = rr[rr.procedure == rr.groupby("patient").procedure.transform("min")]
lead_cov_first = pd.Series({SHORT[k]: int(sum(SHORT[k] in s.split() for s in first.ecg_leads_nonflat)) for k in STD12})
combo = rr.ecg_leads_nonflat.value_counts()

ex_rid, ex = example_json
ex_short = {k: (v if k != "maclabMeas" else {kk.strip(): vv for kk, vv in list(v.items())[:6]} | {"...": "..."}) for k, v in ex.items()}

with open("inventory.md", "w", encoding="utf-8") as f:
    w = lambda s="": f.write(s + "\n")
    w("# Inventory: SCG-RHC v1.0.0 (Step 0.1)"); w()
    w("Generated by `scripts/s01_inventory.py`. Raw per-channel / per-record tables: "
      "`outputs/inventory_channels.csv`, `outputs/inventory_records.csv`."); w()
    w("## Folder tree (downloaded subset)"); w()
    w("```\nscg-rhc/\n  SHA256SUMS.txt, RECORDS\n  processed_data/   TRMXXX-RHCY.{hea,dat,json}  x %d records\n"
      "  meta_information/ acronyms_RHC.csv, HO_names_RHC.csv, clinic_names_RHC.csv,\n"
      "                    PAM_PCWP_timestamp_in_TBME.json, RHC_values.csv,\n"
      "                    list_coarsely_aligned.txt, list_exported_recs.txt\n"
      "  (not downloaded: raw_data/{annotations,macLabData,wearable_patch}, signal_preview/)\n```" % len(recs)); w()
    w("## Counts"); w()
    w(f"- Records (processed_data): **{len(recs)}**; patients: **{rr.patient.nunique()}**")
    w(f"- Procedures per patient: {dict(Counter(rr.groupby('patient').size()))} (count of patients with n procedures)")
    w(f"- Records with first procedure != RHC1: {sorted(set(first.record) - set(first[first.procedure==1].record)) or 'none'}")
    w(f"- list_exported_recs.txt: {len(exported)} IDs; list_coarsely_aligned.txt: {len(coarse)} IDs ({', '.join(coarse)})")
    w(f"- IsChallenge=1: {int((rr.IsChallenge==1).sum())} records; Missing_MaclabRHC=True: {int((rr.Missing_MaclabRHC==True).sum())}; "
      f"fine_alignment=False: {int((rr.fine_alignment==False).sum())}")
    w(f"- Sampling rate (all records, from .hea): {sorted(rr.fs.unique())} Hz. Duration median {rr.duration_s.median()/60:.1f} min "
      f"(range {rr.duration_s.min()/60:.1f}-{rr.duration_s.max()/60:.1f}).")
    w("- All signals are stored as 32-bit with gain 100000/unit. Per the dataset page, Mac-Lab (native 250 Hz for pressure) "
      "and patch signals were synchronised and **resampled to 500 Hz** by the dataset authors."); w()
    w("## Signals present"); w()
    allch = ch.groupby("channel").agg(n_in_header=("record", "size"), n_nonflat=("flat_or_absent", lambda s: int((~s).sum())),
                                      unit=("unit", "first")).reset_index()
    w(md_table(allch.sort_values("n_in_header", ascending=False))); w()
    w(f"'nonflat' = finite and std >= {FLAT_STD} in native units. A channel listed in the header can still be all zeros.")
    w()
    w("## 12-lead ECG coverage (THE key feasibility finding)"); w()
    w(md_table(pd.DataFrame({"lead": lead_hdr.index, "records_in_header": lead_hdr.values,
                             "records_nonflat": lead_cov.values, "first_procedure_nonflat (patients)": lead_cov_first.values})))
    w()
    w(f"- Records with all 12 leads non-flat: **{int(rr.has_all12.sum())}** ({', '.join(rr[rr.has_all12].record) or 'none'})")
    w(f"- Patients (first procedure) with all 12 leads: **{int(first.has_all12.sum())}** of {len(first)}")
    w(f"- Distribution of number of usable leads per record: {dict(sorted(Counter(rr.n_leads_nonflat).items()))}"); w()
    w("Lead combinations (non-flat), count of records:"); w()
    w(md_table(combo.rename_axis("leads").reset_index(name="n_records"))); w()
    w("## Are limb leads derived?"); w()
    w("For records with I and II, the script compares III with II-I, aVR with -(I+II)/2, aVL with I-II/2, aVF with II-I/2 "
      "(Pearson r, and RMS residual as a fraction of the lead's RMS). r~1 and residual~0 => numerically derived/consistent.")
    w()
    d = rr[["record", "III_vs_II_minus_I_r", "III_vs_II_minus_I_relres", "aVR_derived_r", "aVL_derived_r", "aVF_derived_r"]]
    w(md_table(d.drop(columns="record").describe().loc[["count", "min", "25%", "50%", "75%", "max"]].T.reset_index().rename(columns={"index": "check"})))
    w()
    lo = d[(d.III_vs_II_minus_I_r < 0.95)]
    w(f"Records where III vs II-I has r < 0.95: {', '.join(lo.record) or 'none'}"); w()
    w("## Arterial line and RHC pressure"); w()
    w(f"- `ART` non-flat in **{int(rr.has_ART.sum())}** records ({', '.join(rr[rr.has_ART].record) or 'none'}).")
    w(f"- `RHC_pressure` non-flat in {int(rr.has_RHC.sum())} records; missing/flat in: {', '.join(rr[~rr.has_RHC].record) or 'none'}.")
    w(f"- JSON `sbp`/`dbp` present (non-null) in {int(rr.sbp.notna().sum())}/{int(rr.dbp.notna().sum())} records. "
      "The dataset page does not say whether these are cuff or invasive; they are one value per record, not window-specific."); w()
    w("## JSON keys"); w()
    w(f"Keys (count of records): {dict(json_keys)}"); w()
    w(f"`ChamEvents_in_s` sub-keys: {dict(cham_keys)}"); w()
    w(f"`maclabMeas` keys (whitespace-stripped; raw keys are right-padded with spaces): {dict(mm_keys)}"); w()
    w(f"Example ({ex_rid}, maclabMeas truncated):"); w()
    w("```json\n" + json.dumps(ex_short, indent=1) + "\n```"); w()
    w("## Annotation / event format"); w()
    w("Two sources, neither matching the four events in the brief exactly:"); w()
    w("1. **Per-record JSON `ChamEvents` / `ChamEvents_in_s`** (all records): one *approximate* time (nurse-recorded) at which "
      "the catheter *entered* each chamber during baseline (RA, RV, PA, PCW, sometimes TDCO). Seconds are relative to record start. "
      "These are single entry times, not windows, and are baseline only.")
    w(f"2. **`meta_information/PAM_PCWP_timestamp_in_TBME.json`**: {len(tbme)} records only "
      f"({', '.join(sorted(tbme))}). Keys per record: PA_BL, PCW_BL, SV_BL, PA_VI, PCW_VI, SV_VI, each "
      "`{\"datetime\": \"HH:MM:SS\"}` (wall-clock, same shifted clock as MacStTime); SV_* are blank. Again single timestamps, not windows.")
    w("3. `raw_data/annotations/` exists (83 files) but was not downloaded; the page calls it the raw source of the above.")
    w()
    w(f"ChamEvents coverage: RA {int(rr.cham_RA_s.notna().sum())}, RV {int(rr.cham_RV_s.notna().sum())}, "
      f"PA {int(rr.cham_PA_s.notna().sum())}, PCW {int(rr.cham_PCW_s.notna().sum())} of {len(rr)} records. "
      f"Records where the PA time is not after RA (order looks odd): "
      f"{', '.join(rr[(rr.cham_PA_s.notna()) & (rr.cham_RA_s.notna()) & (rr.cham_PA_s < rr.cham_RA_s)].record) or 'none'}.")
    w()
    w("## RHC_values.csv"); w()
    w(f"- {len(rhc)} rows; columns: {', '.join(rhc.columns[1:])}")
    w(f"- `RHC Phase` counts: {rhc['RHC Phase'].value_counts(dropna=False).to_dict()}")
    w("- Same fields as JSON `maclabMeas`, plus post-challenge rows (nitroprusside, nitro, NO, dobutamine, exercise, etc.). "
      "Values are the clinical Mac-Lab measurements (triplicate-averaged per protocol). Non-numeric entries such as 'nd' occur.")
    w(f"- Rows with blank Study ID: {int(rhc['Study ID'].isna().sum())} (appear to be blank spacer rows: "
      f"{int(rhc['RHC Phase'].isna().sum())} rows have no phase).")
    w()
print("wrote inventory.md")
