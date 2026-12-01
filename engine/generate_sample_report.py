from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "sample_report.pdf"

INK = colors.HexColor("#17212f")
MUTED = colors.HexColor("#536174")
AMBER = colors.HexColor("#c46a13")
PALE = colors.HexColor("#f4f6f8")
LINE = colors.HexColor("#d5dbe3")
WHITE = colors.white

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="SampleTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=23,
    leading=27,
    textColor=INK,
    alignment=TA_LEFT,
    spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="SampleDeck",
    parent=styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=9.5,
    leading=13,
    textColor=AMBER,
    spaceAfter=10,
))
styles.add(ParagraphStyle(
    name="SampleHeading",
    parent=styles["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=11,
    leading=14,
    textColor=INK,
    spaceBefore=6,
    spaceAfter=4,
))
styles.add(ParagraphStyle(
    name="SampleBody",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=8,
    leading=10.5,
    textColor=MUTED,
    spaceAfter=4,
))
styles.add(ParagraphStyle(
    name="SampleSmall",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=7,
    leading=9,
    textColor=MUTED,
))
styles.add(ParagraphStyle(
    name="SampleTableHead",
    parent=styles["BodyText"],
    fontName="Helvetica-Bold",
    fontSize=7,
    leading=8.5,
    textColor=WHITE,
))
styles.add(ParagraphStyle(
    name="SampleTableCell",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=7,
    leading=8.8,
    textColor=INK,
))
styles.add(ParagraphStyle(
    name="SampleCallout",
    parent=styles["BodyText"],
    fontName="Helvetica-Bold",
    fontSize=7.8,
    leading=10.5,
    textColor=INK,
    backColor=PALE,
    borderColor=AMBER,
    borderWidth=1,
    borderPadding=7,
    spaceBefore=3,
    spaceAfter=6,
))


def para(text, style="SampleBody"):
    return Paragraph(text, styles[style])


def add_table(story, rows, widths):
    formatted = []
    for row_index, row in enumerate(rows):
        style = "SampleTableHead" if row_index == 0 else "SampleTableCell"
        formatted.append([para(str(cell), style) for cell in row])
    table = Table(formatted, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("BACKGROUND", (0, 1), (-1, -1), WHITE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE]),
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(table)
    story.append(Spacer(1, 6))


def add_bullets(story, items):
    for item in items:
        story.append(para(f"- {item}"))


def add_page(story, title, deck, intro=None):
    story.append(para(title, "SampleTitle"))
    story.append(para(deck.upper(), "SampleDeck"))
    if intro:
        story.append(para(intro))


def draw_page(canvas, doc):
    canvas.saveState()
    width, height = letter
    canvas.setStrokeColor(AMBER)
    canvas.setLineWidth(2)
    canvas.line(doc.leftMargin, height - 38, width - doc.rightMargin, height - 38)
    canvas.setFont("Helvetica-Bold", 7)
    canvas.setFillColor(INK)
    canvas.drawString(doc.leftMargin, height - 30, "LAMBOSPEC AI | LIMITED ILLUSTRATIVE SAMPLE")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(doc.leftMargin, 34, width - doc.rightMargin, 34)
    canvas.setFont("Helvetica", 6.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, 23, "Generic educational example - no real vehicle, records, inspection, or market data.")
    canvas.drawRightString(width - doc.rightMargin, 23, f"PAGE {doc.page} OF 6")
    canvas.restoreState()


def build():
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=letter,
        leftMargin=0.62 * inch,
        rightMargin=0.62 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.62 * inch,
        title="LamboSpec AI - Limited Illustrative Buyer Guide Sample",
        author="LamboSpec AI",
        subject="Generic educational example; not a vehicle-specific report",
    )
    story = []

    add_page(
        story,
        "Supercar Buyer Reference",
        "Limited illustrative sample | generic worksheet only",
        "This sample demonstrates a way to organize questions and evidence before a vehicle purchase. It contains no real listing, vehicle, inspection, valuation, or market research.",
    )
    story.append(para(
        "<b>All fields and scenarios are placeholders.</b> This file is a short preview, not the paid general buyer guide, "
        "a personalized report, or advice about a particular purchase.",
        "SampleCallout",
    ))
    story.append(para("Decision worksheet", "SampleHeading"))
    add_table(story, [
        ["Review area", "Sample status", "What a buyer should verify"],
        ["Vehicle identity", "Not supplied", "Match the vehicle, title, and seller documents in person."],
        ["Condition", "Not inspected", "Arrange an independent specialist inspection."],
        ["Price", "Not assessed", "Research current, comparable completed sales independently."],
        ["Purchase terms", "Not reviewed", "Read the written deposit, payment, delivery, and warranty terms."],
    ], [1.25 * inch, 1.15 * inch, 3.9 * inch])
    story.append(para("Use this preview to assess layout and approach", "SampleHeading"))
    add_bullets(story, [
        "Record the source and date for every important statement.",
        "Treat seller statements and photos as leads to verify, not proof.",
        "Keep unknown items marked unknown until checked.",
        "Do not rely on this sample to make an offer or transfer funds.",
    ])
    story.append(PageBreak())

    add_page(
        story,
        "Evidence Register",
        "Separate documented facts from statements and unknowns",
        "A useful review records who supplied each item, when it was checked, and what follow-up remains.",
    )
    add_table(story, [
        ["Evidence item", "Sample status", "Buyer follow-up"],
        ["Vehicle identity", "Not supplied", "Compare physical identifiers with ownership records."],
        ["Ownership / title", "Not checked", "Confirm seller authority and applicable title status."],
        ["Mileage history", "Not supplied", "Review dated service and inspection records for consistency."],
        ["Factory specification", "Not checked", "Compare original build documentation with equipment present."],
        ["Service history", "Not checked", "Ask issuing workshops to confirm records where possible."],
        ["Accident / repair history", "Not checked", "Arrange an independent physical review and check available records."],
        ["Diagnostic scan", "Not performed", "Ask a qualified technician to interpret the scan in context."],
    ], [1.5 * inch, 1.15 * inch, 3.65 * inch])
    story.append(para("Suggested evidence grades", "SampleHeading"))
    add_table(story, [
        ["Grade", "Meaning", "Example"],
        ["A", "Independently confirmed", "Information confirmed with its issuing source."],
        ["B", "Document supplied, not confirmed", "A seller-provided invoice awaiting verification."],
        ["C", "Statement or visual indication", "A verbal claim or listing photo."],
        ["U", "Unknown / not checked", "No supporting record is available."],
    ], [0.55 * inch, 1.8 * inch, 3.95 * inch])
    story.append(para(
        "A polished document does not make an unverified claim more reliable. Preserve the source and limitations.",
        "SampleCallout",
    ))
    story.append(PageBreak())

    add_page(
        story,
        "Comparable-Sale Worksheet",
        "Research independently; this sample contains no market figures",
        "Keep completed transactions separate from current asking prices. Compare only after confirming relevant details.",
    )
    add_table(story, [
        ["Source / date", "Configuration", "Condition / records", "Completed sale"],
        ["________________", "________________", "________________", "________________"],
        ["________________", "________________", "________________", "________________"],
        ["________________", "________________", "________________", "________________"],
        ["________________", "________________", "________________", "________________"],
    ], [1.25 * inch, 1.45 * inch, 2.0 * inch, 1.6 * inch])
    story.append(para("A defensible comparison process", "SampleHeading"))
    add_bullets(story, [
        "Use traceable, recent completed transactions with sufficiently similar configuration and condition.",
        "Record source, date, sale status, location, mileage, options, and known limitations.",
        "Keep asking prices separate from completed sale prices.",
        "Use written inspection findings and repair estimates; do not infer defects from a model name or photo.",
        "If the evidence is too thin, report the uncertainty rather than inventing a precise value.",
    ])
    story.append(para(
        "No prices, comparable sales, discounts, seller claims, or target offer are asserted in this sample.",
        "SampleCallout",
    ))
    story.append(PageBreak())

    add_page(
        story,
        "Independent Inspection Plan",
        "Ask for observations, measurements, context, and written findings",
        "Choose an independent technician with suitable experience and equipment for the specific vehicle under review.",
    )
    add_table(story, [
        ["Area", "Ask the technician to document", "Follow-up"],
        ["Engine / cooling", "Cold start, leaks, temperatures, service evidence, scan context", "Written findings"],
        ["Transmission / drive", "Road-test behavior, fault context, leaks, service records", "Explain concerns"],
        ["Brakes / tires", "Measured condition, tire age, wear pattern, applicable limits", "Estimate if needed"],
        ["Suspension / controls", "Operation, warnings, leaks, underbody evidence", "Test advertised features"],
        ["Body / structure", "Panel fit, paint readings, repair evidence, underbody", "Photos / report"],
        ["Electrical / modules", "Scan results, battery health, module faults, key count", "Interpret codes"],
    ], [1.15 * inch, 3.7 * inch, 1.45 * inch])
    story.append(para("Before the appointment", "SampleHeading"))
    add_bullets(story, [
        "Agree who pays, what is included, and whether access and road testing are allowed.",
        "Share available records and the seller's written description with the inspector.",
        "Ask for diagnostic codes with context, not only a list of code names.",
        "Request a written estimate for any finding before considering a price adjustment.",
    ])
    story.append(para(
        "A remote guide or listing photo cannot replace a hands-on inspection by a qualified professional.",
        "SampleCallout",
    ))
    story.append(PageBreak())

    add_page(
        story,
        "Documents and Purchase Terms",
        "Resolve identity, records, and written terms before sending funds",
    )
    add_table(story, [
        ["Document / item", "What to confirm", "Resolved?"],
        ["Seller authority", "Named owner or documented dealer authorization", "Yes / No / N/A"],
        ["Title / registration", "Status and jurisdiction-specific requirements", "Yes / No / N/A"],
        ["Build specification", "Advertised equipment matches reliable records", "Yes / No / N/A"],
        ["Service records", "Dates, mileage, work, and issuing source", "Yes / No / N/A"],
        ["Deposit terms", "Refund conditions, deadlines, and contingencies", "Yes / No / N/A"],
        ["Sale agreement", "Price, fees, included items, warranty, delivery", "Yes / No / N/A"],
    ], [1.3 * inch, 4.0 * inch, 1.0 * inch])
    story.append(para("Questions to resolve in writing", "SampleHeading"))
    add_bullets(story, [
        "Can the seller provide the records needed for independent verification?",
        "Can an independent inspection occur before a deposit becomes non-refundable?",
        "Who is responsible for taxes, transport, fees, and any agreed repair?",
        "What happens if documents or inspection findings differ from the listing?",
    ])
    story.append(para(
        "Do not transfer funds to a party whose identity or authority you have not independently confirmed.",
        "SampleCallout",
    ))
    story.append(PageBreak())

    add_page(
        story,
        "Decision and Handover",
        "Proceed only when evidence and written terms support your decision",
    )
    add_table(story, [
        ["Decision gate", "Pass condition", "If unresolved"],
        ["Identity", "Vehicle, seller, and documents agree", "Pause and verify independently."],
        ["Condition", "Inspection completed and findings understood", "Resolve concerns or reconsider."],
        ["Value", "Current evidence reviewed and limitations understood", "Do not rely on this sample for pricing."],
        ["Terms", "Deposit, payment, and delivery terms are written", "Do not send funds until clear."],
        ["Handover", "Title, keys, included items, and condition recorded", "Document discrepancies before acceptance."],
    ], [1.0 * inch, 3.0 * inch, 2.3 * inch])
    story.append(para("Handover checklist", "SampleHeading"))
    add_bullets(story, [
        "Match vehicle identity and odometer to the signed paperwork.",
        "Record condition, keys, accessories, and any agreed work.",
        "Keep the signed agreement, inspection report, invoices, and payment receipt.",
        "Document discrepancies before accepting delivery or releasing final funds.",
    ])
    story.append(para(
        "This six-page file is a limited generic sample only. It contains no vehicle-specific findings, market data, "
        "appraisal, inspection, or personalized recommendation. The paid LamboSpec deliverable is a separate general "
        "reference guide, not a buyer-specific report. Payment is verified server-side before that guide is emailed.",
        "SampleCallout",
    ))
    story.append(para(
        "Independent educational material; not affiliated with or endorsed by Automobili Lamborghini S.p.A.",
        "SampleSmall",
    ))

    doc.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    build()
