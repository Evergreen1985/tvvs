from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.db_models import ValidationCase, CaseStatus, InputType, ReviewQueue, TrafficStudy, StudyType, StudyStatus, FeedbackLabel

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    total = db.query(ValidationCase).count()
    if total == 0:
        return {
            "total_cases": 0,
            "auto_approved": 0, "soft_flagged": 0,
            "human_queue": 0, "hard_blocked": 0,
            "reviewed_approved": 0, "reviewed_rejected": 0,
            "avg_confidence": 0.0, "auto_approve_rate": 0.0,
            "avg_processing_time_ms": 0.0,
            "cases_by_country": {}, "cases_by_input_type": {},
            "accuracy_by_country": {},
        }

    def count_status(s):
        return db.query(ValidationCase).filter(ValidationCase.status == s).count()

    auto_approved = count_status(CaseStatus.AUTO_APPROVED)
    soft_flagged = count_status(CaseStatus.SOFT_FLAGGED)
    human_queue = count_status(CaseStatus.HUMAN_QUEUE)
    hard_blocked = count_status(CaseStatus.HARD_BLOCKED)
    rev_approved = count_status(CaseStatus.REVIEWED_APPROVED)
    rev_rejected = count_status(CaseStatus.REVIEWED_REJECTED)

    avg_conf = db.query(func.avg(ValidationCase.confidence_score)).scalar() or 0.0
    avg_proc = db.query(func.avg(ValidationCase.processing_time_ms)).scalar() or 0.0

    resolved = total - db.query(ValidationCase).filter(
        ValidationCase.status == CaseStatus.PENDING
    ).count() - db.query(ValidationCase).filter(
        ValidationCase.status == CaseStatus.PROCESSING
    ).count()

    auto_rate = ((auto_approved + soft_flagged) / resolved * 100) if resolved > 0 else 0.0

    country_rows = (
        db.query(ValidationCase.country_code, func.count(ValidationCase.id))
        .filter(ValidationCase.country_code.isnot(None))
        .group_by(ValidationCase.country_code)
        .all()
    )

    type_rows = (
        db.query(ValidationCase.input_type, func.count(ValidationCase.id))
        .group_by(ValidationCase.input_type)
        .all()
    )

    accuracy_by_country = {}
    for cc, _ in country_rows:
        if cc:
            cc_total = db.query(ValidationCase).filter(ValidationCase.country_code == cc).count()
            cc_approved = db.query(ValidationCase).filter(
                ValidationCase.country_code == cc,
                ValidationCase.status.in_([CaseStatus.AUTO_APPROVED, CaseStatus.SOFT_FLAGGED, CaseStatus.REVIEWED_APPROVED])
            ).count()
            accuracy_by_country[cc] = round((cc_approved / cc_total * 100) if cc_total > 0 else 0, 1)

    return {
        "total_cases": total,
        "auto_approved": auto_approved,
        "soft_flagged": soft_flagged,
        "human_queue": human_queue,
        "hard_blocked": hard_blocked,
        "reviewed_approved": rev_approved,
        "reviewed_rejected": rev_rejected,
        "avg_confidence": round(float(avg_conf), 4),
        "auto_approve_rate": round(auto_rate, 2),
        "avg_processing_time_ms": round(float(avg_proc), 1),
        "cases_by_country": {r[0]: r[1] for r in country_rows if r[0]},
        "cases_by_input_type": {str(r[0].value if r[0] else "unknown"): r[1] for r in type_rows},
        "accuracy_by_country": accuracy_by_country,
    }


