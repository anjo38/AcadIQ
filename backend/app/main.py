from datetime import date, datetime
import re
import time
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .agent import run_academic_agent
from .auth import (
    create_access_token,
    get_current_user,
    require_roles,
    verify_password,
)
from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .ml_engine import calculate_75_predictor, ml_engine
from .models import (
    Announcement,
    AttendanceRecord,
    Enrollment,
    RevokedToken,
    Subject,
    User,
)
from .pdf_export import generate_attendance_pdf
from .seed import seed_database
from .services import (
    get_recent_announcements,
    get_student_attendance_logs,
    get_student_attendance_summary,
    get_student_marks_summary,
    get_student_ml_insights,
)
from .vector_store import vector_store

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time-Ms"],
)


@app.middleware("http")
async def add_process_time_header(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    return response


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


# ---------- Schemas ----------
class LoginRequest(BaseModel):
    admission_no: str | None = None
    username: str | None = None
    password: str = Field(..., min_length=2)


class AttendanceEntry(BaseModel):
    student_id: int
    status: str = Field(..., pattern="^(present|absent)$")


class MarkAttendanceRequest(BaseModel):
    subject_id: int
    date: date
    hour_slot: int = Field(default=1, ge=1, le=8)
    entries: list[AttendanceEntry]


class AnnouncementCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=5)
    category: str = Field(default="Academic", max_length=50)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class MLPredictRequest(BaseModel):
    attendance_pct: float = Field(..., ge=0, le=100)
    internal_avg_pct: float = Field(..., ge=0, le=100)
    recent_trend: float = 0.0
    missed_streak: int = 0


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "admission_no": user.admission_no,
        "username": user.username,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "register_no": user.register_no,
        "department": user.department,
        "semester": user.semester,
    }


# ---------- Health & Auth ----------
@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "institution": settings.INSTITUTION,
        "database_backend": "MySQL" if "mysql" in settings.DATABASE_URL else "SQLite (MySQL-compatible)",
        "ml_engine": ml_engine.metadata(),
        "vector_db": vector_store.stats(),
        "llm_mode": "External LLM + Tools"
        if (settings.GEMINI_API_KEY or settings.OPENAI_API_KEY)
        else "Built-in Function-Calling Agent",
    }


@app.post("/api/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    admission_no = (payload.admission_no or payload.username or "").strip()
    if not re.fullmatch(r"\d{5}", admission_no):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a valid 5-digit Admission Number (e.g. 24103).",
        )

    user = db.query(User).filter(User.admission_no == admission_no).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid 5-digit Admission Number or password.",
        )

    token, _ = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@app.post("/api/auth/logout")
