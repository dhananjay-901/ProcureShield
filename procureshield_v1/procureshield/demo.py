"""Runs the rules engine on sample OCR text (no Tesseract needed)."""
import datetime as dt
from engine import verify, make_gstin, report_html
G = make_gstin("07ABCDE1234F1Z")
GOOD = {
 "gst.pdf": f"Goods and Services Tax Registration\nLegal Name: M/s Sharma Traders Pvt Ltd\nGSTIN: {G}\nValid upto: 31/12/2030",
 "pan.pdf": "Income Tax Department\nName: Sharma Traders Private Limited\nPermanent Account Number: ABCDE1234F",
 "udyam.pdf": "Udyam Registration Certificate\nUDYAM-DL-01-1234567\nName of Enterprise: Sharma Traders Pvt Ltd",
 "oem.pdf": "Authorization Letter from OEM manufacturer\nValid from: 01/01/2026\nValid up to: 31/12/2027",
}
BAD = dict(GOOD)
BAD["udyam.pdf"] = BAD["udyam.pdf"].replace("Sharma Traders", "Sharma Trader")
BAD["oem.pdf"] = BAD["oem.pdf"].replace("31/12/2027", "30/06/2026")
BAD["gst.pdf"] = BAD["gst.pdf"].replace(G, G[:-1] + ("A" if G[-1] != "A" else "B"))
if __name__ == "__main__":
    ts, te = dt.date(2026, 11, 1), dt.date(2027, 10, 31)
    for label, d in (("CLEAN BUNDLE", GOOD), ("TAMPERED BUNDLE", BAD)):
        st, F, docs = verify(d, ts, te, today=dt.date(2026, 10, 17))
        print(f"\n== {label}: {st}")
        for f in F: print(f"  [{f['level']}] {f['rule']}: {f['msg']}")
        open(f"samples/{label.split()[0].lower()}_report.html", "w").write(report_html(st, F, docs, label))
