"""
Database and persistence layer for the Student Achievement Intelligence Platform.

Embedded SQLite (database/platform.db) accessed through the standard library `sqlite3`.
Covers users and authentication, achievements, opportunities, notifications and
institution-wide analytics.
"""

import os
import csv
import sqlite3
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional

import pandas as pd

from backend.scoring import achievement_points, portfolio_score

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("ACHIEVEMENT_DB_PATH", os.path.join(BASE_DIR, "database", "platform.db"))
OPPORTUNITIES_CSV = os.path.join(BASE_DIR, "datasets", "opportunities.csv")

CATEGORIES = [
    "Hackathon", "Competition", "Research Publication", "Patent",
    "Certification", "Internship", "Project", "Sports",
    "Leadership", "Extracurricular", "Other",
]

STATUSES = ["Pending", "Approved", "Correction Requested", "Rejected"]

DEPARTMENTS = [
    "Computer Science & Engineering",
    "Electronics & Communication",
    "Information Technology",
    "Mechanical Engineering",
    "Biotechnology",
    "Academic Affairs",
]

DEMO_PASSWORD = "password123"


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_password(password: str, salt: str = "agy_salt_2026") -> str:
    """Returns the SHA-256 salted hash of a password."""
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def verify_password(plain_password: str, password_hash: str) -> bool:
    return hash_password(plain_password) == password_hash


