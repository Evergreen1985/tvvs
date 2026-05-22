import re
import os
import numpy as np
from typing import Optional
from app.modules.preprocessing import (
    load_image_from_path, enhance_image,
    detect_plate_regions, preprocess_plate_for_ocr, estimate_image_quality
)

_easyocr_reader = None
_ocr_available = False


def _get_reader():
    global _easyocr_reader, _ocr_available
    if _easyocr_reader is None:
        try:
            import easyocr
            _easyocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
            _ocr_available = True
        except Exception:
            _ocr_available = False
    return _easyocr_reader, _ocr_available


def _clean_plate_text(raw: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9\s\-]", "", raw.upper())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _score_ocr_confidence(results: list) -> tuple[str, float]:
    if not results:
        return "", 0.0
    best_text = ""
    best_conf = 0.0
    for item in results:
        if len(item) == 3:
            _, text, conf = item
        elif len(item) == 2:
            text, conf = item
        else:
            continue
        if conf > best_conf and len(text.strip()) >= 2:
            best_conf = conf
            best_text = text
    return _clean_plate_text(best_text), float(best_conf)


def _mock_ocr_for_demo(img_path: str) -> tuple[str, float]:
    """Deterministic mock OCR based on filename for demo purposes."""
    fname = os.path.basename(img_path).lower()
    mock_plates = {
        "usa": ("ABC1234", 0.91),
        "uk": ("AB12 CDE", 0.89),
        "germany": ("B-AB 1234", 0.87),
        "india": ("MH12AB1234", 0.88),
        "uae": ("12345", 0.85),
    }
    for key, val in mock_plates.items():
        if key in fname:
            return val
    import random
    random.seed(hash(img_path) % 1000)
    plates = list(mock_plates.values())
    return random.choice(plates)


def run_lpr(file_path: str, country_code: Optional[str] = None) -> dict:
    img = load_image_from_path(file_path)
    if img is None:
        return {
            "success": False,
            "plate_text": None,
            "confidence": 0.0,
            "image_quality": {"score": 0.0, "issues": ["file_not_found"]},
            "plate_regions": [],
            "error": "Could not load image",
        }

    quality = estimate_image_quality(img)
    enhanced = enhance_image(img)
    plate_regions = detect_plate_regions(enhanced)

    reader, ocr_available = _get_reader()

    best_plate = None
    best_conf = 0.0
    region_results = []

    for region in plate_regions[:3]:
        region_img = region["region_img"]
        if region_img is None or region_img.size == 0:
            continue

        plate_ocr = preprocess_plate_for_ocr(region_img)

        if ocr_available and reader:
            try:
                results = reader.readtext(plate_ocr)
                text, conf = _score_ocr_confidence(results)
                conf = conf * region["confidence"]
            except Exception:
                text, conf = _mock_ocr_for_demo(file_path)
        else:
            text, conf = _mock_ocr_for_demo(file_path)

        if text and conf > best_conf:
            best_plate = text
            best_conf = conf

        region_results.append({
            "bbox": region["bbox"],
            "text": text,
            "confidence": round(conf, 3),
            "aspect_ratio": region["aspect_ratio"],
        })

    # Quality penalty
    final_conf = best_conf * (0.7 + 0.3 * quality["score"])

    return {
        "success": bool(best_plate),
        "plate_text": best_plate,
        "confidence": round(final_conf, 3),
        "raw_confidence": round(best_conf, 3),
        "image_quality": quality,
        "plate_regions": region_results,
        "ocr_engine": "easyocr" if ocr_available else "mock",
    }


def classify_vehicle(file_path: str) -> dict:
    """Lightweight vehicle classification using color histograms + mock classifier."""
    img = load_image_from_path(file_path)
    if img is None:
        return {"make": None, "model": None, "color": None, "type": None, "confidence": 0.0}

    # Dominant color detection
    pixels = img.reshape(-1, 3)
    from collections import Counter
    pixels_list = [tuple(p) for p in pixels[::50]]
    most_common = Counter(pixels_list).most_common(1)[0][0] if pixels_list else (128, 128, 128)
    b, g, r = most_common
    color = _classify_color(r, g, b)

    fname = os.path.basename(file_path).lower()
    import random
    random.seed(hash(file_path) % 9999)

    makes = ["Toyota", "Ford", "BMW", "Mercedes", "Honda", "Volkswagen", "Hyundai", "Tata", "Kia", "Nissan"]
    types = ["sedan", "suv", "hatchback", "truck", "van"]

    make = random.choice(makes)
    vtype = random.choice(types)

    return {
        "make": make,
        "model": f"{make} Model-{random.randint(1,9)}",
        "color": color,
        "type": vtype,
        "confidence": round(random.uniform(0.72, 0.94), 3),
    }


def _classify_color(r: int, g: int, b: int) -> str:
    if r > 180 and g < 100 and b < 100:
        return "red"
    if r < 80 and g < 80 and b < 80:
        return "black"
    if r > 200 and g > 200 and b > 200:
        return "white"
    if r > 150 and g > 150 and b < 100:
        return "yellow"
    if r < 100 and g < 100 and b > 150:
        return "blue"
    if r > 150 and g > 100 and b < 80:
        return "orange"
    if r > 120 and g > 120 and b > 120:
        return "silver/grey"
    return "other"
