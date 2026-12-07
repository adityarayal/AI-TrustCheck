"""PDF report generation for saved AI TrustCheck analysis records."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from models import AnalysisHistory


def generate_analysis_pdf(record: AnalysisHistory) -> BytesIO:
    """Build a downloadable PDF report for a user's saved analysis."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=48,
        rightMargin=48,
        topMargin=48,
        bottomMargin=48,
        title=f"AI TrustCheck Report #{record.id}",
    )

    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    heading_style = styles["Heading2"]
    body_style = styles["BodyText"]
    warning_style = ParagraphStyle(
        "WarningBox",
        parent=body_style,
        backColor=colors.HexColor("#FEF3C7"),
        borderColor=colors.HexColor("#D97706"),
        borderWidth=1,
        borderPadding=8,
        textColor=colors.HexColor("#78350F"),
    )

    analysis = record.parsed_result()
    mode_label = "Live Gemini Analysis" if record.analysis_mode == "live" else "Demo Mode (Sample Heuristic)"

    story = [
        Paragraph(f"AI TrustCheck &mdash; Analysis Report #{record.id}", title_style),
        Spacer(1, 8),
        Paragraph(
            f"<b>Date:</b> {escape(record.created_at.strftime('%Y-%m-%d %H:%M UTC'))} &nbsp;|&nbsp; "
            f"<b>Mode:</b> {escape(mode_label)} &nbsp;|&nbsp; "
            f"<b>Assessment:</b> {escape(record.overall_assessment)}",
            body_style,
        ),
        Spacer(1, 10),
        Paragraph(
            "<b>Important Notice:</b> "
            + escape(
                analysis.get(
                    "general_warning",
                    "This report is AI-generated or heuristic-based and may contain errors. "
                    "It is not proof of accuracy; verify key claims with reliable primary sources.",
                )
            ),
            warning_style,
        ),
        Spacer(1, 14),
        Paragraph("Summary", heading_style),
        Paragraph(escape(str(analysis.get("summary", "No summary provided."))), body_style),
        Spacer(1, 12),
    ]

    if record.original_prompt:
        story.extend(
            [
                Paragraph("Original Prompt", heading_style),
                Paragraph(escape(record.original_prompt), body_style),
                Spacer(1, 10),
            ]
        )

    story.extend(
        [
            Paragraph("Submitted AI Response", heading_style),
            Paragraph(escape(record.ai_response), body_style),
            Spacer(1, 12),
            Paragraph("Claim-by-Claim Findings", heading_style),
        ]
    )

    issues = analysis.get("potential_issues") or []
    if issues:
        for idx, issue in enumerate(issues, start=1):
            claim = escape(str(issue.get("claim", "")))
            issue_type = escape(str(issue.get("issue_type", "Needs Verification")))
            uncertainty = escape(str(issue.get("uncertainty", "Unverified")))
            explanation = escape(str(issue.get("explanation", "")))
            method = escape(str(issue.get("verification_method", "")))
            story.append(
                Paragraph(
                    f"<b>{idx}. [{issue_type}]</b> ({uncertainty})<br/>"
                    f"<i>Claim:</i> \"{claim}\"<br/>"
                    f"<i>Why it needs review:</i> {explanation}<br/>"
                    f"<i>Suggested verification:</i> {method}",
                    body_style,
                )
            )
            story.append(Spacer(1, 8))
    else:
        story.append(Paragraph("No individual claim warnings recorded.", body_style))
        story.append(Spacer(1, 8))

    for section_title, key in [
        ("Unsupported Claims", "unsupported_claims"),
        ("Statements to Verify", "statements_to_verify"),
        ("Missing Context", "missing_context"),
        ("Suggested Verification Steps", "suggested_verification_steps"),
    ]:
        items = analysis.get(key) or []
        if items:
            story.append(Paragraph(section_title, heading_style))
            for item in items:
                story.append(Paragraph(f"&bull; {escape(str(item))}", body_style))
            story.append(Spacer(1, 8))

    doc.build(story)
    buffer.seek(0)
    return buffer
