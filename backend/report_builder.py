"""
PDF report generation (reportlab): student portfolio and institutional NAAC/NIRF summary.
"""

import io
from datetime import datetime
from typing import Dict, Any, List

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

BLUE = colors.HexColor("#1D4ED8")
INK = colors.HexColor("#0F172A")
MUTED = colors.HexColor("#64748B")
LINE = colors.HexColor("#E2E8F0")
HEAD_BG = colors.HexColor("#EFF6FF")

# Suggested mapping of achievement categories to NAAC criteria (for the accreditation summary)
NAAC_MAPPING = {
    "Research Publication": "3.3 Research publications",
    "Patent": "3.3 Research / IPR (patents)",
    "Hackathon": "5.3.1 Awards in technical events",
    "Competition": "5.3.1 Awards in technical events",
    "Sports": "5.3.1 Awards in sports",
    "Extracurricular": "5.3.3 Cultural & extension activities",
    "Leadership": "5.3.2 Student council & bodies",
    "Certification": "5.1.3 Capability enhancement",
    "Internship": "1.3.4 Internships / field work",
    "Project": "1.3.4 Project work",
    "Other": "5.3.1 Other awards & scholarships",
}


def _styles():
    s = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=s["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=INK, alignment=0, spaceAfter=2),
        "sub": ParagraphStyle("s", parent=s["Normal"], fontSize=9, textColor=MUTED, spaceAfter=10),
        "h2": ParagraphStyle("h", parent=s["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=BLUE, spaceBefore=10, spaceAfter=6),
        "body": ParagraphStyle("b", parent=s["Normal"], fontSize=9, textColor=INK, leading=12),
        "cell": ParagraphStyle("c", parent=s["Normal"], fontSize=8, textColor=INK, leading=10),
    }


def _table(rows: List[List[Any]], widths: List[float]) -> Table:
    st = _styles()
    data = [[Paragraph(str(c), st["cell"]) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), BLUE),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def _kv_table(pairs: List[List[str]]) -> Table:
    t = _table([["Item", "Value"]] + pairs, [60 * mm, 110 * mm])
    return t


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, f"Student Achievement Intelligence Platform  |  generated {datetime.now():%d %b %Y %H:%M}")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_student_report_pdf(student: Dict[str, Any], summary: Dict[str, Any]) -> bytes:
    st = _styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm)
    story = [
        Paragraph("Student Achievement Portfolio", st["title"]),
        Paragraph(f"{student['full_name']}  |  {student['department']}  |  {student.get('year') or ''}", st["sub"]),
        _kv_table([
            ["Email", student.get("email", "")],
            ["Total submissions", summary["total"]],
            ["Faculty verified", summary["approved"]],
            ["Pending review", summary["pending"]],
            ["Portfolio score", f"{summary['score']} / 100"],
            ["Skills", student.get("skills") or "-"],
        ]),
        Paragraph("Verified achievements", st["h2"]),
    ]
    approved = [a for a in summary["achievements"] if a["status"] == "Approved"]
    if approved:
        rows = [["Title", "Category", "Organization", "Date", "Position", "Verified by"]]
        rows += [[a["title"], a["category"], a.get("organization") or "-", a.get("issue_date") or "-",
                  a.get("position") or "-", a.get("verified_by") or "-"] for a in approved]
        story.append(_table(rows, [45 * mm, 24 * mm, 32 * mm, 20 * mm, 24 * mm, 29 * mm]))
    else:
        story.append(Paragraph("No verified achievements yet.", st["body"]))

    others = [a for a in summary["achievements"] if a["status"] != "Approved"]
    if others:
        story.append(Paragraph("Other submissions", st["h2"]))
        rows = [["Title", "Category", "Status", "Remarks"]]
        rows += [[a["title"], a["category"], a["status"], a.get("remarks") or "-"] for a in others]
        story.append(_table(rows, [60 * mm, 28 * mm, 30 * mm, 56 * mm]))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


def build_institutional_report_pdf(analytics: Dict[str, Any]) -> bytes:
    st = _styles()
    df: pd.DataFrame = analytics["df_achievements"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=18 * mm)
    story = [
        Paragraph("Institutional Achievement Report", st["title"]),
        Paragraph("Summary for NAAC / NIRF documentation (verified records only count towards criteria)", st["sub"]),
        _kv_table([
            ["Registered students", analytics["total_students"]],
            ["Total submissions", analytics["total_achievements"]],
            ["Verified", analytics["verified_count"]],
            ["Pending", analytics["pending_count"]],
            ["Changes requested", analytics["correction_count"]],
            ["Rejected", analytics["rejected_count"]],
            ["Verification rate", f"{analytics['verification_rate']}%"],
        ]),
    ]
    if not df.empty:
        ver = df[df["status"] == "Approved"]
        story.append(Paragraph("Verified achievements by NAAC criterion", st["h2"]))
        rows = [["Category", "Suggested NAAC criterion", "Verified", "All submissions"]]
        for cat, total in df["category"].value_counts().items():
            rows.append([cat, NAAC_MAPPING.get(cat, "-"), int((ver["category"] == cat).sum()), int(total)])
        story.append(_table(rows, [38 * mm, 70 * mm, 30 * mm, 36 * mm]))

        story.append(Paragraph("Department participation", st["h2"]))
        dept = df.groupby("department").agg(submissions=("id", "count"),
                                            verified=("status", lambda s: int((s == "Approved").sum())),
                                            students=("student_id", "nunique")).reset_index()
        rows = [["Department", "Students active", "Submissions", "Verified"]]
        rows += [[r["department"], r["students"], r["submissions"], r["verified"]] for _, r in dept.iterrows()]
        story.append(_table(rows, [80 * mm, 30 * mm, 32 * mm, 32 * mm]))

        story.append(Paragraph("Verified achievement register", st["h2"]))
        rows = [["Student", "Department", "Title", "Category", "Date"]]
        rows += [[r["student_name"], r["department"], r["title"], r["category"], r["issue_date"] or "-"] for _, r in ver.iterrows()]
        story.append(_table(rows, [30 * mm, 40 * mm, 55 * mm, 27 * mm, 22 * mm]))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
