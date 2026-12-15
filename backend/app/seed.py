from datetime import date, timedelta
from sqlalchemy.orm import Session

from .auth import hash_password
from .models import (
    Announcement,
    AssessmentMark,
    AttendanceRecord,
    Enrollment,
    Subject,
    User,
)
from .vector_store import vector_store


def seed_database(db: Session) -> None:
    if db.query(User).first():
        return

    # 1. Single Example Account per Role (5-digit Admission No. = Password)
    student = User(
        admission_no="24103",
        username="anjo",
        full_name="Anjo Joyan",
        email="anjo.mg24103a4872@sgca.edu.in",
        password_hash=hash_password("24103"),
        role="student",
        register_no="MG24103A4872",
        department="Computer Applications (BCA)",
        semester=6,
    )
    faculty = User(
        admission_no="10101",
        username="faculty",
        full_name="Prof. Arun Kurian",
        email="arun.kurian@sgca.edu.in",
        password_hash=hash_password("10101"),
        role="faculty",
        register_no=None,
        department="Computer Applications (BCA)",
        semester=None,
    )
    admin = User(
        admission_no="90001",
        username="admin",
        full_name="Administrator",
        email="admin.bca@sgca.edu.in",
        password_hash=hash_password("90001"),
        role="admin",
        register_no=None,
        department="Computer Applications (BCA)",
        semester=None,
    )

    db.add_all([student, faculty, admin])
    db.flush()

    # 2. Single Example Subject
    subject = Subject(
        code="BCA601",
        name="Artificial Intelligence",
        semester=6,
        credits=4,
        faculty_id=faculty.id,
    )
    db.add(subject)
    db.flush()

    # 3. Single Enrollment
    db.add(Enrollment(student_id=student.id, subject_id=subject.id))
    db.flush()

    # 4. Minimal Example Attendance (2 Present, 1 Absent = 66.67% -> 1 class to reach 75%)
    today = date.today()
    sample_sessions = [
        (today - timedelta(days=3), 1, "present"),
        (today - timedelta(days=2), 1, "absent"),
        (today - timedelta(days=1), 1, "present"),
    ]
    for session_date, hour_slot, status in sample_sessions:
        db.add(
            AttendanceRecord(
                student_id=student.id,
                subject_id=subject.id,
                date=session_date,
                hour_slot=hour_slot,
                status=status,
                marked_by=faculty.id,
            )
        )

    # 5. Single Example Internal Mark
    db.add(
        AssessmentMark(
            student_id=student.id,
            subject_id=subject.id,
            assessment_type="Internal Test 1",
            marks_obtained=40,
            max_marks=50,
        )
    )

    # 6. Single Example Announcement synced to Vector DB
    ann = Announcement(
        title="BCA Sem VI Phase 1 Project Review",
        content="First phase project demonstration and feature verification is scheduled in the BCA Computer Lab.",
        category="Academic",
        posted_by=admin.id,
    )
    db.add(ann)
    vector_store.upsert_document(
        doc_id="announcement-seed-1",
        title=ann.title,
        category=f"Announcement - {ann.category}",
        content=ann.content,
    )

    db.commit()