@router.get("/trend")
def get_trend(days: int = 7, db: Session = Depends(get_db)):
    from datetime import datetime, timedelta
    result = []
    for i in range(days - 1, -1, -1):
        day = datetime.utcnow().date() - timedelta(days=i)
        day_start = datetime(day.year, day.month, day.day)
        day_end = day_start + timedelta(days=1)
        count = db.query(ValidationCase).filter(
            ValidationCase.created_at >= day_start,
            ValidationCase.created_at < day_end,
        ).count()
        approved = db.query(ValidationCase).filter(
            ValidationCase.created_at >= day_start,
            ValidationCase.created_at < day_end,
            ValidationCase.status.in_([CaseStatus.AUTO_APPROVED, CaseStatus.SOFT_FLAGGED]),
        ).count()
        result.append({
            "date": day.strftime("%Y-%m-%d"),
            "total": count,
            "approved": approved,
        })
    return result


@router.get("/confidence-distribution")
def confidence_distribution(db: Session = Depends(get_db)):
    cases = db.query(ValidationCase.confidence_score).filter(
        ValidationCase.confidence_score.isnot(None)
    ).all()
    buckets = {"0-50%": 0, "50-70%": 0, "70-90%": 0, "90-100%": 0}
    for (score,) in cases:
        if score < 0.5:
            buckets["0-50%"] += 1
        elif score < 0.70:
            buckets["50-70%"] += 1
        elif score < 0.90:
            buckets["70-90%"] += 1
        else:
            buckets["90-100%"] += 1
    return buckets


