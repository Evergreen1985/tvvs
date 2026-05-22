from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from io import BytesIO
from datetime import datetime

from app.database import get_db
from app.auth import get_current_user
from app.models.db_models import (
    ValidationCase, TrafficStudy,
    TMCRecord, QueueRecord, PedestrianRecord, ANPRCapture, ParkingObservation, User,
)

router = APIRouter(prefix="/api/reports", tags=["Reports"])

# ── Helpers ───────────────────────────────────────────────────────────────────

def _pdf_response(buf: BytesIO, filename: str) -> StreamingResponse:
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _base_styles():
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    styles = getSampleStyleSheet()
    brand = colors.HexColor('#6366f1')
    dark  = colors.HexColor('#1f2937')
    gray  = colors.HexColor('#9ca3af')
    light = colors.HexColor('#f3f4f6')
    return styles, brand, dark, gray, light


def _header_table_style(brand):
    from reportlab.lib import colors
    from reportlab.platypus import TableStyle
    return TableStyle([
        ('BACKGROUND',   (0, 0), (-1,  0), brand),
        ('TEXTCOLOR',    (0, 0), (-1,  0), colors.white),
        ('FONTNAME',     (0, 0), (-1,  0), 'Helvetica-Bold'),
        ('FONTSIZE',     (0, 0), (-1,  0), 9),
        ('FONTNAME',     (0, 1), ( 0, -1), 'Helvetica-Bold'),
        ('FONTSIZE',     (0, 1), (-1, -1), 9),
        ('ROWBACKGROUNDS',(0,1), (-1, -1), [colors.white, colors.HexColor('#f3f4f6')]),
        ('GRID',         (0, 0), (-1, -1), 0.4, colors.HexColor('#e5e7eb')),
        ('VALIGN',       (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING',   (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING',(0, 0), (-1, -1), 5),
        ('LEFTPADDING',  (0, 0), (-1, -1), 8),
    ])


def _kv_table(rows, brand, col_widths=None):
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import Table, TableStyle
    w = col_widths or [9*cm, 8*cm]
    data = [['Metric', 'Value']] + [[str(k), str(v)] for k, v in rows]
    tbl = Table(data, colWidths=w)
    tbl.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (-1,  0), colors.HexColor('#374151')),
        ('TEXTCOLOR',     (0, 0), (-1,  0), colors.white),
        ('FONTNAME',      (0, 0), (-1,  0), 'Helvetica-Bold'),
        ('FONTSIZE',      (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS',(0, 1), (-1, -1), [colors.white, colors.HexColor('#f3f4f6')]),
        ('GRID',          (0, 0), (-1, -1), 0.4, colors.HexColor('#e5e7eb')),
        ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING',    (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING',   (0, 0), (-1, -1), 8),
    ]))
    return tbl


def _tvvs_header(story, brand, subtitle_text):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, Spacer, HRFlowable
    from reportlab.lib.styles import getSampleStyleSheet
    styles = getSampleStyleSheet()
    gray = colors.HexColor('#9ca3af')
    story.append(Paragraph("TVVS", ParagraphStyle('H', parent=styles['Normal'], fontSize=20, textColor=brand, fontName='Helvetica-Bold', spaceAfter=3)))
    story.append(Paragraph("Traffic Vehicle Validation System", ParagraphStyle('HS', parent=styles['Normal'], fontSize=10, textColor=gray, spaceAfter=10)))
    story.append(HRFlowable(width="100%", thickness=1, color=brand))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(subtitle_text, ParagraphStyle('T', parent=styles['Normal'], fontSize=16, textColor=colors.HexColor('#1f2937'), fontName='Helvetica-Bold', spaceBefore=6, spaceAfter=3)))
    story.append(Paragraph(f"Generated: {datetime.utcnow().strftime('%d %B %Y, %H:%M UTC')}",
                           ParagraphStyle('Gen', parent=styles['Normal'], fontSize=8, textColor=gray)))
    story.append(Spacer(1, 0.4*cm))


def _tvvs_footer(story):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, Spacer, HRFlowable
    styles = getSampleStyleSheet()
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor('#e5e7eb')))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        "This report is generated automatically by TVVS. For queries contact your system administrator.",
        ParagraphStyle('F', parent=styles['Normal'], fontSize=7, textColor=colors.HexColor('#9ca3af'))
    ))


# ── Validation case PDF ───────────────────────────────────────────────────────

