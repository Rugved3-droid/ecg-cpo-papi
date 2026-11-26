"""Build the Clinical Research in Cardiology (Springer) manuscript .docx.

    python -I paper/crc/build/build_ms.py          (repo root; system python with python-docx)

Inputs: build/manuscript_src.md (text with {number} placeholders and [@key] citations), build/numbers.json
(every number, read from committed outputs by numbers.py), build/refs/meta.json (Crossref/DataCite metadata
for every cited DOI, fetched by fetch_refs.py) and the figures from make_figs.py.

Integrity checks (the build fails on any): every placeholder resolves; every citation key has verified metadata;
abstract 150-250 words; 4-6 keywords; no stray digits typed into the text outside placeholders/known constants
is NOT checked automatically (see number_audit.txt, which lists every number in the final text with its key).
"""
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

sys.stdout.reconfigure(encoding="utf-8")
B = Path(__file__).resolve().parent; OUT = B.parent
N = json.load(open(B / "numbers.json", encoding="utf-8"))
REFS = json.load(open(B / "refs/meta.json", encoding="utf-8"))
SRC = (B / "manuscript_src.md").read_text(encoding="utf-8")

TITLE = ("Does the electrocardiogram add hemodynamic information beyond heart rate? A three-cohort study of cardiac "
         "output, cardiac power output and pulmonary artery pulsatility index")
AUTHORS = [("Rugved Parmar", "1"), ("Md Fahim", "1"), ("Adam Budzikowski", "2")]
AFFIL = ["Department of Internal Medicine, SUNY Downstate Health Sciences University, Brooklyn, NY, USA",
         "Department of Cardiology, SUNY Downstate Health Sciences University, Brooklyn, NY, USA"]
CORR = ("Rugved Parmar, MBBS, Department of Internal Medicine, SUNY Downstate Health Sciences University, "
        "Brooklyn, NY, USA. Email: parmarrugved@gmail.com. ORCID: 0009-0005-8941-3745")

JABBR = {"Journal of the American College of Cardiology": "J Am Coll Cardiol", "Cathet Cardio Intervent": "Catheter Cardiovasc Interv",
         "The Journal of Heart and Lung Transplantation": "J Heart Lung Transplant", "Journal of Cardiac Failure": "J Card Fail",
         "JACC: Advances": "JACC Adv", "The American Journal of Cardiology": "Am J Cardiol", "British Journal of Anaesthesia": "Br J Anaesth",
         "Anesthesia &amp; Analgesia": "Anesth Analg", "Circulation Research": "Circ Res", "Liver Transplantation": "Liver Transpl",
         "GigaScience": "GigaScience", "Ecography": "Ecography", "ACM Trans. Knowl. Discov. Data": "ACM Trans Knowl Discov Data",
         "Patterns": "Patterns", "BMC Bioinformatics": "BMC Bioinformatics",
         "Computational Statistics &amp; Data Analysis": "Comput Stat Data Anal",
         "Social Psychological and Personality Science": "Soc Psychol Personal Sci", "BMJ": "BMJ", "Circulation": "Circulation",
         "Sci Data": "Sci Data", "Nat Med": "Nat Med", "Sci Rep": "Sci Rep", "J Clin Monit Comput": "J Clin Monit Comput"}
# Crossref gaps, checked against the publisher record
FIX = {"goldberger": {"page": "e215-e220"}, "riley": {"volume": "368"}, "lakens": {"title": "Equivalence tests: a practical primer for t tests, correlations, and meta-analyses"},
       "scgrhc": {"version": "1.0.0"}, "mimic3wdb": {"version": "1.0"}}
SMALL = {"a", "an", "the", "of", "in", "on", "for", "and", "or", "to", "with", "by", "from", "at", "as", "vs", "via"}

# ---------------- placeholders ----------------
missing = sorted(set(re.findall(r"\{([A-Za-z0-9_]+)\}", SRC)) - set(N))
assert not missing, f"undefined placeholders: {missing}"
used_keys = re.findall(r"\{([A-Za-z0-9_]+)\}", SRC)
TEXT = re.sub(r"\{([A-Za-z0-9_]+)\}", lambda m: N[m.group(1)], SRC)

# ---------------- citations: number by first appearance ----------------
order = []
for grp in re.findall(r"\[(@[^\]]+)\]", TEXT):
    for k in re.findall(r"@([a-z0-9]+)", grp):
        if k not in order:
            order.append(k)
