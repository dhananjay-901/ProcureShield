import re, difflib, datetime as dt

REQUIRED = ["GST", "PAN", "UDYAM", "OEM"]          # Startup India is optional
PAN_RE = r"\b[A-Z]{5}\d{4}[A-Z]\b"
GSTIN_RE = r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b"
UDYAM_RE = r"UDYAM-[A-Z]{2}-\d{2}-\d{7}"
DATE_RE = r"(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})"
CH = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# ---------- OCR layer (images + scanned PDFs) ----------
_RAPID = None
def _rapid():                      # pure-pip OCR, no system install needed
    global _RAPID
    if _RAPID is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _RAPID = RapidOCR()
        except Exception:
            _RAPID = False
    return _RAPID

def _tesseract_ok():
    try:
        import pytesseract, os, shutil
        if not shutil.which("tesseract"):
            for p in (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
                if os.path.exists(p): pytesseract.pytesseract.tesseract_cmd = p; break
        pytesseract.get_tesseract_version(); return True
    except Exception:
        return False

def ocr_engine():
    """Name of the OCR engine that will be used, or None."""
    if _rapid(): return "RapidOCR (built-in)"
    if _tesseract_ok(): return "Tesseract"
    return None

def _load_image(path):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path))
    if im.mode in ("RGBA", "LA", "P"):                       # flatten transparency onto white
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    im = im.convert("RGB")
    if im.width < 1400: im = im.resize((im.width * 2, im.height * 2))
    elif im.width > 3200: im = im.resize((3200, int(im.height * 3200 / im.width)))
    return im

def _group_lines(items):          # merge OCR boxes on the same row into one text line
    rows = []
    for box, txt, _ in sorted(items, key=lambda r: sum(p[1] for p in r[0]) / 4):
        y = sum(p[1] for p in box) / 4; h = max(abs(box[3][1] - box[0][1]), 1); x = box[0][0]
        if rows and abs(rows[-1]["y"] - y) < 0.6 * h: rows[-1]["w"].append((x, txt))
        else: rows.append(dict(y=y, w=[(x, txt)]))
    return "\n".join(" ".join(t for _, t in sorted(r["w"])) for r in rows)

def ocr_image(im):
    from PIL import ImageOps, ImageFilter
    r = _rapid()
    if r:
        import numpy as np
        res, _ = r(np.array(ImageOps.autocontrast(im)))
        return _group_lines(res) if res else ""
    if _tesseract_ok():
        import pytesseract
        g = ImageOps.autocontrast(ImageOps.grayscale(im)).filter(ImageFilter.SHARPEN)
        return pytesseract.image_to_string(g, config="--psm 6")
    raise RuntimeError("No OCR engine found. Run: py -m pip install rapidocr-onnxruntime")

def extract_text(path):
    if path.lower().endswith(".pdf"):
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        if len(text.strip()) > 30: return text                 # digital PDF, no OCR needed
        try:
            import pypdfium2 as pdfium
            pdf = pdfium.PdfDocument(path)
            imgs = [pg.render(scale=2.5).to_pil() for pg in pdf]
        except ImportError:
            from pdf2image import convert_from_path
            imgs = convert_from_path(path, dpi=300)
        return "\n".join(ocr_image(im.convert("RGB")) for im in imgs)
    return ocr_image(_load_image(path))                         # jpg, jpeg, png, webp, bmp, tiff, gif

# ---------- helpers ----------
def gstin_checksum_ok(g):
    t = 0
    for i, c in enumerate(g[:14]):
        f = CH.index(c) * (1 if i % 2 == 0 else 2)
        t += f // 36 + f % 36
    return CH[(36 - t % 36) % 36] == g[14]

def make_gstin(base14):                           # used by demo/tests
    t = 0
    for i, c in enumerate(base14):
        f = CH.index(c) * (1 if i % 2 == 0 else 2)
        t += f // 36 + f % 36
    return base14 + CH[(36 - t % 36) % 36]


_D = dict(O="0", Q="0", I="1", L="1", S="5", B="8", G="6", Z="2")
_L = {v: k for k, v in _D.items() if k in "OIS" or k in "BGZ"}
def _fix(tok, kinds):
    """Repair classic OCR confusions (O/0, I/1, S/5, B/8...) using each position's expected type."""
    if len(tok) != len(kinds): return None
    out = []
    for c, k in zip(tok, kinds):
        if k == "D": c = _D.get(c, c)
        elif k == "L": c = _L.get(c, c)
        elif k == "Z": c = "Z" if c in "Z2" else c
        out.append(c)
    return "".join(out)

