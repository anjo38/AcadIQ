from sqlalchemy.orm import Session

from .ml_engine import calculate_75_predictor, ml_engine
from .models import Announcement, AssessmentMark, AttendanceRecord, Enrollment, Subject, User


def get_student_attendance_summary(db: Session, student_id: int) -> dict:
    enrollments = (
        db.query(Enrollment, Subject, User)
        .join(Subject, Enrollment.subject_id == Subject.id)
        .join(User, Subject.faculty_id == User.id)
        .filter(Enrollment.student_id == student_id)
        .order_by(Subject.code)
        .all()
    )

    subjects_summary = []
    total_attended = 0
    total_classes = 0

    for _, subject, faculty in enrollments:
        records = (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.student_id == student_id,
                AttendanceRecord.subject_id == subject.id,
            )
            .order_by(AttendanceRecord.date.desc(), AttendanceRecord.hour_slot.desc())
            .all()
        )
        attended = sum(1 for r in records if r.status == "present")
        total = len(records)
        total_attended += attended
        total_classes += total

        pred = calculate_75_predictor(attended, total)

        # Recent 5-session trend vs overall
        recent = records[:5]
        recent_pct = (
            (sum(1 for r in recent if r.status == "present") / len(recent)) * 100.0
            if recent
            else pred["percentage"]
        )
        trend_delta = round(recent_pct - pred["percentage"], 1)

        # Consecutive missed streak from latest class
        missed_streak = 0
        for r in records:
            if r.status == "absent":
                missed_streak += 1
            else:
                break

        subjects_summary.append(
            {
                "subject_id": subject.id,
                "code": subject.code,
                "name": subject.name,
                "credits": subject.credits,
                "faculty_name": faculty.full_name,
                **pred,
                "recent_trend_delta": trend_delta,
                "missed_streak": missed_streak,
            }
        )

    overall = calculate_75_predictor(total_attended, total_classes)
    at_risk_count = sum(
        1 for s in subjects_summary if s["status"] in {"At Risk", "Critical"}
    )

    return {
        "overall": overall,
        "at_risk_subjects_count": at_risk_count,
        "subjects": subjects_summary,
    }


def get_student_attendance_logs(
    db: Session, student_id: int, subject_id: int | None = None, limit: int = 40
) -> list[dict]:
    query = (
        db.query(AttendanceRecord, Subject)
        .join(Subject, AttendanceRecord.subject_id == Subject.id)
        .filter(AttendanceRecord.student_id == student_id)
    )
    if subject_id:
        query = query.filter(AttendanceRecord.subject_id == subject_id)

    rows = (
        query.order_by(AttendanceRecord.date.desc(), AttendanceRecord.hour_slot.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": rec.id,
            "date": rec.date.isoformat(),
            "hour_slot": rec.hour_slot,
            "subject_code": subj.code,
            "subject_name": subj.name,
            "status": rec.status,
        }
        for rec, subj in rows
    ]


def get_student_marks_summary(db: Session, student_id: int) -> dict:
    enrollments = (
        db.query(Enrollment, Subject)
        .join(Subject, Enrollment.subject_id == Subject.id)
        .filter(Enrollment.student_id == student_id)
        .order_by(Subject.code)
        .all()
    )

    subject_marks = []
    total_obtained = 0.0
    total_max = 0.0

    for _, subj in enrollments:
        marks = (
            db.query(AssessmentMark)
            .filter(
                AssessmentMark.student_id == student_id,
                AssessmentMark.subject_id == subj.id,
            )
            .all()
        )
        obt = sum(m.marks_obtained for m in marks)
        mx = sum(m.max_marks for m in marks)
        total_obtained += obt
        total_max += mx
        pct = round((obt / mx) * 100.0, 1) if mx > 0 else 0.0
        subject_marks.append(
            {
                "subject_id": subj.id,
                "code": subj.code,
                "name": subj.name,
                "obtained": round(obt, 1),
                "max_marks": round(mx, 1),
                "percentage": pct,
                "assessments": [
                    {
                        "type": m.assessment_type,
                        "obtained": m.marks_obtained,
                        "max": m.max_marks,
                    }
                    for m in marks
                ],
            }
        )

    overall_pct = round((total_obtained / total_max) * 100.0, 1) if total_max > 0 else 0.0
    return {
        "overall_internal_percentage": overall_pct,
        "subjects": subject_marks,
    }


def get_student_ml_insights(db: Session, student_id: int) -> dict:
    att = get_student_attendance_summary(db, student_id)
    marks = get_student_marks_summary(db, student_id)
    overall_att_pct = att["overall"]["percentage"]
    internal_pct = marks["overall_internal_percentage"]

    avg_trend = (
        sum(s["recent_trend_delta"] for s in att["subjects"]) / len(att["subjects"])
        if att["subjects"]
        else 0.0
    )
    max_streak = max((s["missed_streak"] for s in att["subjects"]), default=0)

    overall_prediction = ml_engine.predict_student_outcome(
        attendance_pct=overall_att_pct,
        internal_avg_pct=internal_pct,
        recent_trend=avg_trend,
        missed_streak=max_streak,
    )

    marks_by_code = {m["code"]: m["percentage"] for m in marks["subjects"]}
    subject_predictions = []
    for s in att["subjects"]:
        m_pct = marks_by_code.get(s["code"], internal_pct)
        pred = ml_engine.predict_student_outcome(
            attendance_pct=s["percentage"],
            internal_avg_pct=m_pct,
            recent_trend=s["recent_trend_delta"],
            missed_streak=s["missed_streak"],
        )
        subject_predictions.append(
            {
                "code": s["code"],
                "name": s["name"],
                "attendance_pct": s["percentage"],
                "internal_pct": m_pct,
                **pred,
            }
        )

    return {
        "overall": overall_prediction,
        "subjects": subject_predictions,
        "model_metadata": ml_engine.metadata(),
    }


def get_recent_announcements(db: Session, limit: int = 8) -> list[dict]:
    rows = (
        db.query(Announcement, User)
        .join(User, Announcement.posted_by == User.id)
        .order_by(Announcement.created_at.desc(), Announcement.id.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": ann.id,
            "title": ann.title,
            "content": ann.content,
            "category": ann.category,
            "posted_by": author.full_name,
            "created_at": ann.created_at.isoformat() if ann.created_at else "",
        }
        for ann, author in rows
    ]
