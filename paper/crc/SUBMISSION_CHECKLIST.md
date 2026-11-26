# Clinical Research in Cardiology: submission package

Built on 2026-11-26. Rebuild from the repo root:

```
.venv/Scripts/python -I paper/crc/build/numbers.py
python -I paper/crc/build/make_figs.py
python -I paper/crc/build/build_ms.py
python -I paper/crc/build/build_esm.py
python -I paper/crc/build/make_ga.py
python -I paper/crc/build/build_cover.py
```

PDFs and the graphical-abstract images come from Word and PowerPoint, via `build/pptx2img.ps1` and `D:\submission_CVDT\build\docx2pdf.ps1`.

## What to upload

| Portal item | File |
|---|---|
| Manuscript (editable) | `Parmar_CRC_Manuscript.docx` (title page, abstract, text, declarations, references, tables, legends, figures) |
| Figures | `Fig1.tif`, `Fig2.tif`, `Fig3.tif` (600 dpi, RGB, Arial). EPS and PDF copies are also provided. |
| Graphic Abstract (mandatory) | `Graphic_Abstract.tif`, plus `Graphic_Abstract.pptx` |
| Supplementary | `ESM_1.pdf` ("Online Resource 1"); editable source is `ESM_1.docx` |
| Cover letter | `Cover_Letter.docx` |

`Parmar_CRC_Manuscript_preview.pdf` is for checking the layout only. Do not upload it.

## Checks the build enforces

- **Numbers:** every number comes from the committed outputs, through `build/numbers.json`. The full list is in `build/number_audit.txt`.
- **References:** all 28 resolve to Crossref or DataCite metadata (`build/refs/meta.json`).
- **Abstract:** 250 words. The limit is 150–250.
- **Keywords:** 6. The limit is 4–6.
- **Main text:** 3,292 words.

## Graphic Abstract specification

- Size: 16 × 10 cm.
- Text: Arial bold, 12 pt throughout.
- Lines: 1.5 pt.
- Colours: only RGB 192,0,0 and RGB 38,38,38.
- Text lengths:

| Element | Length | Limit |
|---|---|---|
| Title | 105 characters | 110 |
| Key Question | 49 characters | 75 |
| Conclusion | 49 characters | 75 |

- It is labelled "Graphic Abstract".
- It was built from scratch to this specification, not from the journal's .pptx template. If the portal insists, paste the content into their template.

## OPEN AUTHOR ITEMS (resolve before submitting)

1. **Author list.** Your message ended with "...and Adam Budzikowski and". Is there a fourth author? If so, give their name, degree and affiliation. The title page currently lists three authors.
2. **ORCIDs.** Md Fahim and Adam Budzikowski need ORCIDs on the portal. Both co-authors must also approve the submission.
3. **Author contributions.** Budzikowski's contribution is listed as review, editing and supervision. Confirm that this is accurate.
4. **Ethics wording.** Confirm the wording is acceptable to SUNY Downstate. The safest route is a not-human-subjects or exempt determination letter from the IRB for public de-identified data.
5. **Code availability.** The current text says "on request; public on acceptance". A public GitHub repository at submission would be stronger. The repo has no remote yet.
6. **Funding and competing interests.** Confirm "none" for both.
7. **Cost.** At acceptance, choose the standard subscription route and do not select Open Choice. Open Choice carries an APC; the subscription route is free.
8. **Preprint.** None exists. If you post one, disclose it in the cover letter.

## Disclosed limitations (already in the text)

- Many analyses are post hoc, and all are labelled as such.
- The SESOIs were set after the MIMIC-III test intervals were known.
- All VitalDB CO cases are liver transplantations.
- MIMIC-III CO values are monitor-reported.
- SCG-RHC is a feasibility-sized cohort.
- The λ counts quoted in ESM S9 (3,658 of 3,660 fits; fixed-λ 0.361 to 0.204) come from the console output of `s10_lpo_diagnostics.py`, not from a saved file.
