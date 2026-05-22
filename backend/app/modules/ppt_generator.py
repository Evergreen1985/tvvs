"""Generate TVVS demo presentations using python-pptx."""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

DARK_BG  = RGBColor(0x0F, 0x17, 0x2A)
BRAND    = RGBColor(0x6D, 0x28, 0xD9)
WHITE    = RGBColor(0xFF, 0xFF, 0xFF)
GREY     = RGBColor(0x94, 0xA3, 0xB8)
LIGHT_BG = RGBColor(0x1E, 0x29, 0x3B)

SERVICE_CONTENT = {
    "vehicle_validation": {
        "title": "Vehicle Validation System",
        "tagline": "AI-Powered Vehicle Identity & Document Verification",
        "problems": [
            "Manual checks are slow, error-prone, and expensive",
            "Cross-border vehicle documentation is fragmented",
            "Fraudulent registrations go undetected until too late",
            "High volume leads to backlogs and SLA breaches",
        ],
        "features": [
            ("Multi-modal AI Analysis", "LPR, document parsing, visual cross-referencing"),
            ("Real-time Fraud Detection", "Duplicate detection, anomaly flags, confidence scoring"),
            ("Automated Review Queue", "SLA tracking, reviewer assignment, full audit trail"),
            ("Multi-country Support", "UK, USA, India, UAE, Australia, Germany registries"),
        ],
        "metrics": ["95%+ auto-approval", "< 2s processing", "99.7% fraud detection", "60% cost reduction"],
        "demo_flow": [
            "Upload vehicle image or document",
            "Watch AI extract plate, make, model, colour",
            "Review multi-layer confidence scoring",
            "See flagged cases routed to human queue",
            "Export full audit report",
        ],
    },
    "traffic_studies": {
        "title": "Traffic Studies Platform",
        "tagline": "End-to-End Traffic Survey Management & Analysis",
        "problems": [
            "Manual counting is costly and weather-dependent",
            "Data entry from field sheets is slow and error-prone",
            "Multiple surveys are hard to correlate",
            "Reporting takes days after data collection",
        ],
        "features": [
            ("TMC & Queue Studies", "Turning movement counts, queue length measurement"),
            ("ANPR Origin-Destination", "Plate matching across sites for journey time"),
            ("Pedestrian Studies", "Crossing counts, user classification"),
            ("Parking Surveys", "Occupancy, duration, compliance tracking"),
        ],
        "metrics": ["5 study types", "Real-time dashboard", "Excel & PDF export", "Multi-site correlation"],
        "demo_flow": [
            "Create a new traffic study",
            "Import or manually enter count data",
            "View real-time dashboard and charts",
            "Run ANPR journey time analysis",
            "Export professional report",
        ],
    },
    "analytics": {
        "title": "Analytics & Reporting",
        "tagline": "Deep Insights from Your Traffic & Validation Data",
        "problems": [
            "Data siloed across multiple systems",
            "Manual report generation takes hours",
            "No early warning for trend changes",
            "Hard to demonstrate ROI to stakeholders",
        ],
        "features": [
            ("Performance Dashboard", "Live KPIs, throughput, processing times"),
            ("ML Performance Metrics", "Model accuracy, confusion matrix, drift detection"),
            ("Journey Analytics", "Origin-destination flows, travel time distributions"),
            ("Custom Reports", "Scheduled PDF/Excel exports, stakeholder summaries"),
        ],
        "metrics": ["Real-time updates", "50+ chart types", "Role-based views", "API access"],
        "demo_flow": [
            "Explore live dashboard with sample data",
            "Drill into case-level analytics",
            "Review ML model performance scores",
            "Run journey analysis between sites",
            "Generate and download stakeholder report",
        ],
    },
    "full_suite": {
        "title": "TVVS Full Suite",
        "tagline": "Complete Traffic & Vehicle Intelligence Platform",
        "problems": [
            "Fragmented tools across validation, studies, and analytics",
            "No single source of truth for traffic and vehicle data",
            "Manual processes throughout the workflow",
            "Scaling requires hiring, not software",
        ],
        "features": [
            ("Vehicle Validation", "AI-powered document and image verification"),
            ("Traffic Studies", "TMC, ANPR, pedestrian, queue, and parking surveys"),
            ("Client Portal", "Self-service submission and case tracking for clients"),
            ("Analytics & AI", "ML performance, journey analysis, automated reports"),
        ],
        "metrics": ["All-in-one platform", "100% cloud-native", "Docker deployment", "Full audit trail"],
        "demo_flow": [
            "Admin dashboard overview",
            "Submit a validation case end-to-end",
            "Run a traffic study with live data",
            "Review analytics and ML metrics",
            "Client portal walkthrough",
        ],
    },
}


