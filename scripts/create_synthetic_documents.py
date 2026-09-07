from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

OUTPUT_DIRECTORY = Path("sample_data/documents")
PAGE_WIDTH, PAGE_HEIGHT = A4

PURPLE = colors.HexColor("#342C58")
LAVENDER = colors.HexColor("#EDE9FF")
INK = colors.HexColor("#25233A")
MUTED = colors.HexColor("#6E6884")
GREEN = colors.HexColor("#167A61")
PALE_GREEN = colors.HexColor("#E7F5F0")


def draw_page(canvas: object, document: BaseDocTemplate) -> None:
    page_canvas = canvas
    page_canvas.saveState()
    page_canvas.setFillColor(PURPLE)
    page_canvas.rect(0, PAGE_HEIGHT - 20 * mm, PAGE_WIDTH, 20 * mm, fill=1, stroke=0)
    page_canvas.setFillColor(colors.white)
    page_canvas.setFont("Helvetica-Bold", 8)
    page_canvas.drawString(18 * mm, PAGE_HEIGHT - 12 * mm, "INT-AI-01 / SYNTHETIC TEST DOCUMENT")
    page_canvas.setFillColor(MUTED)
    page_canvas.setFont("Helvetica", 8)
    page_canvas.drawString(18 * mm, 11 * mm, "Not official APTWatch product documentation")
    page_canvas.drawRightString(
        PAGE_WIDTH - 18 * mm,
        11 * mm,
        f"Page {document.page}",
    )
    page_canvas.restoreState()


def styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "cover_label": ParagraphStyle(
            "CoverLabel",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            textColor=GREEN,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=27,
            leading=33,
            textColor=PURPLE,
            alignment=TA_CENTER,
            spaceAfter=12,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["Normal"],
            fontSize=12,
            leading=18,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
        "heading": ParagraphStyle(
            "Heading",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=25,
            textColor=PURPLE,
            spaceAfter=12,
        ),
        "subheading": ParagraphStyle(
            "Subheading",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=INK,
            spaceBefore=10,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=INK,
            spaceAfter=7,
        ),
        "step": ParagraphStyle(
            "Step",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            leftIndent=7 * mm,
            firstLineIndent=-7 * mm,
            textColor=INK,
            spaceAfter=7,
        ),
        "note": ParagraphStyle(
            "Note",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=14,
            textColor=GREEN,
        ),
    }