bad = [k for k in order if k not in REFS]
assert not bad, f"citation keys without verified metadata: {bad}"
unused = [k for k in REFS if k not in order]
num = {k: i + 1 for i, k in enumerate(order)}


def cite(m):
    ns = sorted(num[k] for k in re.findall(r"@([a-z0-9]+)", m.group(1)))
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out.append(f"{ns[i]}–{ns[j]}" if j - i >= 2 else ",".join(map(str, ns[i:j + 1])))
        i = j + 1
    return "[" + ",".join(out) + "]"


TEXT = re.sub(r"\[(@[^\]]+)\]", cite, TEXT)


def sentence_case(t):
    t = t.replace("&amp;", "&")
    return t


def fmt_ref(k):
    r = dict(REFS[k]); r.update(FIX.get(k, {}))
    au = r["authors"]
    names = []
    for fam, giv in au:
        ini = "".join(p[0] for p in re.split(r"[\s\-.]+", giv) if p) if giv else ""
        fam = fam.title() if fam.isupper() else fam
        names.append(f"{fam} {ini}".strip())
    if len(names) > 4:
        names = names[:3] + ["et al"]
        a = ", ".join(names[:3]) + " et al"
    else:
        a = ", ".join(names)
    title = sentence_case(r["title"]).rstrip(".")
    if r["src"] == "datacite":
        ver = f" (version {r['version']})" if r.get("version") else ""
        return f"{a} ({r['year']}) {title}{ver}. {r['publisher']}. https://doi.org/{r['DOI']}"
    j = JABBR.get(r["journal"], r["journal"].replace("&amp;", "&"))
    vol = r.get("volume") or ""
    pg = (r.get("page") or "").replace("-", "–")
    loc = f"{vol}:{pg}" if vol and pg else (vol or pg)
    return f"{a} ({r['year']}) {title}. {j} {loc}. https://doi.org/{r['DOI'].lower()}"


# ---------------- document helpers ----------------
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.5
sec = doc.sections[0]; sec.page_width, sec.page_height = Mm(210), Mm(297)
for side in ["left_margin", "right_margin", "top_margin", "bottom_margin"]:
    setattr(sec, side, Mm(25))
# automatic page number in footer
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
for t, v in [("begin", None), (None, "PAGE"), ("end", None)]:
    r = fp.add_run()
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = v; r._r.append(e)


def runs(p, text, size=None, bold=False, italic=False):
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|\^[^^]+\^)", text):
        if not part:
            continue
        b, i, sup = bold, italic, False
        if part.startswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("*"):
            part, i = part[1:-1], True
        elif part.startswith("^"):
            part, sup = part[1:-1], True
        r = p.add_run(part); r.bold, r.italic = b, i; r.font.superscript = sup
        if size:
            r.font.size = Pt(size)
    return p


def para(text="", size=None, bold=False, align=None, after=None, italic=False, keep=False):
    p = doc.add_paragraph(); runs(p, text, size, bold, italic)
    if align:
        p.alignment = align
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    if keep:
        p.paragraph_format.keep_with_next = True
    return p


def heading(text, level):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = True
    r.font.size = Pt(13 if level == 1 else 11.5); r.italic = level == 3
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8); p.paragraph_format.keep_with_next = True
    return p


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def words(s):
    return len(re.findall(r"\S+", re.sub(r"\*", "", s)))


# ---------------- parse source into sections ----------------
secs, cur = {}, None
for line in TEXT.splitlines():
    if line.startswith("# "):
        cur = line[2:].strip(); secs[cur] = []
    elif cur is not None:
        secs[cur].append(line)
abstract = "\n".join(secs["Abstract"]).strip()
abs_words = words(re.sub(r"\*\*(Background|Methods|Results|Conclusions)\*\*", "", abstract))
assert 150 <= abs_words <= 250, f"abstract {abs_words} words"
kw = [k.strip() for k in "\n".join(secs["Keywords"]).strip().split(";")]
assert 4 <= len(kw) <= 6
body_secs = ["Introduction", "Methods", "Results", "Discussion", "Conclusions"]
main_words = sum(words(l) for s_ in body_secs for l in secs[s_] if l.strip())

# ---------------- title page ----------------
para(TITLE, size=15, bold=True, after=12)
p = doc.add_paragraph()
for i, (n_, a_) in enumerate(AUTHORS):
    runs(p, n_ + f"^{a_}^" + (", " if i < len(AUTHORS) - 1 else ""))
