from engine import ocr_engine, extract_text
eng = ocr_engine()
print("OCR engine:", eng or "NONE  ->  run: py -m pip install rapidocr-onnxruntime")
if eng:
    print("--- text read from samples/images_clean/PAN_Card.png ---")
    print(extract_text("samples/images_clean/PAN_Card.png"))
