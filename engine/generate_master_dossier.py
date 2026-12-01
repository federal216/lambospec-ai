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
OUTPUT = ROOT / "lib" / "pdfs" / "LamboSpec_10Page_Master_Dossier.pdf"

INK = colors.HexColor("#17212f")
MUTED = colors.HexColor("#536174")
AMBER = colors.HexColor("#c46a13")
PALE = colors.HexColor("#f4f6f8")
LINE = colors.HexColor("#d5dbe3")
WHITE = colors.white

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="GuideTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=25,
    leading=29,
    textColor=INK,
    alignment=TA_LEFT,
    spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="GuideDeck",
    parent=styles["Normal"],
    fontName="Helvetica-Bold",
    fontSize=10,
    leading=14,
    textColor=AMBER,
    spaceAfter=12,
))
styles.add(ParagraphStyle(
    name="GuideHeading",
    parent=styles["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=12,
    leading=15,
    textColor=INK,
    spaceBefore=8,
    spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="GuideBody",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=8.5,
    leading=12,
    textColor=MUTED,
    spaceAfter=6,
))
styles.add(ParagraphStyle(
    name="GuideSmall",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=7.5,
    leading=10,
    textColor=MUTED,
))
styles.add(ParagraphStyle(
    name="GuideTableHead",
    parent=styles["BodyText"],
    fontName="Helvetica-Bold",
    fontSize=7.5,
    leading=9.5,
    textColor=WHITE,
))
styles.add(ParagraphStyle(
    name="GuideTableCell",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=7.5,
    leading=10,
    textColor=INK,
))
styles.add(ParagraphStyle(
    name="GuideCallout",
    parent=styles["BodyText"],
    fontName="Helvetica-Bold",
    fontSize=8.5,
    leading=12,
    textColor=INK,
    backColor=PALE,
    borderColor=AMBER,
    borderWidth=1,
    borderPadding=8,
    spaceBefore=4,
    spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="GuideCenter",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=8,
    leading=11,
    textColor=MUTED,
    alignment=TA_CENTER,
))


def para(text, style="GuideBody"):
    return Paragraph(text, styles[style])


def add_table(story, rows, widths):
    formatted = []
    for row_index, row in enumerate(rows):
        style = "GuideTableHead" if row_index == 0 else "GuideTableCell"
        formatted.append([para(str(cell), style) for cell in row])
    table = Table(formatted, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("BACKGROUND", (0, 1), (-1, -1), WHITE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE]),
        ("GRID", (0, 0), (-1, -1), 0.45, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(table)
    story.append(Spacer(1, 8))


def add_bullets(story, items):
    for item in items:
        story.append(para(f"- {item}", "GuideBody"))


def add_page(story, title, deck, intro=None):
    story.append(para(title, "GuideTitle"))
    story.append(para(deck.upper(), "GuideDeck"))
    if intro:
        story.append(para(intro))


def draw_page(canvas, doc):
    canvas.saveState()
    width, height = letter
    canvas.setStrokeColor(AMBER)
    canvas.setLineWidth(2)
    canvas.line(doc.leftMargin, height - 38, width - doc.rightMargin, height - 38)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.setFillColor(INK)
    canvas.drawString(doc.leftMargin, height - 30, "LAMBOSPEC AI | GENERAL BUYER REFERENCE")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(doc.leftMargin, 34, width - doc.rightMargin, 34)
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, 23, "General information only - not an inspection, appraisal, or vehicle-specific finding.")
    canvas.drawRightString(width - doc.rightMargin, 23, f"PAGE {doc.page} OF 10")
    canvas.restoreState()


def build():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=letter,
        leftMargin=0.62 * inch,
        rightMargin=0.62 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.62 * inch,
        title="LamboSpec AI - General Lamborghini Buyer Reference",
        author="LamboSpec AI",
        subject="General inspection and negotiation reference guide",
    )
    story = []

    add_page(
        story,
        "Lamborghini Buyer Reference Guide",
        "A ten-page framework for organizing your own inspection and research",
        "Use this guide to prepare questions, record evidence, and plan next steps when considering a used Lamborghini.",
    )
    story.append(para(
        "<b>Scope:</b> This is general reference material. It is the same guide for every buyer and is not generated "
        "from a VIN, listing, photo, vehicle year, mileage, selected options, or live market data.",
        "GuideCallout",
    ))
    story.append(para("How to use this guide", "GuideHeading"))
    add_bullets(story, [
        "Record the source and date for every important statement.",
        "Treat seller statements and photos as leads to verify, not proof of condition.",
        "Have an independent Lamborghini-qualified technician inspect the actual vehicle.",
        "Use recent, comparable completed sales and written repair estimates before discussing price.",
        "Pause if the seller will not allow reasonable document review or independent inspection.",
    ])
    story.append(para("Buyer and vehicle worksheet", "GuideHeading"))
    add_table(story, [
        ["Field", "Complete before relying on any conclusion"],
        ["Vehicle / model", "____________________________________________________________"],
        ["VIN (record privately)", "____________________________________________________________"],
        ["Seller / listing reference", "____________________________________________________________"],
        ["Date and location", "____________________________________________________________"],
        ["Buyer notes", "____________________________________________________________"],
    ], [1.65 * inch, 4.65 * inch])
    story.append(para(
        "No vehicle has been inspected for this guide. Blank fields are intentional; do not treat them as verified findings.",
        "GuideSmall",
    ))
    story.append(PageBreak())

    add_page(story, "Evidence Log", "Separate what is known from what still needs checking",
             "A useful review makes its evidence trail visible. Keep original documents and note who supplied them.")
    add_table(story, [
        ["Item", "Status", "Source / date / follow-up"],
        ["VIN and identity", "Unknown", "________________________________________"],
        ["Ownership and title", "Unknown", "________________________________________"],
        ["Mileage records", "Unknown", "________________________________________"],
        ["Build sheet / options", "Unknown", "________________________________________"],
        ["Service invoices", "Unknown", "________________________________________"],
        ["Accident / repair history", "Unknown", "________________________________________"],
        ["Diagnostic scan", "Not performed", "________________________________________"],
        ["Independent inspection", "Not performed", "________________________________________"],
    ], [1.55 * inch, 1.2 * inch, 3.55 * inch])
    story.append(para("Suggested evidence grades", "GuideHeading"))
    add_table(story, [
        ["Grade", "Meaning", "Example"],
        ["A", "Independently confirmed", "Record confirmed with issuing shop or official source"],
        ["B", "Document supplied, not confirmed", "Seller-provided service invoice"],
        ["C", "Statement or visual indication", "Verbal description or listing photo"],
        ["U", "Unknown / not checked", "No supporting record available"],
    ], [0.65 * inch, 1.65 * inch, 4.0 * inch])
    story.append(para(
        "Do not upgrade a claim's evidence grade merely because it appears in a polished listing or report.",
        "GuideCallout",
    ))
    story.append(PageBreak())

    add_page(story, "Identity, Title, and Documents", "Resolve paperwork questions before paying a deposit")
    add_table(story, [
        ["Check", "What to compare", "Resolved?"],
        ["VIN identity", "Vehicle stamp, dashboard plate, title, service invoices", "Yes / No / N/A"],
        ["Seller authority", "Named owner or documented dealer authorization", "Yes / No / N/A"],
        ["Title status", "Liens, jurisdiction, salvage / import status where applicable", "Yes / No / N/A"],
        ["Mileage trail", "Dated inspections, invoices, and ownership records", "Yes / No / N/A"],
        ["Factory specification", "Build documentation against physical equipment", "Yes / No / N/A"],
        ["Open campaigns", "Ask an authorized service center to check the VIN", "Yes / No / N/A"],
    ], [1.15 * inch, 4.25 * inch, 0.9 * inch])
    story.append(para("Questions to ask", "GuideHeading"))
    add_bullets(story, [
        "Can the seller provide the VIN and ownership evidence before a deposit?",
        "Can the service history be confirmed directly with the issuing workshop?",
        "Are any import, title, finance, or registration matters unresolved?",
        "Are every included option, key, accessory, and warranty term listed in the sale contract?",
    ])
    story.append(para(
        "If documents conflict, stop and resolve the discrepancy through an appropriate independent or official source.",
        "GuideCallout",
    ))
    story.append(PageBreak())

    add_page(story, "Independent Inspection Plan", "Ask for measured results, context, and written findings",
             "Choose an independent specialist with suitable model knowledge and diagnostic equipment.")
    add_table(story, [
        ["Area", "Request the technician to document", "Follow-up"],
        ["Engine / cooling", "Cold start, leaks, temperatures, service evidence, scan context", "Written findings"],
        ["Transmission / AWD", "Road-test behavior, faults, leaks, service evidence", "Written findings"],
        ["Brakes / tires", "Measured condition, tire age, wear pattern, applicable limits", "Estimate if needed"],
        ["Suspension / lift", "Operation, ride height, warnings, underbody evidence", "Test options"],
        ["Body / structure", "Panel fit, paint readings, repair evidence, underbody", "Photos / report"],
        ["Electrical / modules", "Full scan, battery health, module faults, key count", "Explain codes"],
    ], [1.15 * inch, 3.7 * inch, 1.45 * inch])
    story.append(para("Before the appointment", "GuideHeading"))
    add_bullets(story, [
        "Agree in writing who pays, what is included, and whether the seller will allow a road test.",
        "Request a cold vehicle where appropriate and bring the listing and service records.",
        "Ask for fault codes with freeze-frame or contextual data, not just a list of code names.",
        "Obtain written estimates from the shop; costs depend on diagnosis, parts, labor, and location.",
    ])
    story.append(PageBreak())

    add_page(story, "Options and Equipment", "Confirm advertised equipment using documents and an in-person test")
    add_table(story, [
        ["Equipment / feature", "Evidence to request", "Test / note"],
        ["Front axle lift", "Build sheet / window sticker", "Operate it; inspect for warnings"],
        ["Brakes", "Service records and technician measurements", "Ask for condition report"],
        ["Exhaust", "Build sheet and current configuration", "Check operation and local compliance"],
        ["Suspension", "Build information and repair history", "Inspect for leaks and warning messages"],
        ["Interior / carbon trim", "Original specification and repair records", "Check condition and fit"],
        ["Keys / accessories", "Sale inventory and handover list", "Count and record at delivery"],
    ], [1.45 * inch, 2.85 * inch, 2.0 * inch])
    story.append(para("Do not assume a universal dollar adjustment", "GuideHeading"))
    story.append(para(
        "An option's effect on price varies with model, year, specification, condition, location, and buyer demand. "
        "Verify equipment first, then compare similar completed transactions. Treat any generic calculator or rule "
        "of thumb as an example only.",
    ))
    story.append(para(
        "Record the document or direct observation supporting each option. If the evidence is incomplete, mark it unknown "
        "and ask the seller or technician to resolve it before making a price adjustment.",
        "GuideCallout",
    ))
    story.append(PageBreak())

    add_page(story, "Service and Condition Record", "Use invoices and inspection findings, not model reputation alone")
    add_table(story, [
        ["Date / mileage", "Work or finding", "Source", "Next step"],
        ["____________", "________________________", "____________", "________________"],
        ["____________", "________________________", "____________", "________________"],
        ["____________", "________________________", "____________", "________________"],
        ["____________", "________________________", "____________", "________________"],
        ["____________", "________________________", "____________", "________________"],
        ["____________", "________________________", "____________", "________________"],
    ], [1.05 * inch, 2.3 * inch, 1.25 * inch, 1.7 * inch])
    story.append(para("Review points", "GuideHeading"))
    add_bullets(story, [
        "Compare service dates and mileage across invoices, inspection records, and seller statements.",
        "Ask the specialist which maintenance is due now and what evidence supports that conclusion.",
        "Separate observed condition from likely future maintenance; obtain estimates before pricing either.",
        "Record unresolved warning lights, fluid leaks, noises, or inconsistent readings and require a diagnosis.",
        "Do not infer a defect, remaining life, or repair cost from a model name or photograph alone.",
    ])
    story.append(PageBreak())

    add_page(story, "Comparable-Sale Worksheet", "Build a traceable comparison set before estimating value",
             "Record completed sales separately from asking prices. Note the source, date, and limits of each comparison.")
    add_table(story, [
        ["Source / date", "Model / year / miles", "Condition / options", "Sale price"],
        ["________________", "____________________", "____________________", "____________"],
        ["________________", "____________________", "____________________", "____________"],
        ["________________", "____________________", "____________________", "____________"],
        ["________________", "____________________", "____________________", "____________"],
    ], [1.25 * inch, 1.65 * inch, 2.05 * inch, 1.35 * inch])
    story.append(para("Normalize comparisons", "GuideHeading"))
    add_bullets(story, [
        "Match generation, body style, drivetrain, year, mileage, and material options where possible.",
        "Record sale location, date, buyer premium, warranty, and whether the transaction actually closed.",
        "Adjust only for documented differences and explain the method; do not double-count a defect.",
        "If the data is sparse or inconsistent, report a broad range or state that no reliable range is available.",
    ])
    story.append(para(
        "No comparable sales or market value are supplied in this guide. Enter only independently traceable evidence.",
        "GuideCallout",
    ))
    story.append(PageBreak())

    add_page(story, "Offer Worksheet", "Keep price, repair estimates, and transaction costs separate")
    add_table(story, [
        ["Line item", "Amount / reference", "Evidence"],
        ["Seller asking price", "____________________", "Written offer"],
        ["Comparable-sale range", "____________________", "Dated sales records"],
        ["Inspection repairs", "____________________", "Written shop estimate"],
        ["Tax / transport / fees", "____________________", "Provider / jurisdiction quote"],
        ["Warranty or condition terms", "____________________", "Contract wording"],
        ["Buyer offer range", "____________________", "Your documented calculation"],
    ], [1.65 * inch, 1.75 * inch, 2.9 * inch])
    story.append(para("Calculation discipline", "GuideHeading"))
    add_bullets(story, [
        "Start from a comparable-sale range, not a generic percentage of asking price.",
        "Subtract only supported repair or equipment adjustments, using written estimates.",
        "Include all fees and taxes in the total cost to the buyer.",
        "Keep assumptions visible and use a range when the evidence is uncertain.",
    ])
    story.append(para(
        "This worksheet contains no pre-filled market price, discount target, repair amount, or recommendation.",
        "GuideCallout",
    ))
    story.append(PageBreak())

    add_page(story, "Negotiation and Contract Checklist", "Be specific, factual, and conditional on evidence")
    story.append(para("Neutral message template", "GuideHeading"))
    story.append(para(
        "\"I am interested, subject to confirming the VIN and documents and completing an independent inspection. "
        "Please provide the service invoices, build specification, title information, and written sale terms. "
        "After reviewing the inspection findings and comparable sales, I will respond with any questions or offer.\"",
        "GuideCallout",
    ))
    add_table(story, [
        ["If you find", "Practical next step"],
        ["A document mismatch", "Pause and verify with the issuing source."],
        ["A repair issue", "Request diagnosis and a written estimate."],
        ["An equipment discrepancy", "Confirm build data and amend the contract inventory."],
        ["A title or ownership concern", "Do not transfer funds until resolved."],
        ["No material issue", "Confirm warranty, exclusions, delivery, and handover terms."],
    ], [2.0 * inch, 4.3 * inch])
    story.append(para("Contract points to confirm", "GuideHeading"))
    add_bullets(story, [
        "Exact vehicle identity, included equipment, condition representations, and title status.",
        "Deposit amount, refundability, inspection deadline, and what happens if findings are material.",
        "Payment recipient, delivery method, insurance, taxes, and transfer of ownership.",
        "Warranty, exclusions, keys, accessories, and signed handover record.",
    ])
    story.append(PageBreak())

    add_page(story, "Decision and Handover", "Proceed only when documents, inspection, value, and terms align")
    add_table(story, [
        ["Gate", "Pass condition", "Status"],
        ["Identity", "VIN, seller authority, and documents agree", "Pass / Hold"],
        ["Condition", "Independent inspection completed and understood", "Pass / Hold"],
        ["Value", "Current comparable sales and total cost reviewed", "Pass / Hold"],
        ["Terms", "Deposit, payment, warranty, and delivery are written", "Pass / Hold"],
        ["Handover", "Title, keys, equipment, and condition recorded", "Pass / Hold"],
    ], [1.0 * inch, 4.35 * inch, 0.95 * inch])
    story.append(para("At handover", "GuideHeading"))
    add_bullets(story, [
        "Match the VIN and odometer to the signed paperwork.",
        "Photograph the vehicle, keys, included equipment, and any agreed repair work.",
        "Keep the signed contract, payment receipt, inspection report, and service records together.",
        "Document any discrepancy before accepting delivery or releasing final funds.",
    ])
    story.append(para(
        "Important limitation: This guide is educational reference material only. It is not a certified appraisal, "
        "mechanical inspection, diagnosis, legal opinion, or guarantee of value, reliability, or savings. Use an "
        "independent qualified technician and current market evidence for the specific vehicle. LamboSpec AI is not "
        "affiliated with or endorsed by Automobili Lamborghini S.p.A.",
        "GuideCallout",
    ))
    story.append(Spacer(1, 8))
    story.append(para("End of 10-page general reference guide", "GuideCenter"))

    doc.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    build()
