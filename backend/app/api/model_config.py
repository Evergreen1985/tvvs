from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.auth import get_current_user
from app.models.db_models import ModelConfig, User, gen_uuid
from app.modules.model_router import PROVIDERS, STAGES

router = APIRouter(prefix="/api/model-config", tags=["Model Configuration"])


class ModelConfigUpdate(BaseModel):
    provider:      str
    model_variant: Optional[str] = None
    api_key:       Optional[str] = None
    api_secret:    Optional[str] = None
    api_endpoint:  Optional[str] = None


def _mask(val: Optional[str]) -> Optional[str]:
    """Return masked key — never send raw secrets to the client."""
    if not val:
        return None
    return val[:4] + "••••••••" + val[-3:] if len(val) > 10 else "••••••••"


def _row_to_dict(row: ModelConfig, mask_keys: bool = True) -> dict:
    provider_meta = PROVIDERS.get(row.provider, {})
    return {
        "id":            row.id,
        "stage":         row.stage,
        "stage_label":   STAGES.get(row.stage, {}).get("label", row.stage),
        "provider":      row.provider,
        "provider_label": provider_meta.get("label", row.provider),
        "model_variant": row.model_variant,
        "api_key":       _mask(row.api_key) if mask_keys else row.api_key,
        "api_secret":    _mask(row.api_secret) if mask_keys else row.api_secret,
        "api_endpoint":  row.api_endpoint,
        "is_paid":       row.is_paid,
        "enabled":       row.enabled,
        "updated_by":    row.updated_by,
        "updated_at":    row.updated_at.isoformat() if row.updated_at else None,
        # Provider metadata for the UI
        "cost_note":     provider_meta.get("cost_note"),
        "description":   provider_meta.get("description"),
        "has_api_key":   bool(row.api_key),
    }


