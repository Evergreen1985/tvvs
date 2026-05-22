"""
AI Model Router — selects and dispatches to the configured provider for each pipeline stage.

Pipeline stages:
  enhancement       — image pre-processing before OCR
  vehicle_detection — detect and classify vehicles in frame
  plate_ocr         — read the number plate text
  llm_reasoning     — generate natural-language case summaries and flags
"""
from __future__ import annotations
import re
import os
from typing import Optional

# ── Provider catalogue ────────────────────────────────────────────────────────
# This is the single source of truth shown to the frontend.

PROVIDERS: dict[str, dict] = {
    # ── Enhancement ──────────────────────────────────────────────────────────
    "opencv": {
        "stage": "enhancement",
        "label": "OpenCV (CLAHE + Denoise)",
        "is_paid": False,
        "description": "Contrast-limited adaptive histogram equalisation + fast non-local means denoising. Runs entirely locally, no API key needed.",
        "cost_note": "Free — built-in",
        "fields": [],
    },
    # ── Vehicle Detection ─────────────────────────────────────────────────────
    "yolov8": {
        "stage": "vehicle_detection",
        "label": "YOLOv8 (Ultralytics)",
        "is_paid": False,
        "description": "Real-time object detection model. Detects cars, trucks, buses, motorcycles, and bicycles at high speed. Runs locally on CPU or GPU.",
        "cost_note": "Free — Apache 2.0 licence",
        "fields": [
            {
                "key": "model_variant",
                "label": "Model size",
                "type": "select",
                "options": ["yolov8n", "yolov8s", "yolov8m", "yolov8l", "yolov8x"],
                "default": "yolov8n",
                "hint": "n = fastest / smallest  ·  x = slowest / most accurate",
            }
        ],
    },
    "aws_rekognition_detect": {
        "stage": "vehicle_detection",
        "label": "AWS Rekognition",
        "is_paid": True,
        "description": "Amazon Rekognition DetectLabels API. High-accuracy vehicle detection with type classification. Requires an AWS account.",
        "cost_note": "~$1.00 / 1,000 images",
        "fields": [
            {"key": "api_key",      "label": "AWS Access Key ID",     "type": "password"},
            {"key": "api_secret",   "label": "AWS Secret Access Key", "type": "password"},
            {"key": "api_endpoint", "label": "AWS Region",            "type": "text", "default": "us-east-1"},
        ],
    },
    "google_vision_detect": {
        "stage": "vehicle_detection",
        "label": "Google Cloud Vision",
        "is_paid": True,
        "description": "Google Vision API object localisation. Detects and classifies vehicles worldwide using Google's pre-trained models.",
        "cost_note": "~$1.50 / 1,000 images",
        "fields": [
            {"key": "api_key", "label": "Google API Key", "type": "password"},
        ],
    },
    "azure_vision_detect": {
        "stage": "vehicle_detection",
        "label": "Azure Computer Vision",
        "is_paid": True,
        "description": "Microsoft Azure Analyze Image API. Returns object bounding boxes and vehicle category labels.",
        "cost_note": "~$1.00 / 1,000 images",
        "fields": [
            {"key": "api_key",      "label": "Azure Subscription Key", "type": "password"},
            {"key": "api_endpoint", "label": "Azure Endpoint URL",     "type": "text",
             "hint": "e.g. https://your-resource.cognitiveservices.azure.com/"},
        ],
    },
    # ── Plate OCR ─────────────────────────────────────────────────────────────
    "easyocr": {
        "stage": "plate_ocr",
        "label": "EasyOCR",
        "is_paid": False,
        "description": "Deep-learning OCR with PyTorch. Supports 80+ languages including Arabic, Hindi, Chinese. Works fully offline.",
        "cost_note": "Free — Apache 2.0 licence",
        "fields": [],
    },
    "paddleocr": {
        "stage": "plate_ocr",
        "label": "PaddleOCR (Baidu)",
        "is_paid": False,
        "description": "Baidu PaddlePaddle OCR. Excellent accuracy for Asian scripts. Runs offline.",
        "cost_note": "Free — Apache 2.0 licence",
        "fields": [],
    },
    "plate_recognizer": {
        "stage": "plate_ocr",
        "label": "Plate Recognizer",
        "is_paid": True,
        "description": "Specialised ANPR cloud API at platerecognizer.com. Supports 100+ country plate formats with country-specific validation.",
        "cost_note": "From $49/month (2,500 reads/month)",
        "fields": [
            {"key": "api_key", "label": "Plate Recognizer API Token", "type": "password",
             "hint": "Get from app.platerecognizer.com"},
        ],
    },
    "openalpr": {
        "stage": "plate_ocr",
        "label": "Rekor Scout (OpenALPR)",
        "is_paid": True,
        "description": "Industry-grade ANPR. High throughput for USA, EU, India and AUS plates. Used by law enforcement globally.",
        "cost_note": "From $99/month",
        "fields": [
            {"key": "api_key",      "label": "Rekor/OpenALPR API Key",   "type": "password"},
            {"key": "api_endpoint", "label": "OpenALPR API URL",          "type": "text",
             "default": "https://api.openalpr.com/v3/recognize"},
        ],
    },
    "google_vision_ocr": {
        "stage": "plate_ocr",
        "label": "Google Cloud Vision OCR",
        "is_paid": True,
        "description": "Google Vision TEXT_DETECTION. Works on any plate style worldwide. Same API key as Google Vision vehicle detection.",
        "cost_note": "~$1.50 / 1,000 images",
        "fields": [
            {"key": "api_key", "label": "Google API Key", "type": "password"},
        ],
    },
    # ── LLM Reasoning ────────────────────────────────────────────────────────
    "none": {
        "stage": "llm_reasoning",
        "label": "Disabled (rule-based only)",
        "is_paid": False,
        "description": "No LLM. The system uses threshold-based rules and confidence scoring only. Fastest option with no API cost.",
        "cost_note": "Free",
        "fields": [],
    },
    "claude": {
        "stage": "llm_reasoning",
        "label": "Claude (Anthropic)",
        "is_paid": True,
        "description": "Anthropic Claude generates natural-language case summaries, anomaly explanations, and risk flags from structured case data.",
        "cost_note": "~$0.003 / case (Sonnet 4)",
        "fields": [
            {"key": "api_key", "label": "Anthropic API Key", "type": "password",
             "hint": "Get from console.anthropic.com"},
            {
                "key": "model_variant",
                "label": "Model",
                "type": "select",
                "options": ["claude-sonnet-4-6", "claude-haiku-4-5-20251001", "claude-opus-4-7"],
                "default": "claude-sonnet-4-6",
                "hint": "Haiku = cheapest  ·  Opus = most capable",
            },
        ],
    },
    "openai": {
        "stage": "llm_reasoning",
        "label": "OpenAI GPT",
        "is_paid": True,
        "description": "OpenAI GPT-4 generates case summaries and anomaly explanations.",
        "cost_note": "~$0.002 / case (GPT-4o-mini)",
        "fields": [
            {"key": "api_key", "label": "OpenAI API Key", "type": "password",
             "hint": "Get from platform.openai.com"},
            {
                "key": "model_variant",
                "label": "Model",
                "type": "select",
                "options": ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo"],
                "default": "gpt-4o-mini",
                "hint": "gpt-4o-mini = cheapest  ·  gpt-4o = most capable",
            },
        ],
    },
}

