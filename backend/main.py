"""
FastAPI REST backend.

    py -m uvicorn backend.main:app --reload --port 8000
    Swagger UI: http://127.0.0.1:8000/docs
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from backend.database import (
    init_database, get_achievements, get_achievement, add_achievement, update_achievement_status,
    get_platform_analytics, authenticate_user, get_user_by_id, get_notifications, get_opportunities,
    get_student_summary, get_leaderboard, get_verified_training_samples, STATUSES,
)
from backend.report_builder import build_student_report_pdf, build_institutional_report_pdf
from backend.schemas.models import (
    ExtractRequest, ExtractResponse, AchievementSubmitRequest, VerificationRequest, LoginRequest,
)
from ai_engine.ocr_engine import process_document
from ai_engine.nlp_extractor import extract_structured_information
from ai_engine.classifier import predict_achievement_category, get_benchmarks, benchmark_and_train_models
from ai_engine.semantic_matcher import detect_duplicates
from ai_engine.recommender import recommend_opportunities
from ai_engine.explainer import explain_prediction


@asynccontextmanager
async def lifespan(_app):
    init_database()
    yield


app = FastAPI(title="Student Achievement Intelligence API", version="2.0.0", lifespan=lifespan,
              description="Document ingestion, AI analysis, verification, recommendations, analytics and reports.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _public_user(u):
    u = dict(u)
    u.pop("password_hash", None)
    return u


def _analyze(text: str, student_id: int):
    nlp = extract_structured_information(text)
    ml = predict_achievement_category(text)
    exp = explain_prediction(text)
    dup = detect_duplicates(text, nlp["achievement_title"], get_achievements(),
                            candidate_cert_id=nlp["certificate_id"], student_id=student_id)
    return nlp, ml, exp, dup


@app.get("/")
def root():
    return {"status": "online", "service": "Student Achievement Intelligence API", "version": "2.0.0"}


@app.post("/api/v1/auth/login")
def login(payload: LoginRequest):
    u = authenticate_user(payload.username, payload.password)
    if not u:
        raise HTTPException(401, "Invalid username or password")
    return _public_user(u)


@app.get("/api/v1/users/{user_id}")
def get_user(user_id: int):
    u = get_user_by_id(user_id)
    if not u:
        raise HTTPException(404, "User not found")
    return _public_user(u)


@app.post("/api/v1/achievements/extract", response_model=ExtractResponse)
def extract_and_analyze(payload: ExtractRequest):
    nlp, ml, exp, dup = _analyze(payload.raw_text, payload.student_id)
    return {
        "student_name": nlp["student_name"], "achievement_title": nlp["achievement_title"],
        "organization": nlp["organization"], "issue_date": nlp["issue_date"], "position": nlp["position"],
        "certificate_id": nlp["certificate_id"], "predicted_category": ml["predicted_category"],
        "confidence": ml["confidence"], "confidence_percentage": ml["confidence_percentage"],
        "low_confidence": ml["low_confidence"], "duplicate_warning": dup["warning"],
        "is_duplicate": dup["is_duplicate"], "top_contributing_words": exp["top_contributions"],
    }


@app.post("/api/v1/achievements/upload")
async def upload_document(file: UploadFile = File(...), student_id: int = Form(1)):
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "File larger than 10 MB")
    doc = process_document(content, file.filename)
    if doc["needs_manual_text"]:
        return {"filename": doc["filename"], "file_path": doc["file_path"], "raw_text": doc["raw_text"],
                "needs_manual_text": True,
                "message": "No text could be read. Send the certificate text to /api/v1/achievements/extract."}
    nlp, ml, exp, dup = _analyze(doc["raw_text"], student_id)
    return {"filename": doc["filename"], "file_path": doc["file_path"], "raw_text": doc["raw_text"],
            "needs_manual_text": False, "extracted_info": nlp, "classification": ml,
            "duplicate_check": {k: v for k, v in dup.items() if k != "matched_record"}, "explainability": exp}


@app.post("/api/v1/achievements/submit")
def submit_achievement(payload: AchievementSubmitRequest):
    if not get_user_by_id(payload.student_id):
        raise HTTPException(404, "Student not found")
    return {"success": True, "achievement_id": add_achievement(payload.model_dump())}


@app.get("/api/v1/achievements")
def list_achievements(student_id: Optional[int] = Query(None), status: Optional[str] = Query(None)):
    return get_achievements(student_id=student_id, status=status)


@app.get("/api/v1/achievements/{achievement_id}")
def get_one(achievement_id: int):
    a = get_achievement(achievement_id)
    if not a:
        raise HTTPException(404, "Achievement not found")
    return a


@app.post("/api/v1/achievements/{achievement_id}/verify")
def verify_achievement(achievement_id: int, payload: VerificationRequest):
    if payload.status not in STATUSES or payload.status == "Pending":
        raise HTTPException(400, "status must be Approved, Rejected or Correction Requested")
    if not get_achievement(achievement_id):
        raise HTTPException(404, "Achievement not found")
    update_achievement_status(achievement_id, payload.status, payload.verified_by, payload.remarks or "", payload.category)
    return {"success": True, "achievement_id": achievement_id, "status": payload.status}


@app.get("/api/v1/opportunities")
def recommendations(student_id: int = 1, top_k: int = 6):
    u = get_user_by_id(student_id)
    if not u:
        raise HTTPException(404, "Student not found")
    skills = [s.strip() for s in (u.get("skills") or "").split(",") if s.strip()]
    recs = recommend_opportunities({"skills": skills, "achievements": get_achievements(student_id=student_id)},
                                   top_k=top_k, opportunities=get_opportunities())
    return recs


@app.get("/api/v1/notifications/{user_id}")
def notifications(user_id: int):
    return get_notifications(user_id)


@app.get("/api/v1/analytics")
def analytics():
    s = get_platform_analytics()
    return {k: v for k, v in s.items() if not k.startswith("df_")} | {"leaderboard": get_leaderboard().to_dict("records")}


@app.get("/api/v1/model/metrics")
def model_metrics():
    return get_benchmarks()


@app.post("/api/v1/model/retrain")
def retrain(include_verified: bool = True):
    m = benchmark_and_train_models(get_verified_training_samples() if include_verified else None)
    return {"trained_at": m["trained_at"], "total_samples": m["total_samples"], "algorithms": m["algorithms"]}


@app.get("/api/v1/reports/student/{student_id}.pdf")
def student_report(student_id: int):
    u = get_user_by_id(student_id)
    if not u:
        raise HTTPException(404, "Student not found")
    pdf = build_student_report_pdf(u, get_student_summary(student_id))
    return Response(pdf, media_type="application/pdf")


@app.get("/api/v1/reports/institution.pdf")
def institution_report():
    return Response(build_institutional_report_pdf(get_platform_analytics()), media_type="application/pdf")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
