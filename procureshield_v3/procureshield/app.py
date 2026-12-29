import os, tempfile, datetime as dt
from flask import Flask, request, render_template_string, Response
from engine import extract_text, verify, report_html

app = Flask(__name__); LAST = {}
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
#names{margin-top:12px}.chip{display:inline-block;background:#22c55e22;border:1px solid #22c55e66;color:#bbf7d0;padding:4px 10px;border-radius:99px;font-size:13px;margin:3px}.chip a{color:#fca5a5;text-decoration:none;margin-left:6px;font-weight:700}.cnt{color:#9fb0d6;font-size:13px;margin-top:6px}.hint{font-size:12px;color:#9fb0d6;margin-top:6px}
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
</style></head><body><div class=wrap>
<header><div class=logo>🛡️</div><h1>ProcureShield AI</h1>
<div class=tag>Automated vendor document verification for government procurement</div>
<div class=pills><span>⚡ Seconds, not days</span><span>🔍 OCR + rule engine</span><span>🧾 Evidence-backed report</span></div></header>
<form class=card method=post enctype=multipart/form-data>
<div class=row>
<div><label>Vendor name</label><input type=text name=vendor value="Sharma Traders Pvt Ltd"></div>
<div><label>Tender start</label><input type=date name=ts value="2026-11-01" required></div>
<div><label>Tender end</label><input type=date name=te value="2027-10-31" required></div></div>
<label class=drop id=dz>📂 <b>Click to choose</b> or drag &amp; drop all the vendor's documents here (PDF / PNG / JPG)
<div class=hint>You can select many files at once (Ctrl/Shift-click), or add more in several rounds.</div>
<input type=file name=files id=f multiple accept=".pdf,.png,.jpg,.jpeg"></label>
<div id=names></div>
<script>
var f=document.getElementById('f'),dz=document.getElementById('dz'),box=document.getElementById('names'),store=new DataTransfer();
function add(list){for(var x of list){if(![...store.files].some(y=>y.name==x.name))store.items.add(x)}f.files=store.files;draw()}
function draw(){box.innerHTML=[...store.files].map((x,i)=>'<span class=chip>'+x.name+' <a href="#" onclick="rm('+i+');return false">&times;</a></span>').join('')+(store.files.length?'<div class=cnt>'+store.files.length+' file(s) ready</div>':'')}
function rm(i){var t=new DataTransfer();[...store.files].forEach((x,j)=>{if(j!=i)t.items.add(x)});store=t;f.files=store.files;draw()}
f.addEventListener('change',function(){var l=[...this.files];store=new DataTransfer();add(l)});
f.addEventListener('click',function(e){e.stopPropagation()});
['dragover','dragenter'].forEach(ev=>dz.addEventListener(ev,e=>{e.preventDefault();dz.style.background='#60a5fa22'}));
['dragleave','drop'].forEach(ev=>dz.addEventListener(ev,e=>{e.preventDefault();dz.style.background=''}));
dz.addEventListener('drop',e=>add(e.dataTransfer.files));
document.querySelector('form').addEventListener('submit',e=>{if(!store.files.length){e.preventDefault();alert('Please add at least one document')}});
</script>
<button>Verify compliance →</button></form>
{% if html %}<div class=card>{{ html|safe }}<a class=dl href="/download">⬇ Download report</a></div>{% endif %}
<footer>ProcureShield AI · Hack@BVP 8.0 · SDG 8 · 9 · 16</footer></div></body></html>"""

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
    page = "<meta charset=utf-8><body style='font-family:sans-serif;max-width:900px;margin:30px auto'>" + LAST.get("html", "")
    return Response(page, mimetype="text/html",
                    headers={"Content-Disposition": "attachment; filename=compliance_report.html"})

if __name__ == "__main__":
    app.run(debug=True)
