"""Generates realistic test documents: samples/clean/ and samples/tampered/ (PDFs + one scanned PNG)."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from engine import make_gstin

G = make_gstin("07ABCDE1234F1Z")
BADG = G[:-1] + ("A" if G[-1] != "A" else "B")

def pdf(path, title, color, lines):
    c = canvas.Canvas(path, pagesize=A4); w, h = A4
    c.setFillColorRGB(*color); c.rect(0, h - 90, w, 90, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 20); c.drawString(40, h - 55, title)
    c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica", 13); y = h - 150
    for l in lines: c.drawString(50, y, l); y -= 28
    c.setStrokeColorRGB(.6, .6, .6); c.rect(30, 40, w - 60, h - 150, fill=0)
    c.setFont("Helvetica-Oblique", 9); c.drawString(50, 55, "System generated test document - for demonstration only")
    c.save()

def png(path, title, lines):
    im = Image.new("RGB", (1300, 640), (250, 247, 235)); d = ImageDraw.Draw(im)
    try: f, fb = ImageFont.truetype("DejaVuSans.ttf", 38), ImageFont.truetype("DejaVuSans-Bold.ttf", 46)
    except OSError: f = fb = ImageFont.load_default()
    d.rectangle([0, 0, 1300, 110], fill=(30, 64, 140)); d.text((30, 28), title, fill="white", font=fb)
    y = 170
    for l in lines: d.text((40, y), l, fill=(20, 20, 20), font=f); y += 80
    im = im.rotate(0.8, fillcolor=(235, 235, 235)).filter(ImageFilter.GaussianBlur(0.6))  # scan-like
    im.save(path)

def bundle(folder, gstin, udyam_name, oem_to):
    os.makedirs(folder, exist_ok=True)
    pdf(f"{folder}/GST_Certificate.pdf", "Goods and Services Tax Registration Certificate", (.1, .4, .2), [
        "Legal Name: M/s Sharma Traders Pvt Ltd", f"GSTIN: {gstin}", "State: Delhi",
        "Date of Registration: 01/04/2019", "Valid upto: 31/12/2030"])
    png(f"{folder}/PAN_Card_scan.png", "INCOME TAX DEPARTMENT", [
        "Name: Sharma Traders Private Limited", "Permanent Account Number: ABCDE1234F", "Date of Incorporation: 12/03/2018"])
    pdf(f"{folder}/Udyam_Certificate.pdf", "Udyam Registration Certificate (MSME)", (.5, .2, .1), [
        "UDYAM-DL-01-1234567", f"Name of Enterprise: {udyam_name}", "Type: Small Enterprise", "Date of Udyam Registration: 15/06/2021"])
    pdf(f"{folder}/OEM_Authorization.pdf", "Authorization Letter from OEM Manufacturer", (.2, .2, .5), [
        "We, Acme Industries Ltd, the original equipment manufacturer,", "hereby authorise M/s Sharma Traders Pvt Ltd as our dealer.",
        "Valid from: 01/01/2026", f"Valid up to: {oem_to}"])
    pdf(f"{folder}/Startup_India.pdf", "Startup India - DPIIT Recognition Certificate", (.6, .3, .0), [
        "Name of Enterprise: Sharma Traders Pvt Ltd", "Recognition No: DIPP12345", "Valid upto: 31/03/2031"])

def images_bundle(folder, gstin, udyam_name, oem_to):
    os.makedirs(folder, exist_ok=True)
    png(f"{folder}/GST_Certificate.jpg", "GST REGISTRATION CERTIFICATE", ["Legal Name: M/s Sharma Traders Pvt Ltd", f"GSTIN: {gstin}", "Valid upto: 31/12/2030"])
    png(f"{folder}/PAN_Card.png", "INCOME TAX DEPARTMENT", ["Name: Sharma Traders Private Limited", "Permanent Account Number: ABCDE1234F"])
    png(f"{folder}/Udyam_Certificate.jpeg", "UDYAM REGISTRATION CERTIFICATE", ["UDYAM-DL-01-1234567", f"Name of Enterprise: {udyam_name}"])
    png(f"{folder}/OEM_Authorization.png", "OEM AUTHORIZATION LETTER", ["Authorised by the OEM manufacturer", "Valid from: 01/01/2026", f"Valid up to: {oem_to}"])

images_bundle("samples/images_clean", G, "Sharma Traders Pvt Ltd", "31/12/2027")
images_bundle("samples/images_tampered", BADG, "Sharma Trader Pvt Ltd", "30/06/2026")
bundle("samples/clean", G, "Sharma Traders Pvt Ltd", "31/12/2027")
bundle("samples/tampered", BADG, "Sharma Trader Pvt Ltd", "30/06/2026")
os.remove("samples/tampered/Startup_India.pdf")
print("Generated samples/clean and samples/tampered")