STAGES: dict[str, dict] = {
    "enhancement":       {"label": "Image Enhancement",   "default_provider": "opencv",  "icon": "🔆"},
    "vehicle_detection": {"label": "Vehicle Detection",   "default_provider": "yolov8",  "icon": "🚗"},
    "plate_ocr":         {"label": "Plate OCR",           "default_provider": "easyocr", "icon": "🔤"},
    "llm_reasoning":     {"label": "LLM Reasoning",       "default_provider": "none",    "icon": "🧠"},
}


# ── Runtime caches ────────────────────────────────────────────────────────────

_yolo_cache: dict[str, object] = {}      # model_variant -> YOLO instance
_paddle_reader = None
_easy_reader = None


# ── Enhancement ───────────────────────────────────────────────────────────────

def run_enhancement(img, provider: str = "opencv", **_):
    return _enhance_opencv(img)


def _enhance_opencv(img: np.ndarray) -> np.ndarray:
    from app.modules.preprocessing import enhance_image
    return enhance_image(img)


# ── Vehicle Detection ─────────────────────────────────────────────────────────

_YOLO_VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck", 1: "bicycle"}


def run_vehicle_detection(
    img,
    provider: str = "yolov8",
    model_variant: str = "yolov8n",
    api_key: str = "",
    api_secret: str = "",
    api_endpoint: str = "",
) -> list[dict]:
    if provider == "yolov8":
        return _detect_yolov8(img, model_variant or "yolov8n")
    if provider == "aws_rekognition_detect":
        return _detect_aws(img, api_key, api_secret, api_endpoint or "us-east-1")
    if provider == "google_vision_detect":
        return _detect_google(img, api_key)
    if provider == "azure_vision_detect":
        return _detect_azure(img, api_key, api_endpoint)
    return _detect_yolov8(img, "yolov8n")


