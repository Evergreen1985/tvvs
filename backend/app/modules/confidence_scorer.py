from typing import Optional
from app.modules.country_configs import get_confidence_weights
from app.config import settings
from app.modules.flag_definitions import flag_severity


def compute_confidence_score(
    score_lpr: float,
    score_doc: float,
    score_cross_ref: float,
    score_visual: float,
    country_code: Optional[str],
    validation_composite: float,
    has_critical_alert: bool = False,
    flags: list = None,
) -> dict:
    if flags is None:
        flags = []

    if has_critical_alert:
        return {
            "final_score": 0.0,
            "decision": "hard_blocked",
            "routing": "HARD_BLOCK",
            "reason": "Critical alert detected (stolen/sanctions/INTERPOL hit)",
            "components": {
                "lpr": score_lpr,
                "doc": score_doc,
                "cross_ref": score_cross_ref,
                "visual": score_visual,
                "validation": validation_composite,
            },
            "weights_used": {},
        }

    weights = get_confidence_weights(country_code or "USA")

    # Weighted ensemble
    weighted = (
        weights["lpr"] * score_lpr
        + weights["doc"] * score_doc
        + weights["cross_ref"] * score_cross_ref
        + weights["visual"] * score_visual
    )

    # Blend with validation composite (independent signal)
    final_score = 0.6 * weighted + 0.4 * validation_composite

    # Penalties from flags — weighted by severity
    _severity_weights = {"critical": 0.20, "high": 0.08, "warning": 0.04, "info": 0.01}
    flag_penalty = sum(_severity_weights.get(flag_severity(f), 0.04) for f in flags)
    final_score = max(0.0, final_score - flag_penalty)

    final_score = round(min(1.0, final_score), 4)

    # Routing decision
    if final_score >= settings.AUTO_APPROVE_THRESHOLD:
        decision = "auto_approved"
        routing = "AUTO_APPROVE"
        reason = f"High confidence ({final_score:.2%}) — meets auto-approval threshold"
    elif final_score >= settings.SOFT_FLAG_THRESHOLD:
        decision = "soft_flagged"
        routing = "SOFT_FLAG"
        reason = f"Moderate confidence ({final_score:.2%}) — approved with soft flag for spot-check"
    elif final_score >= settings.HUMAN_QUEUE_THRESHOLD:
        decision = "human_queue"
        routing = "HUMAN_QUEUE"
        reason = f"Low confidence ({final_score:.2%}) — routed to human review queue"
    else:
        decision = "hard_blocked"
        routing = "HARD_BLOCK"
        reason = f"Very low confidence ({final_score:.2%}) — blocked, mandatory review required"

    return {
        "final_score": final_score,
        "decision": decision,
        "routing": routing,
        "reason": reason,
        "components": {
            "lpr": round(score_lpr, 4),
            "doc": round(score_doc, 4),
            "cross_ref": round(score_cross_ref, 4),
            "visual": round(score_visual, 4),
            "validation_composite": round(validation_composite, 4),
            "weighted_ensemble": round(weighted, 4),
        },
        "weights_used": weights,
        "flag_penalty": round(flag_penalty, 4),
        "flags_count": len(flags),
    }


def get_sla_minutes(routing: str) -> int:
    return {
        "AUTO_APPROVE": 0,
        "SOFT_FLAG": 1440,   # 24h
        "HUMAN_QUEUE": 120,  # 2h
        "HARD_BLOCK": 15,    # 15min
    }.get(routing, 120)


def get_review_priority(routing: str, flags: list) -> int:
    base = {"HARD_BLOCK": 1, "HUMAN_QUEUE": 5, "SOFT_FLAG": 8, "AUTO_APPROVE": 10}.get(routing, 5)
    critical = sum(1 for f in flags if flag_severity(f) == "critical")
    return max(1, base - critical * 2)
