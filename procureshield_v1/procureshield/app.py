import os, tempfile, datetime as dt
from flask import Flask, request, render_template_string, Response
from engine import extract_text, verify, report_html

app = Flask(__name__); LAST = {}
PAGE = """<!doctype html><title>ProcureShield AI</title>
<body style="font-family:system-ui;max-width:900px;margin:30px auto">
<h1>🛡️ ProcureShield AI</h1><p>Upload the vendor's document bundle (PDF / image).</p>
<form method=post enctype=multipart/form-data>
Vendor: <input name=vendor value="Vendor"><br><br>
Tender start: <input type=date name=ts required> Tender end: <input type=date name=te required><br><br>
<input type=file name=files multiple required> <button>Verify</button></form>
{% if html %}<hr>{{ html|safe }}<p><a href="/download">Download report</a></p>{% endif %}"""

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        texts = {}
        for f in request.files.getlist("files"):
            p = os.path.join(tempfile.mkdtemp(), f.filename); f.save(p)
            texts[f.filename] = extract_text(p)
        ts, te = (dt.date.fromisoformat(request.form[k]) for k in ("ts", "te"))
        st, F, docs = verify(texts, ts, te)
        LAST["html"] = report_html(st, F, docs, request.form["vendor"])
        return render_template_string(PAGE, html=LAST["html"])
    return render_template_string(PAGE, html=None)

@app.route("/download")
def download():
    return Response(LAST.get("html", ""), mimetype="text/html",
                    headers={"Content-Disposition": "attachment; filename=compliance_report.html"})

if __name__ == "__main__":
    app.run(debug=True)