def metadata_table(platform: str, module: str) -> Table:
    data = [
        ["Platform", platform, "Version", "1.0"],
        ["Module", module, "Language", "English"],
        ["Scope", "Synthetic Tenant A", "Status", "Approved for prototype testing"],
        [
            "Roles",
            "Platform User, Platform Administrator",
            "Classification",
            "Synthetic / Non-sensitive",
        ],
    ]
    table = Table(data, colWidths=[24 * mm, 52 * mm, 25 * mm, 58 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("BACKGROUND", (0, 0), (0, -1), LAVENDER),
                ("BACKGROUND", (2, 0), (2, -1), LAVENDER),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("TEXTCOLOR", (0, 0), (-1, -1), INK),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CDC7E3")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return table


def note_box(text: str, style: ParagraphStyle) -> Table:
    box = Table([[Paragraph(text, style)]], colWidths=[159 * mm])
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_GREEN),
                ("BOX", (0, 0), (-1, -1), 0.6, GREEN),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return box


def procedure_page(
    title: str,
    purpose: str,
    prerequisites: list[str],
    steps: list[str],
    result: str,
    unavailable: str,
    style: dict[str, ParagraphStyle],
) -> list[object]:
    content: list[object] = [
        Paragraph(title, style["heading"]),
        Paragraph("Purpose", style["subheading"]),
        Paragraph(purpose, style["body"]),
        Paragraph("Before you begin", style["subheading"]),
    ]
    content.extend(
        Paragraph(f"- {item}", style["body"])
        for item in prerequisites
    )
    content.append(Paragraph("Steps", style["subheading"]))
    content.extend(
        Paragraph(f"<b>{number}.</b> {step}", style["step"])
        for number, step in enumerate(steps, 1)
    )
    content.extend(
        [
            Paragraph("Expected result", style["subheading"]),
            note_box(result, style["note"]),
            Paragraph("If the action is unavailable", style["subheading"]),
            Paragraph(unavailable, style["body"]),
        ]
    )
    return content


def build_guide(
    output_path: Path,
    title: str,
    platform: str,
    module: str,
    procedures: list[dict[str, object]],
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    style = styles()
    document = BaseDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=25 * mm,
        rightMargin=25 * mm,
        topMargin=30 * mm,
        bottomMargin=22 * mm,
        title=title,
        author="INT-AI-01 Synthetic Test Data",
        subject="Non-sensitive fictional documentation for local RAG testing",
    )
    frame = Frame(
        document.leftMargin,
        document.bottomMargin,
        document.width,
        document.height,
        id="content",
    )
    document.addPageTemplates([PageTemplate(id="standard", frames=[frame], onPage=draw_page)])

    story: list[object] = [
        Spacer(1, 28 * mm),
        Paragraph("SYNTHETIC SAMPLE", style["cover_label"]),
        Paragraph(title, style["cover_title"]),
        Paragraph(
            "Created only for the INT-AI-01 local RAG prototype",
            style["cover_subtitle"],
        ),
        Spacer(1, 18 * mm),
        metadata_table(platform, module),
        Spacer(1, 15 * mm),
        note_box(
            "This guide is fictional and non-sensitive. It is not an official product manual, "
            "does not describe a production customer environment, and must not be treated as "
            "authoritative outside this prototype.",
            style["note"],
        ),
    ]

    for procedure in procedures:
        story.append(PageBreak())
        story.extend(procedure_page(style=style, **procedure))

    document.build(story)


def main() -> None:
    imtithal_procedures = [
        {
            "title": "Assigning a Control Owner",
            "purpose": (
                "Assign an authorized person to be responsible for a control record "
                "in the synthetic IMTITHAL workspace."
            ),
            "prerequisites": [
                "You are signed in to the correct tenant.",
                "Your role permits you to edit the control record.",
                "The intended owner is an active user in the same tenant.",
            ],
            "steps": [
                "Open <b>Governance</b>, then select <b>Controls</b>.",
                "Search for the required control and open its record.",
                "In the <b>Assignment</b> section, select <b>Assign Owner</b>.",
                "Choose an authorized user from the current tenant.",
                "Review the selected name and select <b>Save</b>.",
            ],
            "result": (
                "The selected owner appears in the Assignment section and the control "
                "record shows the status Assigned."
            ),
            "unavailable": (
                "Do not try to bypass the restriction. Ask a platform administrator to "
                "confirm your role and the selected user's tenant access."
            ),
        },
        {
            "title": "Uploading Control Evidence",
            "purpose": (
                "Attach a non-sensitive evidence file to a control record for review "
                "in the synthetic IMTITHAL workspace."
            ),
            "prerequisites": [
                "The evidence file contains no confidential or customer information.",
                "The control record belongs to your current tenant.",
            ],
            "steps": [
                "Open <b>Governance</b>, select <b>Controls</b>, and open the required control.",
                "Open the <b>Evidence</b> section and select <b>Add Evidence</b>.",
                "Choose the file and enter a short description.",
                "Select the evidence period and confirm the control reference.",
                "Select <b>Upload</b> and wait for the status to show Ready for Review.",
            ],
            "result": (
                "The evidence item appears under the control with its file name, "
                "description, period, and Ready for Review status."
            ),
            "unavailable": (
                "Confirm that your role allows evidence uploads and that the file is an "
                "allowed type. Contact a platform administrator if access is still blocked."
            ),
        },
    ]

    emdad_procedures = [
        {
            "title": "Creating a New Supplier",
            "purpose": (
                "Create a draft supplier record in the synthetic EMDAD procurement "
                "workspace."
            ),
            "prerequisites": [
                "You are working in the correct tenant.",
                "Your role permits supplier creation.",
                "The supplier reference is not already in use.",
            ],
            "steps": [
                "Open <b>Procurement</b>, then select <b>Suppliers</b>.",
                "Select <b>New Supplier</b>.",
                "Enter the legal name, supplier reference, country, and primary contact.",
                "Review the information and select <b>Save as Draft</b>.",
                "When the record is complete, select <b>Submit for Approval</b>.",
            ],
            "result": "The supplier appears in the supplier list with the status Pending Approval.",
            "unavailable": (
                "Do not reuse another tenant's supplier record. Ask a procurement "
                "administrator to confirm your role or check whether the reference "
                "already exists."
            ),
        },
        {
            "title": "Creating a Purchase Order",
            "purpose": (
                "Create a draft purchase order for an approved supplier in the synthetic "
                "EMDAD procurement workspace."
            ),
            "prerequisites": [
                "The supplier has Approved status in the current tenant.",
                "At least one product is available for ordering.",
            ],
            "steps": [
                "Open <b>Procurement</b>, then select <b>Purchase Orders</b>.",
                "Select <b>New Purchase Order</b> and choose an approved supplier.",
                "Add the required product, quantity, and requested delivery date.",
                "Review the order summary and select <b>Save as Draft</b>.",
                "Select <b>Submit for Approval</b> when the order is ready.",
            ],
            "result": (
                "The purchase order appears with a generated reference and the status "
                "Pending Approval."
            ),
            "unavailable": (
                "Check that the supplier is approved and that your role permits "
                "purchase-order creation. Contact a procurement administrator if needed."
            ),
        },
    ]

    build_guide(
        OUTPUT_DIRECTORY / "imtithal" / "synthetic_imtithal_controls_guide_v1.0.pdf",
        "Synthetic IMTITHAL Controls Guide",
        "IMTITHAL",
        "Governance / Controls",
        imtithal_procedures,
    )
    build_guide(
        OUTPUT_DIRECTORY / "emdad" / "synthetic_emdad_procurement_guide_v1.0.pdf",
        "Synthetic EMDAD Procurement Guide",
        "EMDAD",
        "Procurement",
        emdad_procedures,
    )


if __name__ == "__main__":
    main()
