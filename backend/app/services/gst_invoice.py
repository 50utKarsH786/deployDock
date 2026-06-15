"""GST-compliant invoice computation + PDF generator.

India GST rules implemented:
- Tax-inclusive pricing (configurable): displayed amount already contains GST.
- Intra-state (same as COMPANY_STATE) → CGST + SGST (each at half of GST rate).
- Inter-state → IGST (full GST rate).
- Each line uses an HSN/SAC code.
- Invoice number format: DD/YYYY-YY/NNNN (sequential, year prefixed).
"""
import io
import os
from datetime import datetime, timezone
from typing import Dict, Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether,
)


def _flag(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes")


def _money(n: float) -> str:
    return f"₹{n:,.2f}"


def compute_tax(amount: float, place_of_supply_state: Optional[str] = None) -> Dict:
    """Given a final billed amount, return GST breakdown.

    place_of_supply_state: usually the customer's state. If equal to COMPANY_STATE → CGST+SGST,
    else → IGST. If unknown, defaults to intra-state.
    """
    rate = float(os.environ.get("GST_RATE", "0.18"))
    inclusive = _flag("GST_INCLUSIVE", True)
    company_state = os.environ.get("COMPANY_STATE", "Karnataka")
    inter_state = bool(place_of_supply_state and place_of_supply_state.strip().lower() != company_state.strip().lower())

    if inclusive:
        # amount = taxable + tax → taxable = amount / (1 + rate)
        taxable = round(amount / (1 + rate), 2)
        total_tax = round(amount - taxable, 2)
        gross = round(amount, 2)
    else:
        taxable = round(amount, 2)
        total_tax = round(amount * rate, 2)
        gross = round(amount + total_tax, 2)

    if inter_state:
        igst = total_tax
        cgst = sgst = 0.0
    else:
        cgst = round(total_tax / 2, 2)
        sgst = round(total_tax - cgst, 2)  # ensure sum equals total_tax
        igst = 0.0

    return {
        "taxable": taxable,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "tax_total": round(cgst + sgst + igst, 2),
        "gross": gross,
        "rate": rate,
        "inclusive": inclusive,
        "inter_state": inter_state,
    }


def build_invoice_number(seq: int) -> str:
    now = datetime.now(timezone.utc)
    fy_start = now.year if now.month >= 4 else now.year - 1
    fy_end = (fy_start + 1) % 100
    return f"DD/{fy_start}-{fy_end:02d}/{seq:04d}"


def hsn_for_type(invoice_type: str) -> str:
    if invoice_type == "subscription":
        return os.environ.get("HSN_SUBSCRIPTION", "998314")
    if invoice_type == "domain":
        return os.environ.get("HSN_DOMAIN", "998414")
    return "998314"


def _h(text, size=14, color=colors.HexColor("#0a0a0a"), bold=True):
    style = ParagraphStyle("h", fontName="Helvetica-Bold" if bold else "Helvetica",
                           fontSize=size, textColor=color, leading=size * 1.2)
    return Paragraph(text, style)


def generate_invoice_pdf(invoice: Dict, user: Dict) -> bytes:
    """invoice: deploydock invoice dict (with `amount`, `description`, `type`, ...).
    user: customer dict (name, email, optional billing_state, gstin)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm,
                            title=f"Invoice {invoice.get('number', invoice.get('id', ''))}")

    place_of_supply = (user.get("billing_state") or "").strip() or os.environ.get("COMPANY_STATE", "Karnataka")
    tax = compute_tax(float(invoice["amount"]), place_of_supply)
    hsn = hsn_for_type(invoice.get("type", "subscription"))

    story = []

    # Header
    story.append(_h("TAX INVOICE", 18))
    story.append(Spacer(1, 4 * mm))

    company_block = [
        [_h(os.environ.get("COMPANY_NAME", "DeployDock Labs Pvt Ltd"), 11),
         _h(f"Invoice #: {invoice.get('number') or invoice['id'][:8].upper()}", 10, colors.HexColor("#404040"))],
        [Paragraph(os.environ.get("COMPANY_ADDRESS", "").replace(", ", "<br/>"),
                   ParagraphStyle("addr", fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#404040"), leading=12)),
         Paragraph(
             f"Date: {datetime.fromisoformat(invoice['created_at']).strftime('%d %b %Y')}<br/>"
             f"Status: {invoice.get('status', 'paid').upper()}<br/>"
             f"Place of supply: {place_of_supply} (state code {os.environ.get('COMPANY_STATE_CODE', '29')})",
             ParagraphStyle("meta", fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#404040"), leading=12)),
         ],
    ]
    gstin = os.environ.get("COMPANY_GSTIN", "").strip()
    if gstin:
        company_block[1][0] = Paragraph(
            os.environ.get("COMPANY_ADDRESS", "").replace(", ", "<br/>") + f"<br/><b>GSTIN: {gstin}</b>",
            ParagraphStyle("addr", fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#404040"), leading=12))
    t = Table(company_block, colWidths=[90 * mm, 80 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(t)
    story.append(Spacer(1, 6 * mm))

    # Bill to
    story.append(_h("BILL TO", 9, colors.HexColor("#737373")))
    bill_to_lines = [user.get("name", ""), user.get("email", "")]
    if user.get("gstin"):
        bill_to_lines.append(f"GSTIN: {user['gstin']}")
    bill_to_html = "<br/>".join(bill_to_lines)
    story.append(Paragraph(bill_to_html, ParagraphStyle(
        "bt", fontName="Helvetica", fontSize=10, leading=14)))
    story.append(Spacer(1, 6 * mm))

    # Line items table
    header = ["#", "Description", "HSN/SAC", "Qty", "Rate (₹)", "Amount (₹)"]
    rate_per_unit = tax["taxable"]
    rows = [
        header,
        ["1", invoice["description"], hsn, "1", f"{rate_per_unit:,.2f}", f"{rate_per_unit:,.2f}"],
    ]
    line_table = Table(rows, colWidths=[10 * mm, 70 * mm, 22 * mm, 14 * mm, 27 * mm, 27 * mm])
    line_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0a0a0a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (2, 0), (2, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#e5e5e5")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(line_table)
    story.append(Spacer(1, 4 * mm))

    # Totals
    tot_rows = [
        ["Taxable value", _money(tax["taxable"])],
    ]
    if tax["inter_state"]:
        tot_rows.append([f"IGST @ {tax['rate']*100:.0f}%", _money(tax["igst"])])
    else:
        tot_rows.append([f"CGST @ {tax['rate']*50:.0f}%", _money(tax["cgst"])])
        tot_rows.append([f"SGST @ {tax['rate']*50:.0f}%", _money(tax["sgst"])])
    tot_rows.append(["Total tax", _money(tax["tax_total"])])
    tot_rows.append(["Grand total (INR)", _money(tax["gross"])])

    tot_table = Table(tot_rows, colWidths=[120 * mm, 40 * mm], hAlign="RIGHT")
    tot_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -2), "Helvetica"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEABOVE", (0, -1), (-1, -1), 1.2, colors.HexColor("#0a0a0a")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tot_table)
    story.append(Spacer(1, 8 * mm))

    # Amount in words
    story.append(Paragraph(
        f"<b>Amount in words:</b> {_amount_in_words(tax['gross'])} only.",
        ParagraphStyle("words", fontName="Helvetica-Oblique", fontSize=9, textColor=colors.HexColor("#404040"))))
    story.append(Spacer(1, 4 * mm))

    # Notes / footer
    pay_method = invoice.get("payment_method") or "Razorpay"
    notes = [
        f"Payment method: {pay_method}",
        f"Reference: {invoice.get('payment_id') or invoice.get('order_id') or invoice.get('id')}",
        "This is a system-generated invoice and does not require a signature.",
    ]
    if tax["inclusive"]:
        notes.append("Prices are inclusive of applicable GST.")
    story.append(Paragraph("<br/>".join(notes), ParagraphStyle(
        "footer", fontName="Helvetica", fontSize=8, textColor=colors.HexColor("#737373"), leading=12)))

    doc.build(story)
    return buf.getvalue()


# ---- amount in words (Indian numbering) ----
_ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
         "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
         "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _two_digits(n: int) -> str:
    if n < 20:
        return _ONES[n]
    return (_TENS[n // 10] + (" " + _ONES[n % 10] if n % 10 else "")).strip()


def _three_digits(n: int) -> str:
    if n == 0:
        return ""
    if n < 100:
        return _two_digits(n)
    rest = _two_digits(n % 100)
    return _ONES[n // 100] + " hundred" + ((" " + rest) if rest else "")


def _amount_in_words(amount: float) -> str:
    rupees = int(amount)
    paise = int(round((amount - rupees) * 100))
    parts = []
    if rupees >= 10000000:
        parts.append(_three_digits(rupees // 10000000) + " crore"); rupees %= 10000000
    if rupees >= 100000:
        parts.append(_three_digits(rupees // 100000) + " lakh"); rupees %= 100000
    if rupees >= 1000:
        parts.append(_three_digits(rupees // 1000) + " thousand"); rupees %= 1000
    if rupees:
        parts.append(_three_digits(rupees))
    rupees_text = " ".join(parts) or "zero"
    s = "INR " + rupees_text.title() + " rupees"
    if paise:
        s += f" and {_two_digits(paise).title()} paise"
    return s
