"""Step 0.2b: hemodynamic labels (per DECISIONS.md D3, D5, F2-F4).

One row per (record, phase). Baseline values come from the JSON `maclabMeas` (primary), checked against the
RHC_values.csv baseline row. Post-baseline phases come from RHC_values.csv and are kept, flagged, for future
use only (D5). Trace-derived PA pressures (outputs/pa_trace.csv, from s02a) are merged as a cross-check.

Derived:  BSA = sqrt(height_cm * weight_kg / 3600) (Mosteller)
          CO  = thermodilution (TDCOL/min) if numeric and > 0, else Fick; co_method records which
          CI  = CO / BSA;  PAPi = (PASP - PADP) / RAP;  papi_unstable = RAP <= 1
          MAP = (SBP + 2*DBP)/3 from JSON sbp/dbp (-1 = missing); TRM137-RHC1 uses its annotation MAP (F2)
          CPO = MAP * CO / 451  (secondary)
Outputs: labels.csv, exclusions.csv (label-stage exclusions only), outputs/annotation_phases.csv
Usage: .venv/Scripts/python -I scripts/s02b_labels.py data_raw/scg-rhc
"""
import json, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1]); PD = ROOT / "processed_data"; MI = ROOT / "meta_information"; ANN = ROOT / "raw_data" / "annotations"
OUT = Path("outputs")

def num(v):
    try:
        v = float(v)
        return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError):
        return np.nan

# ---------- annotations: phases, drugs, BP lines ----------
ann_rows = []
for f in sorted(ANN.glob("*.txt")):
    rid = f.stem.replace(".", "-")
    txt = f.read_text(errors="replace")
    phases = [p.strip() for p in re.findall(r"^PHASE:\s*(.+)$", txt, flags=re.M)]
    bp = re.search(r"^BP \(mmHg\):\s*(.+)$", txt, flags=re.M)
    mapm = re.search(r"^MAP \(mmHg\):\s*([\d.]+)", txt, flags=re.M)
    notes = re.search(r"^Notes:\s*(.+)$", txt, flags=re.M)
    base = [p for p in phases if p.upper().startswith("BASELINE")]
    post = [p for p in phases if not p.upper().startswith("BASELINE")]
    ann_rows.append(dict(
        record=rid, n_phases=len(phases), baseline_phase=" | ".join(base), post_phases=" | ".join(post),
        has_post_phase=len(post) > 0,
        baseline_on_inotrope=any(re.search(r"dobutamine|milrinone|dopamine|epinephrine", p, re.I) for p in base),
        ann_bp=bp.group(1).strip() if bp else None, ann_map=num(mapm.group(1)) if mapm else np.nan,
        ann_notes=notes.group(1).strip() if notes else ""))
ann = pd.DataFrame(ann_rows).set_index("record")
ann.to_csv(OUT / "annotation_phases.csv")

# ---------- metadata ----------
rhc = pd.read_csv(MI / "RHC_values.csv", encoding="utf-8-sig").dropna(subset=["Study ID"])
rhc["record"] = rhc["Study ID"].str.strip().str.replace(".", "-", regex=False)
rhc.columns = [c.strip() for c in rhc.columns]
coarse = {l.strip().replace(".", "-") for l in (MI / "list_coarsely_aligned.txt").read_text().splitlines() if l.strip()}
pa_tr = pd.read_csv(OUT / "pa_trace.csv").set_index("record")

FIELDS = {"RAP": "RAM", "PASP": "PAS", "PADP": "PAD", "PAMP": "PAM", "PCWP": "PCWM", "RVSP": "RVS", "RVEDP": "RVEDP",
          "CO_TD": "TDCOL/min", "CO_FICK": "Fick COL/min", "CI_TD_meta": "TDCIL/min/m^2", "SV_meta": "SVmL/beat", "HR_PA_meta": "PAHR"}