def logout(
    auth_data: tuple[User, str] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user, jti = auth_data
    exists = db.query(RevokedToken).filter(RevokedToken.token_jti == jti).first()
    if not exists:
        db.add(RevokedToken(token_jti=jti))
        db.commit()
    return {"message": f"Logged out {user.username} successfully."}


@app.get("/api/auth/me")
def get_me(auth_data: tuple[User, str] = Depends(get_current_user)):
    user, _ = auth_data
    return {"user": _serialize_user(user)}


# ---------- Student Endpoints ----------
@app.get("/api/student/dashboard")
def student_dashboard(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    attendance = get_student_attendance_summary(db, user.id)
    marks = get_student_marks_summary(db, user.id)
    ml_insights = get_student_ml_insights(db, user.id)
    logs = get_student_attendance_logs(db, user.id, limit=25)
    announcements = get_recent_announcements(db, limit=6)
    return {
        "student": _serialize_user(user),
        "attendance": attendance,
        "marks": marks,
        "ml_insights": ml_insights,
        "recent_logs": logs,
        "announcements": announcements,
    }


@app.get("/api/student/attendance/logs")
def student_attendance_logs(
    subject_id: int | None = Query(default=None),
    limit: int = Query(default=40, ge=1, le=200),
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    return {"logs": get_student_attendance_logs(db, user.id, subject_id, limit)}


@app.get("/api/student/report/pdf")
def student_attendance_pdf(
    auth_data: tuple[User, str] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user, _ = auth_data
    target = user
    if user.role != "student":
        sample = db.query(User).filter(User.role == "student").order_by(User.id).first()
        if not sample:
            raise HTTPException(status_code=404, detail="No student found")
        target = sample

    attendance = get_student_attendance_summary(db, target.id)
    ml_insights = get_student_ml_insights(db, target.id)
    pdf_bytes = generate_attendance_pdf(target, attendance, ml_insights)
    filename = f"AMS_Report_{target.register_no or target.username}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------- Faculty Endpoints ----------
@app.get("/api/faculty/dashboard")
def faculty_dashboard(
    user: User = Depends(require_roles("faculty", "admin")),
    db: Session = Depends(get_db),
):
    query = db.query(Subject)
    if user.role == "faculty":
        query = query.filter(Subject.faculty_id == user.id)
    subjects = query.order_by(Subject.code).all()

    subject_list = []
    for subj in subjects:
        enrollments = (
            db.query(Enrollment, User)
            .join(User, Enrollment.student_id == User.id)
            .filter(Enrollment.subject_id == subj.id)
            .order_by(User.register_no)
            .all()
        )
        students_info = []
        for _, st in enrollments:
            recs = (
                db.query(AttendanceRecord)
                .filter(
                    AttendanceRecord.student_id == st.id,
                    AttendanceRecord.subject_id == subj.id,
                )
                .all()
            )
            attended = sum(1 for r in recs if r.status == "present")
            pred = calculate_75_predictor(attended, len(recs))
            students_info.append(
                {
                    "id": st.id,
                    "admission_no": st.admission_no,
                    "full_name": st.full_name,
                    "register_no": st.register_no,
                    **pred,
                }
            )
        subject_list.append(
            {
                "id": subj.id,
                "code": subj.code,
                "name": subj.name,
                "semester": subj.semester,
                "credits": subj.credits,
                "students": students_info,
            }
        )

    return {
        "faculty": _serialize_user(user),
        "today": date.today().isoformat(),
        "subjects": subject_list,
        "announcements": get_recent_announcements(db, limit=6),
    }


@app.post("/api/faculty/attendance/mark")
def mark_attendance(
    payload: MarkAttendanceRequest,
    user: User = Depends(require_roles("faculty", "admin")),
    db: Session = Depends(get_db),
):
    subject = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found.")
    if user.role == "faculty" and subject.faculty_id != user.id:
        raise HTTPException(
            status_code=403, detail="You are not assigned to this subject."
        )

    saved = 0
    for entry in payload.entries:
        existing = (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.student_id == entry.student_id,
                AttendanceRecord.subject_id == payload.subject_id,
                AttendanceRecord.date == payload.date,
                AttendanceRecord.hour_slot == payload.hour_slot,
            )
            .first()
        )
        if existing:
            existing.status = entry.status
            existing.marked_by = user.id
        else:
            db.add(
                AttendanceRecord(
                    student_id=entry.student_id,
                    subject_id=payload.subject_id,
                    date=payload.date,
                    hour_slot=payload.hour_slot,
                    status=entry.status,
                    marked_by=user.id,
                )
            )
        saved += 1

    db.commit()
    return {
        "message": f"Saved attendance for {saved} student(s) in {subject.code} ({payload.date}, Hour {payload.hour_slot}).",
        "saved_count": saved,
    }


# ---------- Admin & Shared AI Endpoints ----------
@app.get("/api/admin/overview")
def admin_overview(
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    students = db.query(User).filter(User.role == "student").order_by(User.register_no).all()
    faculty = db.query(User).filter(User.role == "faculty").all()
    subjects = db.query(Subject).order_by(Subject.code).all()
    total_records = db.query(AttendanceRecord).count()

    student_summaries = []
    for st in students:
        att = get_student_attendance_summary(db, st.id)
        ml = get_student_ml_insights(db, st.id)
        student_summaries.append(
            {
                "id": st.id,
                "full_name": st.full_name,
                "register_no": st.register_no,
                "overall_pct": att["overall"]["percentage"],
                "status": att["overall"]["status"],
                "at_risk_subjects": att["at_risk_subjects_count"],
                "ml_risk": ml["overall"]["risk_level"],
                "predicted_sgpa": ml["overall"]["predicted_sgpa"],
            }
        )

    return {
        "admin": _serialize_user(user),
        "counts": {
            "students": len(students),
            "faculty": len(faculty),
            "subjects": len(subjects),
            "attendance_records": total_records,
        },
        "ai_stack": {
            "database": "MySQL-compatible SQLAlchemy ORM",
            "ml_and_dl": ml_engine.metadata(),
            "vector_db": vector_store.stats(),
        },
        "students": student_summaries,
        "announcements": get_recent_announcements(db, limit=10),
    }


@app.post("/api/announcements")
def create_announcement(
    payload: AnnouncementCreate,
    user: User = Depends(require_roles("admin", "faculty")),
    db: Session = Depends(get_db),
):
    ann = Announcement(
        title=payload.title.strip(),
        content=payload.content.strip(),
        category=payload.category.strip(),
        posted_by=user.id,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)

    # Immediately index into Vector Database for AI RAG retrieval
    vector_store.upsert_document(
        doc_id=f"announcement-{ann.id}",
        title=ann.title,
        category=f"Announcement - {ann.category}",
        content=ann.content,
    )

    return {
        "message": "Announcement published and indexed into Vector DB.",
        "announcement": {
            "id": ann.id,
            "title": ann.title,
            "content": ann.content,
            "category": ann.category,
            "posted_by": user.full_name,
            "created_at": ann.created_at.isoformat() if ann.created_at else datetime.now().isoformat(),
        },
    }


@app.post("/api/ai/chat")
async def ai_chat(
    payload: ChatRequest,
    auth_data: tuple[User, str] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user, _ = auth_data
    return await run_academic_agent(payload.message, db, user)


@app.get("/api/ai/vector-search")
def ai_vector_search(
    q: str = Query(..., min_length=2),
    top_k: int = Query(default=3, ge=1, le=10),
    auth_data: tuple[User, str] = Depends(get_current_user),
):
    return {
        "query": q,
        "stats": vector_store.stats(),
        "results": vector_store.search(q, top_k=top_k),
    }


@app.post("/api/ai/ml-predict")
def ai_ml_predict(
    payload: MLPredictRequest,
    auth_data: tuple[User, str] = Depends(get_current_user),
):
    return ml_engine.predict_student_outcome(
        attendance_pct=payload.attendance_pct,
        internal_avg_pct=payload.internal_avg_pct,
        recent_trend=payload.recent_trend,
        missed_streak=payload.missed_streak,
    )