def _detect_yolov8(img, variant: str) -> list[dict]:
    try:
        from ultralytics import YOLO
    except ImportError:
        raise RuntimeError("ultralytics not installed. Run: pip install ultralytics")
    if variant not in _yolo_cache:
        _yolo_cache[variant] = YOLO(variant)
    model = _yolo_cache[variant]
    results = model(img, verbose=False)[0]
    detections = []
    for box in results.boxes:
        cls_id = int(box.cls[0])
        if cls_id in _YOLO_VEHICLE_CLASSES:
            x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
            detections.append({
                "class": _YOLO_VEHICLE_CLASSES[cls_id],
                "confidence": round(float(box.conf[0]), 3),
                "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
                "provider": "yolov8",
            })
    return detections


def _detect_aws(img, key: str, secret: str, region: str) -> list[dict]:
    import cv2
    if not key or not secret:
        raise ValueError("AWS Rekognition requires Access Key ID and Secret Access Key.")
    try:
        import boto3
    except ImportError:
        raise RuntimeError("boto3 not installed. Run: pip install boto3")
    _, buf = cv2.imencode(".jpg", img)
    client = boto3.client("rekognition", region_name=region,
                          aws_access_key_id=key, aws_secret_access_key=secret)
    resp = client.detect_labels(Image={"Bytes": buf.tobytes()}, MaxLabels=20, MinConfidence=60)
    vehicle_map = {"Car": "car", "Truck": "truck", "Bus": "bus",
                   "Motorcycle": "motorcycle", "Vehicle": "car"}
    results = []
    for lbl in resp.get("Labels", []):
        name = lbl["Name"]
        if name in vehicle_map:
            for inst in lbl.get("Instances", [{}]):
                bb = inst.get("BoundingBox", {})
                h, w = img.shape[:2]
                results.append({
                    "class": vehicle_map[name],
                    "confidence": round(lbl["Confidence"] / 100, 3),
                    "bbox": {
                        "x1": int(bb.get("Left", 0) * w),
                        "y1": int(bb.get("Top", 0) * h),
                        "x2": int((bb.get("Left", 0) + bb.get("Width", 1)) * w),
                        "y2": int((bb.get("Top", 0) + bb.get("Height", 1)) * h),
                    },
                    "provider": "aws_rekognition",
                })
    return results


def _detect_google(img, api_key: str) -> list[dict]:
    import cv2, base64, httpx
    if not api_key:
        raise ValueError("Google Cloud Vision requires an API key.")
    _, buf = cv2.imencode(".jpg", img)
    b64 = base64.b64encode(buf.tobytes()).decode()
    payload = {"requests": [{"image": {"content": b64},
                              "features": [{"type": "OBJECT_LOCALIZATION"}]}]}
    r = httpx.post(f"https://vision.googleapis.com/v1/images:annotate?key={api_key}",
                   json=payload, timeout=15)
    r.raise_for_status()
    h, w = img.shape[:2]
    vehicle_names = {"Car", "Truck", "Bus", "Motorcycle", "Bicycle", "Vehicle"}
    results = []
    for obj in r.json()["responses"][0].get("localizedObjectAnnotations", []):
        if obj["name"] not in vehicle_names:
            continue
        verts = obj["boundingPoly"]["normalizedVertices"]
        xs = [int(v.get("x", 0) * w) for v in verts]
        ys = [int(v.get("y", 0) * h) for v in verts]
        results.append({
            "class": obj["name"].lower(),
            "confidence": round(obj["score"], 3),
            "bbox": {"x1": min(xs), "y1": min(ys), "x2": max(xs), "y2": max(ys)},
            "provider": "google_vision",
        })
    return results


