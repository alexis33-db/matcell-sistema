import csv
from datetime import datetime
from io import BytesIO, StringIO

from flask import Blueprint, Response, flash, redirect, render_template, url_for
from flask_login import login_required
from sqlalchemy import func

from app.models import AuditLog, Invoice, Product
from app.security import role_required

reports_bp = Blueprint("reports", __name__, url_prefix="/reportes")


@reports_bp.route("/")
@login_required
@role_required("admin", "cajero")
def index_reports():
    total_sales = Invoice.query.with_entities(func.sum(Invoice.total)).scalar() or 0
    total_balance = (
        Invoice.query.with_entities(func.sum(Invoice.balance))
        .filter(Invoice.balance > 0)
        .scalar()
        or 0
    )
    pending_invoices = Invoice.query.filter(Invoice.balance > 0).count()
    low_stock_products = Product.query.filter(
        Product.stock <= Product.min_stock
    ).count()
    return render_template(
        "reports/index.html",
        total_sales=total_sales,
        total_balance=total_balance,
        pending_invoices=pending_invoices,
        low_stock_products=low_stock_products,
    )


@reports_bp.route("/ventas.csv")
@login_required
@role_required("admin", "cajero")
def sales_csv():
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["Numero", "Fecha", "Cliente", "Total", "Pagado", "Saldo", "Estado"]
    )
    for invoice in Invoice.query.order_by(Invoice.issue_date.desc()).all():
        writer.writerow(
            [
                invoice.number,
                invoice.issue_date.strftime("%Y-%m-%d"),
                invoice.client.full_name,
                invoice.total,
                invoice.amount_paid,
                invoice.balance,
                invoice.status,
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=ventas_{datetime.utcnow().date()}.csv"
        },
    )


@reports_bp.route("/inventario_critico.csv")
@login_required
@role_required("admin", "tecnico")
def low_stock_csv():
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["SKU", "Producto", "Categoria", "Stock", "Stock Minimo"])
    for product in (
        Product.query.filter(Product.stock <= Product.min_stock)
        .order_by(Product.stock.asc())
        .all()
    ):
        writer.writerow(
            [
                product.sku,
                product.name,
                product.category.name,
                product.stock,
                product.min_stock,
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=inventario_critico_{datetime.utcnow().date()}.csv"
        },
    )


@reports_bp.route("/factura/<int:invoice_id>/pdf")
@login_required
def invoice_pdf(invoice_id: int):
    invoice = Invoice.query.get_or_404(invoice_id)
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError:
        flash("Instala reportlab para generar PDF: pip install reportlab", "warning")
        return redirect(url_for("invoices.view_invoice", invoice_id=invoice_id))

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle(f"Factura {invoice.number}")

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, 760, "Matcell - Factura")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, 742, f"Numero: {invoice.number}")
    pdf.drawString(50, 728, f"Fecha: {invoice.issue_date.strftime('%Y-%m-%d')}")
    pdf.drawString(50, 714, f"Cliente: {invoice.client.full_name}")

    y = 680
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(50, y, "Descripcion")
    pdf.drawString(320, y, "Cant")
    pdf.drawString(380, y, "Unit")
    pdf.drawString(460, y, "Total")
    pdf.setFont("Helvetica", 10)

    y -= 18
    for item in invoice.items:
        if y < 120:
            pdf.showPage()
            y = 760
        pdf.drawString(50, y, item.description[:48])
        pdf.drawString(320, y, str(item.quantity))
        pdf.drawString(380, y, f"{item.unit_price:.2f}")
        pdf.drawString(460, y, f"{item.line_total:.2f}")
        y -= 16

    y -= 8
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(360, y, "Subtotal:")
    pdf.drawString(460, y, f"{invoice.subtotal:.2f}")
    y -= 16
    pdf.drawString(360, y, "IVA:")
    pdf.drawString(460, y, f"{invoice.tax:.2f}")
    y -= 16
    pdf.drawString(360, y, "Total:")
    pdf.drawString(460, y, f"{invoice.total:.2f}")
    y -= 16
    pdf.drawString(360, y, "Saldo:")
    pdf.drawString(460, y, f"{invoice.balance:.2f}")

    pdf.save()
    buffer.seek(0)
    return Response(
        buffer.getvalue(),
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={invoice.number}.pdf"},
    )


@reports_bp.route("/auditoria")
@login_required
@role_required("admin")
def audit_trail():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(200).all()
    return render_template("reports/audit.html", logs=logs)