def _build_validation_pdf(case: ValidationCase) -> BytesIO:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
    styles, brand, dark, gray, light = _base_styles()
    section_style = ParagraphStyle('Sec', parent=styles['Normal'], fontSize=11, textColor=dark, fontName='Helvetica-Bold', spaceBefore=10, spaceAfter=5)
    body_style    = ParagraphStyle('Bod', parent=styles['Normal'], fontSize=9,  textColor=dark, spaceAfter=3)

    story = []
    _tvvs_header(story, brand, f"Validation Case — {case.case_number}")

    # Main info table
    status_label = str(case.status.value).replace('_', ' ').title() if case.status else '—'
    confidence   = f"{round((case.confidence_score or 0) * 100, 1)}%"
    info_data = [
        ['Field', 'Value'],
        ['Case Number',   case.case_number],
        ['Status',        status_label],
        ['Country',       case.country_code or '—'],
        ['Input Type',    str(case.input_type.value).replace('_', ' ').title() if case.input_type else '—'],
        ['Detected Plate', case.detected_plate or '—'],
        ['Make',          case.detected_make or '—'],
        ['Model',         case.detected_model or '—'],
        ['Color',         case.detected_color or '—'],
        ['Vehicle Type',  case.detected_vehicle_type or '—'],
        ['Confidence',    confidence],
        ['Processing',    f"{case.processing_time_ms or 0} ms"],
        ['Created',       case.created_at.strftime('%d %b %Y %H:%M') if case.created_at else '—'],
    ]
    t = Table(info_data, colWidths=[5*cm, 12*cm])
    t.setStyle(_header_table_style(brand))
    story.append(t)
    story.append(Spacer(1, 0.4*cm))

    # Scores
    scores = [
        ('LPR Score', case.score_lpr),
        ('Document Parse', case.score_doc_parse),
        ('Cross-Reference', case.score_cross_ref),
        ('Visual', case.score_visual),
        ('Final Confidence', case.confidence_score),
    ]
    score_rows = [(lbl, f"{round(s*100,1)}%") for lbl, s in scores if s is not None]
    if score_rows:
        story.append(Paragraph("Confidence Score Breakdown", section_style))
        story.append(_kv_table(score_rows, brand))
        story.append(Spacer(1, 0.4*cm))

    # Flags
    flags = case.flags or []
    if flags:
        story.append(Paragraph("Validation Flags", section_style))
        for f in flags:
            story.append(Paragraph(f"• {f}", body_style))
        story.append(Spacer(1, 0.3*cm))

    # Decision reason
    if case.decision_reason:
        story.append(Paragraph("Decision Reason", section_style))
        story.append(Paragraph(case.decision_reason, body_style))
        story.append(Spacer(1, 0.3*cm))

    # Notes
    if case.notes:
        story.append(Paragraph("Analyst Notes", section_style))
        story.append(Paragraph(case.notes, body_style))

    _tvvs_footer(story)
    doc.build(story)
    return buf


# ── Traffic study PDF ─────────────────────────────────────────────────────────

STUDY_LABELS = {
    'tmc':        'Turn Movement Count Study',
    'queue':      'Queue Length Study',
    'pedestrian': 'Pedestrian & Cyclist Count',
    'anpr_od':    'ANPR Origin-Destination Study',
    'parking':    'Parking Utilisation Study',
}

STUDY_COLORS = {
    'tmc':        '#6366f1',
    'queue':      '#eab308',
    'pedestrian': '#22c55e',
    'anpr_od':    '#8b5cf6',
    'parking':    '#f97316',
}


