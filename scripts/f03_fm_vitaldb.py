"""A4.2-A4.4 VitalDB (protocol_addendum_a4.md; POST HOC). Past-only centering exactly as A2.1/A3.1 (v06 machinery);
FM32 PCs are predictors centered like every other predictor. Same GBM learner, leave-one-case-out.
Amendment A4.0a: P3 = CPO change-MAE improvement, P4 = log(PAPi) change-MAE improvement, both T+HR+FM vs T
(3-anchor baseline); CO secondary. Positive only if also shown with the 6-anchor baseline and 15-min direction accuracy
vs T is not worse (upper bound >= 0).
Usage: .venv/Scripts/python -I scripts/f03_fm_vitaldb.py
"""
import sys, json, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import fm_lib as L
import v06_vitaldb_realtime as R6
import v02_vitaldb_models as V
from v09_vitaldb_a3 import chg15, boot_pair

warnings.filterwarnings("ignore")
R6.MODELS.update({"T+HR+FM": ["t_s", "hr_ecg"] + L.FM32, "T+FM": ["t_s"] + L.FM32})
BASE = ["T", "T+HR", "T+FM", "T+HR+FM"]
_LOG = [False]; _dir = R6.direction


def _direction(df, p, lag=3, thr=0.10):
    """log targets: |change| >= 0.10 log units (about 10% relative) instead of 10% of the log-scale baseline"""
    return _dir(df.assign(_base_y=1.0) if _LOG[0] else df, p, lag, thr)


R6.direction = _direction
PAIRS = [("T+HR+FM", "T"), ("T+HR+FM", "T+HR"), ("T+FM", "T")]


def contrasts(rows, BS, P, df, DIR, label, rng):
    out = []
    ids = pd.unique(df.caseid); C15 = {m: chg15(df, P[m]) for m in P}
    for a, b in PAIRS:
        cr = R6.contrast(BS, a, b, rows, label, DIR, rng)
        next(r for r in cr if r["metric"] == "MAE (improvement)")["p_boot"] = L.boot_p(BS[b]["MAE"] - BS[a]["MAE"])
        out += cr
        ea, eb = C15[a].rename(columns={"err": "v"}), C15[b].rename(columns={"err": "v"})
        bd = -boot_pair(ids, ea, eb, rng)
        out.append(dict(target=label, contrast=f"{a} vs {b}", metric="chg15_MAE (improvement)", delta=eb.v.mean() - ea.v.mean(),
                        lo=np.percentile(bd, 2.5), hi=np.percentile(bd, 97.5)))
    return out


def pick(K, label, contrast, metric):
    r = K[(K.target == label) & (K.contrast == contrast) & (K.metric == metric)].iloc[0]
    return {k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in r.items() if pd.notna(v)}


if __name__ == "__main__":
    L.require_gate()
    C = pd.read_csv("outputs/vitaldb/cohort.csv"); ids = set(C.caseid[C.role == "analysis"])
    D = pd.concat([pd.read_csv(f) for f in Path("outputs/vitaldb/cases").glob("*.csv") if int(f.stem) in ids], ignore_index=True)
    Z = pd.read_csv(L.OUT / "vitaldb_fm32.csv"); Z[["caseid", "t_s"]] = Z.id.str.split("_", expand=True).astype(int)
    D = D.merge(Z.drop(columns=["id", "n_valid_crops"]), on=["caseid", "t_s"], how="left")
    assert D.loc[D.ecg_ok == 1, L.FM32[0]].notna().mean() > 0.95, "FM missing for >5% of ecg_ok anchors"
    D["log_papi"] = np.log(D.papi); D["cpo"] = D.co * D.mbp_lab / 451
    rng = np.random.default_rng(V.SEED); R, K = [], []
    plan = [(f"{t} baseline={nb}", col, nb, BASE, True) for t, col in [("CPO", "cpo"), ("log(PAPi)", "log_papi"), ("CO", "co")] for nb in (3, 6)]
    for label, col, nb, models, dirn in plan:
        R6.NB = nb; _LOG[0] = label.startswith("log")
        rows, BS, P, df, DIR = R6.run(D, label, col, models, rng, dirn=dirn); R += rows
        if dirn:
            K += contrasts(rows, BS, P, df, DIR, label, rng)
        else:
            for a, b in PAIRS:
                K += R6.contrast(BS, a, b, rows, label)
    R6.NB = 3; _LOG[0] = False  # positive reference arm (A2.1), abp_ok anchors
    rows, BS, P, df, DIR = R6.run(D, "CO abp_ok baseline=3", "co", ["T+HR", "T+HR+FM", "T+HR+ABP"], rng, dirn=True); R += rows
    for a, b in [("T+HR+FM", "T+HR"), ("T+HR+ABP", "T+HR")]:
        K += R6.contrast(BS, a, b, rows, "CO abp_ok baseline=3", DIR, rng)
    # full-case centering (uses future information; prespecified-style)
    V.MODELS.update({"T": (["t_s"], "gbm"), "T+HR": (["t_s", "hr_ecg"], "gbm"), "T+HR+FM": (["t_s", "hr_ecg"] + L.FM32, "gbm"),
                     "T+FM": (["t_s"] + L.FM32, "gbm")})
    rows, bs = V.run_target(D, "CO full-case", "co", BASE, rng)
    rr = {r["model"]: r["trend_r"] for r in rows}
    for a, b in PAIRS:
        o, lo, hi, p = V.delta(bs, a, b, rr[a], rr[b]); K.append(dict(target="CO full-case", contrast=f"{a} vs {b}", metric="trend_r", delta=o, lo=lo, hi=hi, p_boot=p))
    R += [dict(target=r["target"], model=r["model"], n_cases=r["n_cases"], n_anchors=r["n_anchors"], change_r=r["trend_r"],
               change_r_lo=r["r_lo"], change_r_hi=r["r_hi"], median_patient_r=r["median_patient_r"]) for r in rows]
    R, K = pd.DataFrame(R), pd.DataFrame(K)
    R.to_csv(L.OUT / "vitaldb_results.csv", index=False); K.to_csv(L.OUT / "vitaldb_contrasts.csv", index=False)
    J = {}
    for key, t in [("P3", "CPO"), ("P4", "log(PAPi)"), ("CO_secondary", "CO")]:
        J[key] = dict(primary=pick(K, f"{t} baseline=3", "T+HR+FM vs T", "MAE (improvement)"),
                      check_6anchor=pick(K, f"{t} baseline=6", "T+HR+FM vs T", "MAE (improvement)"),
                      check_direction=pick(K, f"{t} baseline=3", "T+HR+FM vs T", "direction_acc"))
    json.dump(J, open(L.OUT / "vitaldb_primary.json", "w"), indent=1)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print("A4 VitalDB (post hoc)\n"); print(R.round(3).to_string(index=False)); print(); print(K.round(4).to_string(index=False))
    for k, v in J.items():
        print(f"\n{k}:", v)
