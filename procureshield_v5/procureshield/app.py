import os, tempfile, datetime as dt
from flask import Flask, request, render_template_string, Response
from engine import extract_text, verify, report_html, ocr_engine

app = Flask(__name__); LAST = {}

@app.context_processor
def _ctx(): return dict(ocr=ocr_engine())
PAGE = """<!doctype html><html><head><meta charset=utf-8><title>ProcureShield AI</title>
<meta name=viewport content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}
body{margin:0;min-height:100vh;font-family:'Segoe UI',system-ui,sans-serif;color:#e8eefc;
background:radial-gradient(circle at 15% 10%,#1d4ed8 0,transparent 35%),radial-gradient(circle at 85% 90%,#7c3aed 0,transparent 35%),#0b1020}
.wrap{max-width:980px;margin:0 auto;padding:40px 20px}
header{text-align:center;margin-bottom:28px}
.logo{font-size:54px}
h1{margin:6px 0;font-size:40px;letter-spacing:-1px;background:linear-gradient(90deg,#60a5fa,#c084fc);-webkit-background-clip:text;color:transparent}
.tag{color:#9fb0d6}
.pills{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:14px}
.pills span{background:#ffffff14;border:1px solid #ffffff22;padding:5px 12px;border-radius:99px;font-size:13px}
.card{background:#ffffff0f;border:1px solid #ffffff1f;backdrop-filter:blur(14px);border-radius:20px;padding:26px;box-shadow:0 20px 60px #0008;margin-bottom:24px}
label{font-size:13px;color:#9fb0d6;display:block;margin-bottom:5px}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin-bottom:18px}
input[type=text],input[type=date]{width:100%;padding:11px;border-radius:10px;border:1px solid #ffffff2a;background:#0b1020aa;color:#fff;color-scheme:dark}
.drop{border:2px dashed #60a5fa88;border-radius:16px;padding:30px;text-align:center;cursor:pointer;transition:.2s;display:block}
.drop:hover{background:#60a5fa14;border-color:#60a5fa}
.drop input{display:none}
#names{margin-top:12px}.chipx{display:inline-block;background:#22c55e22;border:1px solid #22c55e66;color:#bbf7d0;padding:4px 10px;border-radius:99px;font-size:13px;margin:3px}.chip a{color:#fca5a5;text-decoration:none;margin-left:6px;font-weight:700}.cnt{color:#9fb0d6;font-size:13px;margin-top:6px}.hint{font-size:12px;color:#9fb0d6;margin-top:6px}
button{margin-top:18px;width:100%;padding:14px;border:0;border-radius:12px;font-size:16px;font-weight:700;color:#fff;cursor:pointer;
background:linear-gradient(90deg,#2563eb,#7c3aed);transition:.2s}
button:hover{transform:translateY(-2px);box-shadow:0 10px 30px #7c3aed66}
h2{margin-top:0}.meta{color:#9fb0d6;font-size:14px}
.verdict{padding:16px;border-radius:14px;font-size:22px;font-weight:700;text-align:center;margin:14px 0}
.vC{background:#16a34a33;border:1px solid #22c55e;color:#86efac}
.vN{background:#dc262633;border:1px solid #ef4444;color:#fca5a5}
.vNe{background:#d9770633;border:1px solid #f59e0b;color:#fcd34d}
table{width:100%;border-collapse:collapse;font-size:14px}
th{text-align:left;color:#9fb0d6;padding:8px;border-bottom:1px solid #ffffff2a}
td{padding:9px 8px;border-bottom:1px solid #ffffff12;vertical-align:top}
td i{color:#9fb0d6}
a.dl{display:inline-block;margin-top:16px;padding:10px 18px;border-radius:10px;background:#ffffff1a;color:#fff;text-decoration:none}
a.dl:hover{background:#ffffff30}
footer{text-align:center;color:#6b7aa1;font-size:12px}
.chip{display:inline-block;background:#22c55e22;border:1px solid #22c55e66;color:#bbf7d0;padding:4px 10px;border-radius:99px;font-size:13px;margin:3px}#names{margin-top:12px}.cnt{color:#9fb0d6;font-size:13px;margin-top:6px}.hint{font-size:12px;color:#9fb0d6;margin-top:6px}.err{color:#fca5a5}.ocr{padding:10px 16px;border-radius:12px;font-size:13px;text-align:center;margin-bottom:18px}.ocr.ok{background:#16a34a22;border:1px solid #22c55e66;color:#bbf7d0}.ocr.bad{background:#dc262633;border:1px solid #ef4444;color:#fecaca}code{background:#0008;padding:2px 6px;border-radius:6px}</style></head><body><div class=wrap>
<header><div class=logo>🛡️</div><h1>ProcureShield AI</h1>
<div class=tag>Automated vendor document verification for government procurement</div>
<div class=pills><span>⚡ Seconds, not days</span><span>🔍 OCR + rule engine</span><span>🧾 Evidence-backed report</span></div></header>
{% if ocr %}<div class='ocr ok'>✅ OCR engine ready: {{ ocr }} &middot; images (JPG, PNG, WEBP, BMP, TIFF) and scanned PDFs supported</div>{% else %}<div class='ocr bad'>⚠️ No OCR engine found, so images cannot be read yet. Run <code>py -m pip install rapidocr-onnxruntime</code> then restart this app.</div>{% endif %}
<form class=card method=post enctype=multipart/form-data>
<div class=row>
<div><label>Vendor name</label><input type=text name=vendor value="Sharma Traders Pvt Ltd"></div>
<div><label>Tender start</label><input type=date name=ts value="{{ ts }}" required></div>
<div><label>Tender end</label><input type=date name=te value="{{ te }}" required></div></div>
<label class=drop>📂 <b>Click to choose</b> all the vendor's documents at once (PDF / JPG / PNG / any image)
<div class=hint>Tip: open the folder and press Ctrl+A to select every file, then Open.</div>
<input type=file name=files id=f multiple required accept=".pdf,image/*"
 onchange="var l=[...this.files];document.getElementById('names').innerHTML=l.map(x=>'<span class=chip>'+x.name+'</span>').join('')+'<div class=cnt>'+l.length+' file(s) ready</div>'"></label>
<div id=names></div>
<button>Verify all documents →</button>
<div class=hint style="text-align:center;margin-top:14px">No files handy? Try a built-in sample:
 <a style="color:#93c5fd" href="/demo/clean">clean bundle</a> · <a style="color:#93c5fd" href="/demo/tampered">tampered bundle</a></div></form>
{% if html %}<div class=card id=report>{{ html|safe }}<a class=dl href="/download">⬇ Download report</a></div>
<script>document.getElementById('report').scrollIntoView({behavior:'smooth'})</script>{% endif %}
<footer>ProcureShield AI · Hack@BVP 8.0 · SDG 8 · 9 · 16</footer></div></body></html>"""