def _study_summary_from_db(study_id: str, study_type: str, db: Session) -> dict:
    if study_type == 'tmc':
        records = db.query(TMCRecord).filter(TMCRecord.study_id == study_id).all()
        by_class = {}; by_approach = {}; total = 0
        for r in records:
            by_class[r.vehicle_class]   = by_class.get(r.vehicle_class, 0) + r.count
            by_approach[r.approach]     = by_approach.get(r.approach, 0) + r.count
            total += r.count
        return {'grand_total': total, 'by_vehicle_class': by_class, 'by_approach': by_approach}

    if study_type == 'queue':
        records = db.query(QueueRecord).filter(QueueRecord.study_id == study_id).all()
        by_ap = {}
        for r in records:
            if r.approach not in by_ap:
                by_ap[r.approach] = {'max_q': 0, 'readings': [], 'max_v': 0}
            by_ap[r.approach]['max_q'] = max(by_ap[r.approach]['max_q'], r.max_queue_m or 0)
            by_ap[r.approach]['max_v'] = max(by_ap[r.approach]['max_v'], r.max_vehicles or 0)
            by_ap[r.approach]['readings'].append(r.avg_queue_m or 0)
        out = {}
        for ap, d in by_ap.items():
            rdgs = d['readings']
            out[ap] = {'max_queue_m': round(d['max_q'],1), 'avg_queue_m': round(sum(rdgs)/len(rdgs),1) if rdgs else 0, 'max_vehicles': d['max_v']}
        return {'by_approach': out, 'total_intervals': len({r.interval_start for r in records})}

    if study_type == 'pedestrian':
        records = db.query(PedestrianRecord).filter(PedestrianRecord.study_id == study_id).all()
        by_interval = {}
        for r in records:
            by_interval[r.interval_start] = by_interval.get(r.interval_start, 0) + r.pedestrian_count + r.cyclist_count
        peak = max(by_interval, key=by_interval.get) if by_interval else None
        return {
            'total_pedestrians': sum(r.pedestrian_count for r in records),
            'total_cyclists':    sum(r.cyclist_count for r in records),
            'total_active':      sum(r.pedestrian_count + r.cyclist_count for r in records),
            'peak_interval':     peak,
            'peak_count':        by_interval[peak] if peak else 0,
        }

    if study_type == 'anpr_od':
        records = db.query(ANPRCapture).filter(ANPRCapture.study_id == study_id).all()
        matched = [r for r in records if r.matched_site]
        jts = [r.journey_time_s for r in matched if r.journey_time_s]
        od = {}
        for r in matched:
            key = f"{r.site_name or r.site_id} → {r.matched_site}"
            od[key] = od.get(key, 0) + 1
        return {
            'total_captures': len(records),
            'total_matched': len(matched),
            'match_rate_pct': round(len(matched)/len(records)*100,1) if records else 0,
            'avg_journey_min': round(sum(jts)/len(jts)/60,1) if jts else None,
            'min_journey_min': round(min(jts)/60,1) if jts else None,
            'max_journey_min': round(max(jts)/60,1) if jts else None,
            'od_matrix': dict(sorted(od.items(), key=lambda x: -x[1])[:10]),
        }

    if study_type == 'parking':
        records = db.query(ParkingObservation).filter(ParkingObservation.study_id == study_id).all()
        occupied     = [r for r in records if r.is_occupied]
        non_compliant = [r for r in occupied if not r.is_compliant]
        durations    = [r.duration_minutes for r in occupied if r.duration_minutes]
        by_zone = {}
        for r in records:
            z = r.bay_zone or 'Unknown'
            if z not in by_zone:
                by_zone[z] = {'total': 0, 'occupied': 0}
            by_zone[z]['total'] += 1
            if r.is_occupied:
                by_zone[z]['occupied'] += 1
        return {
            'total_observations': len(records),
            'total_spaces': len({r.space_id for r in records}),
            'occupancy_pct': round(len(occupied)/len(records)*100,1) if records else 0,
            'compliance_pct': round((len(occupied)-len(non_compliant))/len(occupied)*100,1) if occupied else 100,
            'non_compliant': len(non_compliant),
            'avg_duration_min': round(sum(durations)/len(durations),1) if durations else None,
            'by_zone': {z: {**d, 'occ_pct': round(d['occupied']/d['total']*100,1) if d['total'] else 0} for z, d in by_zone.items()},
        }
    return {}