for i, a in enumerate(AFFIL, 1):
    para(f"^{i}^{a}", size=10, after=2)
para("")
para("**Corresponding author:** " + CORR, size=10)
para(f"**Running title:** ECG features and hemodynamics beyond heart rate", size=10)
para(f"**Word count:** {main_words:,} (Introduction to Conclusions). **Abstract:** {abs_words} words. "
     f"**Tables:** 2. **Figures:** 3. **References:** {len(order)}.", size=10)
heading("Acknowledgments", 2)
para("We thank the investigators who created and shared the SCG-RHC, MIMIC-III Waveform Database Matched Subset and "
     "VitalDB datasets, and PhysioNet and the VitalDB team for hosting them.", size=10)
page_break()

# ---------------- abstract ----------------
heading("Abstract", 1)
for line in abstract.splitlines():
    if line.strip():
        para(line.strip())
para("**Keywords** " + " · ".join(kw))
page_break()

# ---------------- body ----------------
for s_ in body_secs:
    heading(s_, 1)
    for line in secs[s_]:
        l = line.strip()
        if not l:
            continue
        if l.startswith("## "):
            heading(l[3:], 2)
        elif re.match(r"^\d+\. ", l):
            p = para(l); p.paragraph_format.left_indent = Mm(6); p.paragraph_format.first_line_indent = Mm(-6)
        else:
            para(l)

# ---------------- declarations ----------------
heading("Statements and Declarations", 1)
DECL = [
    ("Funding", "The authors did not receive support from any organization for the submitted work."),
    ("Competing interests", "The authors have no relevant financial or non-financial interests to disclose."),
    ("Ethics approval", "This study used only publicly available, de-identified data and involved no contact with patients. "
     "Data collection for each source dataset was approved by the institutional review boards of the contributing institutions, "
     "as described in the dataset publications [" + str(num["scgrhc"]) + "," + str(num["mimic3"]) + "," + str(num["vitaldb"]) + "]. "
     "Secondary analysis of these de-identified public datasets did not require additional ethics approval. "
     "The source studies were conducted in accordance with the 1964 Declaration of Helsinki and its later amendments."),
    ("Consent to participate", "Not applicable to this secondary analysis. Consent, or a waiver of consent, was handled by the source studies."),
    ("Consent to publish", "Not applicable. The manuscript contains no individually identifiable data or images."),
    ("Data availability", "All three datasets are publicly available: SCG-RHC and the MIMIC-III Waveform Database Matched Subset from "
     "PhysioNet [" + str(num["scgrhc"]) + "," + str(num["mimic3wdb"]) + "], and VitalDB from vitaldb.net [" + str(num["vitaldb"]) + "]. "
     "Derived SCG-RHC and MIMIC-III files and all aggregate result tables are included in the code repository."),
    ("Code availability", "The analysis code, frozen protocols (with the commits at which each was frozen), decision log and aggregate "
     "result tables are publicly available at https://github.com/Rugved3-droid/ecg-cpo-papi under the MIT license."),
    ("Author contributions", "Conceptualization: Rugved Parmar; Methodology: Rugved Parmar, Md Fahim; Formal analysis and investigation: "
     "Rugved Parmar; Writing - original draft preparation: Rugved Parmar; Writing - review and editing: Md Fahim, Adam Budzikowski; "
     "Supervision: Adam Budzikowski. All authors read and approved the final manuscript."),
]
for h, t in DECL:
    para(f"**{h}** {t}")

# ---------------- references ----------------
heading("References", 1)
for k in order:
    p = para(f"{num[k]}. {fmt_ref(k)}", size=10, after=3)
    p.paragraph_format.left_indent = Mm(7); p.paragraph_format.first_line_indent = Mm(-7); p.paragraph_format.line_spacing = 1.15

# ---------------- tables ----------------
def table(rows, widths, header_rows=1, size=8.5):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.width = Mm(widths[j]); c.paragraphs[0].paragraph_format.line_spacing = 1.0
            c.paragraphs[0].paragraph_format.space_after = Pt(1)
            runs(c.paragraphs[0], v, size=size, bold=i < header_rows)
    return t


