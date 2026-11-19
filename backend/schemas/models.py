"""Pydantic schemas for FastAPI request / response validation."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class ExtractRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, description="Certificate text for NLP and ML analysis")
    student_id: int = 1


class ExtractResponse(BaseModel):
    student_name: str
    achievement_title: str
    organization: str
    issue_date: str
    position: str
    certificate_id: str
    predicted_category: str
    confidence: float
    confidence_percentage: float
    low_confidence: bool
    duplicate_warning: Optional[str] = None
    is_duplicate: bool = False
    top_contributing_words: List[Dict[str, Any]] = []


class AchievementSubmitRequest(BaseModel):
    student_id: int
    student_name: str
    title: str
    category: str
    predicted_category: str
    confidence: float
    event_name: Optional[str] = ""
    organization: Optional[str] = ""
    issue_date: Optional[str] = ""
    position: Optional[str] = "Participant"
    certificate_id: Optional[str] = "N/A"
    file_path: Optional[str] = ""
    extracted_text: Optional[str] = ""
    duplicate_warning: Optional[str] = None


class VerificationRequest(BaseModel):
    status: str = Field(..., description="'Approved', 'Rejected' or 'Correction Requested'")
    verified_by: str
    remarks: Optional[str] = ""
    category: Optional[str] = Field(None, description="Optional corrected category")
