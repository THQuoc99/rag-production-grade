"""Synthetic, local-only probe of the installed OCR detector; not an accuracy benchmark."""

import json
import time
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.ingest.image_ocr import create_engine
from tests.document_fixtures import image_pdf


def main():
    engine = create_engine()
    cases = {}
    for name in ("illustration", "clear_text", "small_text", "scanned_pdf"):
        image = Image.new("RGB", (800, 480), "white")
        draw = ImageDraw.Draw(image)
        if name == "illustration":
            draw.ellipse((80, 60, 330, 310), fill="steelblue")
            draw.polygon([(370, 350), (560, 70), (740, 350)], fill="darkgreen")
        else:
            font = ImageFont.truetype("arial.ttf", 10 if name == "small_text" else 40)
            draw.text((40, 100), "INVOICE 125 TOTAL 48000", fill="black", font=font)
        if name == "scanned_pdf":
            import pypdfium2 as pdfium

            encoded = BytesIO()
            image.save(encoded, format="PNG")
            document = pdfium.PdfDocument(image_pdf(encoded.getvalue()))
            page = document[0]
            bitmap = page.render(scale=2)
            pixels = np.array(bitmap.to_pil().convert("RGB"))
            bitmap.close()
            page.close()
            document.close()
        else:
            pixels = np.asarray(image)
        start = time.perf_counter()
        result = engine(pixels, use_det=True, use_cls=False, use_rec=False)
        boxes = 0 if result.boxes is None else len(result.boxes)
        cases[name] = {"boxes": boxes, "seconds": round(time.perf_counter() - start, 3)}
    print(json.dumps({"cases": cases, "detector_loaded": engine.text_det is not None,
                      "classifier_loaded": engine.text_cls is not None,
                      "recognizer_loaded": engine.text_rec is not None}, indent=2))


if __name__ == "__main__":
    main()
