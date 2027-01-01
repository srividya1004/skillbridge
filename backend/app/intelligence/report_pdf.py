"""Generate comprehensive downloadable ATS evaluation PDF reports using ReportLab in memory."""
import io


def build_ats_pdf_report(ats_doc: dict, resume_name: str, user_name: str) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="SkillBridge ATS Evaluation Report")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("SkillBridge — ATS Evaluation Report", styles["Title"]))
    role_info = ats_doc.get("target_role") or "Not specified"
    story.append(
        Paragraph(
            f"Candidate: {user_name} | Resume: {resume_name} (v{ats_doc.get('resume_version', 1)}) | "
            f"Mode: {ats_doc.get('mode', 'general').replace('_', ' ').title()} | Target Role: {role_info}",
            styles["Normal"],
        )
    )
    story.append(
        Paragraph(
            f"Rubric Version: {ats_doc.get('rubric_version', '1.1.0')} | Total Score: <b>{ats_doc.get('total_score', 0)} / 100</b>",
            styles["Heading2"],
        )
    )
    if ats_doc.get("summary"):
        story.append(Paragraph(ats_doc["summary"], styles["Normal"]))
    story.append(Spacer(1, 10))

    table_data = [["Criterion", "Weight", "Fraction", "Points", "Evidence"]]
    for item in ats_doc.get("breakdown", []):
        table_data.append([
            item.get("label", ""),
            str(item.get("weight", 0)),
            f"{item.get('fraction', 0):.2f}",
            f"{item.get('points', 0):.2f}",
            item.get("evidence", "")[:70],
        ])

    tbl = Table(table_data, colWidths=[135, 45, 55, 50, 185])
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#063B65")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F8FC")]),
        ])
    )
    story.append(tbl)
    story.append(Spacer(1, 12))

    ach = ats_doc.get("achievement_analysis") or {}
    if ach:
        story.append(
            Paragraph(
                f"<b>Achievement Impact:</b> {ach.get('impact_bullets_count', 0)} quantified bullets out of "
                f"{ach.get('total_work_bullets', 0)} work/project bullets; {ach.get('action_verb_bullets', 0)} start with action verbs.",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 8))

    matched = ats_doc.get("matched_skills", [])
    missing = ats_doc.get("missing_skills", [])
    if matched:
        story.append(Paragraph(f"<b>Matched Skills:</b> {', '.join(matched)}", styles["Normal"]))
        story.append(Spacer(1, 4))
    if missing:
        story.append(Paragraph(f"<b>Missing / Un-evidenced Skills:</b> {', '.join(missing)}", styles["Normal"]))
        story.append(Spacer(1, 8))

    issues = ats_doc.get("issues", [])
    if issues:
        story.append(Paragraph("Potential ATS Issues", styles["Heading3"]))
        for iss in issues:
            story.append(Paragraph(f"• [{iss.get('severity', 'info').upper()}] {iss.get('section')}: {iss.get('message')} ({iss.get('evidence', '')})", styles["Normal"]))
        story.append(Spacer(1, 8))

    notes = ats_doc.get("readability_notes", [])
    if notes:
        story.append(Paragraph("Parsing & Readability Notes", styles["Heading3"]))
        for n in notes:
            story.append(Paragraph(f"• {n}", styles["Normal"]))

    doc.build(story)
    return buf.getvalue()
