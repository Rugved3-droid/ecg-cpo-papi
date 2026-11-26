"""A4.2 FT (protocol_addendum_a4.md; secondary, POST HOC): partial fine-tuning of ECGFounder on MIMIC-III development.
Stages 0-4 frozen (cached by f01 in data_raw/fm/mimic_<split>_h4.npy); stages 5-6 + new head trained. Head input =
pooled 1024-d features concatenated with standardised hr_ecg. Huber loss, AdamW (lr 1e-4 stages, 1e-3 head, wd 0.01),
batch 32, one random crop per event per epoch; evaluation = mean prediction over the 12 crops.
Early stopping on a fixed 10% of development patients (patience 4, max 30 epochs), then refit on all development
patients for the selected epoch count and score the test set once. Compared with L2 (m06 GBM on hr_ecg) on the same events.
Usage: .venv/Scripts/python -I scripts/f05_fm_finetune.py [threads]
"""
import sys, json, copy, time, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import torch, torch.nn as nn
import fm_lib as L
from m08_mimic3_test import load, gbm
from f02_fm_mimic import dmae_draws

warnings.filterwarnings("ignore")
SEED = 20261124; MAXEP = 30; PAT = 4; BS = 32


class FT(nn.Module):
    def __init__(s, base):
        super().__init__()
        s.stages = nn.ModuleList([copy.deepcopy(base.stage_list[i]) for i in range(L.SPLIT_STAGE, base.n_stages)])
        s.head = nn.Sequential(nn.Dropout(0.2), nn.Linear(1025, 1))
    def forward(s, h, hr):
        for st in s.stages:
            h = st(h)
        return s.head(torch.cat([h.mean(-1), hr[:, None]], 1)).squeeze(1)


def batches(H, rows, hr, y, rng):
    o = rng.permutation(len(rows))
    for k in range(0, len(o), BS):
        b = o[k:k + BS]; c = rng.integers(0, H.shape[1], len(b))
        yield (torch.from_numpy(np.stack([H[rows[i], c[j]] for j, i in enumerate(b)]).astype(np.float32)),
               torch.from_numpy(hr[b]), torch.from_numpy(y[b]))


def predict(net, H, rows, hr):
    net.eval(); out = np.zeros(len(rows))
    with torch.no_grad():
        for k in range(0, len(rows), 8):
            r = rows[k:k + 8]; x = torch.from_numpy(H[r].astype(np.float32)).reshape(-1, *H.shape[2:])
            h = torch.from_numpy(np.repeat(hr[k:k + 8], H.shape[1]))
            out[k:k + 8] = net(x, h).reshape(len(r), H.shape[1]).mean(1).numpy()
    return out


def train(base, H, rows, hr, y, epochs, val=None, seed=SEED):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    net = FT(base); opt = torch.optim.AdamW([{"params": net.stages.parameters(), "lr": 1e-4}, {"params": net.head.parameters(), "lr": 1e-3}], weight_decay=0.01)
    lossf = nn.HuberLoss(); best, best_ep, hist = np.inf, 0, []
    for ep in range(1, epochs + 1):
        net.train(); t0 = time.time()
        for x, h, t in batches(H, rows, hr, y, rng):
            opt.zero_grad(); l = lossf(net(x, h), t); l.backward(); opt.step()
        if val is not None:
            vr, vhr, vy = val; mae = float(np.mean(np.abs(predict(net, H, vr, vhr) - vy))); hist.append(mae)
            print(f"   epoch {ep}: val MAE (std units) {mae:.4f} ({time.time() - t0:.0f}s)", flush=True)
            if mae < best - 1e-4:
                best, best_ep = mae, ep
            elif ep - best_ep >= PAT:
                break
        else:
            print(f"   epoch {ep}/{epochs} ({time.time() - t0:.0f}s)", flush=True)
    return net, best_ep, hist


