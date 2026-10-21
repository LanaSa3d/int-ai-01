# ruff: noqa: E501

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUTPUT = Path("output/pdf/INT-AI-01_Final_Completion_Report_2026-10-21.pdf")
NAVY = colors.HexColor("#0B2D45")
TEAL = colors.HexColor("#00A89D")
PALE = colors.HexColor("#EAF7F6")
INK = colors.HexColor("#243746")
MUTED = colors.HexColor("#607482")


def footer(canvas, document):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 14 * mm, A4[0], 14 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawString(16 * mm, A4[1] - 9 * mm, "INT-AI-01 / FINAL COMPLETION REPORT")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(16 * mm, 10 * mm, "Private internship work product - synthetic data only")
    canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {document.page}")
    canvas.restoreState()


styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=26, leading=31, textColor=NAVY, alignment=TA_CENTER, spaceAfter=10 * mm))
styles.add(ParagraphStyle(name="CoverSub", parent=styles["BodyText"], fontSize=13, leading=19, textColor=INK, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=NAVY, spaceAfter=6 * mm))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=TEAL, spaceBefore=4 * mm, spaceAfter=2 * mm))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontSize=10.2, leading=15, textColor=INK, spaceAfter=3 * mm))
styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontSize=8.5, leading=12, textColor=INK))


def table(rows, widths):
    result = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("LEADING", (0, 0), (-1, -1), 11),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B8C7CF")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return result


story = [Spacer(1, 42 * mm), Paragraph("INT-AI-01", styles["CoverTitle"]), Paragraph("Platform-Aware RAG Chatbot for APTWatch Services", styles["CoverSub"]), Spacer(1, 10 * mm), Paragraph("Final Completion Report", styles["CoverTitle"]), Paragraph("Prepared by Lana Saad<br/>Supervisor: Dr. Almuthanna Alageel<br/>October 21, 2026", styles["CoverSub"]), Spacer(1, 24 * mm), Paragraph("Local prototype using synthetic IMTITHAL and EMDAD documents only", styles["CoverSub"]), PageBreak()]

story += [Paragraph("Executive summary", styles["H1x"]), Paragraph("INT-AI-01 now provides the complete accepted local prototype: trusted Supabase authentication, platform and tenant isolation, four document formats, local Qwen embeddings and answers, filtered pgvector retrieval, Arabic and English responses, verified citations, controlled fallback, saved chat history, feedback, redacted audit events, administrator document lifecycle controls, evaluation, Docker delivery, and handover documentation.", styles["Bodyx"]), Paragraph("Latest verification", styles["H2x"]), table([
    ["Check", "Result"],
    ["Python tests", "69 passed; one third-party deprecation warning"],
    ["Ruff", "All checks passed"],
    ["mypy", "No issues in 34 source files"],
    ["React build", "Vite production build passed"],
    ["npm audit", "0 vulnerabilities"],
    ["Database lint", "No schema errors"],
    ["Live AI evaluation", "9 of 9 cases passed"],
    ["Docker services", "FastAPI and React healthy"],
    ["Document deletion", "Live upload, delete, absence, and audit check passed"],
], [55 * mm, 115 * mm]), Spacer(1, 6 * mm), Paragraph("Core design", styles["H2x"]), Paragraph("Supabase verifies identity. FastAPI checks trusted membership. PostgreSQL filters approved chunks before vector ranking. Ollama generates from authorized evidence only. FastAPI attaches citations from database metadata. The model never decides authorization.", styles["Bodyx"]), PageBreak()]

story += [Paragraph("Completed capability map", styles["H1x"]), table([
    ["Area", "Completed result"],
    ["Platforms", "Separate IMTITHAL and EMDAD configuration and fallback behavior"],
    ["Documents", "PDF, DOCX, TXT, and Markdown; 10 MB validation; Arabic and English metadata"],
    ["Retrieval", "700-word chunks, 100-word overlap, Top K 5, minimum similarity 0.45"],
    ["Security", "Verified token, platform/tenant/role scope, SQL filtering, RLS, prompt boundaries"],
    ["Answers", "Local qwen3:8b grounded generation, citations, controlled fallback"],
    ["Conversations", "Saved history, new chat, bounded six-message follow-up, scoped deletion"],
    ["Feedback", "Thumbs up/down and optional note on saved assistant messages"],
    ["Administration", "Upload, list, re-index, retire, and permanent delete"],
    ["Audit", "Append-only redacted answer, feedback, chat-delete, and document-delete events"],
    ["Delivery", "Docker images, Compose, health checks, setup and shutdown guides"],
], [44 * mm, 126 * mm]), Spacer(1, 6 * mm), Paragraph("Document lifecycle decision", styles["H2x"]), Paragraph("Retire is reversible and keeps history while excluding content from retrieval. Delete is permanent and removes the scoped database record, dependent chunks and versions, and private source files. Replace means uploading a new version; the system does not silently overwrite an existing version.", styles["Bodyx"]), PageBreak()]