DEFAULT = dict(ts="2026-11-01", te="2027-10-31")

def run(files, ts, te, vendor):
    """files: {display_name: path}. Reads every document, then builds ONE combined report."""
    texts, errors = {}, []
    for name, path in files.items():
        try: texts[name] = extract_text(path)
        except Exception as e: errors.append((name, str(e).strip().splitlines()[0][:150]))
    st, F, docs = verify(texts, ts, te)
    for name, err in errors:
        F.insert(0, dict(level="REVIEW", rule="OCR", msg=f"{name}: could not be read ({err})",
                         evidence="Install an OCR engine: py -m pip install rapidocr-onnxruntime"))
    if errors and st == "Compliant": st = "Needs Review"
    LAST["html"] = report_html(st, F, docs, vendor, total=len(files))
    return LAST["html"]

@app.route("/", methods=["GET", "POST"])
def home():
    html = None
    if request.method == "POST":
        files = {}
        for f in request.files.getlist("files"):
            if not f.filename: continue
            p = os.path.join(tempfile.mkdtemp(), os.path.basename(f.filename)); f.save(p)
            files[f.filename] = p
        ts, te = (dt.date.fromisoformat(request.form[k]) for k in ("ts", "te"))
        html = run(files, ts, te, request.form["vendor"])
    return render_template_string(PAGE, html=html, **DEFAULT)

@app.route("/demo/<kind>")
def demo(kind):
    d = os.path.join(os.path.dirname(__file__), "samples", "clean" if kind == "clean" else "tampered")
    files = {fn: os.path.join(d, fn) for fn in sorted(os.listdir(d))}
    html = run(files, dt.date(2026, 11, 1), dt.date(2027, 10, 31), f"Sample {kind} bundle")
    return render_template_string(PAGE, html=html, **DEFAULT)

@app.route("/download")
def download():
    page = "<meta charset=utf-8><style>body{font-family:sans-serif;max-width:900px;margin:30px auto}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:6px;text-align:left}.verdict{padding:12px;font-size:20px;font-weight:bold;margin:12px 0;border:2px solid #888}</style>" + LAST.get("html", "")
    return Response(page, mimetype="text/html", headers={"Content-Disposition": "attachment; filename=compliance_report.html"})

if __name__ == "__main__":
    app.run(debug=True)
