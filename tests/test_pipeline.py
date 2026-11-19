"""
Tests for the AI pipeline, database workflow and reports.
Run from the project root:  py -m pytest -q
Uses a temporary database, so the real database/platform.db is never touched.
"""

import os
import sys
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
os.environ["ACHIEVEMENT_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest

from backend import database as db
from backend.scoring import achievement_points, portfolio_score
from backend.report_builder import build_student_report_pdf, build_institutional_report_pdf
from ai_engine.nlp_extractor import extract_structured_information
from ai_engine.classifier import predict_achievement_category, get_benchmarks, CATEGORIES
from ai_engine.explainer import explain_prediction
from ai_engine.semantic_matcher import detect_duplicates
from ai_engine.recommender import recommend_opportunities

SAMPLE = ("Certificate of Achievement awarded to Himanshu Rai for winning 1st Prize in Smart India Hackathon 2026 "
          "organized by Ministry of Education & AICTE. Date: March 2026. Credential ID: SIH-2026-98124.")


@pytest.fixture(scope="module", autouse=True)
def seeded_db():
    db.init_database()
    yield


def test_nlp_extracts_fields():
    nlp = extract_structured_information(SAMPLE)
    assert nlp["student_name"] == "Himanshu Rai"
    assert nlp["issue_date"] == "March 2026"
    assert nlp["certificate_id"] == "SIH-2026-98124"
    assert "Prize" in nlp["position"]


@pytest.mark.parametrize("text,expected", [
    (SAMPLE, "Hackathon"),
    ("Published research paper on graph neural networks in IEEE Access journal", "Research Publication"),
    ("Completed 8 week summer internship at Infosys as a software developer intern", "Internship"),
    ("Earned AWS Certified Cloud Practitioner certification credential", "Certification"),
    ("Gold medal in inter university athletics 200m sprint", "Sports"),
])
def test_classifier_predicts_obvious_cases(text, expected):
    ml = predict_achievement_category(text)
    assert ml["predicted_category"] == expected
    assert 0 < ml["confidence"] <= 1


def test_classifier_metrics_are_reasonable():
    m = get_benchmarks()
    assert m["algorithms"]["Logistic Regression"]["accuracy"] > 70
    assert len(m["confusion_matrix"]) == len(CATEGORIES)


def test_explainer_returns_keywords():
    exp = explain_prediction(SAMPLE)
    assert exp["predicted_category"] == "Hackathon"
    assert any("hackathon" in c["token"] for c in exp["top_contributions"])


def test_duplicate_by_certificate_id_across_students():
    dup = detect_duplicates("anything", "Some title", db.get_achievements(), candidate_cert_id="sih-2026-98124", student_id=999)
    assert dup["is_duplicate"] and dup["match_type"] == "certificate_id"


def test_semantic_duplicate_and_non_duplicate():
    himanshu = db.get_user_by_username("himanshu")
    records = db.get_achievements()
    same = detect_duplicates("Smart India Hackathon 2026 Winner", "Smart India Hackathon 2026 Winner", records,
                             student_id=himanshu["id"])
    assert same["is_duplicate"]
    other = detect_duplicates("Gold medal in swimming", "Swimming gold", records, student_id=himanshu["id"])
    assert not other["is_duplicate"]


def test_recommender_ranks_relevant_first():
    opps = db.get_opportunities()
    recs = recommend_opportunities({"skills": ["Solidity", "Web3", "Smart Contracts"], "achievements": []},
                                   top_k=3, opportunities=opps, include_expired=True)
    assert "Web3" in recs[0]["title"] or "ETH" in recs[0]["title"]
    assert recs[0]["match_score"] >= recs[-1]["match_score"]


def test_auth_and_registration():
    assert db.authenticate_user("himanshu", db.DEMO_PASSWORD)
    assert db.authenticate_user("himanshu", "wrong") is None
    uid = db.register_user("newstudent", "secret1", "New Student", "new@u.edu", "student", "Biotechnology")
    assert uid and db.register_user("newstudent", "x", "Dup", "dup@u.edu", "student", "Biotechnology") is None


def test_submit_review_workflow_and_notifications():
    s = db.get_user_by_username("rohan")
    faculty = db.list_users("faculty")
    before = db.get_unread_notification_count(faculty[0]["id"])
    aid = db.add_achievement({"student_id": s["id"], "student_name": s["full_name"], "title": "Test Award",
                              "category": "Other", "position": "Winner"})
    assert db.get_unread_notification_count(faculty[0]["id"]) == before + 1

    db.update_achievement_status(aid, "Correction Requested", "Dr. Test", "Add link")
    db.update_achievement(aid, {"title": "Test Award (fixed)"}, resubmit=True)
    assert db.get_achievement(aid)["status"] == "Pending"

    db.update_achievement_status(aid, "Approved", "Dr. Test", "ok", category="Competition")
    a = db.get_achievement(aid)
    assert a["status"] == "Approved" and a["category"] == "Competition" and a["reviewed_at"]
    assert any(n["title"] == "Achievement approved" for n in db.get_notifications(s["id"]))
    assert any(x["category"] == "Competition" for x in db.get_verified_training_samples())


def test_scoring():
    assert achievement_points("Hackathon", "1st Prize Winner") == 30
    assert achievement_points("Hackathon", "Participant") == 20
    assert portfolio_score([{"category": "Patent", "position": "Inventor", "status": "Approved"}] * 5) == 100
    assert portfolio_score([{"category": "Patent", "position": "", "status": "Pending"}]) == 0


def test_analytics_and_pdf_reports():
    a = db.get_platform_analytics()
    assert a["total_achievements"] > 0 and a["verified_count"] > 0
    assert not db.get_leaderboard().empty
    s = db.get_user_by_username("himanshu")
    assert build_student_report_pdf(s, db.get_student_summary(s["id"])).startswith(b"%PDF")
    assert build_institutional_report_pdf(a).startswith(b"%PDF")
