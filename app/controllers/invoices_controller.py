from datetime import datetime
from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.audit import log_action
from app.models import (
    Client,
    InventoryMovement,
    Invoice,
    InvoiceItem,
    Product,
    ServiceOrder,
)
from app.security import role_required

invoices_bp = Blueprint("invoices", __name__, url_prefix="/facturas")


def _next_invoice_number() -> str:
    current_year = datetime.utcnow().year
    prefix = f"FAC-{current_year}-"
    latest = (
        Invoice.query.filter(Invoice.number.like(f"{prefix}%"))
        .order_by(Invoice.id.desc())
        .first()
    )
    if not latest:
        return f"{prefix}0001"

    seq = int(latest.number.split("-")[-1]) + 1
    return f"{prefix}{seq:04d}"


@invoices_bp.route("/")
@login_required
@role_required("admin", "cajero")
def list_invoices():
    invoices = Invoice.query.order_by(Invoice.issue_date.desc()).all()
    return render_template("invoices/index.html", invoices=invoices)


@invoices_bp.route("/nueva", methods=["GET", "POST"])
@login_required
@role_required("admin", "cajero")
def create_invoice():
    clients = Client.query.order_by(Client.full_name.asc()).all()
    services = (
        ServiceOrder.query.filter(ServiceOrder.status != "Entregado")
        .order_by(ServiceOrder.created_at.desc())
        .all()
    )
    products = (
        Product.query.filter_by(is_active=True).order_by(Product.name.asc()).all()
    )

    if request.method == "POST":
        client_id = int(request.form.get("client_id"))
        service_order_id = request.form.get("service_order_id") or None

        product_ids = request.form.getlist("product_id[]")
        descriptions = request.form.getlist("description[]")
        totals = request.form.getlist("line_total[]")

        if not descriptions:
            flash("Debes agregar al menos un item a la factura.", "danger")
            return render_template(
                "invoices/form.html",
                clients=clients,
                services=services,
                products=products,
                invoice_number=_next_invoice_number(),
            )

        invoice = Invoice(
            number=_next_invoice_number(),
            client_id=client_id,
            service_order_id=int(service_order_id) if service_order_id else None,
            user_id=current_user.id,
            due_date=datetime.strptime(request.form.get("due_date"), "%Y-%m-%d")
            if request.form.get("due_date")
            else None,
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(invoice)
        db.session.flush()

        for idx, description in enumerate(descriptions):
            if idx >= len(totals):
                continue
            qty = 1
            line_total = Decimal(totals[idx] or "0")
            unit_price = line_total

            product_id_raw = product_ids[idx] if idx < len(product_ids) else ""
            product_id = int(product_id_raw) if product_id_raw else None

            if product_id:
                product = Product.query.get(product_id)
                if not product or product.stock < qty:
                    db.session.rollback()
                    flash(f"Stock insuficiente para {description}.", "danger")
                    return redirect(url_for("invoices.create_invoice"))

                product.stock -= qty
                movement = InventoryMovement(
                    product_id=product.id,
                    user_id=current_user.id,
                    movement_type="salida",
                    quantity=qty,
                    reason="Salida por factura",
                    reference=invoice.number,
                )
                db.session.add(movement)

            item = InvoiceItem(
                invoice_id=invoice.id,
                product_id=product_id,
                description=description,
                quantity=qty,
                unit_price=unit_price,
                line_total=line_total,
            )
            db.session.add(item)

        db.session.flush()
        invoice.recalculate_totals()
        log_action("create", "invoice", f"Factura {invoice.number}")
        db.session.commit()
        flash("Factura creada correctamente.", "success")
        return redirect(url_for("invoices.view_invoice", invoice_id=invoice.id))

    return render_template(
        "invoices/form.html",
        clients=clients,
        services=services,
        products=products,
        invoice_number=_next_invoice_number(),
    )


@invoices_bp.route("/<int:invoice_id>")
@login_required
@role_required("admin", "cajero", "tecnico")
def view_invoice(invoice_id: int):
    invoice = Invoice.query.get_or_404(invoice_id)
    return render_template("invoices/show.html", invoice=invoice)


@invoices_bp.route("/<int:invoice_id>/imprimir")
@login_required
@role_required("admin", "cajero", "tecnico")
def print_invoice(invoice_id: int):
    invoice = Invoice.query.get_or_404(invoice_id)
    return render_template("invoices/print.html", invoice=invoice)
