import json
import httpx
from sqlalchemy.orm import Session

from .config import settings
from .models import User
from .services import (
    get_recent_announcements,
    get_student_attendance_summary,
    get_student_marks_summary,
    get_student_ml_insights,
)
from .vector_store import vector_store


def _execute_tool(tool_name: str, db: Session, user: User, query: str) -> dict:
    """Execute one of the backend's structured academic tools."""
    target_student = user
    if user.role != "student":
        # Allow faculty/admin querying the agent to preview sample student Anjo Joyan
        sample = db.query(User).filter(User.role == "student").order_by(User.id).first()
        if sample:
            target_student = sample

    if tool_name == "get_attendance_summary":
        return get_student_attendance_summary(db, target_student.id)
    if tool_name == "get_marks_summary":
        return get_student_marks_summary(db, target_student.id)
    if tool_name == "predict_academic_risk_ml":
        return get_student_ml_insights(db, target_student.id)
    if tool_name == "search_college_knowledge_vector":
        return {"hits": vector_store.search(query, top_k=3)}
    if tool_name == "get_announcements":
        return {"announcements": get_recent_announcements(db, limit=5)}
    return {}


async def _try_external_llm(
    message: str, context_bundle: dict, user: User
) -> str | None:
    """If GEMINI_API_KEY or OPENAI_API_KEY is configured, synthesize a natural LLM reply over tool results."""
    system_prompt = (
        f"You are the AI Academic Agent for {settings.INSTITUTION}. "
        f"User: {user.full_name} (Role: {user.role}, Reg No: {user.register_no or 'N/A'}). "
        "Answer concisely and accurately ONLY using the verified database, ML, and Vector DB tool outputs provided below."
    )
    tool_json = json.dumps(context_bundle, default=str)[:6000]

    try:
        if settings.GEMINI_API_KEY:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={settings.GEMINI_API_KEY}"
            )
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {
                                "text": f"{system_prompt}\n\nTool Results:\n{tool_json}\n\nUser Question: {message}"
                            }
                        ],
                    }
                ]
            }
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]

        if settings.OPENAI_API_KEY:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={
                        "model": "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {
                                "role": "user",
                                "content": f"Tool Results:\n{tool_json}\n\nUser Question: {message}",
                            },
                        ],
                        "temperature": 0.2,
                    },
                )
                if resp.status_code == 200:
                    return resp.json()["choices"][0]["message"]["content"]
    except Exception:
        return None
    return None


