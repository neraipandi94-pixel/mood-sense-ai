"""Generate a printable PDF report for a stored analysis using ReportLab."""

import io
import json

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

INK = colors.HexColor("#161616")
MUTED = colors.HexColor("#62615c")
HOT = colors.HexColor("#2b3cff")
LINE = colors.HexColor("#cbc9c1")


def _p(text: str, style) -> Paragraph:
    safe = (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )
    return Paragraph(safe, style)


def build_pdf(record: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title="MoodSense AI – Emotion Analysis Report",
    )
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1x", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=24, leading=28, textColor=INK, spaceAfter=4)
    h2 = ParagraphStyle("h2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=INK, spaceBefore=12, spaceAfter=6)
    body = ParagraphStyle("bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=10, leading=15, textColor=INK)
    small = ParagraphStyle("smallx", parent=body, fontSize=8.5, leading=12, textColor=MUTED)

    story = [
        _p("MoodSense AI", small),
        _p("Emotion Analysis Report", h1),
        _p(f"Analysis #{record['id']} &nbsp;•&nbsp; {record['created_at']}", small),
        Spacer(1, 8),
        _p("ORIGINAL TEXT", small),
        _p(record["original_text"], body),
        Spacer(1, 8),
    ]

    probs = record.get("emotion_probabilities") or {}
    rows = [["Emotion", "Probability"]]
    for label, score in sorted(probs.items(), key=lambda kv: -kv[1]):
        rows.append([label, f"{float(score) * 100:.1f}%"])
    table = Table(rows, colWidths=[90 * mm, 40 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HOT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f3ef")]),
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([
        _p(f"PRIMARY EMOTION: {record['primary_emotion']} ({record['confidence'] * 100:.1f}%)", h2),
        _p(
            f"Secondary emotion: {record.get('secondary_emotion') or 'None'} &nbsp;•&nbsp; "
            f"Intensity: {record['intensity']} &nbsp;•&nbsp; Model: {record['model_name']}",
            small,
        ),
        table,
        Spacer(1, 6),
        _p("KEYWORDS", h2),
        _p(", ".join(record.get("keywords") or []) or "None", body),
        _p("EXPLANATION", h2),
        _p(record.get("explanation") or "", body),
        _p("SUPPORTIVE SUGGESTIONS", h2),
    ])
    for s in record.get("suggestions") or []:
        story.append(_p(f"• {s}", body))

    if record.get("uncertainty_warning"):
        story.extend([Spacer(1, 6), _p("UNCERTAINTY NOTICE: Low confidence or mixed cues. Interpret this estimate carefully.", small)])
    story.extend([
        Spacer(1, 14),
        _p(
            "DISCLAIMER: This prediction estimates emotional language in text using a statistical/NLP model. "
            "It is not a medical, psychological, or clinical diagnosis and does not reflect certainty about a person's actual feelings."
            + (" No rating was submitted." if record.get("feedback") is None else ""),
            small,
        ),
    ])
    doc.build(story)
    return buffer.getvalue()
