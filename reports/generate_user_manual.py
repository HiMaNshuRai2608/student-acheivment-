"""
Builds the user manual: reports/User_Manual.pdf
Run from the project root:  py reports/generate_user_manual.py
"""

import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, ListFlowable, ListItem

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE_DIR, "reports", "User_Manual.pdf")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=16, spaceBefore=4, spaceAfter=8, textColor=colors.HexColor("#1f3f8f"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12.5, spaceBefore=8, spaceAfter=4)
BODY = ParagraphStyle("B", parent=ss["Normal"], fontSize=10.5, leading=15, spaceAfter=5)
CELL = ParagraphStyle("C", parent=ss["Normal"], fontSize=9.5, leading=12.5)
CODE = ParagraphStyle("Code", parent=BODY, fontName="Courier", fontSize=9.5, backColor=colors.HexColor("#f2f2f2"), borderPadding=5, spaceAfter=8)
NOTE = ParagraphStyle("N", parent=BODY, backColor=colors.HexColor("#fff6dd"), borderPadding=6, spaceBefore=4, spaceAfter=10)


def p(text, style=BODY):
    return Paragraph(text, style)


def steps(items, numbered=True):
    return ListFlowable([ListItem(p(i), leftIndent=12) for i in items], bulletType="1" if numbered else "bullet",
                        leftIndent=14, bulletFontSize=9.5)


