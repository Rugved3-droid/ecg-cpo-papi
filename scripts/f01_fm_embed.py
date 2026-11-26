"""A4.0-A4.1 (protocol_addendum_a4.md): ECGFounder embeddings for all cohorts, MIMIC-dev PCA, label-free sanity gate.
Reads ECG windows and the predictor hr_ecg only; no CO / CPO / PAPi / CI label is read.
Steps (each resumable; finished outputs are skipped):
  mimic_dev, mimic_test : data_raw/mimic3_windows/<split>/<key>.npz, lead per m07.leads, 125 Hz -> 500 Hz, 12 crops
                          + stage-4 cache for FT (data_raw/fm/mimic_<split>_h4.npy, float16, n x 12 x 400 x 79)
  vitaldb               : data_raw/vitaldb_windows/<caseid>.npz (f00), 12 crops
  scg                   : ecg_segments/<patient>.npz, lead II, 3 stored 10-s windows
  pca                   : standardise + PCA(32) fit on MIMIC dev embeddings only, applied to all
  gate                  : ridge hr_ecg ~ FM32, MIMIC dev grouped 5-fold and VitalDB leave-one-case-out; PASS if R2 >= 0.50 both
Outputs: data_raw/fm/<cohort>_emb.npy (+ _probs.npy), outputs/fm/<cohort>_fm32.csv, outputs/fm/pca_mimic_dev.npz,
         outputs/fm/sanity_gate.json
Usage: .venv/Scripts/python -I scripts/f01_fm_embed.py [step ...]   (default: all steps in order)
"""
import sys, json, time, warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
import fm_lib as L

warnings.filterwarnings("ignore")
SEED = 20261124; NCROP = 12
L.OUT.mkdir(parents=True, exist_ok=True); L.RAW.mkdir(parents=True, exist_ok=True)


def selfcheck(m):
    import torch
    x = torch.randn(2, 1, 5000)
    with torch.no_grad():
        a = m(x); b = m.dense(L.upper(m, L.lower(m, x)))
    assert torch.allclose(a, b, atol=1e-4), "split forward differs from Net1D.forward"


def run_items(m, name, items, loader, want_h=False):
    """items: list of ids; loader(id) -> (signal 1-D or (k, 5000) pre-cut, fs) or None. Saves emb/probs (+h4)."""
    fe, fp = L.RAW / f"{name}_emb.npy", L.RAW / f"{name}_probs.npy"
    if fe.exists():
        print(f"{name}: exists, skipped"); return
    n = len(items); E = np.full((n, 1024), np.nan, np.float32); P = np.full((n, 150), np.nan, np.float32)
    nval = np.zeros(n, np.int16)
    if want_h:
        import torch
        with torch.no_grad():
            hs = tuple(L.lower(m, torch.zeros(1, 1, L.CROP)).shape[1:])
        H = np.lib.format.open_memmap(L.RAW / f"{name}_h4.tmp.npy", "w+", np.float16, (n, NCROP) + hs)
    else:
        H = None
    t0 = time.time()
    for i, it in enumerate(items):
        got = loader(it)
        if got is not None:
            sig, fs = got
            if sig.ndim == 1:
                C, ok = L.crops(sig, fs)
            else:
                Cs = [L.crops(s, fs) for s in sig]; C = np.concatenate([c for c, _ in Cs]); ok = np.concatenate([o for _, o in Cs])
            if ok.any():
                f, p, h = L.embed(m, C, want_h)
                E[i] = f[ok].mean(0); P[i] = p[ok].mean(0); nval[i] = ok.sum()
                if want_h:
                    H[i, :len(h)] = h[:NCROP]
        if (i + 1) % 200 == 0 or i + 1 == n:
            el = time.time() - t0; print(f"{name}: {i + 1}/{n}  {el / 60:.1f} min, eta {el / (i + 1) * (n - i - 1) / 60:.0f} min", flush=True)
    if want_h:
        H.flush(); del H; (L.RAW / f"{name}_h4.tmp.npy").replace(L.RAW / f"{name}_h4.npy")
    pd.DataFrame(dict(id=items, n_valid_crops=nval)).to_csv(L.RAW / f"{name}_ids.csv", index=False)
    np.save(fp, P); np.save(fe, E)


def mimic(m, split):
    from m04_mimic3_windows import key
    from m07_mimic3_cnn import leads
    E = pd.read_csv(f"outputs/mimic3/{split}_events.csv")
    keys = {e.event_id: key(e) for e in E.itertuples()}

    def load(eid):
        f = Path(f"data_raw/mimic3_windows/{split}/{keys[eid]}.npz")
        if not f.exists():
            return None
        z = np.load(f); x = leads(z["sig"], z["names"])
        return None if x is None else (x[0], int(z["fs"]))
    run_items(m, f"mimic_{split}", E.event_id.tolist(), load, want_h=True)