def read_id(text, label, kinds, strict_re):
    m = re.search(strict_re, text)
    if m: return m.group(0), None
    m = re.search(label + r"[^A-Z0-9]{0,4}([A-Z0-9 ]{" + str(len(kinds) - 2) + r",}?)(?:\n|$)", text.upper())
    raw = m.group(1).replace(" ", "") if m else None
    fixed = _fix(raw, kinds) if raw else None
    if fixed and re.fullmatch(strict_re.replace(r"\b", ""), fixed): return fixed, raw
    return None, raw

def parse_date(s):
    s = s.strip().replace("-", "/")
    for f in ("%d/%m/%Y", "%d %B %Y", "%d %b %Y"):
        try: return dt.datetime.strptime(s, f).date()
        except ValueError: pass

def norm_name(n):
    n = re.sub(r"[^a-z0-9 ]", " ", n.lower())
    n = re.sub(r"\b(m s|ms|pvt|private|ltd|limited|llp|the)\b", " ", n)
    return " ".join(n.split())

def snippet(text, needle):
    i = text.find(needle)
    return text[max(0, i - 25): i + len(needle) + 25].replace("\n", " ").strip() if i >= 0 else ""

def classify(text):
    t = text.upper()
    if "UDYAM" in t: return "UDYAM"
    if "STARTUP INDIA" in t or "DPIIT" in t: return "STARTUP"
    if "AUTHORI" in t and ("OEM" in t or "MANUFACTURER" in t): return "OEM"
    if "GOODS AND SERVICES TAX" in t or "GSTIN" in t or "GST REG" in t or "GST CERT" in t or re.search(GSTIN_RE, t): return "GST"
    if "INCOME TAX" in t or "PERMANENT ACCOUNT" in t or re.search(PAN_RE, t): return "PAN"
    return "UNKNOWN"

def fields(kind, text):
    f = {}
    m = re.search(r"(?:(?:legal name|trade name|name of (?:the )?(?:enterprise|firm|business|company|unit))\s*[:\-.]?|\bname\s*[:\-])\s*(.+)", text, re.I)
    f["name"] = m.group(1).strip() if m else None
    if kind == "GST":
        f["gstin"], f["raw"] = read_id(text, r"GSTIN", "DDLLLLLDDDDLAZA", GSTIN_RE)
    if kind == "PAN":
        f["pan"], f["raw"] = read_id(text, r"(?:PERMANENT ACCOUNT NUMBER|PAN)", "LLLLLDDDDL", PAN_RE)
    if kind == "UDYAM":
        m = re.search(UDYAM_RE, text); f["udyam"] = m.group(0) if m else None
    m = re.search(r"(?:valid (?:up ?to|till|until|to)|expiry date|date of expiry)\s*[:\-]?\s*" + DATE_RE, text, re.I)
    f["expiry"] = parse_date(m.group(1)) if m else None
    m = re.search(r"valid from\s*[:\-]?\s*" + DATE_RE, text, re.I)
    f["start"] = parse_date(m.group(1)) if m else None
    return f

