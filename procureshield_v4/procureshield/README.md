# ProcureShield AI - Vendor Document Compliance Checker (Hack@BVP 8.0, PS3)

Upload a vendor's bundle (GST, PAN, Udyam, Startup India, OEM letter) -> OCR -> deterministic rules
-> 3-tier verdict (Compliant / Needs Review / Non-Compliant) + evidence-backed downloadable report.

## Pipeline
1. **Upload & preprocess** - PDFs/images; grayscale, autocontrast, sharpen, upscale (`engine.extract_text`)
2. **Extraction** - pdfplumber for digital PDFs, Tesseract OCR for scans; regex -> structured fields
3. **Cross-verification** - PAN inside GSTIN, name match across docs (fuzzy), expiry, OEM validity vs tender window
4. **Report** - every flag carries rule, explanation and text evidence from the source document

## Rules (all programmatic - no LLM, no hallucination)
Missing mandatory docs | PAN/GSTIN/Udyam format | GSTIN mod-36 checksum (catches forged numbers) |
GSTIN[2:12]==PAN | names: >=98% pass, 80-98% Needs Review, <80% fail | expired docs | OEM covers tender period

## Run
    pip install -r requirements.txt      # plus Tesseract OCR and Poppler installed on the system
    python demo.py                        # instant demo, no OCR needed
    python app.py                         # web UI at http://127.0.0.1:5000

## Extend ideas
Aadhaar-style QR verification, live GSTN API lookup, signature/stamp forgery detection, multi-language OCR (Hindi), batch mode.