def table(rows, widths):
    data = [[Paragraph(f"<b>{c}</b>" if i == 0 else str(c), CELL) for c in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eefc")),
                           ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bbbbbb")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def footer(canvas, doc):
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(18 * mm, 10 * mm, "AI-Powered Student Achievement Intelligence Platform - User Manual")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")


def build():
    s = []

    # Cover
    s += [Spacer(1, 65 * mm),
          p("AI-Powered Student Achievement Intelligence Platform", ParagraphStyle("t", parent=ss["Title"], fontSize=22, leading=28)),
          p("User Manual", ParagraphStyle("u", parent=ss["Title"], fontSize=15, textColor=colors.HexColor("#555555"))),
          Spacer(1, 8),
          p("How to run and use the website as a Student and as Faculty", ParagraphStyle("c", parent=BODY, alignment=1)),
          PageBreak()]

    # 1 About
    s += [p("1. About the project", H1),
          p("Students win hackathons, finish internships, earn certificates and publish papers, but these records "
            "are scattered and hard to verify. This website collects them in one place and uses Machine Learning "
            "and NLP to understand each certificate."),
          p("What happens to a certificate:", H2),
          steps(["The student uploads the certificate (PDF / image) or types its text.",
                 "<b>OCR</b> reads the text from the file.",
                 "<b>Information extraction (NLP)</b> finds the name, event title, organization, date, position and certificate ID.",
                 "<b>Classification (ML)</b> predicts the category, e.g. Hackathon or Internship, and shows the words that led to it (SHAP-style explanation).",
                 "<b>Duplicate detection</b> warns if the same certificate was already submitted.",
                 "Faculty get a <b>notification</b>, check the certificate and approve or reject it.",
                 "The student's <b>profile</b>, <b>opportunity recommendations</b> and the faculty <b>analytics dashboard</b> update automatically."]),
          p("Modules and where to find them", H2),
          table([["Module (from project description)", "Where in the website"],
                 ["Achievement Submission", "Student > Submit Achievement"],
                 ["Document / Image Processing, OCR", "Submit Achievement > upload a file > Analyze"],
                 ["Information Extraction", "Submit Achievement > 'Check details and submit' form"],
                 ["Achievement Classification / Categorization", "Submit Achievement > 'Predicted category' and 'Why this category?'"],
                 ["Duplicate Detection", "Yellow 'Duplicate warning' on Submit Achievement and Verify Achievements"],
                 ["Student Profile Generation", "Student > My Profile"],
                 ["Opportunity Recommendation", "Student > Opportunities"],
                 ["Faculty Notification", "Notifications page (both roles)"],
                 ["Analytics Dashboard", "Faculty > Analytics Dashboard"]],
                [75 * mm, 95 * mm])]

    # 2 Run
    s += [PageBreak(), p("2. How to run the website", H1),
          steps(["Open PowerShell and go to the project folder:"
                 "<br/><font face='Courier' size='9'>cd C:\\Users\\hp\\.gemini\\antigravity\\scratch\\student_achievement_platform</font>",
                 "Only the first time, install the packages:<br/><font face='Courier' size='9'>py -m pip install -r requirements.txt</font>",
                 "Start the website:<br/><font face='Courier' size='9'>py -m streamlit run frontend/app.py</font>",
                 "The browser opens <b>http://localhost:8501</b>. If not, open that address yourself."]),
          p("To stop the website press <b>Ctrl + C</b> in PowerShell. Keep PowerShell open while using the website.", NOTE),
          p("3. Login and Sign up", H1),
          p("<b>Login:</b> type your username and password and click <b>Login</b> (or press Enter)."),
          p("<b>Sign up:</b> click <b>Sign up</b>, fill in your name, username, email, role (Student or Faculty), "
            "department, year and password, then click <b>Create account</b>. Click <b>Back to login</b> to return."),
          p("<b>Logout:</b> click <b>Logout</b> in the left menu."),
          p("Existing accounts (password for all: <b>password123</b>)", H2),
          table([["Username", "Role", "Name"],
                 ["himanshu, priya, rohan, ananya, kabir, sara", "Student", "Sample students from different departments"],
                 ["dr_swami, dr_rekha", "Faculty", "Dr. Arvind Swaminathan, Dr. Rekha Nair"],
                 ["dean_acad", "Faculty (admin)", "Prof. K. V. Raman, sees the same pages as faculty"]],
                [62 * mm, 30 * mm, 78 * mm]),
          p("Refreshing the browser page (F5) logs you out. Use the menu on the left to move between pages.", NOTE)]

    # 4 Student
    s += [PageBreak(), p("4. Student pages", H1),
          p("Left menu: <b>Submit Achievement</b>, <b>My Profile</b>, <b>Opportunities</b>, <b>Notifications</b>."),
          p("4.1 Submit Achievement", H2),
          steps(["Click <b>Browse files</b> and choose your certificate (PDF, JPG or PNG, up to 10 MB). "
                 "If you have no file, skip this and type the certificate text in the box.",
                 "If the file is a photo and no text can be read, type the main lines of the certificate in the text box.",
                 "Click <b>Analyze</b>.",
                 "Check the results: <b>Extracted text</b>, <b>Predicted category</b> with confidence, and "
                 "<b>Why this category?</b> (the important words; longer bar = more important).",
                 "If a yellow <b>Duplicate warning</b> appears, this certificate (same certificate ID or very similar text) was already submitted.",
                 "In <b>Check details and submit</b>, correct any field (title, category, organization, date, position, certificate ID).",
                 "Click <b>Submit for verification</b>. Faculty are notified."]),
          p("4.2 My Profile", H2),
          p("Your automatically generated profile: name, department, number of achievements (total / verified / pending), "
            "a one-line summary, a chart of achievements by category and a table of all your achievements with "
            "their status and faculty remarks. Type your <b>skills</b> (comma separated) and click <b>Save skills</b>. "
            "Click <b>Download profile (CSV)</b> to save it."),
          p("4.3 Opportunities", H2),
          p("Hackathons, internships, research calls and scholarships ranked by <b>% match</b> with your skills and "
            "achievements. Each shows the organization, deadline, description and required skills. Click "
            "<b>Apply</b> to open the website. Add skills in My Profile to get better matches."),
          p("4.4 Notifications", H2),
          p("You are notified when faculty approve or reject your achievement, and when a duplicate is detected. "
            "New ones have a blue dot. Click <b>Mark all as read</b> to clear them.")]

    # 5 Faculty
    s += [p("5. Faculty pages", H1),
          p("Left menu: <b>Verify Achievements</b>, <b>Analytics Dashboard</b>, <b>Notifications</b>."),
          p("5.1 Verify Achievements", H2),
          steps(["The page lists all submissions waiting for verification. Click one to open it.",
                 "Look at the uploaded certificate (left) and the extracted details and AI prediction (right). "
                 "Read any duplicate warning.",
                 "Correct the <b>Category</b> if the AI was wrong and write a <b>Remark</b> (optional).",
                 "Click <b>Approve</b> or <b>Reject</b>. The student gets a notification."]),
          p("Below the list, <b>Already reviewed</b> shows every decision made so far."),
          p("5.2 Analytics Dashboard", H2),
          p("Totals (students, achievements, verified, pending), charts of achievements by category, by department "
            "and by status, the list of top students by verified achievements, and the accuracy of the ML "
            "algorithms. Click <b>Download all achievements (CSV)</b> for a report."),
          p("5.3 Notifications", H2),
          p("Faculty get a notification every time a student submits an achievement.")]

    # 6 ML
    s += [PageBreak(), p("6. How the AI / ML works", H1),
          table([["Step", "Technique", "File"],
                 ["OCR", "pypdf reads text from PDFs; Tesseract / RapidOCR read images if installed", "ai_engine/ocr_engine.py"],
                 ["Information extraction", "Regular expressions + list of known organizations (NLP rules)", "ai_engine/nlp_extractor.py"],
                 ["Classification", "TF-IDF features + Logistic Regression, 11 categories", "ai_engine/classifier.py"],
                 ["Explanation", "Word weight x TF-IDF value (SHAP for a linear model)", "ai_engine/explainer.py"],
                 ["Duplicate detection", "Same certificate ID, or cosine similarity of text >= 78% "
                  "(Sentence Transformers if installed, else TF-IDF)", "ai_engine/semantic_matcher.py"],
                 ["Recommendation", "TF-IDF + cosine similarity between student profile and opportunities", "ai_engine/recommender.py"]],
                [32 * mm, 88 * mm, 50 * mm]),
          p("Categories", H2),
          p("Hackathon, Competition, Research Publication, Patent, Certification, Internship, Project, Sports, "
            "Leadership, Extracurricular, Other."),
          p("Training and accuracy", H2),
          p("The model is trained on <b>datasets/achievements_train.csv</b> (209 labelled examples). Three "
            "algorithms are compared with 5-fold cross-validation: Logistic Regression (about 82% accuracy), Linear SVM "
            "(about 82%) and Naive Bayes (about 78%). Logistic Regression is used because it also gives a confidence "
            "score. To retrain: <font face='Courier'>py ai_engine/classifier.py</font>"),
          p("7. Other parts of the project", H1),
          table([["Part", "Details"],
                 ["Database", "SQLite file database/platform.db (users, achievements, opportunities, notifications). "
                              "Delete it to reset to the sample data."],
                 ["REST API (FastAPI)", "py -m uvicorn backend.main:app --port 8000, then open http://127.0.0.1:8000/docs"],
                 ["Tests", "py -m pytest -q"],
                 ["Folders", "frontend/ (website pages), backend/ (database, API), ai_engine/ (ML and NLP), "
                             "datasets/, models/, uploads/, tests/"]],
                [35 * mm, 135 * mm]),
          p("8. Common problems", H1),
          table([["Problem", "Solution"],
                 ["Logged out suddenly", "The page was refreshed or the server restarted. Log in again."],
                 ["localhost:8501 does not open", "The website is not running. Start it again (section 2)."],
                 ["No text read from a photo", "No OCR program installed. Type the text, or install one: py -m pip install rapidocr-onnxruntime"],
                 ["Wrong category predicted", "Choose the correct one before submitting. Faculty can also correct it."]],
                [55 * mm, 115 * mm])]

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title="Student Achievement Intelligence Platform - User Manual")
    doc.build(s, onLaterPages=footer)
    return OUT


if __name__ == "__main__":
    print("Saved:", build())