def _add_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _text_box(slide, text, left, top, width, height,
               size=18, bold=False, color=WHITE, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _title_slide(prs, content, client_name):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_bg(slide, DARK_BG)
    W, H = prs.slide_width, prs.slide_height
    m = Inches(0.6)

    bar = slide.shapes.add_shape(1, 0, 0, W, Inches(0.08))
    bar.fill.solid(); bar.fill.fore_color.rgb = BRAND; bar.line.fill.background()

    _text_box(slide, content["title"], m, Inches(1.5), W - 2*m, Inches(1.2),
              size=40, bold=True, align=PP_ALIGN.CENTER)
    _text_box(slide, content["tagline"], m, Inches(2.8), W - 2*m, Inches(0.7),
              size=18, color=GREY, align=PP_ALIGN.CENTER)
    _text_box(slide, f"Prepared for  {client_name}", m, Inches(3.7), W - 2*m, Inches(0.5),
              size=16, color=BRAND, align=PP_ALIGN.CENTER)
    _text_box(slide, "IntelliVerify AI Solutions  ·  intelliverify.ai  ·  Confidential",
              m, H - Inches(0.6), W - 2*m, Inches(0.4),
              size=10, color=GREY, align=PP_ALIGN.CENTER)


def _bullet_slide(prs, heading, bullets, icon="▸"):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_bg(slide, DARK_BG)
    W, H = prs.slide_width, prs.slide_height
    m = Inches(0.7)

    accent = slide.shapes.add_shape(1, m, Inches(0.7), Inches(0.05), Inches(0.5))
    accent.fill.solid(); accent.fill.fore_color.rgb = BRAND; accent.line.fill.background()

    _text_box(slide, heading, m + Inches(0.15), Inches(0.65), W - 2*m, Inches(0.7),
              size=28, bold=True)

    tb = slide.shapes.add_textbox(m, Inches(1.6), W - 2*m, H - Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, bullet in enumerate(bullets):
        p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        p.space_before = Pt(10)
        run = p.add_run()
        run.text = f"{icon}  {bullet}"
        run.font.size = Pt(20)
        run.font.color.rgb = GREY


def _features_slide(prs, features):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_bg(slide, DARK_BG)
    W, H = prs.slide_width, prs.slide_height
    m = Inches(0.7)

    _text_box(slide, "Key Capabilities", m, Inches(0.5), W - 2*m, Inches(0.7),
              size=28, bold=True)

    card_w = (W - 2*m - Inches(0.3)) / 2
    card_h = Inches(1.5)
    for i, (feat_title, feat_desc) in enumerate(features):
        col, row = i % 2, i // 2
        x = m + col * (card_w + Inches(0.3))
        y = Inches(1.4) + row * (card_h + Inches(0.25))

        card = slide.shapes.add_shape(1, x, y, card_w, card_h)
        card.fill.solid(); card.fill.fore_color.rgb = LIGHT_BG
        card.line.color.rgb = BRAND; card.line.width = Pt(1)

        _text_box(slide, feat_title, x + Inches(0.15), y + Inches(0.12),
                  card_w - Inches(0.3), Inches(0.5), size=14, bold=True)
        _text_box(slide, feat_desc, x + Inches(0.15), y + Inches(0.6),
                  card_w - Inches(0.3), Inches(0.75), size=12, color=GREY)


def _metrics_slide(prs, metrics):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_bg(slide, DARK_BG)
    W, H = prs.slide_width, prs.slide_height
    m = Inches(0.7)

    _text_box(slide, "By the Numbers", m, Inches(0.5), W - 2*m, Inches(0.7),
              size=28, bold=True)

    mw = (W - 2*m - Inches(0.6)) / 4
    for i, metric in enumerate(metrics[:4]):
        x = m + i * (mw + Inches(0.2))
        box = slide.shapes.add_shape(1, x, Inches(1.8), mw, Inches(2))
        box.fill.solid(); box.fill.fore_color.rgb = LIGHT_BG
        box.line.color.rgb = BRAND; box.line.width = Pt(1.5)
        _text_box(slide, metric, x + Inches(0.1), Inches(2.2), mw - Inches(0.2), Inches(1.2),
                  size=18, bold=True, color=BRAND, align=PP_ALIGN.CENTER)


def _cta_slide(prs, client_name):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _add_bg(slide, DARK_BG)
    W, H = prs.slide_width, prs.slide_height
    m = Inches(0.7)

    bar = slide.shapes.add_shape(1, 0, 0, W, Inches(0.08))
    bar.fill.solid(); bar.fill.fore_color.rgb = BRAND; bar.line.fill.background()

    _text_box(slide, "Ready to Get Started?", m, Inches(1.5), W - 2*m, Inches(0.9),
              size=36, bold=True, align=PP_ALIGN.CENTER)
    _text_box(slide, f"We'll tailor IntelliVerify to {client_name}'s exact requirements",
              m, Inches(2.5), W - 2*m, Inches(0.6), size=18, color=GREY, align=PP_ALIGN.CENTER)

    tb = slide.shapes.add_textbox(Inches(2.5), Inches(3.3), W - Inches(5), Inches(2.4))
    tf = tb.text_frame; tf.word_wrap = True
    for i, line in enumerate(["Pilot in 2 weeks", "Custom integration support",
                               "Training & onboarding included", "SLA-backed support"]):
        p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
        p.space_before = Pt(10)
        run = p.add_run()
        run.text = f"✓  {line}"
        run.font.size = Pt(18)
        run.font.color.rgb = WHITE

    _text_box(slide, "gowrisainath@intelliverify.ai  ·  intelliverify.ai",
              m, H - Inches(0.8), W - 2*m, Inches(0.4), size=12, color=BRAND,
              align=PP_ALIGN.CENTER)


def generate_demo_ppt(service_type: str, client_name: str, output_path: str) -> str:
    content = SERVICE_CONTENT.get(service_type) or SERVICE_CONTENT["full_suite"]
    prs = Presentation()
    prs.slide_width  = Inches(13.33)
    prs.slide_height = Inches(7.5)

    _title_slide(prs, content, client_name)
    _bullet_slide(prs, "The Challenge", content["problems"], "⚠")
    _features_slide(prs, content["features"])
    _metrics_slide(prs, content["metrics"])
    _bullet_slide(prs, "Demo Walkthrough", content["demo_flow"], "→")
    _cta_slide(prs, client_name)

    prs.save(output_path)
    return output_path