async def run_academic_agent(message: str, db: Session, user: User) -> dict:
    q = message.lower()
    tools_used: list[str] = []
    context_bundle: dict = {}
    table_data: dict | None = None
    sources: list[dict] = []
    pdf_available = False

    # Intent & Function-Calling Router
    wants_attendance = any(
        k in q
        for k in [
            "attendance",
            "present",
            "absent",
            "75%",
            "75",
            "bunk",
            "skip",
            "miss",
            "shortage",
            "classes",
            "table",
            "report",
            "pdf",
        ]
    )
    wants_marks = any(
        k in q for k in ["mark", "score", "internal", "sgpa", "cgpa", "grade", "exam"]
    )
    wants_ml = any(
        k in q
        for k in [
            "predict",
            "risk",
            "ml",
            "deep learning",
            "neural",
            "forecast",
            "performance",
            "weak",
        ]
    )
    wants_policy_or_study = any(
        k in q
        for k in [
            "rule",
            "policy",
            "condonation",
            "study",
            "tip",
            "prepare",
            "linways",
            "improve",
            "how",
            "what is",
            "notice",
            "announcement",
        ]
    )

    if not any([wants_attendance, wants_marks, wants_ml, wants_policy_or_study]):
        wants_attendance = True
        wants_policy_or_study = True

    if wants_attendance:
        att = _execute_tool("get_attendance_summary", db, user, message)
        tools_used.append("get_attendance_summary(SQL)")
        context_bundle["attendance"] = att
        pdf_available = True

        # Check if filtering for low/at-risk subjects
        subjects = att["subjects"]
        if any(k in q for k in ["low", "risk", "shortage", "below", "critical", "weak"]):
            filtered = [s for s in subjects if s["percentage"] < 75.0]
            if filtered:
                subjects = filtered

        table_data = {
            "columns": ["Code", "Subject", "Attended/Total", "Percentage", "Status", "75% Predictor"],
            "rows": [
                [
                    s["code"],
                    s["name"],
                    f"{s['attended']}/{s['total']}",
                    f"{s['percentage']}%",
                    s["status"],
                    (
                        f"Attend next {s['classes_needed_for_75']}"
                        if s["classes_needed_for_75"] > 0
                        else f"Can skip {s['safe_classes_can_miss']}"
                    ),
                ]
                for s in subjects
            ],
        }

    if wants_marks:
        marks = _execute_tool("get_marks_summary", db, user, message)
        tools_used.append("get_marks_summary(SQL)")
        context_bundle["marks"] = marks
        if table_data is None:
            table_data = {
                "columns": ["Code", "Subject", "Internal Marks", "Percentage"],
                "rows": [
                    [
                        m["code"],
                        m["name"],
                        f"{m['obtained']} / {m['max_marks']}",
                        f"{m['percentage']}%",
                    ]
                    for m in marks["subjects"]
                ],
            }

    if wants_ml:
        ml_res = _execute_tool("predict_academic_risk_ml", db, user, message)
        tools_used.append("predict_academic_risk_ml(RandomForest + MLP Neural Net)")
        context_bundle["ml_predictions"] = ml_res
        if table_data is None:
            table_data = {
                "columns": ["Code", "Subject", "Attendance", "Internal", "ML Risk", "DL Projected %"],
                "rows": [
                    [
                        s["code"],
                        s["name"],
                        f"{s['attendance_pct']}%",
                        f"{s['internal_pct']}%",
                        s["risk_level"],
                        f"{s['predicted_final_percentage']}%",
                    ]
                    for s in ml_res["subjects"]
                ],
            }

    if wants_policy_or_study:
        vec = _execute_tool("search_college_knowledge_vector", db, user, message)
        tools_used.append("search_college_knowledge_vector(VectorDB)")
        sources = vec.get("hits", [])
        context_bundle["vector_rag_hits"] = sources

        if "announcement" in q or "notice" in q:
            ann = _execute_tool("get_announcements", db, user, message)
            tools_used.append("get_announcements(SQL)")
            context_bundle["announcements"] = ann

    # Try live LLM synthesis if configured; otherwise build crisp structured response
    llm_reply = await _try_external_llm(message, context_bundle, user)
    mode = "External LLM + Function Calling" if llm_reply else "Built-in Function-Calling Agent"

    if not llm_reply:
        parts = []
        if "attendance" in context_bundle:
            ov = context_bundle["attendance"]["overall"]
            low = [
                s
                for s in context_bundle["attendance"]["subjects"]
                if s["percentage"] < 75.0
            ]
            parts.append(
                f"Overall Attendance is **{ov['percentage']}%** ({ov['attended']}/{ov['total']} classes, Status: **{ov['status']}**)."
            )
            if low:
                low_desc = "; ".join(
                    f"{s['code']} {s['name']} ({s['percentage']}% -> attend next {s['classes_needed_for_75']} class(es))"
                    for s in low
                )
                parts.append(f"Subjects below 75%: {low_desc}.")
            else:
                parts.append("All subjects are currently at or above 75%.")

        if "marks" in context_bundle:
            mk = context_bundle["marks"]
            parts.append(
                f"Overall Internal Assessment score is **{mk['overall_internal_percentage']}%** across {len(mk['subjects'])} subjects."
            )

        if "ml_predictions" in context_bundle:
            ml_ov = context_bundle["ml_predictions"]["overall"]
            parts.append(
                f"ML Risk Classifier rates overall academic risk as **{ml_ov['risk_level']}** "
                f"(High-risk prob: {ml_ov['risk_probabilities']['high']}%), and the MLP Neural Network "
                f"forecasts **{ml_ov['predicted_final_percentage']}%** final score (Est. SGPA **{ml_ov['predicted_sgpa']}**)."
            )

        if sources:
            top = sources[0]
            parts.append(f"From College Knowledge Base ({top['title']}): {top['content']}")

        llm_reply = "\n\n".join(parts)

    return {
        "reply": llm_reply,
        "agent_mode": mode,
        "tools_used": tools_used,
        "table": table_data,
        "sources": sources,
        "pdf_export_available": pdf_available,
    }
