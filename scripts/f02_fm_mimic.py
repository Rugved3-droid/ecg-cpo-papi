"""A4.2-A4.4 MIMIC-III (protocol_addendum_a4.md; POST HOC; disclosed reanalysis of the unlocked test set).
Same learner as the A2.2 ladder (m06 GBM), trained on all development events, scored once on test.
Models: L1 HR monitor, L2 HR ECG, L4 full ECG, L2+FM (hr_ecg + FM32), L4+FM.
Amendment A4.0a: P1 = CPO MAE improvement (W), P2 = log(PAPi) MAE improvement, both L2+FM vs L2; CO secondary.
CPO = CO x monitor mean arterial pressure / 451, CO events with ABP mean 30-200 mmHg.
Leakage illustration: dev-only random 5-fold vs patient-grouped 5-fold R2 of L2+FM for CO.
Usage: .venv/Scripts/python -I scripts/f02_fm_mimic.py
"""
import sys, json, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from sklearn.model_selection import KFold, GroupKFold
import fm_lib as L
from m08_mimic3_test import ECG, gbm, load
from m09_mimic3_ladder import predict, evaluate

warnings.filterwarnings("ignore")
SEED = 20261124; NB = 2000
MODELS = {"L1 HR monitor": ["hr_num"], "L2 HR ECG": ["hr_ecg"], "L4 full ECG": ECG,
          "L2+FM": ["hr_ecg"] + L.FM32, "L4+FM": ECG + L.FM32}
PAIRS = [("L2+FM", "L2 HR ECG"), ("L4+FM", "L4 full ECG"), ("L2+FM", "L1 HR monitor")]


def with_fm(split):
    d = load(split); z = pd.read_csv(L.OUT / f"mimic_{split}_fm32.csv").rename(columns={"id": "event_id"})
    return d.merge(z, on="event_id", how="left")


def dmae_draws(te, pa, pb, rng):
    pt, y = te.patient.values, te._y.values
    s = pd.DataFrame(dict(pt=pt, a=np.abs(pa - y), b=np.abs(pb - y))).groupby("pt").agg(a=("a", "sum"), b=("b", "sum"), n=("a", "size")).values
    idx = rng.integers(0, len(s), (NB, len(s))); g = s[idx]
    return (g[..., 1].sum(1) - g[..., 0].sum(1)) / g[..., 2].sum(1)


if __name__ == "__main__":
    L.require_gate()
    dev, test = with_fm("dev"), with_fm("test")
    assert not set(dev.patient) & set(test.patient)
    rng = np.random.default_rng(SEED); R, K, PR, prim = [], [], [], {}
    for target, kind in [("CPO", "CO"), ("log(PAPi)", "PAPi"), ("CO", "CO")]:
        tr = dev[(dev.kind == kind) & dev.hr_num.notna()].copy(); te = test[(test.kind == kind) & test.hr_num.notna()].copy()
        if target == "CPO":
            tr = tr[tr.abp_mean.between(30, 200)].copy(); te = te[te.abp_mean.between(30, 200)].copy()
        f = {"CPO": lambda d: d.y.values * d.abp_mean.values / 451, "log(PAPi)": lambda d: np.log(d.y.values), "CO": lambda d: d.y.values}[target]
        tr["_y"] = f(tr); te["_y"] = f(te)
        P = {n: predict(tr, te, c) for n, c in MODELS.items()}
        r, c = evaluate(te, P, list(MODELS), PAIRS, f"{target} A4", rng); R += r; K += c
        d = dmae_draws(te, P["L2+FM"], P["L2 HR ECG"], np.random.default_rng(SEED + 1))
        obs = np.mean(np.abs(P["L2 HR ECG"] - te._y)) - np.mean(np.abs(P["L2+FM"] - te._y))
        prim[target] = dict(contrast="L2+FM vs L2 HR ECG", metric="MAE improvement", delta=float(obs),
                            lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)), p_boot=L.boot_p(d),
                            n_events=len(te), n_patients=int(te.patient.nunique()))
        for n in MODELS:
            PR.append(pd.DataFrame(dict(target=target, model=n, event_id=te.event_id, patient=te.patient, y=te._y, pred=P[n])))
    # leakage illustration (dev only)
    co = dev[(dev.kind == "CO") & dev.hr_num.notna()].copy(); co["_y"] = co.y
    X, y = co[MODELS["L2+FM"]].values.astype(float), co._y.values; lk = {}
    for name, sp in [("random 5-fold", KFold(5, shuffle=True, random_state=SEED).split(X)),
                     ("patient-grouped 5-fold", GroupKFold(5, shuffle=True, random_state=SEED).split(X, groups=co.patient))]:
        p = np.full(len(y), np.nan)
        for a, b in sp:
            p[b] = gbm().fit(X[a], y[a]).predict(X[b])
        lk[name] = float(1 - np.mean((p - y) ** 2) / np.var(y))
    R, K = pd.DataFrame(R), pd.DataFrame(K)
    R.to_csv(L.OUT / "mimic_results.csv", index=False); K.to_csv(L.OUT / "mimic_contrasts.csv", index=False)
    pd.concat(PR).to_csv(L.OUT / "mimic_test_predictions.csv", index=False)
    json.dump(dict(P1=prim["CPO"], P2=prim["log(PAPi)"], CO_secondary=prim["CO"], leakage_R2_CO_L2FM=lk), open(L.OUT / "mimic_primary.json", "w"), indent=1)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print("A4 MIMIC-III (post hoc; unlocked test set reanalysis)\n"); print(R.round(3).to_string(index=False)); print(); print(K.round(4).to_string(index=False))
    print("\nP1 CPO:", json.dumps(prim["CPO"])); print("P2 log(PAPi):", json.dumps(prim["log(PAPi)"])); print("CO (secondary):", json.dumps(prim["CO"]))
    print("leakage R2 (dev, CO, L2+FM):", lk)