@router.get("")
def get_all_configs(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return current model config for every stage, plus the full provider catalogue."""
    rows = {r.stage: r for r in db.query(ModelConfig).all()}

    stages_out = []
    for stage_id, stage_meta in STAGES.items():
        row = rows.get(stage_id)
        if row:
            stages_out.append(_row_to_dict(row))
        else:
            default = stage_meta["default_provider"]
            p = PROVIDERS.get(default, {})
            stages_out.append({
                "stage":          stage_id,
                "stage_label":    stage_meta["label"],
                "provider":       default,
                "provider_label": p.get("label", default),
                "model_variant":  None,
                "api_key":        None,
                "api_secret":     None,
                "api_endpoint":   None,
                "is_paid":        p.get("is_paid", False),
                "enabled":        True,
                "updated_by":     None,
                "updated_at":     None,
                "cost_note":      p.get("cost_note"),
                "description":    p.get("description"),
                "has_api_key":    False,
            })

    # Provider catalogue grouped by stage
    catalogue: dict[str, list] = {s: [] for s in STAGES}
    for pid, pmeta in PROVIDERS.items():
        s = pmeta.get("stage")
        if s in catalogue:
            catalogue[s].append({
                "id":          pid,
                "label":       pmeta["label"],
                "is_paid":     pmeta["is_paid"],
                "description": pmeta["description"],
                "cost_note":   pmeta["cost_note"],
                "fields":      pmeta.get("fields", []),
            })

    return {"stages": stages_out, "catalogue": catalogue}


@router.put("/{stage}")
def update_config(
    stage: str,
    data: ModelConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(403, "Admin only")
    if stage not in STAGES:
        raise HTTPException(404, f"Unknown stage: {stage}")
    if data.provider not in PROVIDERS:
        raise HTTPException(400, f"Unknown provider: {data.provider}")
    if PROVIDERS[data.provider]["stage"] != stage:
        raise HTTPException(400, f"Provider '{data.provider}' is not valid for stage '{stage}'")

    row = db.query(ModelConfig).filter(ModelConfig.stage == stage).first()
    provider_meta = PROVIDERS[data.provider]

    if row is None:
        row = ModelConfig(
            id=gen_uuid(), stage=stage,
            provider=data.provider,
            is_paid=provider_meta["is_paid"],
        )
        db.add(row)
    else:
        row.provider = data.provider
        row.is_paid = provider_meta["is_paid"]

    row.model_variant = data.model_variant or None

    # Only overwrite keys if a non-masked value is supplied
    if data.api_key and "••" not in data.api_key:
        row.api_key = data.api_key
    if data.api_secret and "••" not in data.api_secret:
        row.api_secret = data.api_secret
    if data.api_endpoint is not None:
        row.api_endpoint = data.api_endpoint or None

    row.updated_by = current_user.email
    db.commit()
    db.refresh(row)
    return _row_to_dict(row)


@router.post("/{stage}/test")
def test_config(
    stage: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Quick connectivity / dependency check for the configured provider."""
    if current_user.role != "admin":
        raise HTTPException(403, "Admin only")

    row = db.query(ModelConfig).filter(ModelConfig.stage == stage).first()
    if not row:
        return {"ok": False, "message": "No configuration saved for this stage yet."}

    provider = row.provider

    try:
        if provider == "opencv":
            import cv2
            return {"ok": True, "message": f"OpenCV {cv2.__version__} ready."}

        if provider == "yolov8":
            from ultralytics import YOLO, __version__
            return {"ok": True, "message": f"Ultralytics YOLOv8 {__version__} ready."}

        if provider == "easyocr":
            import easyocr
            return {"ok": True, "message": "EasyOCR ready."}

        if provider == "paddleocr":
            from paddleocr import PaddleOCR
            return {"ok": True, "message": "PaddleOCR ready."}

        if provider in ("aws_rekognition_detect",):
            import boto3
            client = boto3.client(
                "rekognition", region_name=row.api_endpoint or "us-east-1",
                aws_access_key_id=row.api_key, aws_secret_access_key=row.api_secret,
            )
            client.describe_collection(CollectionId="__tvvs_test__")
        # AWS raises ResourceNotFoundException — that still proves auth worked
        if provider in ("google_vision_detect", "google_vision_ocr"):
            import httpx
            r = httpx.get(
                f"https://vision.googleapis.com/v1/operations?key={row.api_key}",
                timeout=8
            )
            if r.status_code == 401:
                return {"ok": False, "message": "Invalid Google API key."}
            return {"ok": True, "message": "Google API key accepted."}

        if provider == "azure_vision_detect":
            import httpx
            r = httpx.get(
                (row.api_endpoint or "").rstrip("/") + "/vision/v3.2/analyze",
                headers={"Ocp-Apim-Subscription-Key": row.api_key or ""},
                timeout=8,
            )
            if r.status_code == 401:
                return {"ok": False, "message": "Invalid Azure subscription key."}
            return {"ok": True, "message": "Azure endpoint reachable."}

        if provider == "plate_recognizer":
            import httpx
            r = httpx.get("https://api.platerecognizer.com/v1/statistics/",
                          headers={"Authorization": f"Token {row.api_key}"}, timeout=8)
            if r.status_code == 401:
                return {"ok": False, "message": "Invalid Plate Recognizer token."}
            d = r.json()
            used = d.get("usage", {}).get("calls", "?")
            limit = d.get("usage", {}).get("allowed_calls", "?")
            return {"ok": True, "message": f"Plate Recognizer connected — {used}/{limit} reads used this month."}

        if provider == "openalpr":
            return {"ok": True, "message": "Rekor/OpenALPR: key stored. Send a real image to verify."}

        if provider == "claude":
            import anthropic
            client = anthropic.Anthropic(api_key=row.api_key or "")
            client.messages.create(
                model=row.model_variant or "claude-sonnet-4-6",
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return {"ok": True, "message": f"Claude ({row.model_variant}) connected."}

        if provider == "openai":
            import openai as oai
            client = oai.OpenAI(api_key=row.api_key or "")
            client.models.retrieve(row.model_variant or "gpt-4o-mini")
            return {"ok": True, "message": f"OpenAI ({row.model_variant}) connected."}

        if provider == "none":
            return {"ok": True, "message": "LLM reasoning disabled — rule-based mode active."}

        return {"ok": False, "message": f"No test implemented for provider '{provider}'."}

    except ImportError as e:
        return {"ok": False, "message": f"Missing package: {e}. Install it and restart the server."}
    except Exception as e:
        msg = str(e)
        # AWS raises ResourceNotFoundException when auth succeeds but collection missing — treat as OK
        if "ResourceNotFoundException" in msg or "Collection" in msg:
            return {"ok": True, "message": "AWS credentials accepted."}
        return {"ok": False, "message": msg[:200]}


@router.get("/providers/all")
def list_providers(_: User = Depends(get_current_user)):
    """Raw provider catalogue."""
    return PROVIDERS
