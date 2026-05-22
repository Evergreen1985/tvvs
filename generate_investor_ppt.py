"""
IntelliVerify AI Solutions — Investor Pitch Deck Generator
Full stakeholder journey: Product Owner → System → End User
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import copy

# ── Brand Colours ──────────────────────────────────────────────────────────────
NAVY       = RGBColor(0x0F, 0x23, 0x4E)   # deep navy - primary bg
BLUE       = RGBColor(0x23, 0x6F, 0xE3)   # brand blue - accent
LIGHT_BLUE = RGBColor(0xDB, 0xEA, 0xFF)   # pale blue - highlights
WHITE      = RGBColor(0xFF, 0xFF, 0xFF)
DARK_TEXT  = RGBColor(0x1E, 0x29, 0x3B)
MID_TEXT   = RGBColor(0x47, 0x56, 0x69)
LIGHT_BG   = RGBColor(0xF8, 0xFA, 0xFC)
GREEN      = RGBColor(0x16, 0xA3, 0x4A)
AMBER      = RGBColor(0xD9, 0x77, 0x06)
RED        = RGBColor(0xDC, 0x26, 0x26)
TEAL       = RGBColor(0x0D, 0x94, 0x88)

W = Inches(13.33)   # widescreen 16:9 width
H = Inches(7.5)     # widescreen 16:9 height

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H
blank = prs.slide_layouts[6]   # completely blank layout


# ── Helpers ────────────────────────────────────────────────────────────────────

def add_rect(slide, x, y, w, h, fill=None, line=None):
    shape = slide.shapes.add_shape(1, x, y, w, h)   # MSO_SHAPE_TYPE.RECTANGLE = 1
    shape.line.fill.background()
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    return shape


def add_text(slide, text, x, y, w, h,
             size=18, bold=False, color=DARK_TEXT,
             align=PP_ALIGN.LEFT, italic=False, wrap=True):
    txb = slide.shapes.add_textbox(x, y, w, h)
    tf  = txb.text_frame
    tf.word_wrap = wrap
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size   = Pt(size)
    run.font.bold   = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return txb


def add_para(tf, text, size=13, bold=False, color=DARK_TEXT,
             align=PP_ALIGN.LEFT, space_before=0, italic=False):
    p = tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(space_before)
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return p


def navy_header(slide, title, subtitle=None):
    """Full-width navy header bar."""
    add_rect(slide, 0, 0, W, Inches(1.45), fill=NAVY)
    add_text(slide, title, Inches(0.5), Inches(0.18), Inches(12), Inches(0.7),
             size=30, bold=True, color=WHITE)
    if subtitle:
        add_text(slide, subtitle, Inches(0.5), Inches(0.88), Inches(12), Inches(0.45),
                 size=14, color=LIGHT_BLUE)


def bullet_box(slide, items, x, y, w, h, title=None,
               bg=LIGHT_BG, border=None, icon="▸",
               title_color=NAVY, item_color=DARK_TEXT, item_size=13):
    """Draws a box with optional title and bullet list."""
    add_rect(slide, x, y, w, h, fill=bg, line=border)
    cur_y = y + Inches(0.18)
    if title:
        add_text(slide, title, x + Inches(0.18), cur_y, w - Inches(0.36), Inches(0.38),
                 size=14, bold=True, color=title_color)
        cur_y += Inches(0.38)
    txb = slide.shapes.add_textbox(x + Inches(0.2), cur_y,
                                   w - Inches(0.4), h - (cur_y - y) - Inches(0.1))
    txb.text_frame.word_wrap = True
    first = True
    for item in items:
        if first:
            p = txb.text_frame.paragraphs[0]
            first = False
        else:
            p = txb.text_frame.add_paragraph()
        p.space_before = Pt(3)
        run = p.add_run()
        run.text = f"{icon}  {item}"
        run.font.size  = Pt(item_size)
        run.font.color.rgb = item_color


def pill(slide, text, x, y, w=Inches(1.8), h=Inches(0.42),
         bg=BLUE, color=WHITE, size=12, bold=True):
    add_rect(slide, x, y, w, h, fill=bg)
    add_text(slide, text, x, y, w, h, size=size, bold=bold, color=color,
             align=PP_ALIGN.CENTER)


def kpi_card(slide, value, label, x, y, w=Inches(2.8), h=Inches(1.3),
             val_color=BLUE, bg=WHITE, border=LIGHT_BLUE):
    add_rect(slide, x, y, w, h, fill=bg, line=border)
    add_text(slide, value, x, y + Inches(0.12), w, Inches(0.65),
             size=32, bold=True, color=val_color, align=PP_ALIGN.CENTER)
    add_text(slide, label, x, y + Inches(0.72), w, Inches(0.45),
             size=12, color=MID_TEXT, align=PP_ALIGN.CENTER)


def step_arrow(slide, steps, x, y, box_w, box_h, gap=Inches(0.25), bg=LIGHT_BLUE):
    """Horizontal step flow with arrows."""
    for i, (icon, label, sub) in enumerate(steps):
        bx = x + i * (box_w + gap)
        add_rect(slide, bx, y, box_w, box_h, fill=bg)
        add_text(slide, icon, bx, y + Inches(0.06), box_w, Inches(0.5),
                 size=22, align=PP_ALIGN.CENTER)
        add_text(slide, label, bx, y + Inches(0.52), box_w, Inches(0.4),
                 size=11, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        if sub:
            add_text(slide, sub, bx, y + Inches(0.88), box_w, Inches(0.35),
                     size=9, color=MID_TEXT, align=PP_ALIGN.CENTER)
        if i < len(steps) - 1:
            ax = bx + box_w + Inches(0.04)
            add_text(slide, "→", ax, y + Inches(0.35), gap - Inches(0.08), Inches(0.4),
                     size=14, bold=True, color=BLUE, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — COVER
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)

# Full navy background
add_rect(sl, 0, 0, W, H, fill=NAVY)
# Blue accent strip left
add_rect(sl, 0, 0, Inches(0.18), H, fill=BLUE)
# Diagonal accent block top-right
add_rect(sl, Inches(9.5), 0, Inches(3.83), Inches(2.8), fill=RGBColor(0x17, 0x3A, 0x7A))

add_text(sl, "IntelliVerify", Inches(0.5), Inches(1.2), Inches(8), Inches(1.1),
         size=52, bold=True, color=WHITE)
add_text(sl, "AI Solutions", Inches(0.5), Inches(2.2), Inches(8), Inches(0.9),
         size=42, bold=False, color=LIGHT_BLUE)

add_rect(sl, Inches(0.5), Inches(3.2), Inches(5.5), Inches(0.05), fill=BLUE)

add_text(sl, "Traffic Intelligence Platform", Inches(0.5), Inches(3.4), Inches(9), Inches(0.6),
         size=22, bold=False, color=WHITE)
add_text(sl, "From Vehicle Validation to Full Traffic Intelligence — Powered by AI",
         Inches(0.5), Inches(4.0), Inches(9), Inches(0.5),
         size=15, italic=True, color=LIGHT_BLUE)

add_text(sl, "INVESTOR PRESENTATION  ·  2026", Inches(0.5), Inches(5.1), Inches(9), Inches(0.4),
         size=12, color=RGBColor(0x94, 0xA3, 0xB8))

# Bottom stats bar
add_rect(sl, 0, Inches(6.3), W, Inches(1.2), fill=RGBColor(0x17, 0x3A, 0x7A))
for i, (val, lbl) in enumerate([
    ("£4.2B", "Global TAM"),
    ("95%+", "Auto-Approval Rate"),
    ("6", "Countries Supported"),
    ("19", "AI Agents Operating"),
]):
    bx = Inches(0.6) + i * Inches(3.2)
    add_text(sl, val, bx, Inches(6.38), Inches(3), Inches(0.52),
             size=24, bold=True, color=WHITE)
    add_text(sl, lbl, bx, Inches(6.88), Inches(3), Inches(0.3),
             size=11, color=LIGHT_BLUE)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — THE PROBLEM
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "The Problem", "Traffic authorities worldwide are drowning in manual vehicle validation")

# Three pain point cards
cards = [
    (RED,   "⏱",  "Days Not Seconds",
     ["Manual validation takes 3–7 business days",
      "Reviewers process documents by hand",
      "Backlogs cost agencies millions in delays",
      "Zero real-time visibility into pipeline"]),
    (AMBER, "🚨",  "Fraud Goes Undetected",
     ["Forged plates & tampered documents slip through",
      "No automated cross-referencing between agencies",
      "DVLA estimates £2B+ annual fraud exposure",
      "Manual checks miss subtle inconsistencies"]),
    (NAVY,  "📊",  "No Intelligence Layer",
     ["Traffic studies still rely on manual surveyors",
      "Data locked in spreadsheets, not dashboards",
      "No journey-speed anomaly detection",
      "Cross-border intelligence impossible"]),
]
for i, (col, icon, title, pts) in enumerate(cards):
    cx = Inches(0.4) + i * Inches(4.28)
    add_rect(sl, cx, Inches(1.65), Inches(4.1), Inches(5.5), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, cx, Inches(1.65), Inches(4.1), Inches(0.72), fill=col)
    add_text(sl, f"{icon}  {title}", cx + Inches(0.15), Inches(1.73),
             Inches(3.8), Inches(0.56), size=15, bold=True, color=WHITE)
    txb = sl.shapes.add_textbox(cx + Inches(0.22), Inches(2.52), Inches(3.7), Inches(4.4))
    txb.text_frame.word_wrap = True
    for j, pt in enumerate(pts):
        p = txb.text_frame.paragraphs[0] if j == 0 else txb.text_frame.add_paragraph()
        p.space_before = Pt(6)
        r = p.add_run()
        r.text = f"▸  {pt}"
        r.font.size  = Pt(13)
        r.font.color.rgb = DARK_TEXT

# Bottom callout
add_rect(sl, Inches(0.4), Inches(7.05), Inches(12.5), Inches(0.35), fill=NAVY)
add_text(sl, "The entire industry is waiting for an AI-native solution. That's IntelliVerify.",
         Inches(0.6), Inches(7.07), Inches(12), Inches(0.3),
         size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — MARKET OPPORTUNITY
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Market Opportunity", "A large and underserved global market ripe for AI disruption")

# TAM/SAM/SOM nested circles (represented as layered boxes)
circles = [
    (Inches(1.0),  Inches(1.7), Inches(8.5), Inches(5.4), RGBColor(0xDB, 0xEA, 0xFF), "TAM — £4.2B", "Global Traffic Management & Compliance Software"),
    (Inches(1.9),  Inches(2.2), Inches(6.7), Inches(4.3), RGBColor(0xBF, 0xDB, 0xFF), "SAM — £1.1B", "AI-Powered Vehicle Validation & ANPR Analytics"),
    (Inches(2.8),  Inches(2.75),Inches(4.9), Inches(3.2), BLUE,                        "SOM — £85M",  "Year-3 Addressable (UK, AUS, IND, UAE)"),
]
for (x, y, w, h, bg, lbl, sub) in circles:
    add_rect(sl, x, y, w, h, fill=bg)
    add_text(sl, lbl, x + Inches(0.1), y + Inches(0.12), w - Inches(0.2), Inches(0.45),
             size=16, bold=True, color=WHITE if bg == BLUE else NAVY)
    add_text(sl, sub, x + Inches(0.1), y + Inches(0.55), w - Inches(0.2), Inches(0.5),
             size=11, color=WHITE if bg == BLUE else MID_TEXT)

# Right side stats
for i, (val, lbl, col) in enumerate([
    ("£4.2B", "Global TAM\nTraffic Mgmt Software", NAVY),
    ("21%",   "CAGR\n2024–2030 Growth Rate", BLUE),
    ("£85M",  "Year-3 Target SOM\nUK/AUS/IND/UAE", GREEN),
    ("£2B+",  "Annual Vehicle Fraud\nExposure (DVLA est.)", RED),
]):
    ky = Inches(1.7) + i * Inches(1.38)
    add_rect(sl, Inches(10.2), ky, Inches(2.85), Inches(1.25), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_text(sl, val, Inches(10.2), ky + Inches(0.08), Inches(2.85), Inches(0.6),
             size=28, bold=True, color=col, align=PP_ALIGN.CENTER)
    add_text(sl, lbl, Inches(10.2), ky + Inches(0.65), Inches(2.85), Inches(0.5),
             size=10, color=MID_TEXT, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — INTELLIVERIFY COMPANY OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=NAVY)
add_rect(sl, 0, 0, Inches(0.18), H, fill=BLUE)

add_text(sl, "IntelliVerify AI Solutions", Inches(0.5), Inches(0.5), Inches(12), Inches(0.8),
         size=36, bold=True, color=WHITE)
add_text(sl, "The world's first fully AI-staffed traffic intelligence company",
         Inches(0.5), Inches(1.25), Inches(12), Inches(0.5),
         size=17, italic=True, color=LIGHT_BLUE)
add_rect(sl, Inches(0.5), Inches(1.8), Inches(10), Inches(0.05), fill=BLUE)

# Two columns
cols = [
    ("🏢  What We Are",
     ["AI-native IT services company",
      "Every operational role is a Claude AI agent",
      "One human: The Founder (oversight & go-live sign-off)",
      "Delivering SaaS products AND custom dev services",
      "Zero legacy tech debt — built for AI from day one"]),
    ("🎯  What We Build",
     ["TVVS — Traffic Vehicle Validation System",
      "Traffic Studies Platform (5 survey types)",
      "ANPR / Number Plate Intelligence",
      "Journey Anomaly Detection",
      "Custom traffic AI for government & enterprise"]),
]
for i, (title, pts) in enumerate(cols):
    cx = Inches(0.5) + i * Inches(6.3)
    add_rect(sl, cx, Inches(2.0), Inches(6.0), Inches(4.2),
             fill=RGBColor(0x17, 0x3A, 0x7A))
    add_text(sl, title, cx + Inches(0.2), Inches(2.12), Inches(5.6), Inches(0.5),
             size=15, bold=True, color=LIGHT_BLUE)
    txb = sl.shapes.add_textbox(cx + Inches(0.25), Inches(2.65), Inches(5.5), Inches(3.4))
    txb.text_frame.word_wrap = True
    for j, pt in enumerate(pts):
        p = txb.text_frame.paragraphs[0] if j == 0 else txb.text_frame.add_paragraph()
        p.space_before = Pt(7)
        r = p.add_run()
        r.text = f"✓  {pt}"
        r.font.size = Pt(13)
        r.font.color.rgb = WHITE

# Bottom banner
add_rect(sl, 0, Inches(6.55), W, Inches(0.95), fill=BLUE)
add_text(sl, "🤖  19 specialised AI agents | CEO to DevOps | All powered by Claude AI | Founder is the only human",
         Inches(0.4), Inches(6.65), Inches(12.5), Inches(0.65),
         size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — THE SOLUTION: TVVS
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "The Solution — TVVS", "Traffic Vehicle Validation System: AI decides in seconds, not days")

# Hero statement
add_rect(sl, Inches(0.4), Inches(1.6), Inches(12.5), Inches(0.75), fill=BLUE)
add_text(sl, "Submit a vehicle image or document  →  AI validates, scores, and decides  →  Result in under 3 seconds",
         Inches(0.6), Inches(1.68), Inches(12), Inches(0.58),
         size=15, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# Four pillars
pillars = [
    (BLUE,  "🔍", "Multi-Country OCR",
     "Reads number plates and documents from USA, UK, Germany, India, UAE & Australia. Auto-detects format."),
    (GREEN, "🧠", "AI Confidence Scoring",
     "YOLOv8 vehicle detection + EasyOCR + Claude LLM reasoning combine to produce a 0–100% confidence score."),
    (AMBER, "🛡", "Fraud Detection",
     "Checks impossible dates, PDF metadata tampering, duplicate submissions, and suspicious field values."),
    (TEAL,  "⚡", "Async Bulk Processing",
     "Submit thousands of cases via CSV or API. Queue workers process in parallel. Real-time status dashboard."),
]
for i, (col, icon, title, desc) in enumerate(pillars):
    cx = Inches(0.4) + i * Inches(3.2)
    add_rect(sl, cx, Inches(2.55), Inches(3.0), Inches(4.55), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, cx, Inches(2.55), Inches(3.0), Inches(0.65), fill=col)
    add_text(sl, f"{icon}  {title}", cx + Inches(0.12), Inches(2.63),
             Inches(2.76), Inches(0.5), size=13, bold=True, color=WHITE)
    add_text(sl, desc, cx + Inches(0.15), Inches(3.32), Inches(2.7), Inches(3.5),
             size=12, color=DARK_TEXT)

# Bottom outcomes
for i, (val, lbl) in enumerate([
    ("95%+", "Auto-approved without human touch"),
    ("<3s",  "Average AI decision time"),
    ("1000s","Cases processed per bulk upload"),
    ("0",    "Legacy systems required"),
]):
    bx = Inches(0.4) + i * Inches(3.2)
    add_rect(sl, bx, Inches(7.08), Inches(3.0), Inches(0.32), fill=NAVY)
    add_text(sl, f"{val}  {lbl}", bx + Inches(0.12), Inches(7.1),
             Inches(2.8), Inches(0.28), size=11, bold=False, color=WHITE)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — STAKEHOLDER MAP (End-to-end journey)
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Complete Stakeholder Journey", "From product owner to end user — every touchpoint powered by AI")

# Central flow diagram
nodes = [
    (BLUE,  "👤", "Product Owner\n(IntelliVerify)",   "Builds, deploys\n& operates TVVS"),
    (NAVY,  "🏛", "Traffic Authority\n(Gov. Client)",  "Licenses TVVS\nfor their agency"),
    (TEAL,  "👔", "Agency Admin\n& Reviewers",         "Manage cases,\nreview flags"),
    (GREEN, "🚗", "Vehicle Owner\n(End User)",          "Submits docs\nfor validation"),
    (AMBER, "🤖", "AI Pipeline\n(TVVS Engine)",         "Validates in\n< 3 seconds"),
    (BLUE,  "📊", "Dashboard\n& Analytics",             "Full visibility\nto all roles"),
]
bw = Inches(1.9)
bh = Inches(1.55)
gap = Inches(0.25)
total = len(nodes) * bw + (len(nodes) - 1) * gap
sx = (W - total) / 2

for i, (col, icon, title, sub) in enumerate(nodes):
    bx = sx + i * (bw + gap)
    by = Inches(1.65)
    add_rect(sl, bx, by, bw, bh, fill=col)
    add_text(sl, icon, bx, by + Inches(0.1), bw, Inches(0.45),
             size=20, align=PP_ALIGN.CENTER, color=WHITE)
    add_text(sl, title, bx, by + Inches(0.5), bw, Inches(0.6),
             size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(sl, sub, bx, by + Inches(1.07), bw, Inches(0.45),
             size=9, color=WHITE, align=PP_ALIGN.CENTER, italic=True)
    if i < len(nodes) - 1:
        ax = bx + bw + Inches(0.03)
        add_text(sl, "→", ax, by + Inches(0.55), gap - Inches(0.06), Inches(0.4),
                 size=16, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

# Three journey rows below
rows = [
    (BLUE,  "Product Owner Journey",
     "IntelliVerify builds TVVS → Deploys on client infrastructure → Configures AI models → "
     "Monitors system health → Runs AI agent workforce → Analyses demo transcripts with Claude AI"),
    (NAVY,  "Client (Authority) Journey",
     "Books demo → Receives AI-generated PPT → Signs contract → Gets dedicated instance → "
     "Onboards staff → Submits bulk cases → Reviews analytics → Requests new features"),
    (GREEN, "End User Journey",
     "Vehicle owner submits image/PDF via web form → AI reads plate & documents → "
     "Fraud check runs in milliseconds → Result returned (approved / flagged / blocked) → "
     "Human reviewer resolves edge cases → Client portal shows status"),
]
for i, (col, title, desc) in enumerate(rows):
    ry = Inches(3.42) + i * Inches(1.28)
    add_rect(sl, Inches(0.4), ry, Inches(12.5), Inches(1.15), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, Inches(0.4), ry, Inches(0.22), Inches(1.15), fill=col)
    add_text(sl, title, Inches(0.72), ry + Inches(0.1), Inches(3.0), Inches(0.38),
             size=13, bold=True, color=col)
    add_text(sl, desc, Inches(0.72), ry + Inches(0.48), Inches(11.8), Inches(0.6),
             size=11, color=MID_TEXT)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — END USER EXPERIENCE
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "End User Experience", "Vehicle owners and submitters — zero friction, instant results")

steps_eu = [
    ("📤", "Submit",       "Upload vehicle\nimage or PDF\nvia web portal"),
    ("🔍", "OCR Reads",    "AI extracts\nplate, make,\nmodel, colour"),
    ("🧠", "AI Validates", "Cross-references\nnational DB &\nfraud checks"),
    ("✅", "Decision",     "Auto-approved,\nflagged, or\nblocked in <3s"),
    ("📧", "Notified",     "Email with\nresult & case\nreference"),
]
bw2 = Inches(2.2)
bh2 = Inches(1.8)
gp2 = Inches(0.28)
sx2 = (W - (len(steps_eu) * bw2 + (len(steps_eu)-1) * gp2)) / 2

for i, (icon, label, desc) in enumerate(steps_eu):
    bx2 = sx2 + i * (bw2 + gp2)
    col2 = [BLUE, TEAL, NAVY, GREEN, AMBER][i]
    add_rect(sl, bx2, Inches(1.65), bw2, bh2, fill=col2)
    add_text(sl, icon, bx2, Inches(1.72), bw2, Inches(0.55),
             size=24, align=PP_ALIGN.CENTER, color=WHITE)
    add_text(sl, label, bx2, Inches(2.25), bw2, Inches(0.38),
             size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(sl, desc, bx2, Inches(2.6), bw2, Inches(0.75),
             size=10, color=WHITE, align=PP_ALIGN.CENTER)
    if i < len(steps_eu) - 1:
        ax = bx2 + bw2 + Inches(0.03)
        add_text(sl, "➜", ax, Inches(2.3), gp2 - Inches(0.06), Inches(0.4),
                 size=18, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

# What the end user sees
add_text(sl, "What the End User Sees at Each Stage",
         Inches(0.4), Inches(3.7), Inches(12), Inches(0.45),
         size=16, bold=True, color=NAVY)

user_cards = [
    ("📱 Web Portal",
     ["Clean upload form — plate number, country, file",
      "Progress indicator during processing",
      "Instant result page with confidence score",
      "Case reference number for tracking"]),
    ("📧 Email Notification",
     ["Auto-email on submission receipt",
      "Result email: approved / under review / blocked",
      "Link to Client Portal to track status",
      "Human reviewer notes if escalated"]),
    ("🔐 Client Portal",
     ["Real-time case status dashboard",
      "View all submissions in one place",
      "Download validation certificates",
      "Contact reviewer directly if queried"]),
]
for i, (title, pts) in enumerate(user_cards):
    cx = Inches(0.4) + i * Inches(4.25)
    bullet_box(sl, pts, cx, Inches(4.2), Inches(4.1), Inches(2.9),
               title=title, bg=WHITE,
               border=RGBColor(0xE2, 0xE8, 0xF0),
               title_color=NAVY, item_color=DARK_TEXT)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — AI PIPELINE (TECHNICAL)
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=NAVY)
add_rect(sl, 0, 0, Inches(0.18), H, fill=BLUE)

add_text(sl, "AI Processing Pipeline", Inches(0.5), Inches(0.2), Inches(12), Inches(0.65),
         size=30, bold=True, color=WHITE)
add_text(sl, "Four intelligent stages — each upgradeable from free to paid provider independently",
         Inches(0.5), Inches(0.85), Inches(12), Inches(0.45),
         size=14, color=LIGHT_BLUE)

pipeline = [
    ("🔆", "Image\nEnhancement", "OpenCV",   "Free",  "Denoising, contrast,\ndeskew & upscale"),
    ("🚗", "Vehicle\nDetection",  "YOLOv8",   "Free",  "Make, model, colour,\nvehicle type"),
    ("🔤", "Plate OCR",          "EasyOCR",  "Free",  "Multi-country plate\nrecognition"),
    ("🧠", "LLM\nReasoning",     "Claude AI", "Paid",  "Context, fraud,\nconsistency check"),
]
bw3 = Inches(2.7)
bh3 = Inches(3.6)
gp3 = Inches(0.45)
sx3 = (W - (len(pipeline)*bw3 + (len(pipeline)-1)*gp3)) / 2

for i, (icon, stage, model, tier, desc) in enumerate(pipeline):
    bx3 = sx3 + i * (bw3 + gp3)
    by3 = Inches(1.55)
    col3 = GREEN if tier == "Free" else AMBER
    add_rect(sl, bx3, by3, bw3, bh3, fill=RGBColor(0x17, 0x3A, 0x7A))
    add_rect(sl, bx3, by3, bw3, Inches(0.55), fill=col3)
    add_text(sl, f"  STAGE {i+1}  ·  {tier.upper()}",
             bx3, by3 + Inches(0.08), bw3, Inches(0.4),
             size=11, bold=True, color=WHITE)
    add_text(sl, icon, bx3, by3 + Inches(0.65), bw3, Inches(0.65),
             size=30, align=PP_ALIGN.CENTER, color=WHITE)
    add_text(sl, stage, bx3, by3 + Inches(1.28), bw3, Inches(0.55),
             size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(sl, model, bx3, by3 + Inches(1.78), bw3, Inches(0.38),
             size=12, italic=True, color=col3, align=PP_ALIGN.CENTER)
    add_rect(sl, bx3 + Inches(0.18), by3 + Inches(2.25), bw3 - Inches(0.36), Inches(0.02),
             fill=RGBColor(0x47, 0x56, 0x69))
    add_text(sl, desc, bx3, by3 + Inches(2.4), bw3, Inches(0.9),
             size=11, color=LIGHT_BLUE, align=PP_ALIGN.CENTER)
    if i < len(pipeline) - 1:
        ax3 = bx3 + bw3 + Inches(0.06)
        add_text(sl, "→", ax3, by3 + Inches(1.5), gp3 - Inches(0.12), Inches(0.5),
                 size=20, bold=True, color=BLUE, align=PP_ALIGN.CENTER)

# Bottom row
add_rect(sl, Inches(0.4), Inches(5.38), Inches(12.5), Inches(1.82),
         fill=RGBColor(0x17, 0x3A, 0x7A))
add_text(sl, "Fraud Detection Engine  (runs in parallel with all stages)",
         Inches(0.6), Inches(5.48), Inches(12), Inches(0.38),
         size=14, bold=True, color=LIGHT_BLUE)
fraud_checks = "  ⚠  Impossible date detection     ⚠  PDF metadata tampering     ⚠  Duplicate submission (24h window)     ⚠  Field inconsistency scoring     ⚠  Cross-reference mismatch"
add_text(sl, fraud_checks, Inches(0.6), Inches(5.9), Inches(12.2), Inches(0.5),
         size=12, color=WHITE)
add_text(sl, "Decision: AUTO_APPROVE  ·  SOFT_FLAG  ·  HUMAN_QUEUE  ·  HARD_BLOCK",
         Inches(0.6), Inches(6.5), Inches(12), Inches(0.5),
         size=13, bold=True, color=AMBER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — ADMIN / REVIEWER DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Admin & Reviewer Dashboard", "Full-featured web platform — role-based access, real-time data")

roles = [
    (BLUE,  "🔑 Admin",
     ["Full system control",
      "User management & role assignment",
      "AI model configuration (free ↔ paid)",
      "Demo request management",
      "System analytics & ML metrics",
      "Export training data for retraining"]),
    (TEAL,  "👁 Reviewer",
     ["Review Queue — SLA-tracked cases",
      "Approve / Reject / Escalate decisions",
      "View vehicle images & AI reasoning",
      "Add case notes & audit trail",
      "Feedback labelling for AI improvement",
      "Journey anomaly review"]),
    (GREEN, "📈 Analyst",
     ["Full analytics dashboard",
      "Leads CRM — prospect pipeline",
      "Traffic Studies management",
      "Confidence distribution charts",
      "Country / input-type breakdowns",
      "ML performance metrics"]),
    (AMBER, "🏢 Client",
     ["Client Portal — own cases only",
      "Real-time validation status",
      "Download validation certificates",
      "Case history & audit trail",
      "Scoped to their organisation only",
      "No access to other clients' data"]),
]
for i, (col, role, pts) in enumerate(roles):
    cx = Inches(0.4) + i * Inches(3.2)
    add_rect(sl, cx, Inches(1.65), Inches(3.05), Inches(5.55), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, cx, Inches(1.65), Inches(3.05), Inches(0.52), fill=col)
    add_text(sl, role, cx + Inches(0.12), Inches(1.73),
             Inches(2.8), Inches(0.38), size=13, bold=True, color=WHITE)
    txb = sl.shapes.add_textbox(cx + Inches(0.18), Inches(2.3),
                                Inches(2.7), Inches(4.7))
    txb.text_frame.word_wrap = True
    for j, pt in enumerate(pts):
        p = txb.text_frame.paragraphs[0] if j == 0 else txb.text_frame.add_paragraph()
        p.space_before = Pt(5)
        r = p.add_run()
        r.text = f"✓  {pt}"
        r.font.size = Pt(12)
        r.font.color.rgb = DARK_TEXT

# Bottom bar
add_rect(sl, 0, Inches(7.2), W, Inches(0.3), fill=NAVY)
add_text(sl, "JWT Authentication  ·  Role-Based Access  ·  Audit Trail on every action  ·  PII Masking on exports  ·  Docker + PostgreSQL + Redis",
         Inches(0.4), Inches(7.22), Inches(12.5), Inches(0.26),
         size=11, color=WHITE, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — TRAFFIC STUDIES PLATFORM
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Traffic Studies Platform", "Second revenue stream — digitising the £600M UK traffic survey industry")

services = [
    (BLUE,  "⟳", "Turning Movement\nCounts (TMC)",
     "Vehicle counts by class at junctions. 15-min intervals, AM/PM peaks. Feeds signal optimisation & modelling."),
    (TEAL,  "⇥", "Queue Length\nStudies",
     "Max & avg queue per cycle, per approach. Supports road widening feasibility & level-of-service assessment."),
    (GREEN, "⚇", "Pedestrian &\nCyclist Counts",
     "Active travel demand at crossings. User classification, desire-line mapping, VISSIM model input."),
    (AMBER, "⬡", "ANPR / Number\nPlate Surveys",
     "Origin-destination matrices, journey time measurement, GDPR-compliant plate pseudonymisation."),
    (RED,   "⊡", "Parking\nStudies",
     "Space-by-space occupancy, duration analysis, compliance tracking. 30/60-min observation intervals."),
]
for i, (col, icon, title, desc) in enumerate(services):
    if i < 3:
        cx = Inches(0.4) + i * Inches(4.25)
        cy = Inches(1.65)
        sw, sh = Inches(4.1), Inches(2.5)
    else:
        cx = Inches(0.4) + (i-3) * Inches(6.3)
        cy = Inches(4.35)
        sw, sh = Inches(6.1), Inches(2.5)
    add_rect(sl, cx, cy, sw, sh, fill=WHITE, line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, cx, cy, sw, Inches(0.55), fill=col)
    add_text(sl, f"{icon}  {title}", cx + Inches(0.15), cy + Inches(0.08),
             sw - Inches(0.3), Inches(0.45), size=13, bold=True, color=WHITE)
    add_text(sl, desc, cx + Inches(0.15), cy + Inches(0.72), sw - Inches(0.3),
             Inches(1.6), size=12, color=DARK_TEXT)

# Right side KPIs
add_rect(sl, Inches(9.0), Inches(1.65), Inches(4.1), Inches(5.2), fill=NAVY)
add_text(sl, "Market Stats", Inches(9.15), Inches(1.78), Inches(3.8), Inches(0.4),
         size=14, bold=True, color=LIGHT_BLUE)
for j, (val, lbl) in enumerate([
    ("£600M", "UK Traffic Survey Market"),
    ("40%",   "Manual surveys still paper-based"),
    ("5×",    "Faster than manual reporting"),
    ("GDPR",  "Compliant ANPR processing"),
]):
    jy = Inches(2.28) + j * Inches(1.12)
    add_rect(sl, Inches(9.15), jy, Inches(3.8), Inches(0.95),
             fill=RGBColor(0x17, 0x3A, 0x7A))
    add_text(sl, val, Inches(9.2), jy + Inches(0.06), Inches(3.7), Inches(0.5),
             size=22, bold=True, color=BLUE)
    add_text(sl, lbl, Inches(9.2), jy + Inches(0.54), Inches(3.7), Inches(0.35),
             size=11, color=WHITE)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 11 — BUSINESS MODEL
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Business Model", "Multiple revenue streams — predictable SaaS + high-margin professional services")

streams = [
    (BLUE,  "💳", "SaaS — Per Validation",
     "£0.10–£0.50 per case",
     ["Pay-per-use for small authorities",
      "Volume discounts at 10K+/month",
      "Instant scalability, no upfront cost",
      "Target: 50K cases/month by Year 2"]),
    (NAVY,  "📋", "Annual Licence",
     "£24K–£120K/year",
     ["Unlimited validations within tier",
      "Dedicated instance + SLA guarantee",
      "Priority support & custom models",
      "Target: 15 licences by Year 2"]),
    (GREEN, "🗺", "Traffic Studies",
     "£5K–£80K per project",
     ["Survey design & data collection",
      "Analysis, reporting & modelling input",
      "ANPR OD matrices & journey time",
      "Repeat revenue: councils buy annually"]),
    (AMBER, "🤝", "White-Label & API",
     "Revenue share / per-call",
     ["License TVVS to other tech vendors",
      "REST API for third-party integrations",
      "Custom AI model fine-tuning",
      "Target: 2 white-label partners Year 2"]),
]
for i, (col, icon, title, price, pts) in enumerate(streams):
    cx = Inches(0.4) + i * Inches(3.2)
    add_rect(sl, cx, Inches(1.65), Inches(3.05), Inches(5.25), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, cx, Inches(1.65), Inches(3.05), Inches(0.85), fill=col)
    add_text(sl, f"{icon}  {title}", cx + Inches(0.15), Inches(1.73),
             Inches(2.8), Inches(0.42), size=13, bold=True, color=WHITE)
    add_text(sl, price, cx + Inches(0.15), Inches(2.1),
             Inches(2.8), Inches(0.35), size=12, italic=True, color=WHITE)
    txb = sl.shapes.add_textbox(cx + Inches(0.18), Inches(2.65), Inches(2.7), Inches(4.0))
    txb.text_frame.word_wrap = True
    for j, pt in enumerate(pts):
        p = txb.text_frame.paragraphs[0] if j == 0 else txb.text_frame.add_paragraph()
        p.space_before = Pt(5)
        r = p.add_run()
        r.text = f"▸  {pt}"
        r.font.size = Pt(12)
        r.font.color.rgb = DARK_TEXT

# Unit economics
add_rect(sl, Inches(0.4), Inches(7.05), Inches(12.5), Inches(0.35), fill=NAVY)
add_text(sl, "Gross Margin target: 78%  ·  CAC: <£2,500  ·  LTV: £45,000  ·  Payback: <6 months",
         Inches(0.6), Inches(7.07), Inches(12), Inches(0.3),
         size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 12 — TRACTION & WHAT'S BUILT
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Traction & Product Status", "Fully built, tested, and containerised — ready for first paying client")

# What's done
add_rect(sl, Inches(0.4), Inches(1.65), Inches(7.8), Inches(5.55), fill=WHITE,
         line=RGBColor(0xE2, 0xE8, 0xF0))
add_text(sl, "✅  What's Live & Working", Inches(0.55), Inches(1.75),
         Inches(7.5), Inches(0.45), size=15, bold=True, color=GREEN)

built_items = [
    "Full AI validation pipeline (OCR + Detection + LLM + Fraud)",
    "Multi-country support: USA, UK, DEU, IND, UAE, AUS",
    "Role-based portal: Admin, Reviewer, Analyst, Client",
    "Async bulk processing queue (1,000s of cases in parallel)",
    "Traffic Studies Platform — 5 survey types with full CRUD",
    "Journey Anomaly Detection (impossible speeds & return trips)",
    "Leads CRM with AI-generated outreach email drafts",
    "ML Performance Metrics (Precision, Recall, F1, Confusion Matrix)",
    "Demo Pipeline — prospect books → AI schedules Meet & generates PPT",
    "Transcript Analysis — post-demo Claude AI insight extraction",
    "Docker production-ready (PostgreSQL + Redis + Nginx + SSL)",
    "PII masking on all exports, audit trail on every action",
]
txb = sl.shapes.add_textbox(Inches(0.55), Inches(2.28), Inches(7.5), Inches(4.7))
txb.text_frame.word_wrap = True
for j, item in enumerate(built_items):
    p = txb.text_frame.paragraphs[0] if j == 0 else txb.text_frame.add_paragraph()
    p.space_before = Pt(4)
    r = p.add_run()
    r.text = f"✓  {item}"
    r.font.size = Pt(12)
    r.font.color.rgb = DARK_TEXT

# Roadmap
add_rect(sl, Inches(8.5), Inches(1.65), Inches(4.6), Inches(5.55), fill=WHITE,
         line=RGBColor(0xE2, 0xE8, 0xF0))
add_text(sl, "🗺  Roadmap", Inches(8.65), Inches(1.75),
         Inches(4.3), Inches(0.42), size=15, bold=True, color=NAVY)
roadmap = [
    (GREEN, "Q3 2026", ["First 3 paying pilot clients", "DVLA API integration live"]),
    (BLUE,  "Q4 2026", ["Mobile app for field surveyors", "Stripe billing integration"]),
    (AMBER, "Q1 2027", ["Series A readiness", "White-label partner #1"]),
    (RED,   "Q2 2027", ["EU expansion (DE, FR, NL)", "ISO 27001 certification"]),
]
for j, (col, period, pts) in enumerate(roadmap):
    ry = Inches(2.3) + j * Inches(1.2)
    add_rect(sl, Inches(8.65), ry, Inches(1.1), Inches(1.0), fill=col)
    add_text(sl, period, Inches(8.65), ry + Inches(0.28), Inches(1.1), Inches(0.42),
             size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txb2 = sl.shapes.add_textbox(Inches(9.85), ry + Inches(0.08), Inches(3.1), Inches(0.85))
    txb2.text_frame.word_wrap = True
    for k, pt in enumerate(pts):
        p = txb2.text_frame.paragraphs[0] if k == 0 else txb2.text_frame.add_paragraph()
        r = p.add_run()
        r.text = f"▸  {pt}"
        r.font.size = Pt(11)
        r.font.color.rgb = DARK_TEXT


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 13 — COMPETITIVE ADVANTAGE
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Why We Win", "AI-native from day one — impossible to replicate with legacy tech")

# Comparison table
headers = ["Capability", "IntelliVerify TVVS", "Legacy Vendors", "Manual Process"]
col_w = [Inches(3.2), Inches(3.1), Inches(3.1), Inches(3.1)]
col_x = [Inches(0.4), Inches(3.7), Inches(6.85), Inches(10.0)]
col_bg = [LIGHT_BG, RGBColor(0xDB, 0xEA, 0xFF), WHITE, WHITE]
hdr_bg = [NAVY, BLUE, RGBColor(0x64, 0x74, 0x8B), RGBColor(0x64, 0x74, 0x8B)]

for i, (hdr, cx, cw, hbg) in enumerate(zip(headers, col_x, col_w, hdr_bg)):
    add_rect(sl, cx, Inches(1.65), cw, Inches(0.52), fill=hbg)
    add_text(sl, hdr, cx + Inches(0.1), Inches(1.7), cw - Inches(0.2), Inches(0.42),
             size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER if i > 0 else PP_ALIGN.LEFT)

rows_cmp = [
    ("AI Decision Speed",       "< 3 seconds ✓",      "Minutes–Hours",     "Days–Weeks"),
    ("Multi-Country Support",   "6 countries ✓",       "1–2 countries",     "Manual research"),
    ("Fraud Detection",         "Automated ✓",         "Basic rules only",  "Human eyeball"),
    ("Traffic Studies",         "Integrated ✓",        "Separate product",  "Spreadsheets"),
    ("Journey Anomaly",         "ANPR + AI ✓",         "Not available",     "Not available"),
    ("Setup Time",              "< 1 week ✓",          "3–6 months",        "Ongoing"),
    ("Cost per Validation",     "£0.10–0.50 ✓",        "£1–5+",             "£15–50+"),
    ("AI Staff (Operations)",   "19 AI agents ✓",      "Large human team",  "Large human team"),
]
for r, row in enumerate(rows_cmp):
    ry = Inches(2.22) + r * Inches(0.58)
    bg_r = WHITE if r % 2 == 0 else LIGHT_BG
    for i, (val, cx, cw) in enumerate(zip(row, col_x, col_w)):
        add_rect(sl, cx, ry, cw, Inches(0.56), fill=RGBColor(0xEF, 0xF9, 0xEF) if (i == 1) else bg_r)
        col_t = GREEN if (i == 1 and "✓" in val) else (RED if (i in [2,3] and val == "Not available") else DARK_TEXT)
        add_text(sl, val, cx + Inches(0.1), ry + Inches(0.1), cw - Inches(0.2), Inches(0.38),
                 size=11, bold=(i == 1), color=col_t,
                 align=PP_ALIGN.CENTER if i > 0 else PP_ALIGN.LEFT)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 14 — FINANCIAL PROJECTIONS
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Financial Projections", "Conservative growth path to £2.5M ARR with £500K seed investment")

# Year columns
years = [
    ("Year 1\n2026–27", "£150K", "5", "50K",  "−£180K", GREEN),
    ("Year 2\n2027–28", "£800K", "25","350K", "+£124K", BLUE),
    ("Year 3\n2028–29", "£2.5M", "75","1.2M", "+£975K", NAVY),
]
for i, (yr, arr, clients, cases, ebitda, col) in enumerate(years):
    cx = Inches(0.5) + i * Inches(4.2)
    add_rect(sl, cx, Inches(1.65), Inches(4.0), Inches(5.3), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, cx, Inches(1.65), Inches(4.0), Inches(0.62), fill=col)
    add_text(sl, yr, cx + Inches(0.15), Inches(1.68), Inches(3.7), Inches(0.56),
             size=14, bold=True, color=WHITE)
    for j, (label, val) in enumerate([
        ("ARR", arr),
        ("Clients", clients),
        ("Cases / mo", cases),
        ("EBITDA", ebitda),
    ]):
        ky = Inches(2.42) + j * Inches(1.1)
        add_rect(sl, cx + Inches(0.2), ky, Inches(3.6), Inches(0.95),
                 fill=LIGHT_BG)
        add_text(sl, label, cx + Inches(0.32), ky + Inches(0.06),
                 Inches(3.2), Inches(0.32), size=10, color=MID_TEXT)
        vcol = GREEN if "+" in val else (RED if "−" in val else DARK_TEXT)
        add_text(sl, val, cx + Inches(0.32), ky + Inches(0.38),
                 Inches(3.2), Inches(0.5), size=22, bold=True, color=vcol)

# Assumptions
add_rect(sl, Inches(0.4), Inches(7.07), Inches(12.5), Inches(0.35), fill=NAVY)
add_text(sl, "Assumptions: 78% gross margin  ·  £25K avg ACV  ·  15% monthly churn (mitigated by annual contracts)  ·  40% of cost base is AI infrastructure",
         Inches(0.6), Inches(7.09), Inches(12), Inches(0.3),
         size=11, color=WHITE, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 15 — GO-TO-MARKET
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "Go-To-Market Strategy", "Direct sales to government + channel partners for scale")

gtm = [
    (BLUE,  "🎯 Primary — Direct Sales",
     ["Target: UK & Australian local councils and transport authorities",
      "Outreach via AI-generated personalised emails (Leads CRM)",
      "Demo booking: prospects self-schedule via intelliverify.ai/demo",
      "AI generates PPT deck per prospect type — zero prep time",
      "Post-demo: Claude AI analyses transcript for follow-up actions"]),
    (NAVY,  "🤝 Channel — Partnerships",
     ["Traffic planning consultancies (sub-license TVVS to clients)",
      "DVLA and DVSA integration pathway (UK government procurement)",
      "Transport for London & National Highways pilot programme",
      "White-label for fleet management software vendors",
      "API integration with existing ANPR camera networks"]),
    (GREEN, "🌏 Expansion — Geography",
     ["Phase 1 (now): UK and Australia — English-speaking, strong ANPR adoption",
      "Phase 2 (Year 2): India — fastest-growing vehicle registration market",
      "Phase 3 (Year 3): UAE and Germany — high compliance requirements",
      "Phase 4 (Year 4): EU-wide expansion post ISO 27001 certification"]),
]
for i, (col, title, pts) in enumerate(gtm):
    cy = Inches(1.65) + i * Inches(1.88)
    add_rect(sl, Inches(0.4), cy, Inches(12.5), Inches(1.72), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, Inches(0.4), cy, Inches(0.2), Inches(1.72), fill=col)
    add_text(sl, title, Inches(0.72), cy + Inches(0.1), Inches(3.5), Inches(0.42),
             size=14, bold=True, color=col)
    txb = sl.shapes.add_textbox(Inches(0.72), cy + Inches(0.55), Inches(11.9), Inches(1.0))
    txb.text_frame.word_wrap = True
    p = txb.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "  ·  ".join(pts[:3])
    r.font.size = Pt(12)
    r.font.color.rgb = DARK_TEXT
    if len(pts) > 3:
        p2 = txb.text_frame.add_paragraph()
        r2 = p2.add_run()
        r2.text = "  ·  ".join(pts[3:])
        r2.font.size = Pt(12)
        r2.font.color.rgb = MID_TEXT


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 16 — THE TEAM
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=NAVY)
add_rect(sl, 0, 0, Inches(0.18), H, fill=BLUE)

add_text(sl, "The Team", Inches(0.5), Inches(0.2), Inches(12), Inches(0.65),
         size=30, bold=True, color=WHITE)
add_text(sl, "An AI-native company — every role is a specialist Claude AI agent",
         Inches(0.5), Inches(0.85), Inches(12), Inches(0.45), size=14, color=LIGHT_BLUE)
add_rect(sl, Inches(0.5), Inches(1.35), Inches(10), Inches(0.05), fill=BLUE)

# Founder card
add_rect(sl, Inches(0.5), Inches(1.55), Inches(4.2), Inches(3.2),
         fill=RGBColor(0x17, 0x3A, 0x7A))
add_text(sl, "👤", Inches(0.5), Inches(1.65), Inches(4.2), Inches(0.7),
         size=30, align=PP_ALIGN.CENTER, color=WHITE)
add_text(sl, "Gowri Sainath", Inches(0.65), Inches(2.35), Inches(3.9), Inches(0.5),
         size=18, bold=True, color=WHITE)
add_text(sl, "Founder & Product Owner\ngowrisainath@intelliverify.ai",
         Inches(0.65), Inches(2.82), Inches(3.9), Inches(0.55),
         size=11, color=LIGHT_BLUE)
add_rect(sl, Inches(0.65), Inches(3.42), Inches(3.9), Inches(0.02), fill=BLUE)
add_text(sl, "Oversight · Product Vision · Go-Live Sign-Off\nThe only human in the company",
         Inches(0.65), Inches(3.5), Inches(3.9), Inches(0.55),
         size=11, italic=True, color=WHITE)

# AI Agents grid
add_text(sl, "🤖  AI Agent Workforce  (Powered by Claude AI)",
         Inches(5.0), Inches(1.55), Inches(8.0), Inches(0.45),
         size=14, bold=True, color=LIGHT_BLUE)

agents = [
    ("Opus 4.7",   AMBER,  ["CEO", "CTO", "Solutions Architect", "ML/AI Engineer", "Security Auditor", "Product Discovery"]),
    ("Sonnet 4.6", BLUE,   ["Sales Agent", "Project Manager", "Backend Dev", "Frontend Dev", "Fullstack Dev", "Data Engineer", "Mobile Dev", "QA Engineer", "DevOps"]),
    ("Haiku 4.5",  GREEN,  ["Technical Support", "Documentation", "Finance"]),
]
for i, (model, col, roles_list) in enumerate(agents):
    ax = Inches(5.0) + i * Inches(2.72)
    add_rect(sl, ax, Inches(2.1), Inches(2.55), Inches(4.6), fill=RGBColor(0x17, 0x3A, 0x7A))
    add_rect(sl, ax, Inches(2.1), Inches(2.55), Inches(0.42), fill=col)
    add_text(sl, model, ax + Inches(0.08), Inches(2.13), Inches(2.4), Inches(0.35),
             size=11, bold=True, color=WHITE)
    txb = sl.shapes.add_textbox(ax + Inches(0.15), Inches(2.6), Inches(2.3), Inches(3.8))
    txb.text_frame.word_wrap = True
    for j, role in enumerate(roles_list):
        p = txb.text_frame.paragraphs[0] if j == 0 else txb.text_frame.add_paragraph()
        p.space_before = Pt(5)
        r = p.add_run()
        r.text = f"• {role}"
        r.font.size = Pt(11)
        r.font.color.rgb = WHITE

add_text(sl, "intelliverify.ai  ·  gowrisainath@intelliverify.ai",
         Inches(0.5), Inches(6.9), Inches(8), Inches(0.38),
         size=12, color=LIGHT_BLUE)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 17 — THE ASK
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=LIGHT_BG)
navy_header(sl, "The Ask", "£500K seed investment — 18-month runway to Series A readiness")

# Big number
add_rect(sl, Inches(0.4), Inches(1.65), Inches(5.5), Inches(2.2), fill=NAVY)
add_text(sl, "£500K", Inches(0.4), Inches(1.82), Inches(5.5), Inches(1.2),
         size=52, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(sl, "Seed Investment", Inches(0.4), Inches(2.95), Inches(5.5), Inches(0.5),
         size=18, color=LIGHT_BLUE, align=PP_ALIGN.CENTER)

# Milestones with investment
add_rect(sl, Inches(6.2), Inches(1.65), Inches(6.8), Inches(2.2), fill=WHITE,
         line=RGBColor(0xE2, 0xE8, 0xF0))
add_text(sl, "What This Achieves (18 months)",
         Inches(6.35), Inches(1.73), Inches(6.4), Inches(0.42),
         size=13, bold=True, color=NAVY)
milestones = [
    "✓  5 paying pilot clients signed and live",
    "✓  DVLA API integration complete",
    "✓  Series A deck and metrics ready",
    "✓  £150K ARR achieved",
]
txb = sl.shapes.add_textbox(Inches(6.35), Inches(2.22), Inches(6.5), Inches(1.4))
txb.text_frame.word_wrap = True
for j, m in enumerate(milestones):
    p = txb.text_frame.paragraphs[0] if j == 0 else txb.text_frame.add_paragraph()
    p.space_before = Pt(4)
    r = p.add_run()
    r.text = m
    r.font.size = Pt(12)
    r.font.color.rgb = DARK_TEXT

# Use of funds
add_text(sl, "Use of Funds", Inches(0.4), Inches(4.05), Inches(12.5), Inches(0.42),
         size=16, bold=True, color=NAVY)

fund_items = [
    (BLUE,  "40%\n£200K", "Sales &\nMarketing",  "Direct sales team, conferences,\ndigital marketing & PR"),
    (NAVY,  "30%\n£150K", "Product\nDevelopment", "Mobile app, DVLA API, advanced\nML model fine-tuning"),
    (GREEN, "20%\n£100K", "Infrastructure\n& Operations", "Cloud hosting, security audits,\nISO 27001 preparation"),
    (AMBER, "10%\n£50K",  "Legal &\nCompliance",  "GDPR compliance, contracts,\nIP protection & patents"),
]
for i, (col, pct, title, desc) in enumerate(fund_items):
    cx = Inches(0.4) + i * Inches(3.2)
    add_rect(sl, cx, Inches(4.6), Inches(3.05), Inches(2.65), fill=WHITE,
             line=RGBColor(0xE2, 0xE8, 0xF0))
    add_rect(sl, cx, Inches(4.6), Inches(3.05), Inches(1.1), fill=col)
    add_text(sl, pct, cx + Inches(0.15), Inches(4.65), Inches(2.75), Inches(0.65),
             size=18, bold=True, color=WHITE)
    add_text(sl, title, cx + Inches(0.15), Inches(5.28), Inches(2.75), Inches(0.38),
             size=11, bold=True, color=WHITE)
    add_text(sl, desc, cx + Inches(0.15), Inches(5.82), Inches(2.75), Inches(1.0),
             size=11, color=DARK_TEXT)


# ══════════════════════════════════════════════════════════════════════════════
# SLIDE 18 — CALL TO ACTION
# ══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(blank)
add_rect(sl, 0, 0, W, H, fill=NAVY)
add_rect(sl, 0, 0, Inches(0.18), H, fill=BLUE)
add_rect(sl, Inches(0.18), 0, W - Inches(0.18), H, fill=NAVY)

add_text(sl, "Let's Build the Future of Traffic Intelligence",
         Inches(0.5), Inches(1.0), Inches(12.5), Inches(1.0),
         size=34, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_rect(sl, Inches(2.0), Inches(2.1), Inches(9.3), Inches(0.05), fill=BLUE)

add_text(sl, "The platform is built. The market is ready. We need the fuel.",
         Inches(0.5), Inches(2.3), Inches(12.5), Inches(0.5),
         size=17, italic=True, color=LIGHT_BLUE, align=PP_ALIGN.CENTER)

# Three CTA boxes
ctas = [
    (BLUE,  "🚀", "Book a Live Demo",    "See TVVS validate a real vehicle\nsubmission in under 3 seconds"),
    (GREEN, "📊", "Request Data Room",   "Full financials, technical docs\nand due diligence pack"),
    (AMBER, "🤝", "Discuss Investment",  "Let's talk terms, structure\nand timeline to close"),
]
for i, (col, icon, title, sub) in enumerate(ctas):
    cx = Inches(1.0) + i * Inches(3.8)
    add_rect(sl, cx, Inches(3.0), Inches(3.5), Inches(2.2), fill=col)
    add_text(sl, icon, cx, Inches(3.1), Inches(3.5), Inches(0.6),
             size=28, align=PP_ALIGN.CENTER, color=WHITE)
    add_text(sl, title, cx, Inches(3.68), Inches(3.5), Inches(0.45),
             size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(sl, sub, cx, Inches(4.1), Inches(3.5), Inches(0.9),
             size=11, italic=True, color=WHITE, align=PP_ALIGN.CENTER)

# Contact
add_rect(sl, Inches(2.0), Inches(5.45), Inches(9.3), Inches(1.45),
         fill=RGBColor(0x17, 0x3A, 0x7A))
add_text(sl, "Gowri Sainath  —  Founder, IntelliVerify AI Solutions",
         Inches(2.2), Inches(5.55), Inches(8.9), Inches(0.48),
         size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(sl, "gowrisainath@intelliverify.ai  ·  intelliverify.ai  ·  intelliverify.ai/demo",
         Inches(2.2), Inches(6.0), Inches(8.9), Inches(0.42),
         size=13, color=LIGHT_BLUE, align=PP_ALIGN.CENTER)

add_text(sl, "IntelliVerify AI Solutions  ·  Investor Presentation 2026  ·  Confidential",
         Inches(0.5), Inches(7.1), Inches(12.5), Inches(0.3),
         size=10, color=RGBColor(0x47, 0x56, 0x69), align=PP_ALIGN.CENTER)


# ── Save ───────────────────────────────────────────────────────────────────────
output = "/app/uploads/IntelliVerify_Investor_Deck_2026.pptx"
prs.save(output)
print(f"Saved: {output}")