# ---------- rules ----------
def verify(texts, tender_start, tender_end, today=None):
    """texts: {filename: ocr_text}. Returns (status, findings, docs)."""
    today = today or dt.date.today()
    docs, F = {}, []
    def add(level, rule, msg, ev=""): F.append(dict(level=level, rule=rule, msg=msg, evidence=ev))

    for fn, tx in texts.items():
        k = classify(tx)
        if k == "UNKNOWN":
            add("REVIEW", "CLASSIFY", f"{fn}: could not identify document type", tx[:80]); continue
        docs[k] = dict(file=fn, text=tx, **fields(k, tx))

    for r in REQUIRED:                                           # completeness
        if r not in docs: add("FAIL", "MISSING", f"Mandatory document missing: {r}")
    if "STARTUP" not in docs: add("INFO", "MISSING", "Startup India certificate not submitted (optional)")

    g, p, u = docs.get("GST", {}), docs.get("PAN", {}), docs.get("UDYAM", {})
    if g:                                                        # format checks
        if not g.get("gstin"):
            if g.get("raw"): add("REVIEW", "FORMAT", f"GSTIN read as '{g['raw']}' is not a valid GSTIN - forged or misread by OCR; check manually", g["raw"])
            else: add("FAIL", "FORMAT", "GSTIN not found", g["text"][:80])
        elif not gstin_checksum_ok(g["gstin"]): add("FAIL", "FORMAT", f"GSTIN {g['gstin']} fails checksum (possible forgery; if from a scan, confirm no OCR misread)", snippet(g["text"], g["gstin"]))
    if p and not p.get("pan"):
        if p.get("raw"): add("REVIEW", "FORMAT", f"PAN read as '{p['raw']}' is not a valid PAN - forged or misread by OCR; check manually", p["raw"])
        else: add("FAIL", "FORMAT", "PAN not found", p["text"][:80])
    if u and not u.get("udyam"): add("FAIL", "FORMAT", "Udyam number not found / invalid format", u["text"][:80])
    if g.get("gstin") and p.get("pan"):                          # GSTIN embeds PAN
        if g["gstin"][2:12] != p["pan"]:
            add("FAIL", "CROSS", f"PAN inside GSTIN ({g['gstin'][2:12]}) != PAN card ({p['pan']})", snippet(p["text"], p["pan"]))
        else: add("PASS", "CROSS", "PAN matches PAN embedded in GSTIN")

    names = {k: d["name"] for k, d in docs.items() if d.get("name") and k in ("GST", "PAN", "UDYAM", "STARTUP")}
    ks = list(names)
    for i in range(len(ks)):                                     # name cross-match
        for j in range(i + 1, len(ks)):
            a, b = names[ks[i]], names[ks[j]]
            s = difflib.SequenceMatcher(None, norm_name(a), norm_name(b)).ratio()
            tag = f"{ks[i]} vs {ks[j]}: '{a}' / '{b}'"
            if s >= 0.98: add("PASS", "NAME", tag + " match")
            elif s >= 0.80: add("REVIEW", "NAME", tag + f" - subtle mismatch ({s:.0%})", tag)
            else: add("FAIL", "NAME", tag + f" - mismatch ({s:.0%})", tag)

    for k, d in docs.items():                                    # expiry
        e = d.get("expiry")
        if e and e < today: add("FAIL", "EXPIRY", f"{k} expired on {e}", snippet(d["text"], e.strftime("%d")))
        elif e: add("PASS", "EXPIRY", f"{k} valid until {e}")

    o = docs.get("OEM")                                          # OEM covers tender period
    if o:
        if not o.get("expiry"): add("REVIEW", "OEM", "OEM authorization validity date not readable", o["text"][:80])
        else:
            if o["expiry"] < tender_end: add("FAIL", "OEM", f"OEM authorization ends {o['expiry']} before tender ends {tender_end}")
            elif o.get("start") and o["start"] > tender_start: add("FAIL", "OEM", f"OEM authorization starts {o['start']} after tender starts {tender_start}")
            else: add("PASS", "OEM", "OEM authorization covers the entire tender period")

    lv = {f["level"] for f in F}
    status = "Non-Compliant" if "FAIL" in lv else "Needs Review" if "REVIEW" in lv else "Compliant"
    return status, F, docs

def report_html(status, F, docs, vendor="Vendor", total=None):
    col = {"FAIL": "#c0392b", "REVIEW": "#d68910", "PASS": "#1e8449", "INFO": "#566573"}
    rows = "".join(f"<tr><td style='color:{col[f['level']]}'><b>{f['level']}</b></td><td>{f['rule']}</td>"
                   f"<td>{f['msg']}</td><td><i>{f['evidence']}</i></td></tr>" for f in F)
    key = lambda d: d.get("gstin") or d.get("pan") or d.get("udyam") or "-"
    drows = "".join(f"<tr><td>{k}</td><td>{d['file']}</td><td>{d.get('name') or '-'}</td><td>{key(d)}</td><td>{d.get('expiry') or '-'}</td></tr>" for k, d in docs.items())
    n = {"FAIL": 0, "REVIEW": 0, "PASS": 0}
    for f in F:
        if f["level"] in n: n[f["level"]] += 1
    summ = f"<p class=meta>{total or len(docs)} document(s) analysed &middot; {n['PASS']} passed &middot; {n['REVIEW']} need review &middot; {n['FAIL']} failed</p>"
    return (f"<h2>Compliance Report</h2><p class=meta><b>{vendor}</b> &middot; {dt.date.today()}</p>"
            f"<div class='verdict v{status[0]}'>Overall status: {status}</div>{summ}<h3>Findings</h3><table>"
            f"<tr><th>Level</th><th>Rule</th><th>Finding</th><th>Evidence</th></tr>{rows}</table>"
            f"<h3>Documents analysed</h3><table><tr><th>Type</th><th>File</th><th>Name</th><th>ID number</th><th>Expiry</th></tr>{drows}</table>")