rows, excl = [], []
recs = sorted(p.stem for p in PD.glob("*.json"))
proc_of = {r: int(r.split("RHC")[1]) for r in recs}
pat_of = {r: r.split("-")[0] for r in recs}
first_proc = {}
for r in recs:
    p = pat_of[r]
    if p not in first_proc or proc_of[r] < proc_of[first_proc[p]]:
        first_proc[p] = r

for rid in recs:
    j = json.loads((PD / f"{rid}.json").read_text())
    mm = {k.strip(): v for k, v in j["maclabMeas"].items()} if isinstance(j["maclabMeas"], dict) else {}
    cev = j["ChamEvents_in_s"] if isinstance(j["ChamEvents_in_s"], dict) else {}
    h, w = num(j.get("height")), num(j.get("weight"))
    sbp, dbp = num(j.get("sbp")), num(j.get("dbp"))
    sbp = np.nan if sbp == -1 else sbp; dbp = np.nan if dbp == -1 else dbp
    a = ann.loc[rid] if rid in ann.index else None
    hist = j.get("history of patient", "") + " " + (a.ann_notes if a is not None else "")
    rr = rhc[rhc.record == rid]
    common = dict(
        patient_id=pat_of[rid], record=rid, procedure=proc_of[rid], is_first_procedure=first_proc[pat_of[rid]] == rid,
        age=num(j.get("age")), sex=j.get("gender"), height_cm=h, weight_kg=w,
        bsa_m2=np.sqrt(h * w / 3600) if h > 0 and w > 0 else np.nan,
        classification=rr["Classification"].iloc[0] if len(rr) else None, nyha=num(j.get("NYHAC")),
        outpatient=j.get("outpatient"), is_challenge_json=j.get("IsChallenge"),
        has_post_phase_annot=bool(a.has_post_phase) if a is not None else None,
        baseline_on_inotrope=bool(a.baseline_on_inotrope) if a is not None else None,
        missing_maclab=j.get("Missing_MaclabRHC"), coarse_alignment=rid in coarse,
        hx_vad=bool(re.search(r"\bVAD\b|LVAD", hist)), hx_oht=bool(re.search(r"OHT", hist)),
        hx_device=bool(re.search(r"CRT|ICD|PPM|pacemaker|BiV", hist, re.I)),
        hx_af=bool(re.search(r"\bAF\b|pAF|atrial fib|flutter", hist, re.I)),
        pa_before_ra=bool("PA" in cev and "RA" in cev and cev["PA"] < cev["RA"]),
        history=j.get("history of patient", ""))
    # ---- baseline row (JSON maclabMeas primary) ----
    vals = {k: num(mm.get(src)) for k, src in FIELDS.items()}
    base_csv = rr[rr["RHC Phase"].str.strip().str.lower() == "baseline"]
    disagree = []
    if len(base_csv):
        b = base_csv.iloc[0]
        for k, src in FIELDS.items():
            x, y = vals[k], num(b[src])
            if not (np.isnan(x) and np.isnan(y)) and not (np.isfinite(x) and np.isfinite(y) and abs(x - y) < 1e-6):
                disagree.append(k)
    for cond, phase, v, src in ([("baseline", "Baseline", vals, "json_maclabMeas")] +
                                [("vasodilator" if re.search(r"nipride|nitro(?!ic)|nitroglycerin", str(p.get("RHC Phase")), re.I)
                                  else "other_intervention", p["RHC Phase"], {k: num(p[s]) for k, s in FIELDS.items()}, "RHC_values.csv")
                                 for _, p in rr[rr["RHC Phase"].str.strip().str.lower() != "baseline"].iterrows()]):
        co, com = (v["CO_TD"], "thermodilution") if v["CO_TD"] > 0 else ((v["CO_FICK"], "fick") if v["CO_FICK"] > 0 else (np.nan, "missing"))
        if cond == "baseline":
            if rid == "TRM137-RHC1" and a is not None and np.isfinite(a.ann_map):
                MAP, map_src = a.ann_map, "annotation_MAP"
            elif np.isfinite(sbp) and np.isfinite(dbp):
                MAP, map_src = (sbp + 2 * dbp) / 3, "json_sbp_dbp_formula"
            else:
                MAP, map_src = np.nan, "missing"
        else:
            MAP, map_src = np.nan, "not_available_for_phase"  # the only BP is the intake reading (F2)
        rap = v["RAP"]
        row = dict(common, condition=cond, phase=str(phase).strip(), label_source=src,
                   json_vs_csv_disagree=";".join(disagree) if cond == "baseline" else "",
                   **{k: v[k] for k in FIELDS}, CO=co, co_method=com,
                   SBP=sbp if cond == "baseline" else np.nan, DBP=dbp if cond == "baseline" else np.nan,
                   MAP=MAP, map_source=map_src,
                   CI=co / common["bsa_m2"] if np.isfinite(co) else np.nan,
                   PAPi=(v["PASP"] - v["PADP"]) / rap if np.isfinite(rap) and rap > 0 else np.nan,
                   papi_unstable=bool(np.isfinite(rap) and rap <= 1),
                   CPO_W=MAP * co / 451 if np.isfinite(MAP) and np.isfinite(co) else np.nan)
        if cond == "baseline" and rid in pa_tr.index:
            t = pa_tr.loc[rid]
            row.update(pa_trace_status=t.pa_trace_status, PASP_trace=t.get("pasp_trace"), PADP_trace=t.get("padp_trace"),
                       pa_trace_flags=t.get("pa_trace_flags") if isinstance(t.get("pa_trace_flags"), str) else "",
                       MAP_art_trace=t.get("map_art_trace"))
            dS = row["PASP_trace"] - row["PASP"]; dD = row["PADP_trace"] - row["PADP"]
            row["pa_trace_meta_disagree_gt10"] = bool((np.isfinite(dS) and abs(dS) > 10) or (np.isfinite(dD) and abs(dD) > 10))
        rows.append(row)