def _detect_azure(img, api_key: str, endpoint: str) -> list[dict]:
    import cv2, httpx
    if not api_key or not endpoint:
        raise ValueError("Azure Computer Vision requires a subscription key and endpoint URL.")
    _, buf = cv2.imencode(".jpg", img)
    url = endpoint.rstrip("/") + "/vision/v3.2/analyze?visualFeatures=Objects"
    r = httpx.post(url, headers={"Ocp-Apim-Subscription-Key": api_key,
                                  "Content-Type": "application/octet-stream"},
                   content=buf.tobytes(), timeout=15)
    r.raise_for_status()
    vehicle_names = {"car", "truck", "bus", "motorcycle", "bicycle"}
    results = []
    for obj in r.json().get("objects", []):
        if obj["object"].lower() not in vehicle_names:
            continue
        rect = obj["rectangle"]
        results.append({
            "class": obj["object"].lower(),
            "confidence": round(obj["confidence"], 3),
            "bbox": {"x1": rect["x"], "y1": rect["y"],
                     "x2": rect["x"] + rect["w"], "y2": rect["y"] + rect["h"]},
            "provider": "azure_vision",
        })
    return results


# ── Plate OCR ─────────────────────────────────────────────────────────────────

def run_plate_ocr(
    img,
    provider: str = "easyocr",
    api_key: str = "",
    api_endpoint: str = "",
    country_code: str = "",
) -> dict:
    if provider == "easyocr":
        return _ocr_easyocr(img)
    if provider == "paddleocr":
        return _ocr_paddle(img)
    if provider == "plate_recognizer":
        return _ocr_plate_recognizer(img, api_key, country_code)
    if provider == "openalpr":
        return _ocr_openalpr(img, api_key, api_endpoint, country_code)
    if provider == "google_vision_ocr":
        return _ocr_google(img, api_key)
    return _ocr_easyocr(img)


def _clean(text: str) -> str:
    return re.sub(r"[^A-Z0-9\-]", "", text.upper()).strip()


def _ocr_easyocr(img) -> dict:
    global _easy_reader
    try:
        import easyocr
        if _easy_reader is None:
            _easy_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
        results = _easy_reader.readtext(img)
        best, conf = "", 0.0
        for _, text, c in results:
            if c > conf and len(text.strip()) >= 2:
                best, conf = text, c
        return {"plate_text": _clean(best), "confidence": round(conf, 3), "provider": "easyocr"}
    except Exception as e:
        return {"plate_text": "", "confidence": 0.0, "error": str(e), "provider": "easyocr"}


def _ocr_paddle(img) -> dict:
    global _paddle_reader
    try:
        from paddleocr import PaddleOCR
        if _paddle_reader is None:
            _paddle_reader = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
        results = _paddle_reader.ocr(img, cls=True)
        best, conf = "", 0.0
        for line in (results or []):
            for item in (line or []):
                text, c = item[1]
                if c > conf and len(text.strip()) >= 2:
                    best, conf = text, c
        return {"plate_text": _clean(best), "confidence": round(conf, 3), "provider": "paddleocr"}
    except ImportError:
        raise RuntimeError("paddleocr not installed. Run: pip install paddleocr")
    except Exception as e:
        return {"plate_text": "", "confidence": 0.0, "error": str(e), "provider": "paddleocr"}


def _ocr_plate_recognizer(img, api_key: str, country_code: str) -> dict:
    import cv2, httpx
    if not api_key:
        raise ValueError("Plate Recognizer requires an API token.")
    _, buf = cv2.imencode(".jpg", img)
    data = {}
    if country_code:
        data["regions"] = country_code.lower()
    r = httpx.post(
        "https://api.platerecognizer.com/v1/plate-reader/",
        headers={"Authorization": f"Token {api_key}"},
        files={"upload": ("plate.jpg", buf.tobytes(), "image/jpeg")},
        data=data, timeout=15,
    )
    r.raise_for_status()
    results = r.json().get("results", [])
    if not results:
        return {"plate_text": "", "confidence": 0.0, "provider": "plate_recognizer"}
    best = results[0]
    return {
        "plate_text": _clean(best["plate"]),
        "confidence": round(best["score"], 3),
        "region": best.get("region", {}).get("code", ""),
        "vehicle_type": best.get("vehicle", {}).get("type", ""),
        "provider": "plate_recognizer",
    }