def get_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _add_column_if_missing(cursor, table: str, column: str, ddl: str):
    cols = [r[1] for r in cursor.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


# --------------------------------------------------------------------------
# Schema & seed data
# --------------------------------------------------------------------------

SEED_USERS = [
    # username, full name, email, role, department, year, skills
    ("himanshu", "Himanshu Rai", "himanshu.rai@university.edu", "student", "Computer Science & Engineering", "4th Year",
     "Python, Machine Learning, Deep Learning, Full Stack, Cloud, Hackathons"),
    ("priya", "Priya Sharma", "priya.sharma@university.edu", "student", "Electronics & Communication", "3rd Year",
     "Embedded Systems, Robotics, IoT, C, Circuit Design"),
    ("rohan", "Rohan Verma", "rohan.verma@university.edu", "student", "Information Technology", "4th Year",
     "Web Development, React, JavaScript, Athletics"),
    ("dr_swami", "Dr. Arvind Swaminathan", "a.swaminathan@university.edu", "faculty", "Computer Science & Engineering", "Professor", ""),
    ("dr_rekha", "Dr. Rekha Nair", "rekha.nair@university.edu", "faculty", "Electronics & Communication", "Assoc. Professor", ""),
    ("dean_acad", "Prof. K. V. Raman", "dean.academics@university.edu", "admin", "Academic Affairs", "Dean", ""),
    ("ananya", "Ananya Iyer", "ananya.iyer@university.edu", "student", "Mechanical Engineering", "3rd Year",
     "CAD, Robotics, Python, Leadership"),
    ("kabir", "Kabir Mehta", "kabir.mehta@university.edu", "student", "Biotechnology", "2nd Year",
     "Research, Bioinformatics, Python, Data Science"),
    ("sara", "Sara Khan", "sara.khan@university.edu", "student", "Computer Science & Engineering", "3rd Year",
     "Cyber Security, Linux, Networking, Python"),
]

# student_username, title, category, organization, date, position, cert_id, status, reviewer, remarks, created_at, text
SEED_ACHIEVEMENTS = [
    ("himanshu", "Smart India Hackathon 2026 Winner", "Hackathon", "Ministry of Education & AICTE", "March 2026", "1st Prize Winner",
     "SIH-2026-98124", "Approved", "Dr. Arvind Swaminathan", "Verified with AICTE results portal.", "2026-05-04 10:12:00",
     "Certificate awarded to Himanshu Rai for winning 1st Prize in Smart India Hackathon 2026 organized by Ministry of Education & AICTE."),
    ("himanshu", "AWS Solutions Architect Associate", "Certification", "Amazon Web Services", "June 2026", "Certified",
     "AWS-SAA-55102", "Approved", "Dr. Arvind Swaminathan", "Credential verified on AWS Credly.", "2026-06-18 14:40:00",
     "Himanshu Rai successfully achieved AWS Certified Solutions Architect Associate certification by Amazon Web Services."),
    ("himanshu", "Deep Learning Research Publication", "Research Publication", "IEEE Computer Society", "December 2025", "First Author",
     "IEEE-PAPER-99281", "Approved", "Dr. Arvind Swaminathan", "DOI checked on IEEE Xplore.", "2026-07-02 09:05:00",
     "Published research paper titled Deep Residual Networks for Early Glaucoma Detection at IEEE International Conference on AI."),
    ("himanshu", "Software Engineering Summer Internship", "Internship", "Microsoft", "July 2026", "Intern",
     "MS-INT-2026-311", "Pending", None, None, "2026-10-21 16:22:00",
     "Completed 2-month software engineering summer internship at Microsoft India Development Center building cloud microservices."),
    ("himanshu", "SIH 2026 Participation Certificate", "Hackathon", "AICTE", "March 2026", "Participation",
     "SIH-2026-98124", "Pending", None, None, "2026-11-02 11:00:00",
     "Certificate of participation in Smart India Hackathon 2026 organized by AICTE awarded to Himanshu Rai."),
    ("priya", "Autonomous Robotics Hardware Patent", "Patent", "Indian Patent Office", "April 2026", "Inventor",
     "IN-PAT-2026-4471", "Approved", "Dr. Rekha Nair", "Patent number verified on IP India.", "2026-05-20 12:30:00",
     "Filed patent application with Indian Patent Office for autonomous robotics hardware gripper with tactile feedback."),
    ("priya", "National Robotics Combat First Runner Up", "Competition", "IIT Bombay Techfest", "January 2026", "First Runner Up",
     "TF-ROBO-2026-88", "Pending", None, None, "2026-10-28 15:10:00",
     "First runner up in Robowars national robotics competition at Techfest IIT Bombay with autonomous combat robot."),
    ("priya", "IoT Smart Irrigation Project", "Project", "University Innovation Cell", "August 2026", "Team Lead",
     "N/A", "Approved", "Dr. Rekha Nair", "Project demo attended by review panel.", "2026-08-30 10:00:00",
     "Built IoT based smart irrigation system with soil moisture sensors, ESP32 and cloud dashboard for rural farms."),
    ("priya", "Texas Instruments Embedded Internship", "Internship", "Texas Instruments", "June 2026", "Intern",
     "TI-EMB-2026-07", "Approved", "Dr. Rekha Nair", "Offer and completion letters verified.", "2026-07-15 09:45:00",
     "Successfully completed embedded systems and IoT internship at Texas Instruments innovation lab."),
    ("rohan", "State Athletics 400m Gold Medal", "Sports", "State Athletics Association", "February 2026", "Gold Medal",
     "SAA-400-2026", "Approved", "Dr. Arvind Swaminathan", "Result sheet verified.", "2026-05-11 08:20:00",
     "Won gold medal in inter-university state athletics championship 400m sprint."),
    ("rohan", "Campus Placement Portal", "Project", "Department of IT", "September 2026", "Developer",
     "N/A", "Correction Requested", "Dr. Arvind Swaminathan", "Please attach GitHub repository link and project report.", "2026-09-25 13:15:00",
     "Developed campus placement portal with resume parser and interview analytics using React and Node."),
    ("rohan", "Meta Front-End Developer Certificate", "Certification", "Coursera", "October 2026", "Certified",
     "COURSERA-META-7781", "Pending", None, None, "2026-11-05 17:05:00",
     "Completed Meta front-end developer professional certificate on Coursera with React and JavaScript."),
    ("ananya", "Baja SAE India Endurance Finalist", "Competition", "SAE India", "February 2026", "Finalist",
     "BAJA-2026-142", "Approved", "Dr. Arvind Swaminathan", "Team certificate verified.", "2026-06-03 11:30:00",
     "Finalist in Baja SAE India all-terrain vehicle design competition endurance event."),
    ("ananya", "President, Mechanical Engineering Society", "Leadership", "University Student Council", "July 2026", "President",
     "N/A", "Approved", "Dr. Arvind Swaminathan", "Appointment letter verified.", "2026-08-12 10:10:00",
     "Elected president of mechanical engineering society leading workshops and industrial visits for 400 members."),
    ("ananya", "Fake Robotics Award", "Competition", "Unknown", "2026", "Winner",
     "N/A", "Rejected", "Dr. Arvind Swaminathan", "Issuing organization could not be verified.", "2026-09-02 09:00:00",
     "Winner robotics award certificate."),
    ("kabir", "Bioinformatics Research Poster", "Research Publication", "Indian Academy of Sciences", "May 2026", "Presenter",
     "IAS-POSTER-2026-19", "Approved", "Dr. Rekha Nair", "Conference proceedings checked.", "2026-06-25 15:00:00",
     "Presented research poster on protein structure prediction with deep learning at Indian Academy of Sciences symposium."),
    ("kabir", "NSS Blood Donation Camp Volunteer", "Extracurricular", "National Service Scheme", "August 2026", "Volunteer",
     "N/A", "Approved", "Dr. Rekha Nair", "NSS coordinator confirmed.", "2026-08-20 12:00:00",
     "Organized university blood donation camp with Red Cross collecting 200 units of blood as NSS volunteer."),
    ("kabir", "NPTEL Data Science Elite Certificate", "Certification", "NPTEL", "October 2026", "Elite",
     "NPTEL-DS-2026-5532", "Pending", None, None, "2026-11-06 10:30:00",
     "Successfully completed NPTEL elite certification in data science for engineers offered by IIT Madras."),
    ("sara", "National CTF Championship Runner Up", "Hackathon", "CyberSec India", "June 2026", "Second Prize",
     "CTF-2026-2201", "Approved", "Dr. Arvind Swaminathan", "Scoreboard verified.", "2026-07-08 18:00:00",
     "Second prize in national capture the flag cyber security hackathon organized by CyberSec India."),
    ("sara", "Cisco CCNA Certification", "Certification", "Cisco", "September 2026", "Certified",
     "CSCO-CCNA-99812", "Approved", "Dr. Arvind Swaminathan", "Cisco verification ID checked.", "2026-09-30 14:00:00",
     "Earned Cisco Certified Network Associate CCNA 200-301 networking certification."),
    ("sara", "Inter-College Chess Championship", "Sports", "University Sports Board", "October 2026", "Bronze Medal",
     "N/A", "Pending", None, None, "2026-11-08 09:30:00",
     "Bronze medal in inter-college chess championship organized by university sports board."),
]

SEED_NOTIFICATIONS = [
    ("himanshu", "Dr. Arvind Swaminathan", "Achievement Approved", "Your submission 'Smart India Hackathon 2026 Winner' has been verified.", "Read"),
    ("himanshu", "Duplicate Detection Engine", "Possible duplicate", "'SIH 2026 Participation Certificate' uses the same certificate ID as an existing record.", "Unread"),
    ("rohan", "Dr. Arvind Swaminathan", "Changes requested", "Please attach GitHub repository link and project report for 'Campus Placement Portal'.", "Unread"),
    ("dr_swami", "System", "Submissions waiting", "There are new student submissions waiting for verification.", "Unread"),
    ("dean_acad", "Accreditation System", "NAAC report ready", "Departmental achievement data is ready for this year's NAAC report.", "Unread"),
]


def init_database():
    """Creates / migrates the schema and seeds demo data on an empty database."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        role TEXT NOT NULL,
        department TEXT NOT NULL,
        year TEXT,
        created_at TEXT NOT NULL
    );""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        student_name TEXT NOT NULL,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        predicted_category TEXT,
        confidence REAL,
        event_name TEXT,
        organization TEXT,
        issue_date TEXT,
        position TEXT,
        certificate_id TEXT,
        status TEXT NOT NULL,
        file_path TEXT,
        extracted_text TEXT,
        duplicate_warning TEXT,
        verified_by TEXT,
        remarks TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (student_id) REFERENCES users(id)
    );""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        organization TEXT NOT NULL,
        description TEXT NOT NULL,
        required_skills TEXT,
        eligibility TEXT,
        deadline TEXT,
        apply_url TEXT
    );""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipient_id INTEGER NOT NULL,
        sender_name TEXT NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT DEFAULT 'Unread',
        created_at TEXT NOT NULL
    );""")

    # Migrations for older databases
    _add_column_if_missing(cursor, "users", "skills", "TEXT DEFAULT ''")
    _add_column_if_missing(cursor, "achievements", "reviewed_at", "TEXT")
    _add_column_if_missing(cursor, "achievements", "updated_at", "TEXT")
    conn.commit()

    # Seed users
    if cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        pw = hash_password(DEMO_PASSWORD)
        for username, name, email, role, dept, year, skills in SEED_USERS:
            cursor.execute(
                "INSERT INTO users (username, password_hash, full_name, email, role, department, year, skills, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (username, pw, name, email, role, dept, year, skills, "2026-04-01 09:00:00"),
            )
        conn.commit()

    ids = {r["username"]: r["id"] for r in cursor.execute("SELECT id, username FROM users").fetchall()}
    names = {r["username"]: r["full_name"] for r in cursor.execute("SELECT username, full_name FROM users").fetchall()}

    # Seed achievements
    if cursor.execute("SELECT COUNT(*) FROM achievements").fetchone()[0] == 0:
        for (uname, title, cat, org, date, pos, cid, status, reviewer, remarks, created, text) in SEED_ACHIEVEMENTS:
            if uname not in ids:
                continue
            dup = None
            if title == "SIH 2026 Participation Certificate":
                dup = ("Same certificate ID (SIH-2026-98124) as existing record "
                       "'Smart India Hackathon 2026 Winner' (Approved).")
            cursor.execute("""
            INSERT INTO achievements (student_id, student_name, title, category, predicted_category, confidence,
                event_name, organization, issue_date, position, certificate_id, status, file_path, extracted_text,
                duplicate_warning, verified_by, remarks, created_at, reviewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", (
                ids[uname], names[uname], title, cat, cat, 0.82, title, org, date, pos, cid, status, "",
                text, dup, reviewer, remarks, created, created if reviewer else None,
            ))
        conn.commit()

    # Seed opportunities from CSV
    if cursor.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0] == 0 and os.path.exists(OPPORTUNITIES_CSV):
        with open(OPPORTUNITIES_CSV, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cursor.execute("""
                INSERT INTO opportunities (title, category, organization, description, required_skills, eligibility, deadline, apply_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (
                    row["title"], row["category"], row["organization"], row["description"],
                    row["required_skills"], row["eligibility"], row["deadline"], row["apply_url"],
                ))
        conn.commit()

    # Seed notifications
    if cursor.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 0:
        for uname, sender, title, msg, status in SEED_NOTIFICATIONS:
            if uname in ids:
                cursor.execute(
                    "INSERT INTO notifications (recipient_id, sender_name, title, message, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (ids[uname], sender, title, msg, status, _now()),
                )
        conn.commit()

    conn.close()


# --------------------------------------------------------------------------
# Users
# --------------------------------------------------------------------------

def register_user(username: str, password: str, full_name: str, email: str, role: str,
                  department: str, year: str = "", skills: str = "") -> Optional[int]:
    """Registers a user and returns the new ID, or None if username / email already exists."""
    conn = get_connection()
    try:
        cur = conn.execute("""
        INSERT INTO users (username, password_hash, full_name, email, role, department, year, skills, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", (
            username.strip().lower(), hash_password(password), full_name.strip(), email.strip().lower(),
            role, department, year, skills, _now(),
        ))
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username.strip(),)).fetchone()
    conn.close()
    if row and verify_password(password, row["password_hash"]):
        return dict(row)
    return None


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_users(role: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_connection()
    if role:
        rows = conn.execute("SELECT * FROM users WHERE role = ? ORDER BY full_name", (role,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM users ORDER BY role, full_name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_user_profile(user_id: int, full_name: str, email: str, department: str, year: str,
                        new_password: Optional[str] = None, skills: Optional[str] = None) -> bool:
    """Updates profile fields. Returns False if the email is already used by another account."""
    conn = get_connection()
    try:
        fields = ["full_name = ?", "email = ?", "department = ?", "year = ?"]
        params: List[Any] = [full_name.strip(), email.strip().lower(), department, year]
        if skills is not None:
            fields.append("skills = ?")
            params.append(skills)
        if new_password and new_password.strip():
            fields.append("password_hash = ?")
            params.append(hash_password(new_password))
        params.append(user_id)
        conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", params)
        conn.execute("UPDATE achievements SET student_name = ? WHERE student_id = ?", (full_name.strip(), user_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_user(user_id: int):
    """Deletes a user together with their achievements and notifications."""
    conn = get_connection()
    conn.execute("DELETE FROM achievements WHERE student_id = ?", (user_id,))
    conn.execute("DELETE FROM notifications WHERE recipient_id = ?", (user_id,))
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


# --------------------------------------------------------------------------
# Notifications
# --------------------------------------------------------------------------

def create_notification(recipient_id: int, sender_name: str, title: str, message: str) -> int:
    conn = get_connection()
    cur = conn.execute("""
    INSERT INTO notifications (recipient_id, sender_name, title, message, status, created_at)
    VALUES (?, ?, ?, ?, 'Unread', ?)""", (recipient_id, sender_name, title, message, _now()))
    conn.commit()
    nid = cur.lastrowid
    conn.close()
    return nid


def notify_role(role: str, sender_name: str, title: str, message: str):
    for u in list_users(role):
        create_notification(u["id"], sender_name, title, message)


def get_notifications(recipient_id: int) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM notifications WHERE recipient_id = ? ORDER BY id DESC", (recipient_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_unread_notification_count(recipient_id: int) -> int:
    conn = get_connection()
    n = conn.execute("SELECT COUNT(*) FROM notifications WHERE recipient_id = ? AND status = 'Unread'", (recipient_id,)).fetchone()[0]
    conn.close()
    return n


def mark_notification_as_read(notification_id: int):
    conn = get_connection()
    conn.execute("UPDATE notifications SET status = 'Read' WHERE id = ?", (notification_id,))
    conn.commit()
    conn.close()


def clear_all_notifications(recipient_id: int):
    conn = get_connection()
    conn.execute("UPDATE notifications SET status = 'Read' WHERE recipient_id = ?", (recipient_id,))
    conn.commit()
    conn.close()


# --------------------------------------------------------------------------
# Achievements
# --------------------------------------------------------------------------

def get_achievements(student_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_connection()
    query = """
    SELECT a.*, u.department AS department, u.year AS student_year
    FROM achievements a LEFT JOIN users u ON u.id = a.student_id WHERE 1=1"""
    params: List[Any] = []
    if student_id is not None:
        query += " AND a.student_id = ?"
        params.append(student_id)
    if status is not None:
        query += " AND a.status = ?"
        params.append(status)
    query += " ORDER BY a.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_achievement(achievement_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("""
    SELECT a.*, u.department AS department FROM achievements a
    LEFT JOIN users u ON u.id = a.student_id WHERE a.id = ?""", (achievement_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_achievement(data: Dict[str, Any]) -> int:
    """Inserts a new achievement (status Pending by default) and notifies all faculty."""
    conn = get_connection()
    cur = conn.execute("""
    INSERT INTO achievements (
        student_id, student_name, title, category, predicted_category, confidence,
        event_name, organization, issue_date, position, certificate_id, status,
        file_path, extracted_text, duplicate_warning, verified_by, remarks, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", (
        data.get("student_id", 1),
        data.get("student_name", "Student"),
        data.get("title") or "Untitled Achievement",
        data.get("category", "Other"),
        data.get("predicted_category", data.get("category", "Other")),
        data.get("confidence", 0.0),
        data.get("event_name", data.get("title", "")),
        data.get("organization", ""),
        data.get("issue_date", ""),
        data.get("position", "Participant"),
        data.get("certificate_id", "N/A"),
        data.get("status", "Pending"),
        data.get("file_path", ""),
        data.get("extracted_text", ""),
        data.get("duplicate_warning"),
        data.get("verified_by"),
        data.get("remarks"),
        _now(),
    ))
    new_id = cur.lastrowid
    conn.commit()
    conn.close()

    student = data.get("student_name", "A student")
    notify_role("faculty", student, "New submission",
                f"{student} submitted '{data.get('title')}' ({data.get('category')}) for verification.")
    if data.get("duplicate_warning"):
        create_notification(data.get("student_id", 1), "Duplicate Detection Engine",
                            "Possible duplicate flagged", data["duplicate_warning"])
    return new_id


def update_achievement(achievement_id: int, fields: Dict[str, Any], resubmit: bool = False):
    """Student edits a record. With resubmit=True the record goes back to the faculty queue."""
    allowed = ["title", "category", "organization", "issue_date", "position", "certificate_id", "event_name"]
    sets, params = [], []
    for k in allowed:
        if k in fields:
            sets.append(f"{k} = ?")
            params.append(fields[k])
    sets.append("updated_at = ?")
    params.append(_now())
    if resubmit:
        sets.append("status = 'Pending'")
    params.append(achievement_id)
    conn = get_connection()
    conn.execute(f"UPDATE achievements SET {', '.join(sets)} WHERE id = ?", params)
    conn.commit()
    conn.close()
    if resubmit:
        ach = get_achievement(achievement_id)
        if ach:
            notify_role("faculty", ach["student_name"], "Resubmitted after changes",
                        f"{ach['student_name']} updated and resubmitted '{ach['title']}'.")


def delete_achievement(achievement_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM achievements WHERE id = ?", (achievement_id,))
    conn.commit()
    conn.close()


def update_achievement_status(achievement_id: int, status: str, verified_by: str, remarks: str,
                              category: Optional[str] = None):
    """Faculty decision. Optionally corrects the category (used as a label when retraining)."""
    conn = get_connection()
    row = conn.execute("SELECT student_id, title FROM achievements WHERE id = ?", (achievement_id,)).fetchone()
    if category:
        conn.execute("""UPDATE achievements SET status = ?, verified_by = ?, remarks = ?, category = ?, reviewed_at = ?
                        WHERE id = ?""", (status, verified_by, remarks, category, _now(), achievement_id))
    else:
        conn.execute("""UPDATE achievements SET status = ?, verified_by = ?, remarks = ?, reviewed_at = ?
                        WHERE id = ?""", (status, verified_by, remarks, _now(), achievement_id))
    conn.commit()
    conn.close()

    if row:
        titles = {"Approved": "Achievement approved", "Rejected": "Achievement rejected",
                  "Correction Requested": "Changes requested"}
        create_notification(row["student_id"], verified_by, titles.get(status, f"Achievement {status}"),
                            f"'{row['title']}' was marked '{status}'. Remarks: {remarks}")


def find_certificate_id_matches(certificate_id: str, exclude_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Returns non-rejected achievements (any student) that share a certificate ID."""
    cid = (certificate_id or "").strip()
    if not cid or cid.upper() in ("N/A", "NA", "NONE", "-"):
        return []
    conn = get_connection()
    rows = conn.execute("""SELECT * FROM achievements WHERE UPPER(TRIM(certificate_id)) = UPPER(?)
                           AND status != 'Rejected'""", (cid,)).fetchall()
    conn.close()
    return [dict(r) for r in rows if r["id"] != exclude_id]


def get_verified_training_samples() -> List[Dict[str, str]]:
    """Faculty-approved records as (text, category) pairs for retraining the classifier."""
    conn = get_connection()
    rows = conn.execute("""SELECT title, organization, position, extracted_text, category
                           FROM achievements WHERE status = 'Approved'""").fetchall()
    conn.close()
    samples = []
    for r in rows:
        text = r["extracted_text"] or " ".join(filter(None, [r["title"], r["organization"], r["position"]]))
        if text and text.strip():
            samples.append({"text": text.strip(), "category": r["category"]})
    return samples


# --------------------------------------------------------------------------
# Opportunities
# --------------------------------------------------------------------------

def get_opportunities() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM opportunities ORDER BY deadline").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_opportunity(data: Dict[str, Any]) -> int:
    conn = get_connection()
    cur = conn.execute("""
    INSERT INTO opportunities (title, category, organization, description, required_skills, eligibility, deadline, apply_url)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (
        data["title"], data["category"], data["organization"], data["description"],
        data.get("required_skills", ""), data.get("eligibility", ""), data.get("deadline", ""), data.get("apply_url", ""),
    ))
    conn.commit()
    oid = cur.lastrowid
    conn.close()
    notify_role("student", "Opportunity Engine", "New opportunity posted",
                f"{data['title']} by {data['organization']} (deadline {data.get('deadline', 'n/a')}).")
    return oid


def delete_opportunity(opportunity_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM opportunities WHERE id = ?", (opportunity_id,))
    conn.commit()
    conn.close()


# --------------------------------------------------------------------------
# Analytics
# --------------------------------------------------------------------------

def get_student_summary(student_id: int) -> Dict[str, Any]:
    achievements = get_achievements(student_id=student_id)
    approved = [a for a in achievements if a["status"] == "Approved"]
    return {
        "total": len(achievements),
        "approved": len(approved),
        "pending": len([a for a in achievements if a["status"] == "Pending"]),
        "changes": len([a for a in achievements if a["status"] == "Correction Requested"]),
        "rejected": len([a for a in achievements if a["status"] == "Rejected"]),
        "score": portfolio_score(achievements),
        "achievements": achievements,
    }


def get_leaderboard(limit: int = 10) -> pd.DataFrame:
    rows = []
    for s in list_users("student"):
        achs = get_achievements(student_id=s["id"])
        approved = [a for a in achs if a["status"] == "Approved"]
        top = pd.Series([a["category"] for a in approved]).value_counts().index[:3].tolist() if approved else []
        rows.append({
            "Student": s["full_name"],
            "Department": s["department"],
            "Submitted": len(achs),
            "Verified": len(approved),
            "Top categories": ", ".join(top) or "-",
            "Score": portfolio_score(achs),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.sort_values(["Score", "Verified"], ascending=False).head(limit).reset_index(drop=True)
    df.insert(0, "Rank", range(1, len(df) + 1))
    return df


def get_platform_analytics() -> Dict[str, Any]:
    conn = get_connection()
    df_ach = pd.read_sql_query("""
        SELECT a.*, u.department AS department FROM achievements a
        LEFT JOIN users u ON u.id = a.student_id""", conn)
    df_users = pd.read_sql_query("SELECT id, username, full_name, email, role, department, year, skills, created_at FROM users", conn)
    conn.close()

    total = len(df_ach)
    status_counts = df_ach["status"].value_counts().to_dict() if total else {}
    verified = status_counts.get("Approved", 0)
    if total:
        df_ach["points"] = df_ach.apply(lambda r: achievement_points(r["category"], r["position"]), axis=1)
        df_ach["month"] = pd.to_datetime(df_ach["created_at"], errors="coerce").dt.to_period("M").astype(str)

    return {
        "total_students": int((df_users["role"] == "student").sum()),
        "total_faculty": int((df_users["role"] == "faculty").sum()),
        "total_achievements": total,
        "verified_count": verified,
        "pending_count": status_counts.get("Pending", 0),
        "rejected_count": status_counts.get("Rejected", 0),
        "correction_count": status_counts.get("Correction Requested", 0),
        "verification_rate": round(verified / max(1, total) * 100, 1),
        "category_distribution": df_ach["category"].value_counts().to_dict() if total else {},
        "status_distribution": status_counts,
        "df_achievements": df_ach,
        "df_users": df_users,
    }


if __name__ == "__main__":
    init_database()
    print(f"[Database] Ready at {DB_PATH}")