lab = pd.DataFrame(rows)
lab["is_primary_label_row"] = lab.is_first_procedure & (lab.condition == "baseline")

# ---- D6: primary CI = dataset thermodilution CI (TDCIL/min/m^2); Mosteller CI kept as sensitivity ----
lab["CI_mosteller"] = lab["CI"]
lab["CI"] = lab["CI_TD_meta"]
lab["ci_source"] = np.where(lab.CI.notna(), "dataset_TDCI", "missing")
# D21: Wang et al. reference definition, used ONLY in S7 (contextual comparison).
# CO = mean(Fick, TD) when both > 0, else whichever exists; CI = that CO / BSA (Mosteller; their BSA formula is unstated).
_both = lab.CO_TD.gt(0) & lab.CO_FICK.gt(0)
lab["CO_wang_ref"] = np.where(_both, (lab.CO_TD + lab.CO_FICK) / 2, np.where(lab.CO_TD.gt(0), lab.CO_TD, np.where(lab.CO_FICK.gt(0), lab.CO_FICK, np.nan)))
lab["CI_wang_ref"] = lab.CO_wang_ref / lab.bsa_m2
lab["co_wang_ref_source"] = np.where(_both, "mean_fick_td", np.where(lab.CO_TD.gt(0), "td_only", np.where(lab.CO_FICK.gt(0), "fick_only", "missing")))

# ---- D11: PA plausibility rule (baseline rows). Metadata primary unless PASP < 15 or PADP <= RAP; then use the
# trace values if the trace PA window passed shape QC (status ok and not dwell_far_from_annotation), else no PAPi.
lab["PAPi_meta_raw"] = lab["PAPi"]
lab["pa_implausible_meta"] = (lab.condition == "baseline") & ((lab.PASP < 15) | (lab.PADP <= lab.RAP))
lab["pa_source"] = np.where(lab.condition == "baseline", "metadata", "RHC_values.csv")
for i, r in lab[lab.pa_implausible_meta].iterrows():
    shape_ok = r.get("pa_trace_status") == "ok" and "dwell_far_from_annotation" not in str(r.get("pa_trace_flags", ""))
    if shape_ok:
        lab.loc[i, ["PASP_used", "PADP_used"]] = [r.PASP_trace, r.PADP_trace]
        lab.loc[i, "pa_source"] = "trace (metadata implausible)"
        lab.loc[i, "PAPi"] = (r.PASP_trace - r.PADP_trace) / r.RAP if r.RAP > 0 else np.nan
    else:
        lab.loc[i, "pa_source"] = "excluded (metadata implausible, trace failed shape QC)"
        lab.loc[i, "PAPi"] = np.nan
