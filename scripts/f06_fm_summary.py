"""A4.3 summary (protocol_addendum_a4.md + amendment A4.0a): Holm across P1-P6, positivity rule, SESOI classes -> outputs/fm/fm_results.md
Usage: .venv/Scripts/python -I scripts/f06_fm_summary.py
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
import fm_lib as L

SESOI = {"CPO MAE": 0.02, "CO MAE": 0.10, "log(PAPi) MAE": 0.05, "r": 0.10, "direction": 0.05}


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
    M = json.load(open(L.OUT / "mimic_primary.json")); V = json.load(open(L.OUT / "vitaldb_primary.json")); S = json.load(open(L.OUT / "scg_primary.json"))
    prim = [("P1 MIMIC-III CPO MAE, L2+FM vs L2", M["P1"], SESOI["CPO MAE"], None),
            ("P2 MIMIC-III log(PAPi) MAE, L2+FM vs L2", M["P2"], SESOI["log(PAPi) MAE"], None),
            ("P3 VitalDB CPO change MAE, T+HR+FM vs T", V["P3"]["primary"], SESOI["CPO MAE"], V["P3"]),
            ("P4 VitalDB log(PAPi) change MAE, T+HR+FM vs T", V["P4"]["primary"], SESOI["log(PAPi) MAE"], V["P4"]),
            ("P5 SCG-RHC CPO<0.8 LPO AUROC, B+FM vs B", S["P5"], None, None),
            ("P6 SCG-RHC log(PAPi) MAE, B+FM vs B", S["P6"], SESOI["log(PAPi) MAE"], None)]
    adj = holm([p["p_boot"] for _, p, _, _ in prim])
    lines = ["# A4 results: ECGFounder (black-box) arm", "", "Post hoc (protocol_addendum_a4.md, amendment A4.0a). Improvement: positive = FM better.", "",
             "| Primary | Improvement (95% CI) | Bootstrap p | Holm p | Class |", "|---|---|---|---|---|"]
    pos, checks = [], []
    for (name, p, s, chk), a in zip(prim, adj):
        c = cls(p["lo"], p["hi"], s); lines.append(f"| {name} | {p['delta']:.3f} ({p['lo']:.3f} to {p['hi']:.3f}) | {p['p_boot']:.3f} | {a:.3f} | {c} |")
        ok = p["lo"] > 0 and a < 0.05
        if chk is not None:
            ok = ok and chk["check_6anchor"]["lo"] > 0 and chk["check_direction"]["hi"] >= 0
            c6, cd = chk["check_6anchor"], chk["check_direction"]
            checks.append(f"{name[:2]} checks: 6-anchor improvement {c6['delta']:.3f} ({c6['lo']:.3f} to {c6['hi']:.3f}); "
                          f"direction accuracy vs T {cd['delta']:.3f} ({cd['lo']:.3f} to {cd['hi']:.3f})")
        pos.append((name, ok))
    lines += [""] + checks + [""]
    lines += [f"- {n}: **{'POSITIVE' if ok else 'not positive'}** under the A4.3 rule" for n, ok in pos]
    ft = L.OUT / "mimic_finetune.json"
    if ft.exists():
        F = json.load(open(ft)); lines += ["", "## Secondary: partial fine-tuning (MIMIC-III test)", ""]
        for t, r in F.items():
            s = {"CO": SESOI["CO MAE"], "CPO": SESOI["CPO MAE"]}.get(t, SESOI["log(PAPi) MAE"])
            lines.append(f"- {t}: FT MAE {r['MAE_FT']:.3f} vs L2 {r['MAE_L2']:.3f}; improvement {r['delta']:.3f} ({r['lo']:.3f} to {r['hi']:.3f}); {cls(r['lo'], r['hi'], s)}; {r['epochs']} epochs")
    lines += ["", "## Secondary contrasts", ""]
    for f, tag in [("mimic_contrasts.csv", "MIMIC-III"), ("vitaldb_contrasts.csv", "VitalDB"), ("scg_contrasts.csv", "SCG-RHC")]:
        K = pd.read_csv(L.OUT / f); lines += [f"### {tag}", "", "```", K.round(4).to_string(index=False), "```", ""]
    (L.OUT / "fm_results.md").write_text("\n".join(lines), encoding="utf-8"); print("\n".join(lines[:lines.index("## Secondary contrasts")]))
