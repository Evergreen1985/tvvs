"""
LLM Reasoning Layer — generates plain-English reasoning summaries for validation cases.

If ANTHROPIC_API_KEY is set and ENABLE_LLM_REASONING is True, uses Claude via the
Anthropic Messages API. Otherwise falls back to a deterministic rule-based summary
that is always available and never hallucinates.
"""
from typing import Optional
from app.config import settings

_PROMPT = """\
You are a vehicle validation AI assistant for an Australian/Indian traffic records platform.
Analyze the following validation case and write a 2-3 sentence plain-English explanation.

Case data:
- Plate number : {plate}
- Country      : {country}
- Vehicle type : {vtype}
- Status       : {status}
- Confidence   : {pct:.1f}%
- LPR score    : {lpr:.1f}%
- Doc score    : {doc:.1f}%
- Cross-ref    : {xref:.1f}%
- Visual score : {vis:.1f}%
- Flags        : {flags}
- Duplicate    : {dup}

Explain:
1. Why this confidence score was assigned
2. What specific issues were found (if any)
3. What a human reviewer should check

Rules: be factual, cite only the numbers above, do not hallucinate, no bullet points,
2-3 sentences maximum. Output plain text only."""


def generate_reasoning_summary(
    plate: Optional[str],
    country: Optional[str],
    confidence: float,
    status: str,
    flags: list,
    scores: dict,
    is_duplicate: bool = False,
    vtype: Optional[str] = None,
) -> str:
    if settings.ANTHROPIC_API_KEY and settings.ENABLE_LLM_REASONING:
        result = _claude_summary(plate, country, confidence, status, flags, scores, is_duplicate, vtype)
        if result:
            return result
    return _rule_based_summary(plate, country, confidence, status, flags, scores, is_duplicate)


def _claude_summary(plate, country, confidence, status, flags, scores, is_duplicate, vtype) -> Optional[str]:
    try:
        import httpx
        prompt = _PROMPT.format(
            plate=plate or "Unknown",
            country=country or "Unknown",
            vtype=vtype or "Unknown",
            status=status.replace("_", " ").title(),
            pct=confidence * 100,
            lpr=scores.get("lpr", 0) * 100,
            doc=scores.get("doc", 0) * 100,
            xref=scores.get("cross_ref", 0) * 100,
            vis=scores.get("visual", 0) * 100,
            flags=", ".join(flags) if flags else "None",
            dup="Yes — possible duplicate submission" if is_duplicate else "No",
        )
        with httpx.Client(timeout=20) as client:
            resp = client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-haiku-4-5-20251001",
                    "max_tokens": 200,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            if resp.status_code == 200:
                return resp.json()["content"][0]["text"].strip()
    except Exception:
        pass
    return None


def _rule_based_summary(plate, country, confidence, status, flags, scores, is_duplicate) -> str:
    pct = round(confidence * 100, 1)
    parts = []

    if is_duplicate:
        parts.append(
            f"This record appears to be a duplicate submission for plate {plate or 'unknown'} "
            f"within the last {settings.DEDUP_WINDOW_HOURS}h window."
        )

    if status == "auto_approved":
        parts.append(
            f"Case auto-approved with {pct}% confidence — all validation layers passed "
            f"the {settings.AUTO_APPROVE_THRESHOLD:.0%} threshold."
        )
    elif status == "soft_flagged":
        parts.append(
            f"Case soft-flagged at {pct}% confidence — above the human-queue threshold "
            f"but below the {settings.AUTO_APPROVE_THRESHOLD:.0%} auto-approval bar, queued for spot-check."
        )
    elif status == "human_queue":
        parts.append(
            f"Routed to human review at {pct}% confidence — one or more layers scored "
            f"below acceptable thresholds and manual verification is required."
        )
    else:
        parts.append(
            f"Hard blocked at {pct}% confidence — critical validation failure detected; "
            f"mandatory immediate review required."
        )

    if flags:
        parts.append(f"Flags raised: {'; '.join(flags)}.")

    lpr  = scores.get("lpr", 0)
    xref = scores.get("cross_ref", 0)
    doc  = scores.get("doc", 0)

    low = []
    if lpr < 0.5:
        low.append("plate recognition (OCR confidence low — possible occlusion or poor image quality)")
    if xref < 0.5:
        low.append("registry cross-reference (plate details may not match official records)")
    if doc < 0.4:
        low.append("document parsing (form may be damaged, skewed, or incomplete)")
    if low:
        parts.append(f"Reviewer should focus on: {'; '.join(low)}.")

    return " ".join(parts) if parts else f"Validation completed with {pct}% overall confidence."
