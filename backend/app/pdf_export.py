from datetime import datetime
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_attendance_pdf(user, attendance_summary: dict, ml_insights: dict) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom",
        parent=styles["Title"],
        fontSize=16,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "SubCustom",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "H2Custom",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=10,
        spaceAfter=6,
    )

    elements = []
    elements.append(
        Paragraph("St. George's College Aruvithura - AI AMS Report", title_style)
    )
    elements.append(
        Paragraph(
            f"Student: <b>{user.full_name}</b> | Admission No: <b>{user.admission_no}</b> | "
            f"Register No: <b>{user.register_no or user.username}</b> | "
            f"Department: {user.department} (Sem {user.semester or 6})<br/>"
            f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
            sub_style,
        )
    )

    overall = attendance_summary["overall"]
    ml_ov = ml_insights["overall"]
    summary_text = (
        f"<b>Overall Attendance:</b> {overall['percentage']}% "
        f"({overall['attended']}/{overall['total']} classes) &nbsp;|&nbsp; "
        f"<b>Status:</b> {overall['status']}<br/>"
        f"<b>ML Risk Classification:</b> {ml_ov['risk_level']} &nbsp;|&nbsp; "
        f"<b>Deep Learning Projected Final Score:</b> {ml_ov['predicted_final_percentage']}% "
        f"(Est. SGPA: {ml_ov['predicted_sgpa']})"
    )
    elements.append(Paragraph(summary_text, styles["Normal"]))
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("Subject-Wise Attendance & 75% Predictor", h2_style))
    table_data = [
        ["Code", "Subject", "Attended", "Total", "%", "Status", "75% Predictor"]
    ]
    for s in attendance_summary["subjects"]:
        predictor_col = (
            f"Need {s['classes_needed_for_75']} class(es)"
            if s["classes_needed_for_75"] > 0
            else f"Can skip {s['safe_classes_can_miss']}"
        )
        table_data.append(
            [
                s["code"],
                s["name"],
                str(s["attended"]),
                str(s["total"]),
                f"{s['percentage']}%",
                s["status"],
                predictor_col,
            ]
        )

    table = Table(table_data, colWidths=[52, 145, 50, 40, 48, 65, 95])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (2, 0), (4, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("AI Guidance Summary", h2_style))
    elements.append(Paragraph(overall["guidance"], styles["Normal"]))

    doc.build(elements)
    return buffer.getvalue()