story += [Paragraph("Evaluation and security evidence", styles["H1x"]), Paragraph("The repeatable live evaluation covers supported IMTITHAL and EMDAD questions, Arabic requests against English sources, wrong-platform fallback, unsupported fallback, direct prompt injection, unauthorized platform access, and cross-tenant denial. All nine cases passed after the final change.", styles["Bodyx"]), table([
    ["Security property", "How it is enforced"],
    ["Platform isolation", "Trusted URL scope and membership plus SQL platform filter"],
    ["Tenant isolation", "Trusted membership plus SQL tenant filter and RLS"],
    ["Role isolation", "Admin dependency and allowed-role filter"],
    ["Approved content only", "Approval status filter runs before similarity ordering"],
    ["Prompt injection resistance", "Question and documents are marked as untrusted data"],
    ["Citation integrity", "Application builds citations from retrieved records"],
    ["Audit privacy", "No full questions, answers, prompts, tokens, or document text"],
], [52 * mm, 118 * mm]), Spacer(1, 6 * mm), Paragraph("Evaluation interpretation", styles["H2x"]), Paragraph("The 0.45 threshold separates the tested supported Arabic case at 0.4878 from the wrong-platform case at 0.4224. This supports the current prototype setting but does not establish a production threshold. A larger human-reviewed bilingual dataset remains necessary before deployment.", styles["Bodyx"]), PageBreak()]

deliverables = [
    ("D001-D006", "Requirements, architecture, repository, API, chat UI, admin UI"),
    ("D007-D013", "Ingestion, pgvector, scoped retrieval, auth, bilingual prompts, Docker"),
    ("D014-D019", "Two synthetic knowledge bases, tests, dataset, evaluation and security reports"),
    ("D020-D024", "API, installation, administrator, user, and technical guides"),
    ("D025", "Final presentation and speaking guide"),
    ("D026", "Live demonstration already delivered; recording remains external evidence"),
    ("D027", "Sanitized final repository export"),
]
story += [Paragraph("Handover package", styles["H1x"]), Paragraph("The full mapping is in docs/deliverables-register.md. The repository contains every code, test, guide, and presentation artifact required for handover, with the already delivered live demonstration recorded as external evidence.", styles["Bodyx"]), table([["IDs", "Handover evidence"]] + [[item, detail] for item, detail in deliverables], [35 * mm, 135 * mm]), Spacer(1, 7 * mm), Paragraph("Important repository documents", styles["H2x"]), Paragraph("Start with README.md, docs/setup-guide.md, docs/architecture.md, docs/database-design.md, docs/api-guide.md, docs/security-controls.md, docs/evaluation-report.md, docs/security-test-report.md, docs/test-report.md, docs/technical-report.md, docs/known-limitations.md, and docs/deliverables-register.md.", styles["Bodyx"]), Paragraph("Run locally", styles["H2x"]), Paragraph("Start Supabase and Ollama first, then run docker compose up --build -d. Open the React interface at http://127.0.0.1:5174 and Swagger at http://127.0.0.1:8000/docs.", styles["Bodyx"]), PageBreak()]

story += [Paragraph("Known limits and next responsible work", styles["H1x"]), Paragraph("The accepted project is complete as a local internship prototype. It is not a production service. The following limits are deliberate and documented.", styles["Bodyx"]), table([
    ["Limit", "Reason or next action"],
    ["Synthetic data only", "Real APTWatch or customer data needs separate approval and controls"],
    ["No OCR", "Scanned PDFs without text remain unsupported"],
    ["No public deployment", "Production identity, network, backup, monitoring, and incident controls are not in scope"],
    ["No distributed rate limiter", "Select hosting architecture before implementing shared limits"],
    ["Small evaluation dataset", "Add approved Arabic sources and human relevance labels"],
    ["Host Ollama and Supabase", "Current laptop deployment reuses local models and persistent CLI volumes"],
    ["No optional retrieval layers", "Hybrid search and reranking require measured evidence first"],
], [48 * mm, 122 * mm]), Spacer(1, 9 * mm), Paragraph("Final status", styles["H2x"]), Paragraph("The implementation, automated checks, live evaluation, local services, database migrations, and handover documentation are ready. The final repository review confirmed that no credential or generated local account file is included in the tracked handover.", styles["Bodyx"])]

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
document = SimpleDocTemplate(str(OUTPUT), pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm, topMargin=22 * mm, bottomMargin=18 * mm, title="INT-AI-01 Final Completion Report", author="Lana Saad")
document.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUTPUT.resolve())