page_break()
para("**Table 1** Cohort characteristics", keep=True)
T1 = [["", "SCG-RHC primary", "SCG-RHC lead II", "MIMIC-III test (CO)", "VitalDB (CO)"],
      ["Setting", "Right-heart catheterization", "Right-heart catheterization", "Intensive care", "Liver transplantation"],
      ["ECG source", "Mac-Lab, leads I, II, V1", "Mac-Lab, lead II", "Bedside monitor, 125 Hz", "Anesthesia monitor, 500 Hz, II and V5"],
      ["CO reference", "Thermodilution (single)", "Thermodilution (single)", "Monitor-reported CO", "Continuous thermodilution"],
      ["Patients", N["scg_p_n"], N["scg_l_n"], N["mim_co_pat"], N["vdb_co_cases"]],
      ["Measurements", "1 per patient", "1 per patient", f"{N['mim_co_ev']} events", f"{N['vdb_co_anch']} anchors"],
      ["Age, years", N["scg_p_age"], N["scg_l_age"], "Not available", N["vdb_age"]],
      ["Male sex", N["scg_p_male"], N["scg_l_male"], "Not available", N["vdb_male"]],
      ["CI, L/min/m²", N["scg_p_ci"], N["scg_l_ci"], "—", "—"],
      ["CO, L/min", "—", "—", "—", N["vdb_coval"]],
      ["PAPi", N["scg_p_papi"], N["scg_l_papi"], "—", N["vdb_papival"] + "^a^"],
      ["CI < 2.2 / < 1.8", f"{N['scg_p_ci22']} / {N['scg_p_ci18']}", f"{N['scg_l_ci22']} / {N['scg_l_ci18']}", "—", "—"],
      ["Ventricular pacing", N["scg_p_paced"], N["scg_l_paced"], "—", "—"],
      ["Case duration, h", "—", "—", "—", N["vdb_dur"]],
      ["Validation", "Leave-one-patient-out; leave-pair-out", "Leave-one-patient-out; leave-pair-out",
       f"Locked test set (development {N['mimdev_co_pat']} patients)", "Leave-one-patient-out"]]
table(T1, [32, 33, 33, 34, 34])
para("Values are median (interquartile range) or n (%). Demographics are not included in the MIMIC-III Waveform Database "
     "Matched Subset. ^a^Across all valid PAPi anchors (" + N["vdb_papi_cases"] + " cases). CI cardiac index; CO cardiac output; "
     "PAPi pulmonary artery pulsatility index", size=8.5)
page_break()
para("**Table 2** Prespecified primary analyses and their post hoc interpretation", keep=True)
T2 = [["Cohort", "Target, metric", "Comparator", "ECG model", "Improvement (95% CI)", "Prespecified result", "Post hoc interpretation"],
      ["SCG-RHC (n = " + N["scg_p_n"] + ")", "CI < 2.2, AUROC (leave-one-out)", N["scg_lopo_ci22_B"], N["scg_lopo_ci22_E_full"].split(" (")[0],
       "Permutation p = " + N["scg_perm_ci22_E"], "Not supported", "Baseline 0.00 is a leave-one-out artifact; leave-pair-out " + N["lpo_primary_CIlt22_B"] + " vs " + N["lpo_primary_CIlt22_E"]],
      ["SCG-RHC (n = " + N["scg_p_n"] + ")", "log(PAPi), MAE", N["scg_papi_mae_B"], N["scg_papi_mae_E"], f"{N['scg_papi_dmae']} ({N['scg_papi_dmae_ci']})",
       "Not supported", "Inconclusive at SESOI"],
      ["MIMIC-III test (" + N["mim_co_pat"] + " patients)", "CO, MAE (L/min)", N["mim_co_HR_lin_mae"], N["mim_co_ECG_mae"], f"{N['mim_co_dmae']} ({N['mim_co_dmae_ci']})",
       "No added value", "Benefit at SESOI ruled out; trend r worse"],
      ["MIMIC-III test (" + N["mim_papi_pat"] + " patients)", "log(PAPi), MAE", N["mim_papi_HR_lin_mae"], N["mim_papi_ECG_mae"], f"{N['mim_papi_dmae']} ({N['mim_papi_dmae_ci']})",
       "No added value", "Benefit at SESOI ruled out"],
      ["VitalDB (" + N["vdb_co_cases"] + " cases)", "CO, within-patient trend r", N["vdb_co_B_r"], N["vdb_co_E_r"], f"{N['vdb_co_dr']} ({N['vdb_co_dr_ci']})",
       "Supported (Holm p = " + N["vdb_co_holm"] + ")", "Explained by elapsed time: ECG + time vs time " + N["vdb_co_ETvT"] + " (" + N["vdb_co_ETvT_ci"] + ")"],
      ["VitalDB (" + N["vdb_papi_cases"] + " cases)", "log(PAPi), within-patient trend r", N["vdb_papi_B_r"], N["vdb_papi_E_r"], f"{N['vdb_papi_dr']} ({N['vdb_papi_dr_ci']})",
       "Not supported (Holm p = " + N["vdb_papi_holm"] + ")", "Benefit at SESOI ruled out"]]