def _build_study_pdf(study: TrafficStudy, summary: dict) -> BytesIO:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table

    study_type = str(study.study_type.value) if hasattr(study.study_type, 'value') else str(study.study_type)
    brand = colors.HexColor(STUDY_COLORS.get(study_type, '#6366f1'))
    label = STUDY_LABELS.get(study_type, study_type.upper())

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
    styles, _, dark, gray, light = _base_styles()
    section_style = ParagraphStyle('Sec', parent=styles['Normal'], fontSize=11, textColor=dark, fontName='Helvetica-Bold', spaceBefore=10, spaceAfter=5)
    body_style    = ParagraphStyle('Bod', parent=styles['Normal'], fontSize=9,  textColor=dark, spaceAfter=3)

    story = []
    _tvvs_header(story, brand, f"{label} — {study.study_ref}")

    # Study info table
    info_data = [
        ['Field', 'Value'],
        ['Study Reference', study.study_ref],
        ['Study Type', label],
        ['Site Name', study.site_name],
        ['Location', study.location or '—'],
        ['City', study.city or '—'],
        ['Country', study.country_code or '—'],
        ['Survey Date', study.survey_date],
        ['Survey End', study.survey_end or '—'],
        ['Client', study.client or '—'],
        ['Status', str(study.status.value).replace('_', ' ').title() if study.status else '—'],
    ]
    t = Table(info_data, colWidths=[5*cm, 12*cm])
    t.setStyle(_header_table_style(brand))
    story.append(t)
    story.append(Spacer(1, 0.5*cm))

    # Type-specific summary
    story.append(Paragraph("Survey Results Summary", section_style))

    if study_type == 'tmc' and summary:
        rows = [('Grand Total Vehicles', summary.get('grand_total', 0))]
        rows += [(f"  {c.title()}", v) for c, v in (summary.get('by_vehicle_class') or {}).items()]
        story.append(_kv_table(rows, brand))
        approach_rows = [(f"Approach {k}", v) for k, v in (summary.get('by_approach') or {}).items()]
        if approach_rows:
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph("Volume by Approach", section_style))
            story.append(_kv_table(approach_rows, brand))

    elif study_type == 'queue' and summary:
        rows = [('Total Intervals', summary.get('total_intervals', 0))]
        for ap, d in (summary.get('by_approach') or {}).items():
            rows += [
                (f"Approach {ap} — Max Queue", f"{d.get('max_queue_m',0)} m"),
                (f"Approach {ap} — Avg Queue", f"{d.get('avg_queue_m',0)} m"),
                (f"Approach {ap} — Max Vehicles", d.get('max_vehicles', 0)),
            ]
        story.append(_kv_table(rows, brand))

    elif study_type == 'pedestrian' and summary:
        rows = [
            ('Total Pedestrians', summary.get('total_pedestrians', 0)),
            ('Total Cyclists', summary.get('total_cyclists', 0)),
            ('Total Active Users', summary.get('total_active', 0)),
            ('Peak Interval', summary.get('peak_interval', '—')),
            ('Peak Count', summary.get('peak_count', 0)),
        ]
        story.append(_kv_table(rows, brand))

    elif study_type == 'anpr_od' and summary:
        rows = [
            ('Total Captures', summary.get('total_captures', 0)),
            ('Total Matched', summary.get('total_matched', 0)),
            ('Match Rate', f"{summary.get('match_rate_pct', 0)}%"),
            ('Avg Journey Time', f"{summary.get('avg_journey_min', '—')} min" if summary.get('avg_journey_min') else '—'),
            ('Min Journey Time', f"{summary.get('min_journey_min', '—')} min" if summary.get('min_journey_min') else '—'),
            ('Max Journey Time', f"{summary.get('max_journey_min', '—')} min" if summary.get('max_journey_min') else '—'),
        ]
        story.append(_kv_table(rows, brand))
        od = summary.get('od_matrix') or {}
        if od:
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph("Top Origin-Destination Pairs", section_style))
            story.append(_kv_table(list(od.items())[:10], brand))

    elif study_type == 'parking' and summary:
        rows = [
            ('Total Observations', summary.get('total_observations', 0)),
            ('Total Spaces', summary.get('total_spaces', 0)),
            ('Avg Occupancy', f"{summary.get('occupancy_pct', 0)}%"),
            ('Compliance Rate', f"{summary.get('compliance_pct', 0)}%"),
            ('Non-Compliant', summary.get('non_compliant', 0)),
            ('Avg Duration', f"{summary.get('avg_duration_min', '—')} min" if summary.get('avg_duration_min') else '—'),
        ]
        story.append(_kv_table(rows, brand))
        zones = summary.get('by_zone') or {}
        if zones:
            story.append(Spacer(1, 0.3*cm))
            story.append(Paragraph("Occupancy by Zone", section_style))
            story.append(_kv_table([(z, f"{d.get('occ_pct',0)}%") for z, d in zones.items()], brand))

    if study.notes:
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph("Notes", section_style))
        story.append(Paragraph(study.notes, body_style))

    _tvvs_footer(story)
    doc.build(story)
    return buf


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/validation/{case_id}")
def download_case_pdf(case_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")
    buf = _build_validation_pdf(case)
    return _pdf_response(buf, f"TVVS-{case.case_number}.pdf")


@router.get("/study/{study_id}")
def download_study_pdf(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    study = db.query(TrafficStudy).filter(TrafficStudy.id == study_id).first()
    if not study:
        raise HTTPException(404, "Study not found")
    study_type = str(study.study_type.value) if hasattr(study.study_type, 'value') else str(study.study_type)
    summary = _study_summary_from_db(study_id, study_type, db)
    buf = _build_study_pdf(study, summary)
    return _pdf_response(buf, f"TVVS-{study.study_ref}.pdf")
