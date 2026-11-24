"""Phase 1 permutation tests (protocol v1.0 §5, D31.2): 1,000 label shuffles, full nested pipeline re-run each time.
Scope: B, E, E2 x 6 targets in the primary cohort; B, E2 x 6 targets in the lead II cohort.
Statistic: AUROC (binary) / MAE (continuous); rho from the same shuffles. The same 1,000 permutations (seed 20261121)
are used for every model within a (cohort, target), so models are compared on identical shuffles.
Outputs: outputs/phase1/perm/<cohort>__<target>__<model>.npz (resumable: finished jobs are skipped).
Usage: .venv/Scripts/python -I scripts/s07b_permutation.py [n_workers]
"""
import os
for v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ[v] = "1"
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from multiprocessing import Pool

NPERM = 1000
OUT = Path("outputs/phase1/perm")


def safe(s):
    return s.replace("<", "lt").replace("(", "").replace(")", "").replace(".", "p")


def job(args):
    cohort, tname, model = args
    from phase1_lib import Design, nested_logistic, nested_ridge, auroc, spearman, SEED
    from phase1_data import load, design_matrix, target
    f = OUT / f"{cohort}__{safe(tname)}__{model}.npz"
    if f.exists():
        return f"skip {f.name}"
    t0 = time.time()
    d = load()
    df = d[d.in_primary_set if cohort == "primary" else d.in_leadII_set].reset_index(drop=True)
    keep, y, binary = target(df, tname)
    sub = df[keep].reset_index(drop=True); y = y[keep]
    X, cont, _ = design_matrix(sub, model)
    D = Design(X, cont)
    rng = np.random.default_rng(SEED)
    perms = np.stack([rng.permutation(len(y)) for _ in range(NPERM)])
    Y = np.vstack([y[None], y[perms]])  # row 0 = observed
    if binary:
        P = np.vstack([nested_logistic(D, Y[s:s + 10])[0] for s in range(0, len(Y), 10)])
        stat = auroc(Y, P); rho = np.full(len(Y), np.nan)
    else:
        P = nested_ridge(D, Y)[0]
        stat = np.abs(P - Y).mean(1); rho = spearman(Y, P)
    np.savez(f, stat=stat, rho=rho, binary=binary, n=len(y), perms=perms)
    return f"done {f.name} {time.time() - t0:.0f}s"


if __name__ == "__main__":
    from phase1_data import TARGETS
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [("leadII", t, m) for t in TARGETS for m in ["E2", "B"]] + [("primary", t, m) for t in TARGETS for m in ["E", "E2", "B"]]
    bin_first = sorted(jobs, key=lambda j: (TARGETS[j[1]][1] is None, j[0] != "leadII"))  # longest (logistic, lead II) first
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as pool:
        for msg in pool.imap_unordered(job, bin_first):
            print(msg, flush=True)
