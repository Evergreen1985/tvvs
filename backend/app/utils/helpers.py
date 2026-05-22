import uuid
import os
from datetime import datetime


def generate_case_number() -> str:
    date_part = datetime.now().strftime("%Y%m%d")
    uid_part = str(uuid.uuid4()).replace("-", "")[:8].upper()
    return f"TVVS-{date_part}-{uid_part}"


def allowed_file(filename: str) -> dict:
    ext = os.path.splitext(filename)[1].lower()
    type_map = {
        ".jpg": "image", ".jpeg": "image", ".png": "image",
        ".bmp": "image", ".tiff": "image", ".webp": "image",
        ".mp4": "video_frame", ".avi": "video_frame", ".mov": "video_frame",
        ".pdf": "pdf",
    }
    return {
        "allowed": ext in type_map,
        "input_type": type_map.get(ext),
        "extension": ext,
    }


def safe_float(val, default=0.0) -> float:
    try:
        return float(val) if val is not None else default
    except (TypeError, ValueError):
        return default
