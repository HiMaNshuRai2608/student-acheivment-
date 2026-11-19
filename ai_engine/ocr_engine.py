"""
Document ingestion and OCR.

- PDF: text layer extracted with pypdf.
- Images: OCR with pytesseract (needs the Tesseract program) or RapidOCR, whichever
  is installed. If no OCR engine is available, the app asks the student to type or
  paste the certificate text instead of inventing it.
- Demo certificates are rendered with Pillow for presentations.
"""

import io
import os
import re
from datetime import datetime
from typing import Dict, Any, Optional

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")

_FONT_CANDIDATES = {
    "serif": ["C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/times.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/Library/Fonts/Georgia.ttf"],
    "serif-bold": ["C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/timesbd.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"],
    "sans": ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial.ttf"],
}


def _font(kind: str, size: int):
    for path in _FONT_CANDIDATES.get(kind, []):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def resolve_path(rel_or_abs: str) -> str:
    if not rel_or_abs:
        return ""
    return rel_or_abs if os.path.isabs(rel_or_abs) else os.path.join(BASE_DIR, rel_or_abs)


def save_uploaded_file(file_bytes: bytes, filename: str) -> str:
    """Saves bytes under uploads/ with a unique name and returns the project-relative path."""
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    clean = re.sub(r"[^\w.\-]", "_", os.path.basename(filename))
    name = f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}_{clean}"
    with open(os.path.join(UPLOADS_DIR, name), "wb") as f:
        f.write(file_bytes)
    return f"uploads/{name}"


def save_image(image: Image.Image, filename: str) -> str:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    return save_uploaded_file(buf.getvalue(), filename if filename.lower().endswith(".png") else filename + ".png")


def ocr_backend() -> Optional[str]:
    """Name of the available image OCR engine, or None."""
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return "Tesseract"
    except Exception:
        pass
    try:
        from rapidocr_onnxruntime import RapidOCR  # noqa: F401
        return "RapidOCR"
    except Exception:
        pass
    return None


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        return "\n".join(t for t in (p.extract_text() for p in reader.pages) if t)
    except Exception as e:
        print(f"[OCR] PDF extraction failed: {e}")
        return ""


def extract_text_from_image(image: Image.Image) -> str:
    backend = ocr_backend()
    try:
        if backend == "Tesseract":
            import pytesseract
            return pytesseract.image_to_string(image).strip()
        if backend == "RapidOCR":
            import numpy as np
            from rapidocr_onnxruntime import RapidOCR
            result, _ = RapidOCR()(np.array(image.convert("RGB")))
            return " ".join(r[1] for r in (result or [])).strip()
    except Exception as e:
        print(f"[OCR] Image OCR failed: {e}")
    return ""


def generate_sample_certificate_image(
    student_name: str = "Himanshu Rai",
    event_title: str = "Smart India Hackathon 2026",
    category: str = "Hackathon",
    position: str = "1st Prize Winner",
    organization: str = "Ministry of Education & AICTE",
    date_str: str = "March 2026",
    cert_id: str = "SIH-2026-98124",
) -> Image.Image:
    """Renders a clean certificate image (used for demos and for records without a file)."""
    w, h = 1200, 800
    img = Image.new("RGB", (w, h), "#FFFFFF")
    d = ImageDraw.Draw(img)
    d.rectangle([(24, 24), (w - 24, h - 24)], outline="#1E3A8A", width=6)
    d.rectangle([(40, 40), (w - 40, h - 40)], outline="#93C5FD", width=2)

    d.text((w // 2, 120), "CERTIFICATE OF ACHIEVEMENT", fill="#1E3A8A", anchor="mm", font=_font("serif-bold", 52))
    d.text((w // 2, 180), f"Issued by {organization}", fill="#475569", anchor="mm", font=_font("sans", 26))
    d.text((w // 2, 270), "This is proudly presented to", fill="#64748B", anchor="mm", font=_font("sans", 26))
    d.text((w // 2, 340), student_name, fill="#0F172A", anchor="mm", font=_font("serif-bold", 60))
    d.line([(w // 2 - 280, 385), (w // 2 + 280, 385)], fill="#CBD5E1", width=2)
    body = f"for {position} in {event_title}\n({category})"
    d.multiline_text((w // 2, 470), body, fill="#334155", anchor="mm", align="center", spacing=14, font=_font("sans", 32))

    small = _font("sans", 22)
    d.line([(140, 640), (440, 640)], fill="#94A3B8", width=2)
    d.text((290, 670), f"Date: {date_str}", fill="#475569", anchor="mm", font=small)
    d.line([(w - 440, 640), (w - 140, 640)], fill="#94A3B8", width=2)
    d.text((w - 290, 670), f"Certificate ID: {cert_id}", fill="#475569", anchor="mm", font=small)
    return img


def process_document(file_bytes: bytes, filename: str) -> Dict[str, Any]:
    """
    Saves the upload and extracts its text.
    Returns raw_text (may be empty), preview_image (PIL image for image files),
    file_path (project-relative) and method (how the text was obtained).
    """
    file_path = save_uploaded_file(file_bytes, filename)
    ext = os.path.splitext(filename)[1].lower()
    raw_text, preview, method = "", None, None

    if ext == ".pdf":
        raw_text = extract_text_from_pdf(file_bytes)
        method = "PDF text layer" if raw_text.strip() else None
    elif ext in (".png", ".jpg", ".jpeg", ".webp"):
        try:
            preview = Image.open(io.BytesIO(file_bytes))
            preview.load()
            raw_text = extract_text_from_image(preview)
            method = ocr_backend() if raw_text.strip() else None
        except Exception as e:
            print(f"[OCR] Could not open image: {e}")

    return {
        "file_path": file_path,
        "filename": filename,
        "raw_text": raw_text.strip(),
        "preview_image": preview,
        "method": method,
        "needs_manual_text": len(raw_text.strip()) < 15,
    }


if __name__ == "__main__":
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    generate_sample_certificate_image().save(os.path.join(UPLOADS_DIR, "demo_certificate.png"))
    print("OCR backend:", ocr_backend() or "none (manual text entry)")
