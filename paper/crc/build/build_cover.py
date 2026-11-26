"""Cover letter for CRC.   python -I paper/crc/build/build_cover.py -> paper/crc/Cover_Letter.docx"""
import json
from pathlib import Path

from docx import Document
from docx.shared import Pt

B = Path(__file__).resolve().parent; OUT = B.parent
N = json.load(open(B / "numbers.json", encoding="utf-8"))
doc = Document(); st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
for t in [
    "26 November 2026",
    "The Editor-in-Chief\nClinical Research in Cardiology",
    "Dear Editor,",
    "We submit our Original Article, “Does the electrocardiogram add hemodynamic information beyond heart rate? A three-cohort "
    "study of cardiac output, cardiac power output and pulmonary artery pulsatility index”, for consideration in Clinical Research in Cardiology.",
    "Artificial-intelligence ECG models are increasingly proposed for hemodynamic assessment, including in cardiogenic shock and right "
    "ventricular failure, where cardiac power output and the pulmonary artery pulsatility index guide management. We asked a question "
    "that underlies these proposals but has not been tested directly: does the ECG waveform carry information about cardiac output, "
    "cardiac power or PAPi beyond heart rate?",
    f"We tested this in three open datasets covering right-heart catheterization, intensive care and intraoperative continuous "
    f"thermodilution. Each analysis plan was frozen at a version-control commit before outcomes were analysed. The answer was "
    f"consistently no. In a locked intensive-care test set of {N['mim_co_pat']} patients, a clinically relevant gain was excluded for "
    f"both cardiac output and PAPi. A prespecified positive intraoperative result was fully explained by elapsed surgical time.",
    "We believe the paper is useful to your readers for two reasons. First, it is a carefully bounded negative result in an area where "
    "positive claims are common. Second, it shows the specific design choices that manufacture apparent ECG signal in hemodynamic "
    "data: random splits, leave-one-out AUROC in small cohorts, weak heart-rate comparators and future-based baselines. We give "
    "practical safeguards for each. All post hoc analyses are labelled as such and reported in full, including those that favoured the ECG.",
    "The manuscript has not been published and is not under consideration elsewhere. All authors approved the submission. "
    "The study used only public, de-identified data. The authors have no competing interests and received no funding. "
    "Use of large language model tools for analysis code and methods critique is described in the Methods. "
    "Code, frozen protocols and their commit history are public at https://github.com/Rugved3-droid/ecg-cpo-papi. "
    "We intend to publish under the journal's standard subscription model.",
    "Thank you for considering our work.",
    "Sincerely,\n\nRugved Parmar, MBBS\nDepartment of Internal Medicine, SUNY Downstate Health Sciences University, Brooklyn, NY, USA\n"
    "parmarrugved@gmail.com\nOn behalf of all authors",
]:
    doc.add_paragraph(t)
doc.save(OUT / "Cover_Letter.docx"); print("cover letter written")
