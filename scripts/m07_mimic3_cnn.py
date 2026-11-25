"""MIMIC-III DEV only: 1-D residual CNN on raw ECG (primary lead = II, or I+III, or best available; + second lead).
Same patient-grouped 5-fold split as m06 (GroupKFold shuffle, seed 20261124). Inside each fold, 10% of the
training patients are held out for early stopping. Training: random 30 s crops; evaluation: mean over 4 crops.
Targets: CO (L/min) and log(PAPi), standardised on the training fold. Huber loss, AdamW.
Cache: data_raw/mimic3_windows/dev_ecg.npy (float16 memmap, N x 2 x 15000), built on first run.
Usage: .venv/Scripts/python -I scripts/m07_mimic3_cnn.py [epochs] [max_events]
Output: outputs/mimic3/dev_cnn_predictions.csv (+ metrics printed with the m06 metric code)
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import torch, torch.nn as nn
from sklearn.model_selection import GroupKFold

torch.set_num_threads(3)
SEED = 20261124; OUT = Path("outputs/mimic3"); WIN = 15000; CROP = 3750
CACHE = Path("data_raw/mimic3_windows/dev_ecg.npy"); CIDX = Path("data_raw/mimic3_windows/dev_ecg_ids.npy")
PRIMARY = ["I", "III", "AVF", "V", "MCL1", "MCL", "AVL", "AVR"]
SECOND = ["V", "MCL1", "MCL", "V1", "V2", "V5", "AVF", "I", "III", "AVL", "AVR"]


def leads(sig, names):
    names = list(names); sig = sig.astype(np.float32)
    good = lambda n: n in names and np.isnan(sig[:, names.index(n)]).mean() < 0.2
    col = lambda n: np.nan_to_num(sig[:, names.index(n)])
    if good("II"):
        a, src = col("II"), "II"
    elif good("I") and good("III"):
        a, src = col("I") + col("III"), "I+III"
    else:
        src = next((n for n in PRIMARY if good(n)), None)
        if src is None:
            return None
        a = col(src)
    l2 = next((n for n in SECOND if good(n) and n != src), None)
    b = col(l2) if l2 else np.zeros_like(a)
    x = np.stack([a, b]); x = x - np.median(x, 1, keepdims=True)
    return np.clip(x, -5, 5)


def build_cache(E):
    from m04_mimic3_windows import key
    ids, arr = [], []
    mm = np.lib.format.open_memmap(CACHE.with_suffix(".tmp.npy"), "w+", np.float16, (len(E), 2, WIN))
    k = 0
    for e in E.itertuples():
        f = Path(f"data_raw/mimic3_windows/dev/{key(e)}.npz")
        if not f.exists():
            continue
        z = np.load(f); x = leads(z["sig"], z["names"])
        if x is None or x.shape[1] != WIN:
            continue
        mm[k] = x.astype(np.float16); ids.append(e.event_id); k += 1
    mm.flush(); del mm
    full = np.load(CACHE.with_suffix(".tmp.npy"), mmap_mode="r")
    out = np.lib.format.open_memmap(CACHE, "w+", np.float16, (k, 2, WIN)); out[:] = full[:k]; out.flush(); del out, full
    CACHE.with_suffix(".tmp.npy").unlink(); np.save(CIDX, np.array(ids))


class Block(nn.Module):
    def __init__(s, ci, co, stride):
        super().__init__()
        s.c1 = nn.Conv1d(ci, co, 7, stride, 3, bias=False); s.b1 = nn.BatchNorm1d(co)
        s.c2 = nn.Conv1d(co, co, 7, 1, 3, bias=False); s.b2 = nn.BatchNorm1d(co)
        s.sk = nn.Sequential(nn.Conv1d(ci, co, 1, stride, bias=False), nn.BatchNorm1d(co))
    def forward(s, x):
        return torch.relu(s.b2(s.c2(torch.relu(s.b1(s.c1(x))))) + s.sk(x))


class Net(nn.Module):
    def __init__(s):
        super().__init__()
        s.stem = nn.Sequential(nn.Conv1d(2, 32, 15, 2, 7, bias=False), nn.BatchNorm1d(32), nn.ReLU())
        s.body = nn.Sequential(Block(32, 32, 2), Block(32, 64, 2), Block(64, 64, 2), Block(64, 128, 2), Block(128, 128, 2))
        s.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(256, 1))
    def forward(s, x):
        h = s.body(s.stem(x)); return s.head(torch.cat([h.mean(-1), h.amax(-1)], 1)).squeeze(1)


def crops(X, idx, rng, n=1):
    st = rng.integers(0, WIN - CROP, (len(idx), n))
    return np.stack([[X[i, :, s:s + CROP] for s in row] for i, row in zip(idx, st)]).astype(np.float32)


def predict(net, X, idx):
    net.eval(); out = []
    with torch.no_grad():
        for b in range(0, len(idx), 64):
            ii = idx[b:b + 64]
            starts = np.linspace(0, WIN - CROP, 4).astype(int)
            xb = np.stack([X[ii][:, :, s:s + CROP] for s in starts], 1).astype(np.float32)  # B x 4 x 2 x CROP
            p = net(torch.from_numpy(xb.reshape(-1, 2, CROP))).view(len(ii), 4).mean(1)
            out.append(p.numpy())
    return np.concatenate(out)


def train_fold(X, y, tr, va, epochs, rng):
    torch.manual_seed(SEED)
    net = Net(); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=epochs * (len(tr) // 64 + 1))
    best, best_state, bad = np.inf, None, 0
    for ep in range(epochs):
        net.train(); perm = rng.permutation(tr)
        for b in range(0, len(perm), 64):
            ii = np.sort(perm[b:b + 64])
            xb = torch.from_numpy(crops(X, ii, rng)[:, 0]); yb = torch.from_numpy(y[ii].astype(np.float32))
            loss = nn.functional.huber_loss(net(xb), yb); opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        v = np.mean(np.abs(predict(net, X, va) - y[va]))
        if v < best:
            best, best_state, bad = v, {k: t.clone() for k, t in net.state_dict().items()}, 0
        else:
            bad += 1
        print(f"    epoch {ep + 1} val MAE(z) {v:.3f}", flush=True)
        if bad >= 4:
            break
    net.load_state_dict(best_state); return net


if __name__ == "__main__":
    epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    E = pd.read_csv(OUT / "dev_events.csv")
    if not CACHE.exists():
        t = time.time(); build_cache(E); print(f"cache built {time.time() - t:.0f}s", flush=True)
    X = np.load(CACHE, mmap_mode="r"); ids = np.load(CIDX)
    M = pd.DataFrame({"event_id": ids, "row": np.arange(len(ids))}).merge(E, on="event_id")
    if len(sys.argv) > 2:
        M = M.sample(min(int(sys.argv[2]), len(M)), random_state=SEED)
    rng = np.random.default_rng(SEED); res = []
    for target, kind, tf in [("CO", "CO", lambda v: v), ("log(PAPi)", "PAPi", np.log)]:
        df = M[M.kind == kind].reset_index(drop=True); yraw = tf(df.y.values); g = df.patient.values
        rows = df.row.values; p = np.full(len(df), np.nan)
        for f, (tr, te) in enumerate(GroupKFold(5, shuffle=True, random_state=SEED).split(df, yraw, g)):
            pts = np.unique(g[tr]); vp = set(np.random.default_rng(SEED + f).choice(pts, max(1, len(pts) // 10), replace=False))
            va = tr[np.isin(g[tr], list(vp))]; tr2 = tr[~np.isin(g[tr], list(vp))]
            mu, sd = yraw[tr2].mean(), yraw[tr2].std()
            yz = np.zeros(len(X), np.float32); yz[rows] = (yraw - mu) / sd
            print(f"{target} fold {f + 1}: train {len(tr2)} val {len(va)} test {len(te)}", flush=True)
            net = train_fold(X, yz, rows[tr2], rows[va], epochs, rng)
            p[te] = predict(net, X, rows[te]) * sd + mu
        res.append(pd.DataFrame(dict(target=target, model="CNN", event_id=df.event_id, patient=df.patient, y=yraw, pred=p)))
    P = pd.concat(res); P.to_csv(OUT / "dev_cnn_predictions.csv", index=False)
    from scipy.stats import spearmanr
    for t, q in P.groupby("target"):
        d = q.pred - q.y
        print(t, f"n={len(q)} pts={q.patient.nunique()} MAE={np.mean(np.abs(d)):.3f} R2={1 - np.sum(d**2) / np.sum((q.y - q.y.mean())**2):.3f} "
                 f"spearman={spearmanr(q.y, q.pred)[0]:.3f}" + (f" pct_err={196 * d.std() / q.y.mean():.1f}" if t == "CO" else ""))
