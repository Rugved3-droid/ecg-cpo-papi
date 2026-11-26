"""Figures 1-3 for the CRC manuscript, read from committed result CSVs.

    python -I paper/crc/build/make_figs.py      (repo root; system python with matplotlib)

Writes paper/crc/Fig1.tif/.pdf/.png ... Fig3 (174 mm wide, Arial, 600 dpi TIFF, RGB).
Colors: blue #2f6db5 and red #c00000 (validated pair, CVD dE 23.9), neutral ink #404040 for comparators.
Identity is also carried by marker shape and direct labels.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; O = R / "outputs"; OUT = R / "paper/crc"
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42, "ps.fonttype": 42, "axes.titlesize": 8.5, "axes.titleweight": "bold",
                     "axes.titlelocation": "left"})
BLUE, RED, INK, GRID = "#2f6db5", "#c00000", "#404040", "#d9d9d9"
MM = 1 / 25.4


def save(fig, name):
    for ext, kw in [("tif", dict(dpi=600, pil_kwargs={"compression": "tiff_lzw"})), ("pdf", {}), ("png", dict(dpi=200)), ("eps", {})]:
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", **kw)
    plt.close(fig)


def dot(ax, y, est, lo, hi, color, marker="o", ms=4.5):
    ax.plot([lo, hi], [y, y], color=color, lw=1.2, solid_capstyle="round")
    ax.plot(est, y, marker, color=color, ms=ms, mec="white", mew=0.6, zorder=3)


# ---------------- Fig 1: VitalDB ----------------
AR = pd.read_csv(O / "vitaldb/analysis_results.csv"); HT = pd.read_csv(O / "vitaldb/posthoc_time_results.csv")
A3 = pd.read_csv(O / "vitaldb/a3_results.csv")
fig, (a, b) = plt.subplots(1, 2, figsize=(174 * MM, 62 * MM), gridspec_kw=dict(wspace=0.75))
rows = [("HR, linear (B)", "B", INK, "s", "prespecified"), ("ECG features (E)", "E", RED, "o", "prespecified"),
        ("Elapsed time (T)", "T", INK, "D", "post hoc"), ("ECG + time (E+T)", "E+T", RED, "^", "post hoc")]
for i, (lab, m, c, mk, _) in enumerate(rows):
    r = HT[(HT.target == "CO") & (HT.model == m)].iloc[0]
    y = len(rows) - 1 - i
    dot(a, y, r.trend_r, r.r_lo, r.r_hi, c, mk)
    a.text(r.r_hi + 0.03, y, f"{r.trend_r:.2f}".replace("-", "2212"), va="center", fontsize=7, color="#262626")
a.set_yticks(range(len(rows))); a.set_yticklabels([r[0] for r in rows][::-1])
a.axvline(0, color=GRID, lw=0.8, zorder=0); a.set_xlim(-0.3, 0.8)
a.set_xlabel("Within-patient trend r (CO), full-case centering")
a.set_title("a  Retrospective centering (n = 54)")
a.axhline(1.5, color=GRID, lw=0.6, ls=(0, (2, 2)))
a.text(0.79, 1.62, "prespecified ↑", ha="right", fontsize=6.5, color="#595959")
a.text(0.79, 1.38, "post hoc ↓", ha="right", va="top", fontsize=6.5, color="#595959")
models = ["T", "T+HR", "T+ECG", "T+HR+ECG"]
for j, (nb, col, mk, off) in enumerate([(3, BLUE, "o", 0.14), (6, RED, "s", -0.14)]):
    for i, m in enumerate(models):
        r = A3[(A3.target == f"CO baseline={nb}") & (A3.model == m)].iloc[0]
        dot(b, len(models) - 1 - i + off, r.change_r, r.change_r_lo, r.change_r_hi, col, mk)
b.set_yticks(range(len(models))); b.set_yticklabels(["Time (T)", "T + HR", "T + ECG features", "T + HR + ECG features"][::-1])
b.axvline(0, color=GRID, lw=0.8, zorder=0); b.set_xlim(-0.05, 0.6)
b.set_xlabel("Change r (CO) vs past-only baseline")
b.set_title("b  Past-only baseline (post hoc, n = 54)")
b.plot([], [], "o", color=BLUE, label="baseline: first 3 anchors"); b.plot([], [], "s", color=RED, label="baseline: first 6 anchors")
b.legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2, handletextpad=0.3)
save(fig, "Fig1")

# ---------------- Fig 2: forest in SESOI units ----------------
TC = pd.read_csv(O / "mimic3/test_contrasts.csv"); LA = pd.read_csv(O / "mimic3/a2_ladder_contrasts.csv")
L43 = pd.read_csv(O / "mimic3/a3_L4_vs_L3.csv"); AC = pd.read_csv(O / "vitaldb/analysis_contrasts.csv")
HC = pd.read_csv(O / "vitaldb/posthoc_time_contrasts.csv"); K = pd.read_csv(O / "vitaldb/a3_contrasts.csv")
S = {"mae_co": 0.10, "mae_papi": 0.05, "r": 0.10, "dir": 0.05}
rows = []  # (group, label, est, lo, hi, sesoi, prespecified)
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = TC[(TC.target == tg) & TC.primary].iloc[0]
    rows += [("MIMIC-III locked test: ECG features vs HR", f"{tg} MAE", r.dMAE, r.dMAE_lo, r.dMAE_hi, S["mae_" + k], True),
             ("MIMIC-III locked test: ECG features vs HR", f"{tg} trend r", r.d_trend_r, r.dtr_lo, r.dtr_hi, S["r"], True)]
for tg, k in [("CO", "co"), ("log(PAPi)", "papi")]:
    r = LA[(LA.analysis == f"{tg} ladder") & (LA.contrast == "L4 full ECG vs L2 HR ECG")].iloc[0]
    rows += [("MIMIC-III, same learner: full ECG vs ECG-derived HR", f"{tg} MAE", r.dMAE, r.dMAE_lo, r.dMAE_hi, S["mae_" + k], False),
             ("MIMIC-III, same learner: full ECG vs ECG-derived HR", f"{tg} trend r", r.dtrend_r, r.dtrend_r_lo, r.dtrend_r_hi, S["r"], False)]
for _, r in L43.iterrows():
    tg = "CO" if r.analysis.startswith("CO") else "log(PAPi)"; k = "co" if tg == "CO" else "papi"
    rows += [("MIMIC-III, same learner: morphology block (vs HR + rhythm)", f"{tg} MAE", r.dMAE, r.dMAE_lo, r.dMAE_hi, S["mae_" + k], False),
             ("MIMIC-III, same learner: morphology block (vs HR + rhythm)", f"{tg} trend r", r.dtrend_r, r.dtrend_r_lo, r.dtrend_r_hi, S["r"], False)]
for tg in ["CO", "log(PAPi)"]:
    r = AC[(AC.target == tg) & (AC.contrast == "E-B")].iloc[0]
    rows.append(("VitalDB, retrospective centering", f"{tg} trend r: E vs B", r.delta_r, r.lo, r.hi, S["r"], True))
r = HC[(HC.target == "CO") & (HC.contrast == "E+T-T")].iloc[0]
rows.append(("VitalDB, retrospective centering", "CO trend r: E+T vs T", r.delta_r, r.lo, r.hi, S["r"], False))
mlab = {"change_r": ("change r", "r"), "MAE improvement": ("MAE", "mae_co"), "direction_acc": ("15-min direction", "dir")}
for nb in ["3", "6"]:
    for c in ["T+HR+ECG vs T+HR", "T+HR+ECG vs T"]:
        for met, (ml, sk) in mlab.items():
            r = K[(K.analysis == f"CO baseline={nb}") & (K.contrast == c) & (K.metric == met)].iloc[0]
            rows.append((f"VitalDB, past-only baseline ({nb} anchors), CO", f"{ml}: {c.replace('T+HR+ECG', 'T+HR+E')}", r.delta, r.lo, r.hi, S[sk], False))
pd.DataFrame(rows, columns=["group", "label", "est", "lo", "hi", "SESOI", "prespecified"]).to_csv(OUT / "build/fig2_rows.csv", index=False)
n = len(rows); groups = list(dict.fromkeys(g for g, *_ in rows))
fig, ax = plt.subplots(figsize=(174 * MM, 178 * MM))
y = 0; yt, yl = [], []
for g in groups:
    y -= 0.6; ax.text(-0.42, y, g, fontweight="bold", fontsize=7.5, va="center", ha="left", transform=ax.get_yaxis_transform())
    y -= 1
    for gg, lab, e, lo, hi, s, pre in rows:
        if gg != g:
            continue
        c = BLUE if lo > 0 else (INK if hi < s else RED)
        mk = "D" if pre else "o"
        dot(ax, y, e / s, lo / s, hi / s, c, mk, 4)
        yt.append(y); yl.append(lab); y -= 1
ax.set_yticks(yt); ax.set_yticklabels(yl, fontsize=7)
ax.axvline(0, color=INK, lw=0.7); ax.axvline(1, color=INK, lw=0.7, ls=(0, (3, 2)))
ax.set_xlim(-4.3, 7); ax.set_ylim(y + 0.4, 0.2)
ax.set_xlabel("Improvement from adding ECG features, in units of the smallest effect of interest (SESOI)\n"
              "(0 = no change; 1 = SESOI; positive = ECG better)")
ax.text(1.08, 0.0, "SESOI", fontsize=6.5, color=INK, va="bottom")
for lab, c, mk in [("benefit ruled out (upper bound < SESOI)", INK, "o"), ("inconclusive", RED, "o"),
                   ("benefit shown (lower bound > 0)", BLUE, "o"), ("prespecified contrast", "#7f7f7f", "D")]:
    ax.plot([], [], mk, color=c, label=lab, ms=4.5)
ax.legend(frameon=False, fontsize=6.5, loc="lower right", handletextpad=0.3)
ax.tick_params(axis="y", length=0)
save(fig, "Fig2")

# ---------------- Fig 3: validation design ----------------
ND = pd.read_csv(O / "vitaldb/posthoc_naive_designs.csv"); S2 = pd.read_csv(O / "simulation/sim2_time_confounding.csv")
S1 = pd.read_csv(O / "simulation/sim1_lopo_inversion.csv"); P = pd.read_csv(O / "phase1/a3_lpo_perm.csv")
LP = pd.read_csv(O / "phase1/a2_lpo_results.csv").dropna(subset=["AUROC_LPO"])
fig, (a, b, c) = plt.subplots(1, 3, figsize=(174 * MM, 64 * MM), gridspec_kw=dict(wspace=0.75, width_ratios=[1.25, 1, 1.15]))
pairs = []
for ds, lab in [("MIMIC-III dev", "MIMIC-III"), ("VitalDB", "VitalDB")]:
    for tg in ["CO", "log(PAPi)"]:
        q = ND[(ND.dataset == ds) & (ND.target == tg)]
        pairs.append((f"{lab} {tg}", q[q.design.str.contains("leaky")].R2.iloc[0], q[~q.design.str.contains("leaky")].R2.iloc[0]))
pairs.append(("Simulation, no ECG effect", S2.R2_random_split.mean(), S2.R2_patient_heldout.mean()))
for i, (lab, lk, ok) in enumerate(pairs):
    yy = len(pairs) - 1 - i
    a.plot([ok, lk], [yy, yy], color=GRID, lw=1.5, zorder=1)
    a.plot(lk, yy, "o", color=RED, ms=5, mec="white", mew=0.6, zorder=3); a.plot(ok, yy, "s", color=BLUE, ms=5, mec="white", mew=0.6, zorder=3)
a.set_yticks(range(len(pairs))); a.set_yticklabels([p[0] for p in pairs][::-1], fontsize=7)
a.axvline(0, color=INK, lw=0.6); a.set_xlim(-0.45, 0.85); a.set_xlabel("R² (absolute level)")
a.plot([], [], "o", color=RED, label="random split (leaky)"); a.plot([], [], "s", color=BLUE, label="patient held out")
a.legend(frameon=False, fontsize=6.3, loc="upper center", bbox_to_anchor=(0.45, -0.22), ncol=1, handletextpad=0.2)
a.set_title("a  Split design")
s1 = S1[S1.sim.str.startswith("1b")]
lab1 = [f"n = {int(r.n)}, {int(100 * r.event_rate)}% events" for _, r in s1.iterrows()]
for i, (_, r) in enumerate(s1.iterrows()):
    b.plot(r.LOPO_AUROC_mean, len(s1) - 1 - i, "o", color=RED, ms=5, mec="white", mew=0.6)
lpo = s1.LPO_AUROC_mean.dropna().iloc[0]
b.plot(lpo, len(s1) - 1 - 1, "s", color=BLUE, ms=5, mec="white", mew=0.6)
b.set_yticks(range(len(s1))); b.set_yticklabels(lab1[::-1], fontsize=7)
b.axvline(0.5, color=INK, lw=0.6, ls=(0, (3, 2))); b.set_xlim(0, 1); b.set_xlabel("AUROC, pure-noise predictors")
b.plot([], [], "o", color=RED, label="leave-one-out"); b.plot([], [], "s", color=BLUE, label="leave-pair-out")
b.legend(frameon=False, fontsize=6.3, loc="upper center", bbox_to_anchor=(0.5, -0.22), handletextpad=0.2)
b.set_title("b  Estimator, no signal")
obs = LP[(LP.cohort == "leadII") & (LP.target == "CI<1.8") & (LP.model == "B")].AUROC_LPO.iloc[0]
e2 = LP[(LP.cohort == "leadII") & (LP.target == "CI<1.8") & (LP.model == "E2")].AUROC_LPO.iloc[0]
c.set_ylim(0, 27); c.hist(P.auroc, bins=np.arange(0, 1.0001, 0.05), color="#bfbfbf", edgecolor="white", lw=0.8)
for v, col, lab, ha in [(obs, RED, f"baseline\n{obs:.2f}", "right"), (e2, BLUE, f"lead II ECG\n{e2:.2f}", "left")]:
    c.axvline(v, color=col, lw=1.4)
    c.text(v + (-0.02 if ha == "right" else 0.02), 26.5, lab, color="#262626", fontsize=6.5, ha=ha, va="top")
c.set_xlim(0, 1); c.set_xlabel("Leave-pair-out AUROC"); c.set_ylabel("Permutations (n = 100)")
c.set_title("c  SCG-RHC CI < 1.8, null")
save(fig, "Fig3")
print("figures written")
