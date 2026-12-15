from datetime import date, datetime
from io import BytesIO

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def generate_qr_png(payload: str, box_size: int = 10) -> bytes:
    """Render a high-contrast PNG QR code for the given URL or payload."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_certificate_pdf(
    *,
    donor_name: str,
    blood_group: str,
    donation_date: date,
    hospital_name: str,
    hospital_city: str,
    certificate_number: str,
    issued_at: datetime,
    verify_url: str,
) -> bytes:
    """Generate a BloodLink PDF donation certificate with an embedded verification QR code."""
    buf = BytesIO()
    page_w, page_h = landscape(A4)
    pdf = canvas.Canvas(buf, pagesize=(page_w, page_h))
    pdf.setTitle(f"BloodLink Certificate {certificate_number}")

    red = colors.HexColor("#DC2626")
    navy = colors.HexColor("#0F172A")
    slate = colors.HexColor("#475569")
    border = colors.HexColor("#E2E8F0")
    soft_bg = colors.HexColor("#F8FAFC")

    # Background and border frame
    pdf.setFillColor(colors.white)
    pdf.rect(0, 0, page_w, page_h, stroke=0, fill=1)

    margin = 28
    pdf.setStrokeColor(border)
    pdf.setLineWidth(1.5)
    pdf.roundRect(margin, margin, page_w - 2 * margin, page_h - 2 * margin, 14, stroke=1, fill=0)

    # Top accent bar
    pdf.setFillColor(red)
    pdf.rect(margin + 24, page_h - margin - 26, 96, 6, stroke=0, fill=1)

    # Brand header
    pdf.setFillColor(red)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(margin + 24, page_h - margin - 52, "BLOODLINK")
    pdf.setFillColor(slate)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(margin + 114, page_h - margin - 52, "Verified Blood Donation Coordination Platform")

    # Certificate title
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 30)
    pdf.drawString(margin + 24, page_h - margin - 105, "Certificate of Verified Donation")

    pdf.setFillColor(slate)
    pdf.setFont("Helvetica", 13)
    pdf.drawString(margin + 24, page_h - margin - 135, "This digital certificate recognizes a verified blood donation coordinated through BloodLink.")

    # Recipient box
    box_y = page_h - margin - 245
    pdf.setFillColor(soft_bg)
    pdf.setStrokeColor(border)
    pdf.setLineWidth(1)
    pdf.roundRect(margin + 24, box_y, page_w - 2 * margin - 48, 86, 10, stroke=1, fill=1)

    pdf.setFillColor(slate)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(margin + 44, box_y + 60, "AWARDED TO DONOR")

    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 24)
    pdf.drawString(margin + 44, box_y + 26, donor_name)

    pdf.setFillColor(red)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawRightString(page_w - margin - 44, box_y + 30, f"Blood Group: {blood_group}")

    # Metadata columns
    meta_y = box_y - 44
    cols = [
        ("ISSUING HOSPITAL", f"{hospital_name} ({hospital_city})"),
        ("VERIFIED DONATION DATE", donation_date.strftime("%B %d, %Y")),
        ("CERTIFICATE REFERENCE", certificate_number),
        ("ISSUED ON", issued_at.strftime("%B %d, %Y")),
    ]
    x_positions = [margin + 24, margin + 270, margin + 455, margin + 640]
    for (label, value), x in zip(cols, x_positions):
        pdf.setFillColor(slate)
        pdf.setFont("Helvetica-Bold", 8.5)
        pdf.drawString(x, meta_y + 16, label)
        pdf.setFillColor(navy)
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(x, meta_y, value[:36])

    # QR code for public certificate verification
    qr_bytes = generate_qr_png(verify_url, box_size=6)
    qr_reader = ImageReader(BytesIO(qr_bytes))
    qr_size = 92
    qr_x = page_w - margin - 24 - qr_size
    qr_y = margin + 28
    pdf.drawImage(qr_reader, qr_x, qr_y, width=qr_size, height=qr_size)
    pdf.setFillColor(slate)
    pdf.setFont("Helvetica", 8)
    pdf.drawRightString(qr_x + qr_size, qr_y - 10, "Scan to verify authenticity")

    # Disclaimer footer
    pdf.setFillColor(slate)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(
        margin + 24,
        margin + 44,
        "Verified by an authorized hospital or platform administrator in BloodLink.",
    )
    pdf.setFont("Helvetica", 8.5)
    pdf.drawString(
        margin + 24,
        margin + 28,
        "BloodLink coordinates donors; medical eligibility and clinical decisions are made by healthcare professionals.",
    )

    pdf.showPage()
    pdf.save()
    return buf.getvalue()
