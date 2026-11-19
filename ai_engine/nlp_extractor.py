"""
Natural Language Processing (NLP) Information Extraction Module.
Converts unstructured certificate OCR text into structured fields:
- Student Name
- Achievement / Event Title
- Category / Type
- Issuing Organization
- Issue Date / Year
- Position / Rank
- Certificate / Credential ID
"""

import re
from typing import Dict, Any, Optional

# Known institutional organizations and bodies for entity matching
KNOWN_ORGS = [
    "Ministry of Education", "AICTE", "IEEE", "ACM", "Amazon Web Services", "AWS",
    "Google", "Microsoft", "IBM", "Coursera", "NPTEL", "IIT Bombay", "IIT Delhi",
    "IIT Madras", "IIT Kharagpur", "IISc Bangalore", "Devfolio", "Major League Hacking",
    "MLH", "Kaggle", "CodeChef", "HackerRank", "Deloitte", "Tata Consultancy Services",
    "Red Cross", "Computer Society of India", "CSI", "Linux Foundation", "Meta",
    "Cisco", "Oracle", "Infosys", "Wipro", "Accenture", "ISRO", "DRDO", "Texas Instruments",
    "Samsung", "Udemy", "edX", "Springer", "Elsevier", "Indian Patent Office", "SAE India",
    "National Service Scheme", "NSS", "NCC", "Unstop", "Flipkart"
]

# Common position / award phrases
POSITION_PATTERNS = [
    r"\b(1st\s+Prize|First\s+Prize|Winner|Champion|Gold\s+Medal)\b",
    r"\b(2nd\s+Prize|Second\s+Prize|1st\s+Runner\s*Up|First\s+Runner\s*Up|Silver\s+Medal)\b",
    r"\b(3rd\s+Prize|Third\s+Prize|2nd\s+Runner\s*Up|Second\s+Runner\s*Up|Bronze\s+Medal)\b",
    r"\b(Finalist|Grand\s+Finalist|Special\s+Mention|Honorable\s+Mention)\b",
    r"\b(Participation|Successfully\s+Completed|Completed\s+with\s+Distinction|Certified)\b"
]

def clean_text(text: str) -> str:
    """Cleans and normalizes OCR extracted text."""
    if not text:
        return ""
    # Remove excessive blank lines and non-printable noise
    text = re.sub(r"[\r\t]", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()

def extract_student_name(text: str) -> Optional[str]:
    """Extracts student name using syntactic certificate cues and NER heuristics."""
    # Note: Do not use re.IGNORECASE for the name tokens so lowercase prepositions like 'for', 'in' are not consumed as name parts
    patterns = [
        r"(?i:awarded\s+to|presented\s+to|certifies\s+that|this\s+is\s+to\s+certify\s+that|conferred\s+upon)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})",
        r"(?i:name\s*:\s*)([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})",
        r"(?i:Mr\.|Ms\.|Mrs\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})"
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            candidate = match.group(1).strip()
            # Exclude known false positives
            if candidate.lower() not in ["the", "a", "his", "her", "their", "successful"]:
                return candidate
    return None

def extract_organization(text: str) -> Optional[str]:
    """Extracts issuing body or organization."""
    for org in KNOWN_ORGS:
        if re.search(rf"\b{re.escape(org)}\b", text, re.IGNORECASE):
            return org
            
    # Pattern fallback: 'organized by ...' or 'issued by ...'
    match = re.search(r"(?:organized\s+by|issued\s+by|conducted\s+by|authorized\s+by)\s+([A-Za-z0-9\s,&]{3,40}?)(?:\.|\n|for|in|on|\bdate\b)", text, re.IGNORECASE)
    if match:
        return match.group(1).strip()
        
    return None

def extract_date_or_year(text: str) -> Optional[str]:
    """Extracts date in DD/MM/YYYY or Month YYYY or YYYY format."""
    # Specific date format e.g., 14/03/2026 or 14-03-2026
    d_match = re.search(r"\b(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b", text)
    if d_match:
        return d_match.group(1)
        
    # Month + Year format e.g. March 2026 or Mar 2026
    m_match = re.search(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(202\d|201\d)\b", text, re.IGNORECASE)
    if m_match:
        return f"{m_match.group(1).capitalize()} {m_match.group(2)}"
        
    # 4-digit year fallback e.g. 2024, 2025, 2026
    y_match = re.search(r"\b(202\d|201\d)\b", text)
    if y_match:
        return y_match.group(1)
        
    return None

def extract_position(text: str) -> Optional[str]:
    """Extracts standing, award position, or participation type."""
    for pattern in POSITION_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            words = re.sub(r"\s+", " ", match.group(1)).split(" ")
            return " ".join(w if w[0].isdigit() else w.capitalize() for w in words)
    return "Participant"

def extract_certificate_id(text: str) -> Optional[str]:
    """Extracts certificate ID or credential verification code."""
    patterns = [
        r"(?:Certificate\s*(?:ID|No|Number)|Credential\s*ID|Verification\s*Code)\s*[:#-]?\s*([A-Za-z0-9\-_]{6,25})",
        r"\b(ID\s*:\s*[A-Za-z0-9\-]{6,20})\b",
        r"\b([A-Z]{3,4}-\d{4}-[A-Z0-9]{4,8})\b"
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None

def extract_achievement_title(text: str) -> Optional[str]:
    """Infers the event or achievement title from prominent phrases."""
    patterns = [
        r"(?:in|for|at)\s+(?:the\s+)?([A-Z][A-Za-z0-9\s\-_]{3,45}?)(?:\s+organized|\s+held|\s+conducted|\s+on|\s+dated|\.|\n)",
        r"(?:participating\s+in|participation\s+in)\s+([A-Za-z0-9\s\-_]{4,40}?)(?:\.|\n|during|held|organized)",
        r"(?:certified\s+as\s+a\s+|credential\s+of\s+)([A-Za-z0-9\s\-_]{4,40}?)(?:\.|\n|issued)"
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            cand = match.group(1).strip()
            # Clean up leading noise
            cand = re.sub(r"^(?:participating in|participation in|the)\s+", "", cand, flags=re.IGNORECASE)
            if len(cand) > 3:
                return cand
    return None

def extract_structured_information(raw_text: str) -> Dict[str, Any]:
    """
    Main extraction pipeline.
    Passes raw OCR text through cleaning and entity extractors.
    """
    cleaned = clean_text(raw_text)
    
    name = extract_student_name(cleaned)
    title = extract_achievement_title(cleaned)
    org = extract_organization(cleaned)
    date_val = extract_date_or_year(cleaned)
    position = extract_position(cleaned)
    cert_id = extract_certificate_id(cleaned)
    
    return {
        "raw_text": cleaned,
        "student_name": name or "Not Detected (Please Verify)",
        "achievement_title": title or "Not Detected (Please Verify)",
        "organization": org or "Not Detected (Please Verify)",
        "issue_date": date_val or "Not Detected (Please Verify)",
        "position": position or "Participant",
        "certificate_id": cert_id or "N/A"
    }

if __name__ == "__main__":
    sample = (
        "Certificate of Participation awarded to Himanshu Rai for participating in "
        "Smart India Hackathon 2026 organized by Ministry of Education. Date: March 2026. "
        "Certificate ID: SIH-2026-98124."
    )
    import pprint
    pprint.pprint(extract_structured_information(sample))
