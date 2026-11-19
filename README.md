# AI-Powered Student Achievement Intelligence Platform

A system that captures, organizes and analyzes student achievements (hackathons, competitions, papers,
patents, certifications, internships, projects...). It uses OCR, NLP and Machine Learning to read
certificates, extract information, classify them, detect duplicates and give insights to students and faculty.

Full guide: `reports/User_Manual.pdf`

## Run

```bash
py -m pip install -r requirements.txt
py -m streamlit run frontend/app.py
```

Open http://localhost:8501. Sample accounts (password `password123`): students `himanshu`, `priya`, `rohan`;
faculty `dr_swami`, `dr_rekha`. You can also sign up.

Optional REST API: `py -m uvicorn backend.main:app --port 8000` → http://127.0.0.1:8000/docs
Tests: `py -m pytest -q`

## Modules

| Module | Page / file |
|---|---|
| Achievement Submission | Submit Achievement (`frontend/views/submit_view.py`) |
| Document / Image Processing, OCR | `ai_engine/ocr_engine.py` |
| Information Extraction (NLP) | `ai_engine/nlp_extractor.py` |
| Classification / Categorization (TF-IDF + Logistic Regression, SHAP-style explanation) | `ai_engine/classifier.py`, `ai_engine/explainer.py` |
| Duplicate Detection (certificate ID + cosine similarity) | `ai_engine/semantic_matcher.py` |
| Student Profile Generation | My Profile (`profile_view.py`) |
| Opportunity Recommendation | Opportunities (`opportunities_view.py`, `ai_engine/recommender.py`) |
| Faculty Notification | Notifications (`notifications_view.py`) |
| Faculty Verification | Verify Achievements (`faculty_view.py`) |
| Analytics Dashboard | Analytics Dashboard (`dashboard_view.py`) |

## Tech stack

Python, Pandas, NumPy, Scikit-learn, NLP (regex extraction, TF-IDF), OCR (pypdf, optional Tesseract / RapidOCR),
Sentence Transformers (optional, for duplicate detection), SHAP-style linear explanations, FastAPI, Streamlit, SQLite.

## Model

209 labelled examples, 11 categories. 5-fold cross-validation: Logistic Regression ~82% accuracy,
Linear SVM ~82%, Naive Bayes ~78%. Retrain with `py ai_engine/classifier.py`.

## Folders

```
frontend/   app.py + views/ (one file per page)
backend/    database.py (SQLite), main.py (FastAPI)
ai_engine/  OCR, NLP extraction, classifier, explainer, duplicate detection, recommender
datasets/   training data, opportunities
models/     trained model + metrics
database/   platform.db
uploads/    uploaded certificates
tests/      pytest tests
```