def _ocr_openalpr(img, api_key: str, endpoint: str, country_code: str) -> dict:
    import cv2, base64, httpx
    if not api_key:
        raise ValueError("Rekor/OpenALPR requires an API key.")
    endpoint = endpoint or "https://api.openalpr.com/v3/recognize"
    _, buf = cv2.imencode(".jpg", img)
    b64 = base64.b64encode(buf.tobytes()).decode()
    payload = {
        "image_bytes": b64,
        "secret_key": api_key,
        "country": country_code.lower() if country_code else "us",
        "recognize_vehicle": 1,
    }
    r = httpx.post(endpoint, json=payload, timeout=15)
    r.raise_for_status()
    plates = r.json().get("results", [])
    if not plates:
        return {"plate_text": "", "confidence": 0.0, "provider": "openalpr"}
    best = plates[0]
    candidates = best.get("candidates", [{}])
    top = candidates[0] if candidates else {}
    return {
        "plate_text": _clean(top.get("plate", "")),
        "confidence": round(top.get("confidence", 0) / 100, 3),
        "vehicle_type": best.get("vehicle", {}).get("body_type", [{}])[0].get("name", ""),
        "provider": "openalpr",
    }


def _ocr_google(img, api_key: str) -> dict:
    import cv2, base64, httpx
    if not api_key:
        raise ValueError("Google Cloud Vision requires an API key.")
    _, buf = cv2.imencode(".jpg", img)
    b64 = base64.b64encode(buf.tobytes()).decode()
    payload = {"requests": [{"image": {"content": b64},
                              "features": [{"type": "TEXT_DETECTION"}]}]}
    r = httpx.post(f"https://vision.googleapis.com/v1/images:annotate?key={api_key}",
                   json=payload, timeout=15)
    r.raise_for_status()
    annotations = r.json()["responses"][0].get("textAnnotations", [])
    if not annotations:
        return {"plate_text": "", "confidence": 0.0, "provider": "google_vision_ocr"}
    raw = annotations[0].get("description", "").split("\n")[0]
    return {
        "plate_text": _clean(raw),
        "confidence": 0.85,  # Google Vision doesn't return per-annotation confidence
        "provider": "google_vision_ocr",
    }


# ── LLM Reasoning ─────────────────────────────────────────────────────────────

def run_llm_reasoning(
    case_data: dict,
    provider: str = "none",
    api_key: str = "",
    model_variant: str = "",
) -> dict:
    if provider == "none" or not provider:
        return {"enabled": False, "summary": None, "flags": []}
    if provider == "claude":
        return _reason_claude(case_data, api_key, model_variant or "claude-sonnet-4-6")
    if provider == "openai":
        return _reason_openai(case_data, api_key, model_variant or "gpt-4o-mini")
    return {"enabled": False, "summary": None, "flags": []}


def _build_prompt(case_data: dict) -> str:
    return (
        "You are an AI assistant for a traffic vehicle validation system. "
        "Analyse the following case data and respond with JSON only — no markdown, no explanation.\n"
        "Required JSON keys: summary (string, max 2 sentences), "
        "flags (array of strings, anomalies found), "
        "recommended_action (one of: approve|flag_for_review|reject), "
        "risk_level (one of: low|medium|high).\n\n"
        f"Case data:\n{case_data}"
    )


def _reason_claude(case_data: dict, api_key: str, model: str) -> dict:
    if not api_key:
        raise ValueError("Claude requires an Anthropic API key.")
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        msg = client.messages.create(
            model=model,
            max_tokens=512,
            messages=[{"role": "user", "content": _build_prompt(case_data)}],
        )
        import json
        return {**json.loads(msg.content[0].text), "enabled": True, "provider": "claude"}
    except Exception as e:
        return {"enabled": True, "summary": f"LLM error: {e}", "flags": [], "provider": "claude"}


def _reason_openai(case_data: dict, api_key: str, model: str) -> dict:
    if not api_key:
        raise ValueError("OpenAI requires an API key.")
    try:
        import openai as oai
        client = oai.OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": _build_prompt(case_data)}],
            max_tokens=512, response_format={"type": "json_object"},
        )
        import json
        return {**json.loads(resp.choices[0].message.content), "enabled": True, "provider": "openai"}
    except Exception as e:
        return {"enabled": True, "summary": f"LLM error: {e}", "flags": [], "provider": "openai"}