def vitaldb(m):
    files = sorted(Path("data_raw/vitaldb_windows").glob("*.npz"), key=lambda p: int(p.stem))
    assert len(files) == 62, f"expected 62 cached VitalDB analysis cases (run f00), found {len(files)}"
    where = {f"{int(f.stem)}_{int(t)}": (int(f.stem), k) for f in files for k, t in enumerate(np.load(f)["t_s"])}
    cache = {}

    def load(s):
        c, k = where[s]
        if c not in cache:
            cache.clear(); cache[c] = np.load(f"data_raw/vitaldb_windows/{c}.npz")["ecg"]
        return cache[c][k].astype(np.float32), 500
    run_items(m, "vitaldb", list(where), load)


def scg(m):
    files = sorted(Path("ecg_segments").glob("*.npz"))

    def load(pid):
        z = np.load(f"ecg_segments/{pid}.npz"); li = list(z["leads"]).index("II"); assert int(z["fs"]) == 500
        return z["windows"][:, li, :].astype(np.float32), 500
    run_items(m, "scg", [f.stem for f in files], load)


def pca():
    from sklearn.preprocessing import StandardScaler
    from sklearn.decomposition import PCA
    E = np.load(L.RAW / "mimic_dev_emb.npy"); ok = np.isfinite(E).all(1)
    sc = StandardScaler().fit(E[ok]); pc = PCA(32, random_state=SEED).fit(sc.transform(E[ok]))
    np.savez(L.OUT / "pca_mimic_dev.npz", mean=sc.mean_, scale=sc.scale_, components=pc.components_, evr=pc.explained_variance_ratio_)
    print(f"PCA on {ok.sum()} MIMIC dev windows; variance explained by 32 PCs: {pc.explained_variance_ratio_.sum():.3f}")
    for name in ["mimic_dev", "mimic_test", "vitaldb", "scg"]:
        E = np.load(L.RAW / f"{name}_emb.npy"); ids = pd.read_csv(L.RAW / f"{name}_ids.csv")
        Z = pc.transform(sc.transform(np.nan_to_num(E))); Z[~np.isfinite(E).all(1)] = np.nan
        D = pd.concat([ids, pd.DataFrame(Z, columns=[f"fm{k + 1}" for k in range(32)])], axis=1)
        D.to_csv(L.OUT / f"{name}_fm32.csv", index=False); print(f"{name}: {len(D)} rows, {np.isfinite(Z).all(1).sum()} with embedding")


def gate():
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
    FM = [f"fm{k + 1}" for k in range(32)]
    res = {}
    F = pd.read_csv("outputs/mimic3/dev_features.csv", usecols=["event_id", "hr_ecg"])
    Ev = pd.read_csv("outputs/mimic3/dev_events.csv", usecols=["event_id", "patient"])
    Z = pd.read_csv(L.OUT / "mimic_dev_fm32.csv").rename(columns={"id": "event_id"}).merge(F, on="event_id").merge(Ev, on="event_id")
    Z = Z[np.isfinite(Z[FM + ["hr_ecg"]]).all(1)]
    p = np.full(len(Z), np.nan)
    for tr, te in GroupKFold(5, shuffle=True, random_state=SEED).split(Z, groups=Z.patient):
        p[te] = Ridge(1.0).fit(Z[FM].values[tr], Z.hr_ecg.values[tr]).predict(Z[FM].values[te])
    res["mimic_dev_R2"] = float(1 - np.mean((p - Z.hr_ecg) ** 2) / np.var(Z.hr_ecg)); res["mimic_dev_n"] = len(Z)
    V = pd.read_csv(L.OUT / "vitaldb_fm32.csv"); V[["caseid", "t_s"]] = V.id.str.split("_", expand=True).astype(int)
    H = pd.concat([pd.read_csv(f"outputs/vitaldb/cases/{c}.csv", usecols=["caseid", "t_s", "hr_ecg"]) for c in V.caseid.unique()])
    V = V.merge(H, on=["caseid", "t_s"]); V = V[np.isfinite(V[FM + ["hr_ecg"]]).all(1)]
    p = np.full(len(V), np.nan)
    for tr, te in LeaveOneGroupOut().split(V, groups=V.caseid):
        p[te] = Ridge(1.0).fit(V[FM].values[tr], V.hr_ecg.values[tr]).predict(V[FM].values[te])
    res["vitaldb_R2"] = float(1 - np.mean((p - V.hr_ecg) ** 2) / np.var(V.hr_ecg)); res["vitaldb_n"] = len(V)
    res["threshold"] = 0.50; res["status"] = "PASS" if min(res["mimic_dev_R2"], res["vitaldb_R2"]) >= 0.50 else "FAIL"
    json.dump(res, open(L.OUT / "sanity_gate.json", "w"), indent=1); print("A4.1 sanity gate:", res)


if __name__ == "__main__":
    steps = sys.argv[1:] or ["mimic_dev", "mimic_test", "vitaldb", "scg", "pca", "gate"]
    m = None
    for s in steps:
        if s in ("mimic_dev", "mimic_test", "vitaldb", "scg") and m is None:
            m = L.load_model(); selfcheck(m); print("encoder loaded, hash verified, split forward verified")
        {"mimic_dev": lambda: mimic(m, "dev"), "mimic_test": lambda: mimic(m, "test"), "vitaldb": lambda: vitaldb(m),
         "scg": lambda: scg(m), "pca": pca, "gate": gate}[s]()