lab["PASP_used"] = lab.get("PASP_used", pd.Series(np.nan, index=lab.index)).fillna(lab.PASP)
lab["PADP_used"] = lab.get("PADP_used", pd.Series(np.nan, index=lab.index)).fillna(lab.PADP)
lab["log_PAPi"] = np.log(lab.PAPi.where(lab.PAPi > 0))

# ---- structural exclusions from all analyses (decided before any model fit, blinded to outcomes) ----
# D8: VAD (CO not native cardiac output). D26: complex congenital heart disease with a systemic RV or
# single-ventricle physiology. History screened with the D26 regex below; only TRM145 (d-TGA s/p Mustard) met it.
EXCLUDE_ALL = {"TRM137": "VAD (CO not native cardiac output); D8",
               "TRM145": "complex CHD: d-TGA s/p Mustard atrial switch, systemic RV (subpulmonary ventricle is morphologic LV); D26"}
D26_SCREEN = r"(?i)mustard|senning|fontan|glenn|transposition|TGA|single.?ventric|univentric|hypoplastic|HLHS|systemic (?:RV|right)|norwood|heterotaxy|atresia|DORV|double.?outlet|ccTGA|eisenmenger"
_hit = lab[lab.is_primary_label_row & lab.history.fillna("").str.contains(D26_SCREEN, regex=True)].patient_id.tolist()
assert set(_hit) == {"TRM145"}, f"D26 screen found new candidates: {_hit}"
lab["excluded_all"] = lab.patient_id.isin(list(EXCLUDE_ALL))
lab["exclusion_reason"] = lab.patient_id.map(EXCLUDE_ALL).fillna("")

for _, r in lab[lab.is_primary_label_row].iterrows():
    if r.excluded_all:
        excl.append(dict(record=r.record, stage="labels", target="all", reason=r.exclusion_reason)); continue
    for tgt, need in [("CI", ["CI_TD_meta"]), ("PAPi", ["PASP_used", "PADP_used", "RAP"]), ("CPO_W", ["MAP", "CO"])]:
        if not np.isfinite(r[tgt]):
            miss = [n for n in need if not np.isfinite(r[n])]
            reason = r.pa_source if tgt == "PAPi" and r.pa_source.startswith("excluded") else ("missing " + ",".join(miss) if miss else "RAP <= 0")
            excl.append(dict(record=r.record, stage="labels", target=tgt, reason=reason))
lab.to_csv("labels.csv", index=False)
new = pd.DataFrame(excl, columns=["record", "stage", "target", "reason"])
if Path("exclusions.csv").exists():  # keep rows written by later steps (e.g. stage=ecg from s03)
    old = pd.read_csv("exclusions.csv"); new = pd.concat([new, old[old.stage != "labels"]])
new.to_csv("exclusions.csv", index=False)
p = lab[lab.is_primary_label_row]
print(f"labels.csv: {len(lab)} rows ({(lab.condition=='baseline').sum()} baseline); primary rows {len(p)} patients")
print("co_method:", p.co_method.value_counts().to_dict(), "| map_source:", p.map_source.value_counts().to_dict())
print("json vs csv disagreements:", (p.json_vs_csv_disagree != "").sum(), p[p.json_vs_csv_disagree != ""][["record", "json_vs_csv_disagree"]].values.tolist())
print("papi_unstable:", int(p.papi_unstable.sum()), "| inotrope baseline:", p[p.baseline_on_inotrope == True].record.tolist())
print("IsChallenge vs annot post phase:", pd.crosstab(lab[lab.condition=='baseline'].is_challenge_json, lab[lab.condition=='baseline'].has_post_phase_annot).to_dict())
print("exclusions:", len(excl))
