"""Summarise the MIMIC-III matched-subset header scan (signal NAMES and durations only; no values).
A channel being listed in a header does not mean it holds valid data; value coverage is a later, separate step.
Usage: .venv/Scripts/python -I scripts/m01_mimic3_scan_summary.py
"""
from pathlib import Path
import pandas as pd

OUT = Path("outputs/mimic3_scan")
d = pd.read_csv(OUT / "records.csv")
ECG = {"I", "II", "III", "AVR", "AVL", "AVF", "V", "V1", "V2", "V3", "V4", "V5", "V6", "MCL", "MCL1"}
split = lambda s: set(str(s).split(";")) if isinstance(s, str) else set()
W = d.wave_signals.map(split); N = d.num_signals.map(split)
d["ecg_leads"] = W.map(lambda s: ";".join(sorted(s & ECG)))
d["n_ecg"] = W.map(lambda s: len(s & ECG))
d["ecg"] = d.n_ecg > 0
d["leadII"] = W.map(lambda s: "II" in s)
d["pap"] = N.map(lambda s: {"PAPSys", "PAPDias"} <= s) | W.map(lambda s: "PAP" in s)
d["cvp"] = N.map(lambda s: "CVP" in s) | W.map(lambda s: "CVP" in s)
d["co"] = N.map(lambda s: "CO" in s)
d["abp"] = N.map(lambda s: "ABPSys" in s) | W.map(lambda s: "ABP" in s)
d["papi_ok"] = d.ecg & d.pap & d.cvp
d["ci_ok"] = d.ecg & d.co
d["all_ok"] = d.papi_ok & d.co
d["cpo_ok"] = d.ci_ok & d.abp

lines = [f"MIMIC-III Waveform DB Matched Subset v1.0 -- header scan (names only). Records scanned: {len(d)}; "
         f"errors: {d.get('error', pd.Series(dtype=str)).notna().sum()}; patients: {d.patient.nunique()}", ""]
lines.append("| Criterion (channel listed in header) | records | patients |")
lines.append("|---|---|---|")
for k, lab in [("ecg", "any ECG"), ("leadII", "ECG lead II"), ("pap", "PA systolic+diastolic"), ("cvp", "CVP"), ("co", "CO numeric"),
               ("papi_ok", "ECG + PAP + CVP (PAPi)"), ("ci_ok", "ECG + CO (CO/CI)"), ("all_ok", "ECG + PAP + CVP + CO"),
               ("cpo_ok", "ECG + CO + ABP (CPO)")]:
    lines.append(f"| {lab} | {int(d[k].sum())} | {d[d[k]].patient.nunique()} |")
sub = d[d.all_ok]
lines += ["", "Among ECG + PAP + CVP + CO records:",
          f"- ECG leads per record: " + sub.n_ecg.value_counts().sort_index().to_dict().__repr__(),
          f"- most common lead sets: " + sub.ecg_leads.value_counts().head(8).to_dict().__repr__(),
          f"- lead II present: {int(sub.leadII.sum())} records / {sub[sub.leadII].patient.nunique()} patients",
          f"- waveform hours per record: median {sub.wave_hours.median():.1f}, IQR {sub.wave_hours.quantile(.25):.1f}-{sub.wave_hours.quantile(.75):.1f}",
          "", "Caveats: header listing != valid data (CO in particular is intermittent and often 0/absent between injections); "
          "headers carry no age/sex/diagnosis (those need the credentialed MIMIC-III Clinical Database); ICU monitor ECG is 1-3 leads, not a 12-lead."]
(OUT / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
d.to_csv(OUT / "records_flags.csv", index=False)
print("\n".join(lines))