@router.get("/monthly-cases")
def monthly_cases(months: int = 12, db: Session = Depends(get_db)):
    from datetime import datetime, timedelta
    import calendar
    result = []
    now = datetime.utcnow()
    for i in range(months - 1, -1, -1):
        # Calculate the first day of each month going back
        month_offset = (now.month - 1 - i) % 12 + 1
        year_offset  = now.year - ((i - now.month + 1) // 12 + (1 if (i - now.month + 1) >= 0 else 0))
        # simpler arithmetic: subtract months from current
        total_months = now.year * 12 + now.month - 1 - i
        yr = total_months // 12
        mo = total_months % 12 + 1
        start = datetime(yr, mo, 1)
        last_day = calendar.monthrange(yr, mo)[1]
        end = datetime(yr, mo, last_day, 23, 59, 59)
        total = db.query(ValidationCase).filter(
            ValidationCase.created_at >= start,
            ValidationCase.created_at <= end,
        ).count()
        approved = db.query(ValidationCase).filter(
            ValidationCase.created_at >= start,
            ValidationCase.created_at <= end,
            ValidationCase.status.in_([CaseStatus.AUTO_APPROVED, CaseStatus.REVIEWED_APPROVED, CaseStatus.SOFT_FLAGGED]),
        ).count()
        result.append({"month": start.strftime("%b %Y"), "total": total, "approved": approved})
    return result


@router.get("/sla-performance")
def sla_performance(db: Session = Depends(get_db)):
    from datetime import datetime
    now = datetime.utcnow()
    total    = db.query(ReviewQueue).count()
    resolved = db.query(ReviewQueue).filter(ReviewQueue.is_resolved == True).count()
    breached = db.query(ReviewQueue).filter(
        ReviewQueue.sla_deadline.isnot(None),
        ReviewQueue.sla_deadline < now,
        ReviewQueue.is_resolved == False,
    ).count()
    breached_resolved = db.query(ReviewQueue).filter(
        ReviewQueue.sla_deadline.isnot(None),
        ReviewQueue.reviewed_at.isnot(None),
        ReviewQueue.reviewed_at > ReviewQueue.sla_deadline,
    ).count()
    total_breached = breached + breached_resolved
    sla_rate = round((resolved / total * 100) if total else 0, 1)
    breach_rate = round((total_breached / total * 100) if total else 0, 1)
    by_priority = []
    for p in [1, 2, 3, 4, 5]:
        cnt = db.query(ReviewQueue).filter(ReviewQueue.priority == p).count()
        if cnt:
            res = db.query(ReviewQueue).filter(ReviewQueue.priority == p, ReviewQueue.is_resolved == True).count()
            by_priority.append({"priority": p, "total": cnt, "resolved": res})
    return {
        "total_queued": total,
        "total_resolved": resolved,
        "total_breached": total_breached,
        "currently_breached": breached,
        "sla_resolution_rate_pct": sla_rate,
        "breach_rate_pct": breach_rate,
        "by_priority": by_priority,
    }


@router.get("/ml-metrics")
def ml_performance_metrics(db: Session = Depends(get_db)):
    """
    Compute precision, recall, F1, and false-positive / false-negative rates
    from human-labeled feedback.

    Definitions (binary: "positive" = system approved the case):
      TP  AI approved  AND  human says correct
      FP  AI approved  AND  human says incorrect  (false alarm)
      FN  AI rejected/blocked AND  human says incorrect  (missed true bad)
      TN  AI rejected/blocked AND  human says correct

    Precision  = TP / (TP + FP)   — of all AI approvals, how many were right?
    Recall     = TP / (TP + FN)   — of all truly-good cases, how many did AI catch?
    F1         = 2 * P * R / (P + R)
    FP rate    = FP / (FP + TN)
    FN rate    = FN / (TP + FN)
    """
    _APPROVED = {"auto_approved", "soft_flagged", "reviewed_approved"}
    _REJECTED  = {"human_queue", "hard_blocked", "reviewed_rejected"}

    labels = db.query(FeedbackLabel).all()
    if not labels:
        return {
            "total_labeled": 0,
            "tp": 0, "fp": 0, "fn": 0, "tn": 0,
            "precision": None, "recall": None, "f1": None,
            "fp_rate": None, "fn_rate": None,
            "accuracy": None,
            "note": "No labeled feedback available yet",
        }

    tp = fp = fn = tn = 0
    for lb in labels:
        ai = lb.ai_decision or ""
        ai_approved = ai in _APPROVED

        if lb.is_correct:
            # Human agrees with AI decision
            if ai_approved:
                tp += 1
            else:
                tn += 1
        else:
            # Human disagrees
            if ai_approved:
                fp += 1   # AI said OK, human says wrong
            else:
                fn += 1   # AI said bad, but label says it was actually good

    total = tp + fp + fn + tn
    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else None
    recall    = round(tp / (tp + fn), 4) if (tp + fn) > 0 else None
    f1        = round(2 * precision * recall / (precision + recall), 4) if (precision and recall) else None
    fp_rate   = round(fp / (fp + tn), 4) if (fp + tn) > 0 else None
    fn_rate   = round(fn / (tp + fn), 4) if (tp + fn) > 0 else None
    accuracy  = round((tp + tn) / total, 4) if total > 0 else None

    # Per-decision confusion breakdown
    confusion: dict[str, dict] = {}
    for lb in labels:
        ai = lb.ai_decision or "unknown"
        human = lb.correct_decision or ("same" if lb.is_correct else "different")
        key = ai
        if key not in confusion:
            confusion[key] = {"correct": 0, "incorrect": 0}
        if lb.is_correct:
            confusion[key]["correct"] += 1
        else:
            confusion[key]["incorrect"] += 1

    return {
        "total_labeled": total,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "fp_rate": fp_rate,
        "fn_rate": fn_rate,
        "accuracy": accuracy,
        "confusion_by_decision": confusion,
    }


@router.get("/study-stats")
def study_stats(db: Session = Depends(get_db)):
    by_type = {}
    for stype in StudyType:
        count = db.query(TrafficStudy).filter(TrafficStudy.study_type == stype).count()
        by_type[stype.value] = count
    by_status = {}
    for sstatus in StudyStatus:
        count = db.query(TrafficStudy).filter(TrafficStudy.status == sstatus).count()
        by_status[sstatus.value] = count
    by_country = {}
    rows = (
        db.query(TrafficStudy.country_code, func.count(TrafficStudy.id))
        .filter(TrafficStudy.country_code.isnot(None))
        .group_by(TrafficStudy.country_code)
        .all()
    )
    for cc, cnt in rows:
        by_country[cc] = cnt
    return {
        "total": db.query(TrafficStudy).count(),
        "by_type": by_type,
        "by_status": by_status,
        "by_country": by_country,
    }
