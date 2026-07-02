"""
Generates a polished, branded PDF version of the resume analysis report.
"""

import io
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


# Palette
NAVY = HexColor("#0F172A")
INDIGO = HexColor("#4F46E5")
PURPLE = HexColor("#7C3AED")
GREEN = HexColor("#059669")
GREEN_BG = HexColor("#ECFDF5")
RED = HexColor("#DC2626")
RED_BG = HexColor("#FEF2F2")
BLUE_BG = HexColor("#EFF6FF")
GRAY = HexColor("#6B7280")
LIGHT_GRAY = HexColor("#E5E7EB")


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=24, textColor=NAVY, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        "ReportSubtitle", parent=styles["Normal"], fontName="Helvetica",
        fontSize=10.5, textColor=GRAY, spaceAfter=14,
    ))
    styles.add(ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=13.5, textColor=NAVY, spaceBefore=18, spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "Body", parent=styles["Normal"], fontName="Helvetica",
        fontSize=10.5, leading=15, textColor=HexColor("#1F2937"),
        alignment=TA_LEFT,
    ))
    styles.add(ParagraphStyle(
        "BulletGood", parent=styles["Normal"], fontName="Helvetica",
        fontSize=10.5, leading=15, textColor=HexColor("#065F46"),
        backColor=GREEN_BG, borderPadding=8, spaceAfter=6, leftIndent=4,
    ))
    styles.add(ParagraphStyle(
        "BulletSuggest", parent=styles["Normal"], fontName="Helvetica",
        fontSize=10.5, leading=15, textColor=HexColor("#1E3A8A"),
        backColor=BLUE_BG, borderPadding=8, spaceAfter=6, leftIndent=4,
    ))
    styles.add(ParagraphStyle(
        "ScoreNumber", parent=styles["Normal"], fontName="Helvetica-Bold",
        fontSize=30, textColor=INDIGO, alignment=1,
    ))
    styles.add(ParagraphStyle(
        "ScoreLabel", parent=styles["Normal"], fontName="Helvetica",
        fontSize=9, textColor=GRAY, alignment=1,
    ))
    return styles


def _skill_chip_table(items, bg, fg, styles, empty_text="None detected."):
    if not items:
        return Paragraph(f"<i>{empty_text}</i>", styles["Body"])

    chip_style = ParagraphStyle(
        "Chip", fontName="Helvetica-Bold", fontSize=9.5,
        textColor=fg, backColor=bg, borderPadding=(5, 10, 5, 10),
        alignment=1,
    )

    cells = [Paragraph(skill, chip_style) for skill in items]

    rows, row = [], []
    for i, cell in enumerate(cells, 1):
        row.append(cell)
        if i % 4 == 0:
            rows.append(row)
            row = []
    if row:
        while len(row) < 4:
            row.append("")
        rows.append(row)

    table = Table(rows, colWidths=[1.6 * inch] * 4, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]))
    return table


def generate_pdf_report(result: dict, job_role: str, candidate_note: str = "") -> bytes:
    """
    Build a professional PDF report from the AI resume analysis result.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        topMargin=0.65 * inch, bottomMargin=0.65 * inch,
        leftMargin=0.75 * inch, rightMargin=0.75 * inch,
    )
    styles = _styles()
    story = []

    score = result.get("ats_score", 0)
    skills = result.get("skills", [])
    missing_skills = result.get("missing_skills", [])
    suggestions = result.get("suggestions", [])
    strengths = result.get("strengths", [])
    experience_level = result.get("experience_level", "—")
    summary = result.get("summary", "No summary available.")

    rating = "Excellent" if score >= 85 else "Good" if score >= 70 else "Needs Work"
    rating_color = GREEN if score >= 85 else INDIGO if score >= 70 else RED

    story.append(Paragraph("AI Resume Analysis Report", styles["ReportTitle"]))
    story.append(Paragraph(
        f"Target Role: <b>{job_role}</b> &nbsp;|&nbsp; "
        f"Generated: {datetime.now().strftime('%B %d, %Y at %H:%M')}"
        + (f" &nbsp;|&nbsp; {candidate_note}" if candidate_note else ""),
        styles["ReportSubtitle"],
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=LIGHT_GRAY, spaceAfter=10))

    score_style = ParagraphStyle("ScoreNumColored", parent=styles["ScoreNumber"], textColor=rating_color)
    summary_table = Table(
        [
            [Paragraph(f"{score}%", score_style),
             Paragraph(str(len(skills)), styles["ScoreNumber"]),
             Paragraph(str(len(missing_skills)), styles["ScoreNumber"]),
             Paragraph(rating, ParagraphStyle("RatingText", parent=styles["ScoreNumber"], fontSize=16, textColor=rating_color))],
            [Paragraph("ATS Score", styles["ScoreLabel"]),
             Paragraph("Skills Found", styles["ScoreLabel"]),
             Paragraph("Skill Gaps", styles["ScoreLabel"]),
             Paragraph("Overall Rating", styles["ScoreLabel"])],
        ],
        colWidths=[1.6 * inch] * 4,
    )
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 1, LIGHT_GRAY),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LIGHT_GRAY),
        ("TOPPADDING", (0, 0), (-1, 0), 14),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"Estimated experience level: <b>{experience_level}</b>", styles["Body"]))

    story.append(Paragraph("Professional Summary", styles["SectionHeading"]))
    story.append(Paragraph(summary, styles["Body"]))

    if strengths:
        story.append(Paragraph("Strengths", styles["SectionHeading"]))
        for s in strengths:
            story.append(Paragraph(f"✓ {s}", styles["BulletGood"]))

    if suggestions:
        story.append(Paragraph("Suggestions to Improve", styles["SectionHeading"]))
        for s in suggestions:
            story.append(Paragraph(f"→ {s}", styles["BulletSuggest"]))

    story.append(Paragraph("Skills Detected", styles["SectionHeading"]))
    story.append(_skill_chip_table(skills, GREEN_BG, HexColor("#065F46"), styles))

    story.append(Paragraph("Skill Gaps", styles["SectionHeading"]))
    story.append(_skill_chip_table(missing_skills, RED_BG, HexColor("#991B1B"), styles))

    story.append(Spacer(1, 24))
    story.append(HRFlowable(width="100%", thickness=1, color=LIGHT_GRAY, spaceAfter=6))
    story.append(Paragraph(
        "Generated by AI Resume Analyzer — this report is AI-generated and intended as guidance, "
        "not a guarantee of hiring outcomes.",
        ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8, textColor=GRAY),
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()