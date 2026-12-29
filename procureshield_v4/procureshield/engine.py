"""ProcureShield AI - OCR extraction + deterministic compliance rules."""
import re, difflib, datetime as dt

REQUIRED = ["GST", "PAN", "UDYAM", "OEM"]          # Startup India is optional
PAN_RE = r"\b[A-Z]{5}\d{4}[A-Z]\b"
GSTIN_RE = r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b"
UDYAM_RE = r"UDYAM-[A-Z]{2}-\d{2}-\d{7}"
DATE_RE = r"(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})"
CH = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# ---------- OCR layer ----------
def extract_text(path):
    from PIL import Image, ImageOps, ImageFilter
    import pytesseract, os
    win = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(win): pytesseract.pytesseract.tesseract_cmd = win
    if path.lower().endswith(".pdf"):
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        if len(text.strip()) > 30:               # digital PDF, no OCR needed
            return text
        from pdf2image import convert_from_path
        imgs = convert_from_path(path, dpi=300)
    else:
        imgs = [Image.open(path)]
    out = []
    for im in imgs:                               # preprocess for clarity
        im = ImageOps.autocontrast(ImageOps.grayscale(im)).filter(ImageFilter.SHARPEN)
        if im.width < 1500:
            im = im.resize((im.width * 2, im.height * 2))
        out.append(pytesseract.image_to_string(im, config="--psm 6"))
    return "\n".join(out)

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
    if "GOODS AND SERVICES TAX" in t or re.search(GSTIN_RE, t): return "GST"
    if "INCOME TAX" in t or re.search(PAN_RE, t): return "PAN"
    return "UNKNOWN"

def fields(kind, text):
    f = {}
    m = re.search(r"(?:legal name|trade name|name of (?:the )?(?:enterprise|firm|business|company)|name)\s*[:\-]\s*(.+)", text, re.I)
    f["name"] = m.group(1).strip() if m else None
    if kind == "GST":
        m = re.search(GSTIN_RE, text); f["gstin"] = m.group(0) if m else None
    if kind == "PAN":
        m = re.search(PAN_RE, text); f["pan"] = m.group(0) if m else None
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
        if not g.get("gstin"): add("FAIL", "FORMAT", "GSTIN not found / invalid format", g["text"][:80])
        elif not gstin_checksum_ok(g["gstin"]): add("FAIL", "FORMAT", f"GSTIN {g['gstin']} fails checksum (possible forgery)", snippet(g["text"], g["gstin"]))
    if p and not p.get("pan"): add("FAIL", "FORMAT", "PAN not found / invalid format", p["text"][:80])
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
