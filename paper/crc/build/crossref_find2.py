import json, sys
sys.stdout.reconfigure(encoding="utf-8")
import json, urllib.request, urllib.parse, time
Q = {
 "korabathina": "pulmonary artery pulsatility index identifies severe right ventricular dysfunction acute inferior myocardial infarction Korabathina",
 "kochav": "Prognostic impact of pulmonary artery pulsatility index PAPi advanced heart failure ESCAPE trial Kochav",
 "kang": "Pulmonary artery pulsatility index predicts right ventricular failure after left ventricular assist device implantation Kang",
 "fincke": "Cardiac power is the strongest hemodynamic correlate of mortality in cardiogenic shock SHOCK trial registry Fincke",
 "attia": "Screening for cardiac contractile dysfunction using an artificial intelligence-enabled electrocardiogram Attia",
 "schlesinger": "A Deep Learning Model for Inferring Elevated Pulmonary Capillary Wedge Pressures From the 12-Lead Electrocardiogram",
 "raghu": "ECG-guided non-invasive estimation of pulmonary congestion in patients with heart failure Raghu",
 "wang": "Deep learning predicts cardiac output from seismocardiographic signals in heart failure Wang Nouraie Kelly Chan",
 "goldberger": "PhysioBank PhysioToolkit PhysioNet components of a new research resource for complex physiologic signals",
 "vitaldb": "VitalDB a high-fidelity multi-parameter vital signs database in surgical patients Lee",
 "mimic3": "MIMIC-III a freely accessible critical care database Johnson",
 "critchley1999": "A meta-analysis of studies using bias and precision statistics to compare cardiac output measurement techniques Critchley",
 "critchley2010": "A critical review of the ability of continuous cardiac output monitors to measure trends in cardiac output",
 "saeb": "The need to approximate the use-case in clinical machine learning Saeb",
 "roberts": "Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure Roberts",
 "airola": "An experimental comparison of cross-validation techniques for estimating the area under the ROC curve Airola",
 "parker": "Stratification bias in low signal microarray studies Parker",
 "varma": "Bias in error estimation when using cross-validation for model selection Varma Simon",
 "lakens": "Equivalence tests a practical primer for t tests correlations and meta-analyses Lakens",
 "tripodai": "TRIPOD+AI statement updated guidance for reporting clinical prediction models that use regression or machine learning methods",
 "brody": "A theoretical analysis of intracavitary blood mass influence on the heart-lead relationship Brody",
 "kaufman": "Leakage in data mining formulation detection and avoidance Kaufman",
 "hilmi": "The impact of postreperfusion syndrome on short-term patient and liver allograft outcome in patients undergoing orthotopic liver transplantation",
 "kapoor": "Leakage and the reproducibility crisis in machine-learning-based science Kapoor Narayanan",
 "riley": "Calculating the sample size required for developing a clinical prediction model Riley",
 "saugel": "Cardiac output estimation using pulse wave analysis physiology algorithms and technologies Saugel",
 "ulloa": "Rationale and design of a deep learning ECG right ventricular function",
 "mcgranaghan": "electrocardiogram artificial intelligence cardiac output estimation hemodynamic",
}
out = {}
for k, q in [(k,Q[k]) for k in ['schlesinger', 'roberts', 'parker', 'lakens', 'tripodai', 'brody', 'kaufman', 'hilmi', 'kapoor', 'riley', 'saugel']]:
    u = "https://api.crossref.org/works?rows=3&query.bibliographic=" + urllib.parse.quote(q)
    req = urllib.request.Request(u, headers={"User-Agent": "ref-check/1.0"})
    try:
        items = json.load(urllib.request.urlopen(req, timeout=30))["message"]["items"]
    except Exception as e:
        print(k, "ERR", e); continue
    out[k] = items
    for it in items[:3]:
        a = it.get("author", [{}])[0].get("family", "?")
        y = (it.get("issued", {}).get("date-parts") or [[None]])[0][0]
        print(f"{k:14s} {it['DOI']:38s} {a:12s} {y} {it.get('title',[''])[0][:90]} | {it.get('container-title',[''])[0][:40] if it.get('container-title') else ''}")
    time.sleep(2)
json.dump(out, open("refs/crossref_search2.json", "w"), indent=1)
