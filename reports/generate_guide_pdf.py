"""
Generates a clean, simple, and professional Progress Report & Presentation Guide PDF
for the faculty review tomorrow.
"""

import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_PDF = os.path.join(BASE_DIR, "reports", "Project_Progress_and_Presentation_Guide.pdf")

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748B"))
        
        # Header rule & title
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.5)
        self.line(36, 11 * inch - 36, 8.5 * inch - 36, 11 * inch - 36)
        self.drawString(36, 11 * inch - 30, "PROJECT 08: AI-Powered Student Achievement Intelligence Platform")
        
        # Footer rule & page number
        self.line(36, 42, 8.5 * inch - 36, 42)
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(8.5 * inch - 36, 30, page_text)
        self.drawString(36, 30, "Faculty Review & Progress Report — 50% Milestone")
        self.restoreState()

def build_pdf():
    os.makedirs(os.path.dirname(OUTPUT_PDF), exist_ok=True)
    doc = SimpleDocTemplate(
        OUTPUT_PDF,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=48,
        bottomMargin=48
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=4
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=15,
        textColor=colors.HexColor('#475569'),
        spaceAfter=14
    )
    
    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#1E1B4B'),
        spaceBefore=12,
        spaceAfter=6
    )
    
    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor('#334155'),
        spaceAfter=5
    )

    bold_body = ParagraphStyle(
        'BoldBody',
        parent=body_style,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#0F172A')
    )

    bullet_style = ParagraphStyle(
        'BulletText',
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=3
    )

    callout_style = ParagraphStyle(
        'CalloutText',
        parent=body_style,
        fontName='Helvetica-Oblique',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor('#1E293B')
    )

    elements = []

    # Title & Header
    elements.append(Paragraph("AI-Powered Student Achievement Intelligence Platform", title_style))
    elements.append(Paragraph("Faculty Review Guide: What Has Been Built (50%), How to Present Tomorrow, and Remaining Roadmap", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#4F46E5"), spaceAfter=10))

    # SECTION 1
    elements.append(Paragraph("1. Project Goal & Core Objective", h1_style))
    elements.append(Paragraph(
        "Student achievements (hackathons, research publications, patents, certifications, internships, projects, and sports) "
        "are scattered across unorganized certificates and PDFs. This project builds a centralized web platform that uses "
        "<b>Natural Language Processing (NLP), Machine Learning, OCR, and Explainable AI</b> to digitize, verify, classify, and extract "
        "institutional intelligence for students, faculty, and university administration.",
        body_style
    ))
    elements.append(Spacer(1, 4))

    # SECTION 2
    elements.append(Paragraph("2. What Has Been Built So Far (50% Milestone)", h1_style))
    elements.append(Paragraph(
        "A complete, interactive working prototype has been developed adhering strictly to the approved technology stack "
        "(Python, Streamlit, Scikit-learn, Pandas, NumPy, NLP, OCR, and SQLite):",
        body_style
    ))

    # Table of built modules
    table_data = [
        [Paragraph("<b>Component</b>", bold_body), Paragraph("<b>Implementation Details</b>", bold_body), Paragraph("<b>Status</b>", bold_body)],
        [
            Paragraph("<b>Modern Web UI</b>", body_style),
            Paragraph("Streamlit web portal with modern university SaaS styling (Navy blue/purple theme, cards, metrics, responsive tabs, badges).", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>Role-Based Access</b>", body_style),
            Paragraph("Seamless sidebar switcher between <b>Student</b> (Himanshu), <b>Faculty</b> (Dr. Swaminathan), and <b>Administrator</b> (Dean).", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>Document Processing & OCR</b>", body_style),
            Paragraph("Supports PDF and image upload with automated text extraction, plus a 1-click sample certificate generator for quick demos.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>NLP Information Extraction</b>", body_style),
            Paragraph("Rule-based entity extraction that automatically parses <i>Student Name, Event/Achievement, Issuing Organization, Date/Year, Position, and Certificate ID</i>.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>ML Achievement Classification</b>", body_style),
            Paragraph("Trained Scikit-learn Pipeline (TF-IDF + Logistic Regression) classifying achievements across <b>11 categories</b> with live confidence percentage.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>Explainable AI (SHAP / Attribution)</b>", body_style),
            Paragraph("Shows token-level attribution weights in interactive bar charts explaining exactly <i>why</i> a category was predicted.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>Duplicate Detection Engine</b>", body_style),
            Paragraph("Cosine similarity engine checking newly submitted text against existing records; flags duplicate warnings with similarity percentage.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>Faculty Verification Portal</b>", body_style),
            Paragraph("Pending review queue showing side-by-side certificate inspection, duplicate warnings, remarks input, and working <b>Approve/Reject</b> buttons.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>Opportunity Recommender</b>", body_style),
            Paragraph("Content-based recommendation matching student's verified skills against hackathons, GSoC, and grants with % match scores.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ],
        [
            Paragraph("<b>Analytics & Reports</b>", body_style),
            Paragraph("Admin charts (category distribution, department participation) and instant CSV download for NAAC/NIRF accreditation criteria.", body_style),
            Paragraph("<font color='#059669'><b>Done (100%)</b></font>", body_style)
        ]
    ]

    t = Table(table_data, colWidths=[1.4 * inch, 5.0 * inch, 0.9 * inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#EEF2FF")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#1E1B4B")),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 8))

    # SECTION 3 - STEP BY STEP PRESENTATION SCRIPT
    elements.append(Paragraph("3. Step-by-Step Presentation Script for Tomorrow", h1_style))
    elements.append(Paragraph(
        "Here is the exact 4-step sequence to demonstrate the platform to your faculty / sir:",
        body_style
    ))

    # Step 1
    elements.append(Paragraph("<b>Step 1: Introduction (Say this first):</b>", bold_body))
    elements.append(Paragraph(
        "<i>\"Respected Sir, our project is the AI-Powered Student Achievement Intelligence Platform. "
        "Currently, college certificates and accomplishments are scattered across unorganized files. "
        "We have developed a functional multi-role system (Student, Faculty, Admin) that automatically reads certificates using OCR, "
        "extracts structured details with NLP, classifies them into 11 categories using Machine Learning, detects duplicate submissions, "
        "and gives faculty an official verification workflow.\"</i>",
        callout_style
    ))
    elements.append(Spacer(1, 4))

    # Step 2
    elements.append(Paragraph("<b>Step 2: Demonstrate Student Upload & AI Extraction:</b>", bold_body))
    elements.append(Paragraph("• In the left sidebar, show you are logged in as <b>Student</b> (Himanshu Rai).", bullet_style))
    elements.append(Paragraph("• Click <b>Upload Achievement</b> in the sidebar.", bullet_style))
    elements.append(Paragraph("• Click the <b>Instant Demo Certificate</b> tab and click <b>Load Smart India Hackathon Certificate</b>.", bullet_style))
    elements.append(Paragraph("• <b>Show the Sir the Side-by-Side Screen:</b>", bullet_style))
    elements.append(Paragraph("  - <i>Left side:</i> Original certificate document preview + raw OCR text.", bullet_style))
    elements.append(Paragraph("  - <i>ML Classification badge:</i> Shows predicted category <b>'Hackathon'</b> with confidence meter.", bullet_style))
    elements.append(Paragraph("  - <i>Explainable AI chart:</i> Shows why the AI predicted Hackathon (words like 'hackathon', 'prize', 'winner').", bullet_style))
    elements.append(Paragraph("  - <i>Duplicate Warning Banner:</i> Highlights an 86% similarity alert against existing records.", bullet_style))
    elements.append(Paragraph("  - <i>Right side:</i> Form pre-filled with extracted Student Name, Event, Org, and Date. Click <b>Submit for Faculty Verification</b>.", bullet_style))
    elements.append(Spacer(1, 4))

    # Step 3
    elements.append(Paragraph("<b>Step 3: Demonstrate Faculty Verification Workflow:</b>", bold_body))
    elements.append(Paragraph("• Switch the sidebar dropdown role from <b>Student</b> to <b>Faculty</b> (Dr. Arvind Swaminathan).", bullet_style))
    elements.append(Paragraph("• Go to <b>Faculty Verification Queue</b>.", bullet_style))
    elements.append(Paragraph("• Show the Sir the pending submission. Expand it to show the certificate document side-by-side with AI predictions.", bullet_style))
    elements.append(Paragraph("• Type remarks: <i>\"Verified with official AICTE roster.\"</i> and click <b>Approve</b>.", bullet_style))
    elements.append(Paragraph("• Point out that the record instantly changes to <b>Verified</b> in the database.", bullet_style))
    elements.append(Spacer(1, 4))

    # Step 4
    elements.append(Paragraph("<b>Step 4: Demonstrate Admin Analytics & Recommendations:</b>", bold_body))
    elements.append(Paragraph("• Switch role to <b>Administrator</b> (Dean Academic).", bullet_style))
    elements.append(Paragraph("• Show the <b>Institutional Intelligence Dashboard</b>: category distribution bar chart, department-wise participation, and top student leaderboards.", bullet_style))
    elements.append(Paragraph("• Open <b>Report Generation</b> and click <b>Export Dataset (CSV)</b> to show NAAC/NIRF accreditation readiness.", bullet_style))
    elements.append(Paragraph("• Switch back to Student and show <b>Opportunities</b> (AI matching hackathons and internships based on student skills).", bullet_style))
    elements.append(Spacer(1, 8))

    # SECTION 4
    elements.append(Paragraph("4. What Needs to Be Done Next (Remaining 50% Roadmap)", h1_style))
    elements.append(Paragraph(
        "When the Sir asks: <i>\"Good, what is your plan for the second half of the project?\"</i>, present these clear future milestones:",
        body_style
    ))

    next_items = [
        ("1. Multi-Page Scanned PDF OCR Enhancement", "Integrate full Tesseract OCR engine with deskewing and adaptive thresholding for poorly lit, physical smartphone scans."),
        ("2. Transformer Embeddings Upgrade", "Connect local Sentence Transformers (`all-MiniLM-L6-v2`) dense vector pipeline for semantic deep-matching across cross-lingual certificates."),
        ("3. Advanced SHAP Kernel Explainer", "Add interactive SHAP waterfall and force plots for deeper feature importance analysis."),
        ("4. Automated Email / Push Notifications", "Integrate real-time notification alerts (via SMTP / Webhooks) when faculty approves or rejects an achievement."),
        ("5. Enhanced Security & Role-Based Auth", "Implement JWT token-based authentication and document encryption for student data privacy."),
        ("6. Cloud Deployment & CI/CD", "Deploy the backend on cloud infrastructure with GitHub Actions automated testing.")
    ]

    for title, desc in next_items:
        elements.append(Paragraph(f"• <b>{title}:</b> {desc}", bullet_style))

    elements.append(Spacer(1, 8))

    # SECTION 5 - VIVA / FACULTY Q&A PREP
    elements.append(Paragraph("5. Anticipated Faculty Questions & Winning Answers", h1_style))
    
    qa_list = [
        (
            "Q: Which machine learning algorithm did you use for categorization?",
            "A: We used a supervised Scikit-learn Pipeline combining TF-IDF N-gram feature extraction (unigrams & bigrams) with Logistic Regression. We trained it on a labeled dataset across 11 institutional categories (Hackathon, Research, Patent, Certification, etc.). It outputs both the category and a confidence probability."
        ),
        (
            "Q: How does your duplicate detection work?",
            "A: We use Cosine Similarity on text representations. If a student submits a certificate describing an event they already submitted (e.g. 'Smart India Hackathon 2026' vs 'SIH 2026'), our engine calculates similarity. If it exceeds 78%, it triggers an automated duplicate warning so faculty can cross-verify."
        ),
        (
            "Q: Where is your data stored?",
            "A: We strictly followed the assigned technology constraints without introducing unauthorized external databases. We use Python's built-in SQLite database (`platform.db`) connected seamlessly with Pandas DataFrames for analytics."
        ),
        (
            "Q: What is the purpose of Explainable AI (SHAP)?",
            "A: In academic institutions, AI predictions cannot be a black box. Our explainability module calculates feature attribution weights, showing faculty the exact words (e.g. 'internship', 'stipend', 'duration') that caused the model to classify an item as an Internship."
        )
    ]

    for q, a in qa_list:
        elements.append(Paragraph(f"<b>{q}</b>", bold_body))
        elements.append(Paragraph(f"<i>{a}</i>", callout_style))
        elements.append(Spacer(1, 3))

    doc.build(elements, canvasmaker=NumberedCanvas)
    print(f"[PDF Generator] Successfully created: {OUTPUT_PDF}")

if __name__ == "__main__":
    build_pdf()
