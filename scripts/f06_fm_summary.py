"""A4.3 summary (protocol_addendum_a4.md): Holm across P1-P3, positivity rule, SESOI classification -> outputs/fm/fm_results.md
Usage: .venv/Scripts/python -I scripts/f06_fm_summary.py
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
import fm_lib as L

SESOI = {"CO MAE": 0.10, "log(PAPi) MAE": 0.05, "r": 0.10, "direction": 0.05}


def cls(lo, hi, sesoi):
    if lo > 0:
        return "benefit shown"
    if sesoi is not None and hi < sesoi:
        return "benefit >= SESOI ruled out"
    return "inconclusive"


def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0.0] * len(ps); run = 0.0
    for k, i in enumerate(o):
        run = max(run, min(1.0, (len(ps) - k) * ps[i])); adj[i] = run
    return adj


if __name__ == "__main__":
    P1 = json.load(open(L.OUT / "mimic_primary.json"))["P1"]
    V = json.load(open(L.OUT / "vitaldb_primary.json")); P2 = V["P2"]
    P3 = json.load(open(L.OUT / "scg_primary.json"))["P3"]
    prim = [("P1 MIMIC-III CO MAE, L2+FM vs L2", P1, SESOI["CO MAE"]), ("P2 VitalDB CO change MAE, T+HR+FM vs T", P2, SESOI["CO MAE"]),
            ("P3 SCG-RHC CI<2.2 LPO AUROC, B+FM vs B", P3, None)]
    adj = holm([p["p_boot"] for _, p, _ in prim])
    lines = ["# A4 results: ECGFounder (black-box) arm", "", "Post hoc (protocol_addendum_a4.md). Improvement: positive = FM better.", "",
             "| Primary | Improvement (95% CI) | Bootstrap p | Holm p | Class |", "|---|---|---|---|---|"]
    pos = []
    for (name, p, s), a in zip(prim, adj):
        c = cls(p["lo"], p["hi"], s); lines.append(f"| {name} | {p['delta']:.3f} ({p['lo']:.3f} to {p['hi']:.3f}) | {p['p_boot']:.3f} | {a:.3f} | {c} |")
        ok = p["lo"] > 0 and a < 0.05
        if name.startswith("P2"):
            ok = ok and V["check_6anchor"]["lo"] > 0 and V["check_direction"]["hi"] >= 0
        pos.append((name, ok))
    lines += ["", f"P2 checks: 6-anchor MAE improvement {V['check_6anchor']['delta']:.3f} ({V['check_6anchor']['lo']:.3f} to {V['check_6anchor']['hi']:.3f}); "
              f"direction accuracy vs T {V['check_direction']['delta']:.3f} ({V['check_direction']['lo']:.3f} to {V['check_direction']['hi']:.3f})", ""]
    lines += [f"- {n}: **{'POSITIVE' if ok else 'not positive'}** under the A4.3 rule" for n, ok in pos]
    ft = L.OUT / "mimic_finetune.json"
    if ft.exists():
        F = json.load(open(ft)); lines += ["", "## Secondary: partial fine-tuning (MIMIC-III test)", ""]
        for t, r in F.items():
            s = SESOI["CO MAE"] if t == "CO" else SESOI["log(PAPi) MAE"]
            lines.append(f"- {t}: FT MAE {r['MAE_FT']:.3f} vs L2 {r['MAE_L2']:.3f}; improvement {r['delta']:.3f} ({r['lo']:.3f} to {r['hi']:.3f}); {cls(r['lo'], r['hi'], s)}; {r['epochs']} epochs")
    lines += ["", "## Secondary contrasts", ""]
    for f, tag in [("mimic_contrasts.csv", "MIMIC-III"), ("vitaldb_contrasts.csv", "VitalDB"), ("scg_contrasts.csv", "SCG-RHC")]:
        K = pd.read_csv(L.OUT / f); lines += [f"### {tag}", "", "```", K.round(4).to_string(index=False), "```", ""]
    (L.OUT / "fm_results.md").write_text("\n".join(lines), encoding="utf-8"); print("\n".join(lines[:16]))
