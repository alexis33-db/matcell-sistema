from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.audit import log_action
from app.models import CashSession, Invoice, Payment
from app.security import role_required

payments_bp = Blueprint("payments", __name__, url_prefix="/pagos")


@payments_bp.route("/")
@login_required
@role_required("admin", "cajero")
def list_payments():
    payments = Payment.query.order_by(Payment.paid_at.desc()).all()
    invoices = (
        Invoice.query.filter(Invoice.balance > 0)
        .order_by(Invoice.issue_date.desc())
        .all()
    )
    return render_template("payments/index.html", payments=payments, invoices=invoices)


@payments_bp.route("/registrar", methods=["POST"])
@login_required
@role_required("admin", "cajero")
def register_payment():
    invoice_id = int(request.form.get("invoice_id"))
    amount = Decimal(request.form.get("amount", "0"))

    invoice = Invoice.query.get_or_404(invoice_id)
    if amount <= 0:
        flash("El monto del pago debe ser mayor a cero.", "danger")
        return redirect(url_for("payments.list_payments"))

    if amount > invoice.balance:
        flash("El pago no puede superar el saldo pendiente.", "danger")
        return redirect(url_for("payments.list_payments"))

    session = (
        CashSession.query.filter_by(status="abierta")
        .order_by(CashSession.opened_at.desc())
        .first()
    )
    if not session:
        flash("No hay caja abierta. Debes abrir caja para registrar cobros.", "warning")
        return redirect(url_for("cash.index_cash"))

    payment = Payment(
        invoice_id=invoice.id,
        user_id=current_user.id,
        cash_session_id=session.id,
        amount=amount,
        method=request.form.get("method", "Efectivo"),
        reference=request.form.get("reference", "").strip(),
        notes=request.form.get("notes", "").strip(),
    )
    db.session.add(payment)
    log_action("create", "payment", f"Pago {amount} factura {invoice.number}")

    invoice.amount_paid += amount
    invoice.balance -= amount
    invoice.update_status()

    db.session.commit()
    flash("Pago registrado correctamente.", "success")
    return redirect(url_for("invoices.view_invoice", invoice_id=invoice.id))