table(T2, [22, 25, 17, 15, 28, 22, 37], size=8)
para("Improvement is expressed so that positive values favour the ECG model. Comparators: SCG-RHC, logistic or ridge regression on "
     "ECG-derived heart rate, age, sex and ventricular pacing; MIMIC-III and VitalDB, linear regression on heart rate. "
     "SESOI smallest effect of interest (CO MAE 0.10 L/min; log(PAPi) MAE 0.05; trend r 0.10). AUROC area under the receiver "
     "operating characteristic curve; CI cardiac index; CO cardiac output; MAE mean absolute error; PAPi pulmonary artery "
     "pulsatility index", size=8.5)

# ---------------- figure captions + figures ----------------
CAP = {
 1: "VitalDB within-patient cardiac output (CO) trending in liver transplantation. **a** Prespecified analysis with full-case "
    "centering: ECG features (E) track CO better than a linear heart-rate model (B), but elapsed surgical time (T) alone tracks it "
    "better still, and adding ECG features to time (E+T) adds nothing. **b** Post hoc past-only analysis, centred on a baseline of "
    "the first 3 (circles) or 6 (squares) valid anchors. Points are pooled within-patient correlations; bars are 95% patient-cluster "
    "bootstrap intervals; n = " + N["vdb_co_cases"] + " cases. HR heart rate",
 2: "Every key contrast of adding ECG features, in units of the smallest effect of interest (SESOI): 0.10 L/min for CO mean "
    "absolute error (MAE), 0.05 for log(PAPi) MAE, 0.10 for trend or change r and 5 percentage points for 15-min direction accuracy. "
    "Diamonds mark prespecified contrasts; circles, post hoc contrasts. Dark grey: benefit at the SESOI ruled out (upper bound below the "
    "dashed line); red: inconclusive; blue: benefit shown (lower bound above 0). Bars are 95% patient-cluster bootstrap intervals. "
    "B heart-rate baseline; E ECG features; HR heart rate; T elapsed surgical time; CO cardiac output; PAPi pulmonary artery pulsatility index",
 3: "How validation choices manufacture apparent signal. **a** Explained variance (R²) of absolute levels with random splits "
    "that ignore patient identity (circles) and with patients held out (squares), in MIMIC-III development data, VitalDB and a simulation "
    "in which the 'ECG' features have no effect on CO conditional on time and patient (mean of 20 replicates). **b** Area under the receiver "
    "operating characteristic curve (AUROC) of the nested L2-logistic pipeline on 5 pure-noise predictors: leave-one-out (circles, mean of 40 "
    "replicates) and leave-pair-out (square, mean of " + N["sim1_lpo_reps"] + " replicates); the dashed line marks chance. **c** Permutation null "
    "of leave-pair-out AUROC for cardiac index below 1.8 in the SCG-RHC lead II cohort (" + N["perm_n"] + " permutations, full nested "
    "procedure rerun each time), with the observed baseline (red) and lead II ECG model (blue)",
}
page_break()
heading("Figure legends", 1)
for i in (1, 2, 3):
    para(f"**Fig. {i}** {CAP[i]}")
for i in (1, 2, 3):
    page_break()
    para(f"**Fig. {i}**", keep=True)
    doc.add_picture(str(OUT / f"Fig{i}.png"), width=Mm(160))

doc.core_properties.author = "Rugved Parmar"; doc.core_properties.title = TITLE
doc.save(OUT / "Parmar_CRC_Manuscript.docx")

# ---------------- audit outputs ----------------
(B / "word_count.txt").write_text(f"abstract {abs_words}\nmain text {main_words}\nreferences {len(order)}\nunused verified refs {unused}\n", encoding="utf-8")
with open(B / "number_audit.txt", "w", encoding="utf-8") as fh:
    for k in dict.fromkeys(used_keys):
        fh.write(f"{k}\t{N[k]}\n")
print(f"abstract {abs_words} words; main {main_words}; refs {len(order)}; unused {unused}")
for k in order:
    print(num[k], fmt_ref(k))