if __name__ == "__main__":
    L.require_gate()
    if len(sys.argv) > 1:
        torch.set_num_threads(int(sys.argv[1]))
    base = L.load_model()
    for p in base.parameters():
        p.requires_grad = False
    S = {}
    for split in ["dev", "test"]:
        d = load(split); ids = pd.read_csv(L.RAW / f"mimic_{split}_ids.csv").rename(columns={"id": "event_id"})
        ids["row"] = np.arange(len(ids)); d = d.merge(ids, on="event_id")
        S[split] = (d, np.load(L.RAW / f"mimic_{split}_h4.npy", mmap_mode="r"))
    out, preds = {}, []
    for target, kind in [("CPO", "CO"), ("log(PAPi)", "PAPi"), ("CO", "CO")]:  # amendment A4.0a: CPO and PAPi first
        (dv, Hd), (ts, Ht) = S["dev"], S["test"]
        tr = dv[(dv.kind == kind) & dv.hr_num.notna() & (dv.n_valid_crops > 0) & dv.hr_ecg.notna()].reset_index(drop=True)
        te = ts[(ts.kind == kind) & ts.hr_num.notna() & (ts.n_valid_crops > 0) & ts.hr_ecg.notna()].reset_index(drop=True)
        if target == "CPO":
            tr = tr[tr.abp_mean.between(30, 200)].reset_index(drop=True); te = te[te.abp_mean.between(30, 200)].reset_index(drop=True)
        f = {"CPO": lambda d: d.y.values * d.abp_mean.values / 451, "log(PAPi)": lambda d: np.log(d.y.values), "CO": lambda d: d.y.values}[target]
        y_tr, y_te = f(tr), f(te); mu, sd = y_tr.mean(), y_tr.std(); hm, hs = tr.hr_ecg.mean(), tr.hr_ecg.std()
        z = lambda v: ((v - mu) / sd).astype(np.float32); zh = lambda v: ((v - hm) / hs).astype(np.float32)
        pts = np.array(sorted(tr.patient.unique())); vp = set(np.random.default_rng(SEED).choice(pts, max(1, len(pts) // 10), replace=False))
        iv = tr.patient.isin(vp).values; it = ~iv
        print(f"{target}: early stopping on {iv.sum()} events / {len(vp)} patients", flush=True)
        _, best_ep, hist = train(base, Hd, tr.row.values[it], zh(tr.hr_ecg.values[it]), z(y_tr[it]), MAXEP,
                                 val=(tr.row.values[iv], zh(tr.hr_ecg.values[iv]), z(y_tr[iv])))
        best_ep = max(best_ep, 1); print(f"{target}: selected {best_ep} epochs; refit on all development events", flush=True)
        net, _, _ = train(base, Hd, tr.row.values, zh(tr.hr_ecg.values), z(y_tr), best_ep)
        p_ft = predict(net, Ht, te.row.values, zh(te.hr_ecg.values)) * sd + mu
        p_l2 = gbm().fit(tr[["hr_ecg"]].values, y_tr).predict(te[["hr_ecg"]].values)
        te = te.assign(_y=y_te); d = dmae_draws(te, p_ft, p_l2, np.random.default_rng(SEED + 2))
        out[target] = dict(contrast="FT vs L2 HR ECG (same events)", metric="MAE improvement",
                           delta=float(np.mean(np.abs(p_l2 - y_te)) - np.mean(np.abs(p_ft - y_te))),
                           lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)), p_boot=L.boot_p(d),
                           MAE_FT=float(np.mean(np.abs(p_ft - y_te))), MAE_L2=float(np.mean(np.abs(p_l2 - y_te))),
                           n_events=len(te), n_patients=int(te.patient.nunique()), epochs=best_ep, val_history=hist)
        preds.append(pd.DataFrame(dict(target=target, event_id=te.event_id, patient=te.patient, y=y_te, FT=p_ft, L2=p_l2)))
        print(target, json.dumps({k: v for k, v in out[target].items() if k != "val_history"}), flush=True)
    json.dump(out, open(L.OUT / "mimic_finetune.json", "w"), indent=1); pd.concat(preds).to_csv(L.OUT / "mimic_finetune_predictions.csv", index=False)
