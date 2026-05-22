import cv2
import numpy as np
from PIL import Image
import io
import os
from typing import Optional


def load_image_from_bytes(data: bytes) -> Optional[np.ndarray]:
    nparr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    return img


def load_image_from_path(path: str) -> Optional[np.ndarray]:
    if not os.path.exists(path):
        return None
    return cv2.imread(path)


def enhance_image(img: np.ndarray) -> np.ndarray:
    if img is None:
        return img

    # Resize if too small
    h, w = img.shape[:2]
    if w < 640:
        scale = 640 / w
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)

    # Convert to LAB for CLAHE
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    lab = cv2.merge([l, a, b])
    img = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

    # Denoise
    img = cv2.fastNlMeansDenoisingColored(img, None, 10, 10, 7, 21)
    return img


def detect_plate_regions(img: np.ndarray) -> list[dict]:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.bilateralFilter(gray, 11, 17, 17)
    edges = cv2.Canny(blur, 30, 200)

    contours, _ = cv2.findContours(edges.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:30]

    plate_regions = []
    h_img, w_img = img.shape[:2]

    for contour in contours:
        peri = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.018 * peri, True)

        if len(approx) == 4:
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = w / float(h)
            area = cv2.contourArea(contour)

            if 1.5 <= aspect_ratio <= 6.0 and area > 500:
                region_img = img[y:y+h, x:x+w]
                plate_regions.append({
                    "bbox": {"x": x, "y": y, "w": w, "h": h},
                    "aspect_ratio": round(aspect_ratio, 2),
                    "area": int(area),
                    "confidence": min(1.0, area / (w_img * h_img * 0.05)),
                    "region_img": region_img,
                })

    # Fallback: use the center-bottom region of image if no plates found
    if not plate_regions:
        h_img, w_img = img.shape[:2]
        x = int(w_img * 0.2)
        y = int(h_img * 0.7)
        w = int(w_img * 0.6)
        h = int(h_img * 0.2)
        plate_regions.append({
            "bbox": {"x": x, "y": y, "w": w, "h": h},
            "aspect_ratio": round(w / max(h, 1), 2),
            "area": w * h,
            "confidence": 0.3,
            "region_img": img[y:y+h, x:x+w],
        })

    return plate_regions


def preprocess_plate_for_ocr(region_img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(region_img, cv2.COLOR_BGR2GRAY) if len(region_img.shape) == 3 else region_img

    # Scale up small plates
    h, w = gray.shape
    if w < 200:
        scale = 200 / w
        gray = cv2.resize(gray, (200, int(h * scale)), interpolation=cv2.INTER_CUBIC)

    # Threshold
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return thresh


def estimate_image_quality(img: np.ndarray) -> dict:
    if img is None:
        return {"score": 0.0, "issues": ["image_not_loaded"]}

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
    issues = []

    # Blur detection via Laplacian variance
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    blur_score = min(1.0, laplacian_var / 500.0)
    if blur_score < 0.3:
        issues.append("blurry")

    # Brightness
    mean_brightness = np.mean(gray)
    if mean_brightness < 50:
        issues.append("too_dark")
    elif mean_brightness > 220:
        issues.append("overexposed")

    brightness_score = 1.0 - abs(mean_brightness - 128) / 128.0

    # Resolution
    h, w = gray.shape
    res_score = min(1.0, (w * h) / (640 * 480))
    if res_score < 0.3:
        issues.append("low_resolution")

    overall = (blur_score * 0.4 + brightness_score * 0.4 + res_score * 0.2)
    return {
        "score": round(overall, 3),
        "blur_score": round(blur_score, 3),
        "brightness_score": round(brightness_score, 3),
        "resolution_score": round(res_score, 3),
        "resolution": f"{w}x{h}",
        "issues": issues,
    }
