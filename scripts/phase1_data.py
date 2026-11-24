"""Phase 1 data: cohorts, targets and feature sets exactly as protocol v1.0 §1-§3 and §7 (D26-D31)."""
import numpy as np
import pandas as pd

B_COLS = ["hr_bpm", "age", "male", "vpaced"]
E_ECG = ["pr_ms", "qrs_ms", "qtc_bazett_ms", "qtc_fridericia_ms", "axis_deg", "v1_r_mV", "v1_s_mV", "log_v1_rs",
         "p_amp_II_mV", "qrs_ptp_I_mV", "qrs_ptp_II_mV", "qrs_ptp_V1_mV", "rhythm_sinus"]
E2_ECG = ["pr_ms", "qrs_ms", "qtc_bazett_ms", "qtc_fridericia_ms", "p_amp_II_mV", "qrs_ptp_II_mV", "rhythm_sinus"]
FEATS = {"B": B_COLS, "E": B_COLS + E_ECG, "E2": B_COLS + E2_ECG}
BINARY = {"male", "vpaced", "rhythm_sinus"}

# target name -> (column, threshold or None). Binary targets are "column < threshold".
TARGETS = {"CI<2.2": ("CI", 2.2), "log(PAPi)": ("log_PAPi", None), "CPO<0.8": ("CPO_W", 0.8),
           "CPO": ("CPO_W", None), "CI<1.8": ("CI", 1.8), "CI": ("CI", None)}
PRIMARY = ["CI<2.2", "log(PAPi)"]


def load():
    lab = pd.read_csv("labels.csv"); feat = pd.read_csv("ecg_features.csv"); ov = pd.read_csv("overread_derived.csv")
    d = lab[lab.is_primary_label_row & ~lab.excluded_all].merge(feat, on=["patient_id", "record"], how="left")
    d = d.merge(ov[["record", "vpaced", "vpaced_sens", "rhythm_sinus", "paced_overread"]], on="record", how="left")
    d["in_primary_set"] = d.in_primary_set.fillna(False).astype(bool); d["in_leadII_set"] = d.in_leadII_set.fillna(False).astype(bool)
    assert d.sex.isin(["Male", "Female"]).all()
    d["male"] = (d.sex == "Male").astype(float)
    d["log_v1_rs"] = np.log(d.v1_rs_ratio)  # v1_rs_ratio is NaN when S < 0.01 mV (s03)
    for c in ["vpaced", "vpaced_sens", "rhythm_sinus"]:
        d.loc[d.in_leadII_set, c] = d.loc[d.in_leadII_set, c].astype(float)
    # S8: TRM246 raw metadata PA values (no D11 override)
    d["log_PAPi_S8"] = d.log_PAPi
    m = d.patient_id.eq("TRM246"); d.loc[m, "log_PAPi_S8"] = np.log(d.loc[m, "PAPi_meta_raw"])
    return d


def zhao_fail_primary(d):
    """Patients in the primary cohort with no window passing template-r QC on I, II, V1 AND zhao2018 != Unacceptable on all three (D7/D31.3)."""
    z = pd.read_csv("ecg_windows.csv")
    ok = z.I_pass.fillna(False).astype(bool) & z.II_pass.fillna(False).astype(bool) & z.V1_pass.fillna(False).astype(bool)
    for c in ["I", "II", "V1"]:
        ok &= z[f"{c}_zhao2018"] != "Unacceptable"
    okP = set(z[ok].record)
    return sorted(set(d[d.in_primary_set].patient_id) - set(d[d.in_primary_set & d.record.isin(okP)].patient_id))


def design_matrix(df, model, vpaced_col="vpaced"):
    """Return X (n x p float with NaN), continuous mask, column names. Missing indicators for any predictor with
    missing values in this sample (§3 + D31.1)."""
    cols = FEATS[model]
    X = df[[vpaced_col if c == "vpaced" else c for c in cols]].astype(float).copy(); X.columns = cols
    names, mats, cont = [], [], []
    for c in cols:
        names.append(c); mats.append(X[c].values); cont.append(c not in BINARY)
    for c in cols:
        if X[c].isna().any():
            assert c not in BINARY, c
            names.append(c + "_missing"); mats.append(X[c].isna().astype(float).values); cont.append(False)
    return np.column_stack(mats), np.array(cont), names


def target(df, name, col_override=None):
    col, thr = TARGETS[name]
    col = col_override or col
    v = df[col].astype(float).values
    keep = np.isfinite(v)
    y = (v < thr).astype(float) if thr is not None else v
    return keep, y, thr is not None
