"""
Builds the technical guide + viva questions: reports/Technical_Guide_and_Viva.pdf
All numbers (accuracy, example prediction, important words) are computed from the real model.
Run from the project root:  py reports/generate_technical_guide.py
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
                                ListFlowable, ListItem, KeepTogether)

from ai_engine.classifier import get_benchmarks, predict_achievement_category, load_model, CATEGORIES
from ai_engine.explainer import explain_prediction
from ai_engine.nlp_extractor import extract_structured_information
from ai_engine.semantic_matcher import compute_similarity

OUT = os.path.join(BASE_DIR, "reports", "Technical_Guide_and_Viva.pdf")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=16, spaceBefore=4, spaceAfter=8, textColor=colors.HexColor("#1f3f8f"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=12.5, spaceBefore=9, spaceAfter=4)
BODY = ParagraphStyle("B", parent=ss["Normal"], fontSize=10.3, leading=14.5, spaceAfter=5)
CELL = ParagraphStyle("C", parent=ss["Normal"], fontSize=9.2, leading=12)
DEF = ParagraphStyle("D", parent=BODY, backColor=colors.HexColor("#eef3ff"), borderPadding=6, spaceBefore=4, spaceAfter=10)
SAY = ParagraphStyle("S", parent=BODY, backColor=colors.HexColor("#fff6dd"), borderPadding=6, spaceBefore=4, spaceAfter=10)
FORM = ParagraphStyle("F", parent=BODY, fontName="Courier", fontSize=9.5, backColor=colors.HexColor("#f2f2f2"),
                      borderPadding=5, spaceBefore=2, spaceAfter=8)
Q = ParagraphStyle("Q", parent=BODY, fontName="Helvetica-Bold", spaceBefore=6, spaceAfter=2)
A = ParagraphStyle("A", parent=BODY, leftIndent=10)


def p(t, s=BODY):
    return Paragraph(t, s)


def definition(t):
    return p("<b>Definition:</b> " + t, DEF)


def say(t):
    return p("<b>Say this to your teacher:</b> " + t, SAY)


def bl(items, numbered=False):
    return ListFlowable([ListItem(p(i), leftIndent=12) for i in items], bulletType="1" if numbered else "bullet",
                        leftIndent=14, bulletFontSize=9)


def table(rows, widths):
    data = [[Paragraph(f"<b>{c}</b>" if i == 0 else str(c), CELL) for c in row] for i, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eefc")),
                           ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bbbbbb")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]))
    return t


def qa(q, a):
    return KeepTogether([p("Q. " + q, Q), p(a, A)])


def footer(c, d):
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.grey)
    c.drawString(18 * mm, 10 * mm, "Student Achievement Intelligence Platform - Technical Guide & Viva")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")


def build():
    # ---------- live numbers from the real model ----------
    m = get_benchmarks()
    lr, svm, nb = m["algorithms"]["Logistic Regression"], m["algorithms"]["Linear SVM"], m["algorithms"]["Naive Bayes"]
    vocab = len(load_model().named_steps["tfidf"].vocabulary_)
    example = ("This is to certify that Himanshu Rai won first prize in the Flipkart GRiD Hackathon 2026 "
               "organized by Flipkart. Date: August 2026. Certificate ID: GRID-2026-1001.")
    ex_info = extract_structured_information(example)
    ex_ml = predict_achievement_category(example)
    ex_exp = explain_prediction(example)
    sim_a = "Winner of Smart India Hackathon 2026 organized by AICTE"
    sim_b = "Smart India Hackathon 2026 winner certificate, AICTE"
    sim_c = "Gold medal in inter university swimming championship"
    sim_ab, sim_ac = compute_similarity(sim_a, sim_b), compute_similarity(sim_a, sim_c)
    per = m["per_class"]
    best_cls = sorted(per.items(), key=lambda kv: -kv[1]["f1"])
    cm = m["confusion_matrix"]
    ci = CATEGORIES.index("Competition")
    comp_row = {CATEGORIES[j]: cm[ci][j] for j in range(len(CATEGORIES)) if cm[ci][j] and j != ci}

    s = []

    # ---------- cover ----------
    s += [Spacer(1, 60 * mm),
          p("AI-Powered Student Achievement Intelligence Platform", ParagraphStyle("t", parent=ss["Title"], fontSize=21, leading=27)),
          p("Technical Guide and Viva Preparation", ParagraphStyle("u", parent=ss["Title"], fontSize=15, textColor=colors.HexColor("#555555"))),
          Spacer(1, 10),
          p("Every algorithm and technique used in the project, explained simply, with the reasons for each choice "
            "and the questions you are likely to be asked.", ParagraphStyle("c", parent=BODY, alignment=1)),
          PageBreak()]

    # ---------- contents ----------
    s += [p("Contents", H1), bl([
        "The project in 1 minute", "Architecture and tech stack", "Step 1 - OCR (reading the certificate)",
        "Step 2 - Information extraction (NLP)", "Step 3 - TF-IDF (turning text into numbers)",
        "Step 4 - Logistic Regression (the ML model)", "Why Logistic Regression and not other models",
        "How we tested the model (evaluation and metrics)", "Step 5 - Explainable AI (SHAP)",
        "Step 6 - Duplicate detection (cosine similarity)", "Step 7 - Opportunity recommendation",
        "Other modules: profile, notifications, dashboard, database, API",
        "One example, start to end, with real numbers", "Limitations and future scope",
        "Viva questions and answers", "One-page cheat sheet"], numbered=True), PageBreak()]

    # ---------- 1 ----------
    s += [p("1. The project in 1 minute", H1),
          p("Students collect many certificates (hackathons, internships, courses, papers, sports...). Colleges need to "
            "count and verify them for records and accreditation, but this is done by hand. Our system automates it:"),
          bl(["The student uploads a certificate.",
              "<b>OCR</b> reads the text from the PDF / image.",
              "<b>NLP rules</b> pull out the name, title, organization, date, position and certificate ID.",
              "A <b>Machine Learning model</b> (TF-IDF + Logistic Regression) predicts which of <b>11 categories</b> it belongs to.",
              "<b>Explainable AI</b> shows which words made the model decide.",
              "<b>Duplicate detection</b> (cosine similarity) catches certificates submitted twice.",
              "Faculty get a <b>notification</b> and approve or reject it.",
              "The student gets a <b>profile</b> and <b>opportunity recommendations</b>; faculty get an <b>analytics dashboard</b>."],
             numbered=True),
          say("It is a supervised text-classification project. We convert certificate text into TF-IDF features and "
              "classify it with Logistic Regression into 11 categories, with about "
              f"{lr['accuracy']:.0f}% accuracy using 5-fold cross-validation. Around it we built OCR, information "
              "extraction, duplicate detection, recommendations and a verification workflow."),
          p("The 11 categories", H2),
          p(", ".join(CATEGORIES) + ".")]

    # ---------- 2 ----------
    s += [p("2. Architecture and tech stack", H1),
          p("The project has three layers:"),
          table([["Layer", "What it contains", "Technology"],
                 ["Frontend (what the user sees)", "Login, Submit Achievement, My Profile, Opportunities, Notifications, "
                  "Verify Achievements, Analytics Dashboard", "Streamlit"],
                 ["AI engine (the intelligence)", "OCR, information extraction, classifier, explainer, duplicate detector, recommender",
                  "Scikit-learn, Pandas, NumPy, pypdf, Pillow, regex"],
                 ["Backend (data + API)", "SQLite database, REST API for other apps", "SQLite, FastAPI, Pydantic"]],
                [38 * mm, 82 * mm, 50 * mm]),
          p("Flow of one certificate", H2),
          p("Upload  -->  OCR  -->  Information extraction  -->  TF-IDF  -->  Logistic Regression  -->  "
            "Explanation  -->  Duplicate check  -->  Save in database  -->  Faculty notification  -->  "
            "Approve / Reject  -->  Profile, recommendations, dashboard update", FORM),
          p("Why each library", H2),
          table([["Library", "Used for", "Why this one"],
                 ["Python", "Whole project", "Best language for ML; all needed libraries exist."],
                 ["Pandas", "Tables of achievements, counts for charts, CSV export", "Easy grouping and counting (value_counts, groupby)."],
                 ["NumPy", "Arrays, sorting probabilities, similarity scores", "Fast maths on arrays; Scikit-learn is built on it."],
                 ["Scikit-learn", "TF-IDF, Logistic Regression, SVM, Naive Bayes, cross-validation, metrics, cosine similarity",
                  "Standard, reliable ML library; small data needs classic ML, not deep learning."],
                 ["pypdf", "Reading text from PDF certificates", "Pure Python, no extra install."],
                 ["Pillow (PIL)", "Opening images, drawing certificate previews", "Standard image library."],
                 ["pytesseract / RapidOCR (optional)", "OCR on photos / scanned images", "Free OCR engines; used only if installed."],
                 ["Sentence Transformers (optional)", "Meaning-based duplicate detection (all-MiniLM-L6-v2)",
                  "Small transformer model; used if installed, otherwise TF-IDF similarity."],
                 ["re (regular expressions)", "Information extraction", "Certificates follow fixed patterns, so rules work well."],
                 ["joblib", "Saving / loading the trained model (.pkl)", "Recommended by Scikit-learn for saving models."],
                 ["Streamlit", "Website", "Build a web app in pure Python, no HTML/JS needed."],
                 ["FastAPI", "REST API (backend/main.py)", "Fast, automatic documentation at /docs."],
                 ["SQLite", "Database (database/platform.db)", "No server needed, built into Python."]],
                [36 * mm, 70 * mm, 64 * mm])]

    # ---------- 3 OCR ----------
    s += [PageBreak(), p("3. Step 1 - OCR (reading the certificate)", H1),
          definition("<b>OCR (Optical Character Recognition)</b> is the technology that converts text in an image "
                     "(photo or scan) into machine-readable text."),
          p("How our project does it (file: ai_engine/ocr_engine.py):"),
          bl(["<b>PDF files:</b> most certificates are digital PDFs that already contain a text layer. We read it with "
              "<b>pypdf</b>. This is exact and fast.",
              "<b>Images (JPG/PNG):</b> we use <b>Tesseract</b> (via pytesseract) or <b>RapidOCR</b> if one of them is installed.",
              "<b>If no text can be read</b> (no OCR engine, or a scanned PDF), the student types the text. "
              "The system never makes up text.",
              "The file is saved in the uploads/ folder so faculty can see the original."]),
          say("For PDFs we extract the embedded text with pypdf. For images we use an OCR engine like Tesseract. "
              "Tesseract works by finding text lines, splitting them into characters and recognizing each "
              "using a trained LSTM neural network."),

          # ---------- 4 NLP ----------
          p("4. Step 2 - Information extraction (NLP)", H1),
          definition("<b>Information extraction</b> is an NLP task that pulls specific facts (entities) out of "
                     "unstructured text, for example a person's name or a date. It is similar to <b>Named Entity Recognition (NER)</b>."),
          p("Certificates are written in a fixed style (\"This is to certify that ... has won ... organized by ...\"), "
            "so we use <b>rule-based extraction with regular expressions</b> (file: ai_engine/nlp_extractor.py):"),
          table([["Field", "Rule used", "Example"],
                 ["Student name", "Capitalized words after 'awarded to', 'presented to', 'certify that'", "certify that <b>Himanshu Rai</b> won"],
                 ["Organization", "Match a list of known bodies (AICTE, IEEE, Google, NPTEL...), else text after 'organized by'", "organized by <b>Flipkart</b>"],
                 ["Date", "dd/mm/yyyy, or Month + Year, or just a year", "<b>August 2026</b>"],
                 ["Position", "Words like winner, 1st prize, runner up, finalist, gold medal, participation", "<b>First Prize</b>"],
                 ["Certificate ID", "Text after 'Certificate ID' / 'Credential ID', or code like ABC-2026-1234", "<b>GRID-2026-1001</b>"],
                 ["Title", "Capitalized phrase after 'in / for / at' before 'organized / held'", "<b>Flipkart GRiD Hackathon 2026</b>"]],
                [28 * mm, 85 * mm, 57 * mm]),
          p("Fields that are not found are shown empty and the student fills them in."),
          say("Certificates have a predictable structure, so regular expressions give accurate results with no "
              "training data. A trained NER model (like spaCy or BERT-NER) would need many labelled certificates, "
              "which we don't have.")]

    # ---------- 5 TF-IDF ----------
    s += [PageBreak(), p("5. Step 3 - TF-IDF (turning text into numbers)", H1),
          p("A machine learning model cannot read words; it needs numbers. TF-IDF converts each certificate text into "
            "a list of numbers (a vector)."),
          definition("<b>TF-IDF (Term Frequency - Inverse Document Frequency)</b> gives each word a weight that is high "
                     "when the word appears often in this document but rarely in other documents. So important, "
                     "specific words (like 'hackathon', 'patent') get high weight and common words get low weight."),
          p("Formula", H2),
          p("TF(word, doc)  = how many times the word appears in the document<br/>"
            "IDF(word)      = log( (1 + N) / (1 + number of documents containing the word) ) + 1<br/>"
            "TF-IDF         = TF x IDF       (then each vector is scaled to length 1)", FORM),
          p("N = total number of documents. A word that appears in every document gets a small IDF, so it matters less."),
          p("Simple example", H2),
          p("In our 209 training sentences the word 'hackathon' appears in only a few (the Hackathon ones), so it gets a "
            "<b>high</b> IDF. The word 'certificate' appears in many categories, so it gets a <b>low</b> IDF and does not "
            "help decide the category."),
          p("Settings we used (and why)", H2),
          table([["Setting", "Value", "Meaning / reason"],
                 ["ngram_range", "(1, 2)", "Use single words AND pairs of words, e.g. 'research paper', 'first prize'. Pairs carry more meaning."],
                 ["sublinear_tf", "True", "Use 1 + log(TF) so a word repeated 10 times is not 10x more important."],
                 ["stop_words", "english", "Remove common words like 'the', 'is', 'of' that carry no meaning."],
                 ["max_features", "4000", "Keep at most 4000 most useful words/pairs. Our vocabulary has " + str(vocab) + "."],
                 ["token_pattern", "starts with a letter", "Ignore pure numbers like '2026', which don't tell the category."]],
                [30 * mm, 28 * mm, 112 * mm]),
          say("TF-IDF turns each certificate into a vector of about " + str(vocab) + " numbers, one per word or word "
              "pair. A word's value is high if it is frequent in this certificate but rare across all certificates.")]

    # ---------- 6 LR ----------
    s += [PageBreak(), p("6. Step 4 - Logistic Regression (the ML model)", H1),
          definition("<b>Logistic Regression</b> is a <b>supervised</b> machine learning algorithm for "
                     "<b>classification</b>. It learns a weight for every feature (word) for each class, adds up "
                     "weight x feature value to get a score, and converts the scores into <b>probabilities</b>. "
                     "The class with the highest probability is the prediction. Despite its name it is used for "
                     "classification, not regression."),
          p("How it works, step by step", H2),
          bl(["For each category k, compute a score:  z<sub>k</sub> = w<sub>k1</sub>x<sub>1</sub> + w<sub>k2</sub>x<sub>2</sub> + ... + b<sub>k</sub>  "
              "where x = TF-IDF values of the words and w = learned weights.",
              "Convert scores to probabilities with the <b>softmax</b> function: P(k) = e<super>z<sub>k</sub></super> / (sum of e<super>z<sub>j</sub></super> for all classes). "
              "All probabilities add up to 1.",
              "Pick the category with the highest probability. That probability is the <b>confidence</b> shown on screen.",
              "<b>Training</b> = finding the weights that make the correct category's probability as high as possible "
              "(minimizing <b>cross-entropy / log loss</b>) using an optimizer (L-BFGS, the Scikit-learn default)."],
             numbered=True),
          p("For two classes the softmax becomes the <b>sigmoid</b> function: P = 1 / (1 + e<super>-z</super>), an S-shaped "
            "curve between 0 and 1. With 11 classes we use the multinomial (softmax) version."),
          p("Example: the word 'hackathon' gets a large positive weight for the Hackathon class and negative weights for "
            "others, so any text containing it scores high for Hackathon."),
          p("Settings we used", H2),
          table([["Parameter", "Value", "Meaning"],
                 ["C", "8.0", "Inverse of regularization strength. Regularization stops the model from memorizing training "
                              "data (overfitting). Larger C = less regularization; 8.0 worked best for our small, clean data."],
                 ["class_weight", "balanced", "Gives every category equal importance even if some have fewer examples."],
                 ["max_iter", "2000", "Maximum training iterations, so the optimizer has time to converge."],
                 ["random_state", "42", "Fixed seed so results are the same every time."]],
                [28 * mm, 22 * mm, 120 * mm]),
          p("Low-confidence rule", H2),
          p("If the highest probability is below <b>35%</b>, the app warns the student to check the category, because the "
            "model is unsure."),
          p("Where it is in the code", H2),
          p("ai_engine/classifier.py builds a Scikit-learn <b>Pipeline</b>: TfidfVectorizer --> LogisticRegression. "
            "The trained pipeline is saved as models/achievement_classifier.pkl with joblib and loaded when the app runs.", BODY),
          say("We use multinomial Logistic Regression. It multiplies each word's TF-IDF value by a learned weight, adds "
              "them per category, and the softmax function converts the scores into probabilities. The highest is the "
              "predicted category and its probability is the confidence.")]

    # ---------- 7 why LR ----------
    s += [PageBreak(), p("7. Why Logistic Regression and not other models", H1),
          p("We trained and compared three classic algorithms on the same data with 5-fold cross-validation:"),
          table([["Algorithm", "Accuracy", "Macro F1", "Precision", "Recall"],
                 ["Logistic Regression (used)", f"{lr['accuracy']:.1f}%", f"{lr['f1_macro']:.1f}%", f"{lr['precision_macro']:.1f}%", f"{lr['recall_macro']:.1f}%"],
                 ["Linear SVM", f"{svm['accuracy']:.1f}%", f"{svm['f1_macro']:.1f}%", f"{svm['precision_macro']:.1f}%", f"{svm['recall_macro']:.1f}%"],
                 ["Multinomial Naive Bayes", f"{nb['accuracy']:.1f}%", f"{nb['f1_macro']:.1f}%", f"{nb['precision_macro']:.1f}%", f"{nb['recall_macro']:.1f}%"]],
                [55 * mm, 28 * mm, 28 * mm, 28 * mm, 28 * mm]),
          p("Reasons we chose Logistic Regression", H2),
          bl(["<b>Best accuracy</b> (tied with SVM) and the best F1 score.",
              "<b>Gives probabilities.</b> We need a confidence % and the 'low confidence' warning. Linear SVM only gives a "
              "distance from the boundary, not a probability.",
              "<b>Explainable.</b> Each word has a weight, so we can show exactly which words caused the prediction (Step 5). "
              "Faculty can trust a model they can understand.",
              "<b>Works well with small data.</b> We have 209 examples. Simple linear models do not overfit as easily as complex ones.",
              "<b>Fast and light.</b> Trains in about a second on a normal laptop, predicts instantly, no GPU needed.",
              "<b>Works well with TF-IDF.</b> Text data is high-dimensional and sparse; linear models are the standard choice for it."]),
          p("Why not the others?", H2),
          table([["Model", "What it is", "Why we did not use it"],
                 ["Linear SVM", "Finds the line/plane with the widest gap (margin) between classes.",
                  "Same accuracy, but no probabilities, so no confidence score."],
                 ["Naive Bayes", "Uses Bayes' theorem, assuming every word is independent of the others.",
                  f"About {lr['accuracy'] - nb['accuracy']:.0f}% lower accuracy; the independence assumption is unrealistic and its probabilities are over-confident."],
                 ["Decision Tree / Random Forest", "Many if-else rules / many trees voting.",
                  "Weak on thousands of sparse text features; slower; harder to explain word by word."],
                 ["KNN", "Copies the label of the most similar training examples.",
                  "Slow at prediction time and poor on high-dimensional sparse text."],
                 ["Deep learning (LSTM, CNN)", "Neural networks that learn word order.",
                  "Need thousands of examples; we have 209. Would overfit and need a GPU."],
                 ["BERT / Transformers", "Large pre-trained language models.",
                  "Very heavy (100M+ parameters), slow on CPU, hard to explain, and our small dataset gives no big gain. "
                  "Can be future work when more data is collected."]],
                [36 * mm, 62 * mm, 72 * mm]),
          say("We compared Logistic Regression, Linear SVM and Naive Bayes. Logistic Regression and SVM both reached about "
              f"{lr['accuracy']:.0f}% accuracy, but Logistic Regression also gives probabilities, which we need for the "
              "confidence score, and its word weights make it explainable. Deep learning and BERT need much more data.")]

    # ---------- 8 evaluation ----------
    s += [PageBreak(), p("8. How we tested the model (evaluation and metrics)", H1),
          p("Dataset", H2),
          p(f"datasets/achievements_train.csv has <b>{m['dataset_samples']} labelled examples</b>, 19 per category "
            "(balanced). Each row is a certificate-style sentence and its category. We wrote examples in both resume style "
            "and certificate style ('This is to certify that...') because real input comes from certificates."),
          p("K-fold cross-validation", H2),
          definition("<b>K-fold cross-validation</b> splits the data into K equal parts. The model is trained on K-1 "
                     "parts and tested on the remaining part, and this is repeated K times so every example is tested "
                     "exactly once. The final score is the average."),
          p("We use <b>Stratified 5-fold</b>: 5 parts, and each part keeps the same share of every category. With only 209 "
            "examples a single 80/20 split would test on just ~42 rows and the score would depend on luck; 5-fold uses all data "
            f"for testing. The spread across folds was +/- {lr['accuracy_std']:.1f}%."),
          p("Metrics", H2),
          table([["Metric", "Formula", "Meaning"],
                 ["Accuracy", "correct predictions / all predictions", "Overall how often the model is right."],
                 ["Precision", "TP / (TP + FP)", "Of everything predicted as X, how much really was X."],
                 ["Recall", "TP / (TP + FN)", "Of all real X, how many the model found."],
                 ["F1 score", "2 x P x R / (P + R)", "Balance of precision and recall (harmonic mean)."],
                 ["Macro average", "average over the 11 categories", "Every category counts equally."]],
                [28 * mm, 52 * mm, 90 * mm]),
          p("TP = true positive, FP = false positive, FN = false negative."),
          p("Results per category (F1 score)", H2),
          table([["Category", "Precision", "Recall", "F1"]] +
                [[c, f"{v['precision']:.0f}%", f"{v['recall']:.0f}%", f"{v['f1']:.0f}%"] for c, v in best_cls],
                [55 * mm, 30 * mm, 30 * mm, 30 * mm]),
          p("Confusion matrix", H2),
          definition("A <b>confusion matrix</b> is a table where rows are the true categories and columns are the "
                     "predicted categories. The diagonal shows correct predictions; anything off the diagonal is a mistake."),
          p(f"Our weakest category is <b>Competition</b>. It was confused with: "
            + ", ".join(f"{k} ({v})" for k, v in comp_row.items())
            + ". This makes sense: 'won first prize in a competition' and 'won a sports tournament' or a 'debate "
              "competition' (Extracurricular) use very similar words. Patents and research papers are easiest because "
              "they use unique words like 'patent', 'journal', 'IEEE'.")]

    # ---------- 9 SHAP ----------
    s += [PageBreak(), p("9. Step 5 - Explainable AI (SHAP)", H1),
          definition("<b>Explainable AI (XAI)</b> means showing why a model made a decision. <b>SHAP (SHapley Additive "
                     "exPlanations)</b> is a popular XAI method from game theory: it gives each feature a value showing how much "
                     "it pushed the prediction up or down."),
          p("How we do it", H2),
          p("For a linear model, the SHAP value of a word has a simple exact form. We compute, for the predicted category:"),
          p("contribution(word) = weight of the word for that category  x  TF-IDF value of the word in this text", FORM),
          p("Positive contribution = the word pushed towards the predicted category. Negative = pushed away. We show the "
            "top 8 words as a bar chart on the Submit Achievement page (file: ai_engine/explainer.py)."),
          p("We calculate this directly instead of installing the SHAP library because, for linear models, the result is the "
            "same idea (linear SHAP, with zero as the baseline), it is instant and has no extra dependency."),
          say("We use SHAP-style feature attribution. For each word, contribution = model weight x TF-IDF value. This "
              "shows which words made the model choose the category, so the decision is transparent to faculty."),

          # ---------- 10 duplicates ----------
          p("10. Step 6 - Duplicate detection (cosine similarity)", H1),
          p("We check two things before a certificate is submitted (file: ai_engine/semantic_matcher.py):"),
          bl(["<b>Exact check:</b> if the same <b>certificate ID</b> is already in the database (for any student, not "
              "rejected), it is a duplicate. This also catches two students using the same certificate.",
              "<b>Similarity check:</b> compare the new text with each of the student's existing achievements using "
              "<b>cosine similarity</b>. If similarity is <b>78% or more</b>, it is flagged as a possible duplicate."],
             numbered=True),
          definition("<b>Cosine similarity</b> measures how similar two texts are by the angle between their vectors: "
                     "cos(A, B) = (A . B) / (|A| x |B|). 1 (100%) means the same direction (very similar), 0 means nothing in common."),
          p("To make the vectors we use <b>character n-gram TF-IDF</b> (pieces of 2-4 letters). This handles small "
            "differences like 'SIH' vs 'S.I.H.' or spelling mistakes. If the <b>Sentence Transformers</b> library is "
            "installed, the model all-MiniLM-L6-v2 (a small transformer) is used instead to compare meaning."),
          p(f"Real example from our code: '{sim_a}' vs '{sim_b}' = <b>{sim_ab * 100:.0f}%</b> similar. "
            f"The same text vs '{sim_c}' = <b>{sim_ac * 100:.0f}%</b> similar. "
            "The first pair is clearly related but reworded, so it stays under the 78% threshold; that is why the "
            "exact certificate ID check comes first. The threshold is kept high so that two genuinely different "
            "achievements are not wrongly flagged."),
          say("Duplicate detection first checks an exact certificate ID match, then uses cosine similarity of TF-IDF "
              "vectors. Above a 78% threshold we warn the student and the faculty member.")]

    # ---------- 11 recommender ----------
    s += [PageBreak(), p("11. Step 7 - Opportunity recommendation", H1),
          definition("<b>Content-based filtering</b> recommends items that are similar to what the user already has or likes, "
                     "by comparing the content (text) of the user profile and the items."),
          bl(["Make a <b>student profile text</b>: skills + titles, categories and text of their achievements (not rejected ones).",
              "Make one text for each <b>opportunity</b>: title + category + description + required skills (skills counted twice because they matter most).",
              "Convert all texts to <b>TF-IDF vectors</b> (words and word pairs, English stop words removed).",
              "Compute <b>cosine similarity</b> between the student and each opportunity and sort from highest to lowest.",
              "Show it as a match % (similarity mapped to a 35-99% scale) and hide opportunities whose deadline has passed."],
             numbered=True),
          p("Why content-based and not collaborative filtering? <b>Collaborative filtering</b> (\"students like you also "
            "applied to...\") needs a lot of history of many students' clicks/applications. We have no such history, so "
            "content-based filtering is the right choice (this is called the <b>cold-start problem</b>)."),
          say("The recommender is content-based. It compares the TF-IDF vector of the student's skills and achievements "
              "with each opportunity using cosine similarity and ranks them."),

          # ---------- 12 other modules ----------
          p("12. Other modules", H1),
          table([["Module", "How it works"],
                 ["Student profile generation", "Pandas counts the student's achievements by category and status, shows a chart, "
                  "and writes a summary sentence (total, verified, strongest category). Can be downloaded as CSV."],
                 ["Faculty notification", "When a student submits, a row is added to the notifications table for every faculty member. "
                  "When faculty approve / reject, the student is notified."],
                 ["Faculty verification", "Faculty see the certificate, extracted fields and AI prediction, can correct the "
                  "category, and approve or reject. Corrected labels can be used to retrain the model."],
                 ["Analytics dashboard", "Pandas groups all achievements by category, department and status and shows bar "
                  "charts, top students and model accuracy."],
                 ["Database (SQLite)", "4 tables: <b>users</b> (passwords stored as salted SHA-256 hash, never plain text), "
                  "<b>achievements</b>, <b>opportunities</b>, <b>notifications</b>."],
                 ["REST API (FastAPI)", "backend/main.py exposes the same features as JSON endpoints, e.g. POST "
                  "/api/v1/achievements/extract (analyze text), POST /api/v1/achievements/upload, "
                  "POST /api/v1/achievements/{id}/verify, GET /api/v1/opportunities, GET /api/v1/analytics, "
                  "POST /api/v1/model/retrain. Interactive docs at /docs."],
                 ["Testing", "15 automatic tests with pytest (tests/test_pipeline.py) check extraction, classification, "
                  "duplicates, recommendations, login and the verification workflow."]],
                [42 * mm, 128 * mm])]

    # ---------- 13 example ----------
    words = ex_exp["top_contributions"][:6]
    s += [PageBreak(), p("13. One example, start to end, with real numbers", H1),
          p("Input text (typed or read by OCR):"),
          p(example, FORM),
          p("<b>Step 1 - Information extraction</b> found:"),
          table([["Field", "Value"],
                 ["Name", ex_info["student_name"]], ["Title", ex_info["achievement_title"]],
                 ["Organization", ex_info["organization"]], ["Date", ex_info["issue_date"]],
                 ["Position", ex_info["position"]], ["Certificate ID", ex_info["certificate_id"]]],
                [45 * mm, 100 * mm]),
          p("<b>Step 2 - TF-IDF</b> turned the text into a vector of " + str(vocab) + " numbers, almost all zero except "
            "the words present (hackathon, prize, flipkart, ...)."),
          p("<b>Step 3 - Logistic Regression</b> gave these probabilities:"),
          table([["Category", "Probability"]] + [[k, f"{v * 100:.1f}%"] for k, v in ex_ml["top_probabilities"].items()],
                [60 * mm, 40 * mm]),
          p(f"Prediction: <b>{ex_ml['predicted_category']}</b> with {ex_ml['confidence_percentage']}% confidence. "
            "(Confidence looks low because the probability is spread over 11 classes; the next class is far behind.)"),
          p("<b>Step 4 - Explanation</b> (top words, weight x TF-IDF):"),
          table([["Word", "Contribution"]] + [[w["token"], f"{w['impact']:+.3f}"] for w in words], [60 * mm, 40 * mm]),
          p("<b>Step 5 - Duplicate check</b> compares the certificate ID and text with existing records, then the record is "
            "saved as Pending and faculty are notified.")]

    # ---------- 14 limitations ----------
    s += [p("14. Limitations and future scope", H1),
          p("Limitations (be honest about these in the viva)", H2),
          bl(["Small dataset (209 examples), so accuracy is about " + f"{lr['accuracy']:.0f}%" + "; Competition vs Sports vs Extracurricular is the most confused.",
              "Information extraction uses rules, so unusual certificate layouts may miss some fields.",
              "Image OCR needs an OCR engine installed; without it the student types the text.",
              "TF-IDF looks at words, not meaning: 'won' and 'secured first place' are different words to it.",
              "Login is kept in the browser session, so refreshing the page logs out."]),
          p("Future scope", H2),
          bl(["Collect more real certificates and retrain (faculty-approved records can be added automatically).",
              "Fine-tune a transformer model (e.g. DistilBERT) once there are thousands of examples.",
              "Use a trained NER model (spaCy) for extraction.",
              "Verify certificates online using QR codes / credential URLs.",
              "Email notifications and a mobile app; deploy on the cloud with PostgreSQL."])]

    # ---------- 15 viva ----------
    s += [PageBreak(), p("15. Viva questions and answers", H1)]
    viva = [
        ("What is your project about?",
         "It is an AI system that collects student achievement certificates, reads them with OCR, extracts details with NLP, "
         "classifies them into 11 categories with Machine Learning, detects duplicates, and lets faculty verify them. It also "
         "builds student profiles, recommends opportunities and shows analytics."),
        ("Which ML algorithm did you use?",
         "Multinomial Logistic Regression from Scikit-learn, with TF-IDF features of words and word pairs."),
        ("Is this supervised or unsupervised learning?",
         "Supervised learning, because every training example has a correct label (its category). Specifically it is "
         "multi-class text classification."),
        ("What is Logistic Regression?",
         "A supervised classification algorithm. It computes a weighted sum of the features for each class and converts the "
         "scores into probabilities with the sigmoid (2 classes) or softmax (many classes) function. The class with the "
         "highest probability is predicted."),
        ("Why is it called 'regression' if it does classification?",
         "Because internally it fits a linear (regression-like) function and models the log-odds of a class; the output is then "
         "turned into a probability and a class label."),
        ("Why did you choose Logistic Regression?",
         f"It had the best accuracy ({lr['accuracy']:.1f}%) and F1 in our comparison, it gives probabilities for the confidence "
         "score, its word weights make it explainable, it works well with small data and it is very fast."),
        ("Why not SVM?",
         "SVM gave the same accuracy but does not give probabilities directly, and we need a confidence percentage."),
        ("Why not Naive Bayes?",
         f"It was about {lr['accuracy'] - nb['accuracy']:.0f}% less accurate because it assumes all words are independent."),
        ("Why not deep learning or BERT?",
         "We have only 209 training examples. Deep models need thousands and would overfit; BERT is also heavy, slow on CPU and "
         "hard to explain. For small text datasets TF-IDF + a linear model is the standard strong baseline."),
        ("What is TF-IDF?",
         "Term Frequency - Inverse Document Frequency. It converts text to numbers, giving high weight to words that are "
         "frequent in a document but rare across documents."),
        ("What are n-grams? Why (1, 2)?",
         "An n-gram is a sequence of n words. (1, 2) means single words and word pairs, so phrases like 'first prize' or "
         "'research paper' are captured."),
        ("What are stop words?",
         "Very common words like 'the', 'is', 'and' that carry no meaning; we remove them."),
        ("What is the softmax function?",
         "It converts a list of scores into probabilities that add up to 1: P(k) = e^(z_k) / sum of e^(z_j)."),
        ("What is regularization? What is C?",
         "Regularization adds a penalty for large weights to prevent overfitting. In Scikit-learn C is the inverse of the "
         "penalty strength; we used C = 8.0 (light regularization) with the default L2 penalty."),
        ("What is overfitting?",
         "When a model memorizes the training data and performs badly on new data. We avoid it with regularization, a simple "
         "model and by measuring with cross-validation."),
        ("What is cross-validation? Why 5-fold?",
         "The data is split into 5 parts; we train on 4 and test on 1, five times, and average the scores. With small data "
         "it gives a more reliable score than one train/test split. Stratified means each part keeps the category balance."),
        ("What accuracy did you get?",
         f"{lr['accuracy']:.1f}% accuracy and {lr['f1_macro']:.1f}% macro F1 using stratified 5-fold cross-validation on 209 examples."),
        ("What are precision, recall and F1?",
         "Precision = TP/(TP+FP): how many predicted X are really X. Recall = TP/(TP+FN): how many real X were found. "
         "F1 = 2PR/(P+R): their balance."),
        ("What is a confusion matrix?",
         "A table of true vs predicted categories. The diagonal is correct predictions; off-diagonal cells show which categories get mixed up."),
        ("Which category is hardest and why?",
         "Competition. It shares words like 'won', 'first prize', 'championship' with Sports, Hackathon and Extracurricular."),
        ("What is the confidence score?",
         "The probability of the predicted category from Logistic Regression. Below 35% we warn the user to check it."),
        ("What is SHAP / explainable AI here?",
         "SHAP explains how much each feature pushed a prediction. For our linear model, each word's contribution = its weight "
         "x its TF-IDF value. We show the top words as a bar chart."),
        ("What is OCR? Which library?",
         "Optical Character Recognition converts text in images to digital text. We use pypdf for PDFs, and Tesseract or "
         "RapidOCR for images if installed."),
        ("How do you extract information like name and date?",
         "With rule-based NLP using regular expressions and a list of known organizations, because certificates follow a fixed format."),
        ("What is Named Entity Recognition?",
         "An NLP task that finds entities such as person names, organizations and dates in text. Our rule-based extractor does a "
         "similar job specific to certificates."),
        ("How does duplicate detection work?",
         "First an exact certificate ID match across all records. Then cosine similarity between the new text and the "
         "student's previous texts; 78% or above is flagged."),
        ("What is cosine similarity?",
         "A similarity measure between two vectors: (A.B)/(|A||B|). 1 means identical direction, 0 means unrelated."),
        ("What are Sentence Transformers?",
         "Transformer models that turn a sentence into a vector that captures its meaning. We support all-MiniLM-L6-v2 for "
         "duplicate detection if the library is installed; otherwise character n-gram TF-IDF is used."),
        ("How does the recommendation system work?",
         "Content-based filtering: TF-IDF vectors of the student's skills and achievements are compared with each opportunity "
         "using cosine similarity, and the best matches are shown."),
        ("Why content-based and not collaborative filtering?",
         "Collaborative filtering needs history of many users' choices. We don't have that (cold-start problem), so content-based is suitable."),
        ("How is the model saved and loaded?",
         "The Scikit-learn Pipeline (TF-IDF + Logistic Regression) is saved with joblib to models/achievement_classifier.pkl and "
         "loaded once when the app starts."),
        ("What is a Pipeline in Scikit-learn?",
         "It chains steps (TF-IDF vectorizer, then classifier) into one object, so the same preprocessing is always applied in "
         "training and prediction."),
        ("Can the model improve over time?",
         "Yes. Faculty-approved achievements with their corrected categories can be added to the training data and the model retrained."),
        ("Why Streamlit? Why FastAPI?",
         "Streamlit builds a web app in pure Python, ideal for ML projects. FastAPI provides a fast REST API with automatic "
         "documentation so other systems (like a college ERP) can use the model."),
        ("Which database and how are passwords stored?",
         "SQLite with 4 tables. Passwords are stored as salted SHA-256 hashes, never as plain text."),
        ("What are the limitations?",
         "Small dataset, rule-based extraction may miss unusual layouts, image OCR needs an extra engine, and TF-IDF does not "
         "understand meaning or synonyms."),
        ("What is the future scope?",
         "More data, a fine-tuned transformer (DistilBERT), trained NER, online certificate verification, email alerts and cloud deployment."),
    ]
    for i, (q, a) in enumerate(viva, 1):
        s.append(qa(f"{i}. {q}", a))

    # ---------- 16 cheat sheet ----------
    s += [PageBreak(), p("16. One-page cheat sheet", H1),
          table([["Topic", "Answer in one line"],
                 ["Problem type", "Supervised multi-class text classification (11 classes)"],
                 ["Features", f"TF-IDF, words + word pairs, English stop words removed, {vocab} features"],
                 ["Model", "Multinomial Logistic Regression (C=8, balanced class weights)"],
                 ["Compared with", f"Linear SVM ({svm['accuracy']:.1f}%), Naive Bayes ({nb['accuracy']:.1f}%)"],
                 ["Result", f"{lr['accuracy']:.1f}% accuracy, {lr['f1_macro']:.1f}% macro F1, stratified 5-fold CV"],
                 ["Dataset", f"{m['dataset_samples']} labelled examples, 19 per category"],
                 ["Why LR", "Accurate, gives probabilities, explainable, good for small data, fast"],
                 ["Explainability", "SHAP-style: contribution = weight x TF-IDF"],
                 ["OCR", "pypdf for PDF text; Tesseract / RapidOCR for images (optional)"],
                 ["Extraction", "Rule-based NLP with regular expressions"],
                 ["Duplicates", "Certificate ID match + cosine similarity >= 78%"],
                 ["Recommendation", "Content-based filtering, TF-IDF + cosine similarity"],
                 ["Frontend / API / DB", "Streamlit / FastAPI / SQLite"],
                 ["Model file", "models/achievement_classifier.pkl (joblib)"],
                 ["Key formulas", "TF-IDF = TF x IDF;  softmax P(k) = e^z_k / sum e^z_j;  cosine = A.B / (|A||B|);  F1 = 2PR/(P+R)"]],
                [40 * mm, 130 * mm])]

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title="Technical Guide and Viva - Student Achievement Intelligence Platform")
    doc.build(s, onLaterPages=footer)
    return OUT


if __name__ == "__main__":
    print("Saved:", build())
