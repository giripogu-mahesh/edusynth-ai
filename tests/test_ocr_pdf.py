import sys
import os

backend_dir = os.path.join(os.path.dirname(__file__), "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.pdf_service import process_pdf, get_ocr_engine

print("Testing OCR Engine initialization...")
engine = get_ocr_engine()
if engine:
    print("SUCCESS: OCR Engine is active.")
else:
    print("WARNING: OCR Engine not available.")

print("PDF Service successfully compiled and loaded.")
