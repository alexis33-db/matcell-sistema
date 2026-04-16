from datetime import datetime
from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.audit import log_action
from app.models import CashMovement, CashSession, Payment
from app.security import role_required

cash_bp = Blueprint("cash", __name__, url_prefix="/caja")


def get_open_session() -> CashSession | None:
    return (
        CashSession.query.filter_by(status="abierta")
        .order_by(CashSession.opened_at.desc())
        .first()
    )


@cash_bp.route("/")
@login_required
@role_required("admin", "cajero")
def index_cash():
    open_session = get_open_session()
    sessions = CashSession.query.order_by(CashSession.opened_at.desc()).limit(10).all()
    movements = []
    summary = None

    if open_session:
        movements = (
            CashMovement.query.filter_by(cash_session_id=open_session.id)
            .order_by(CashMovement.created_at.desc())
            .all()
        )
        cash_payments = db.session.query(func.sum(Payment.amount)).filter(
            Payment.cash_session_id == open_session.id, Payment.method == "Efectivo"
        ).scalar() or Decimal("0.00")
        other_payments = db.session.query(func.sum(Payment.amount)).filter(
            Payment.cash_session_id == open_session.id, Payment.method != "Efectivo"
        ).scalar() or Decimal("0.00")
        ingresos = db.session.query(func.sum(CashMovement.amount)).filter(
            CashMovement.cash_session_id == open_session.id,
            CashMovement.movement_type == "ingreso",
        ).scalar() or Decimal("0.00")
        egresos = db.session.query(func.sum(CashMovement.amount)).filter(
            CashMovement.cash_session_id == open_session.id,
            CashMovement.movement_type == "egreso",
        ).scalar() or Decimal("0.00")
        expected = open_session.opening_amount + cash_payments + ingresos - egresos
        summary = {
            "cash_payments": cash_payments,
            "other_payments": other_payments,
            "ingresos": ingresos,
            "egresos": egresos,
            "expected": expected,
        }

    return render_template(
        "cash/index.html",
        open_session=open_session,
        sessions=sessions,
        movements=movements,
        summary=summary,
    )


@cash_bp.route("/abrir", methods=["POST"])
@login_required
@role_required("admin", "cajero")
def open_cash():
    if get_open_session():
        flash("Ya existe una caja abierta.", "warning")
        return redirect(url_for("cash.index_cash"))

    opening_amount = Decimal(request.form.get("opening_amount", "0"))
    session = CashSession(
        opened_by_id=current_user.id,
        opening_amount=opening_amount,
        status="abierta",
    )
    db.session.add(session)
    log_action("open", "cash_session", f"Caja abierta con {opening_amount}")
    db.session.commit()
    flash("Caja abierta correctamente.", "success")
    return redirect(url_for("cash.index_cash"))


@cash_bp.route("/movimiento", methods=["POST"])
@login_required
@role_required("admin", "cajero")
def add_cash_movement():
    session = get_open_session()
    if not session:
        flash("Debes abrir caja antes de registrar movimientos.", "danger")
        return redirect(url_for("cash.index_cash"))

    amount = Decimal(request.form.get("amount", "0"))
    if amount <= 0:
        flash("El monto del movimiento debe ser mayor a cero.", "danger")
        return redirect(url_for("cash.index_cash"))

    movement = CashMovement(
        cash_session_id=session.id,
        user_id=current_user.id,
        movement_type=request.form.get("movement_type", "egreso"),
        amount=amount,
        concept=request.form.get("concept", "").strip() or "Movimiento de caja",
    )
    db.session.add(movement)
    log_action(
        "movement",
        "cash_session",
        f"{movement.movement_type} {movement.amount} - {movement.concept}",
    )
    db.session.commit()
    flash("Movimiento de caja registrado.", "success")
    return redirect(url_for("cash.index_cash"))


@cash_bp.route("/cerrar", methods=["POST"])
@login_required
@role_required("admin", "cajero")
def close_cash():
    session = get_open_session()
    if not session:
        flash("No hay caja abierta para cerrar.", "warning")
        return redirect(url_for("cash.index_cash"))

    declared = Decimal(request.form.get("closing_amount_declared", "0"))
    cash_payments = db.session.query(func.sum(Payment.amount)).filter(
        Payment.cash_session_id == session.id, Payment.method == "Efectivo"
    ).scalar() or Decimal("0.00")
    ingresos = db.session.query(func.sum(CashMovement.amount)).filter(
        CashMovement.cash_session_id == session.id,
        CashMovement.movement_type == "ingreso",
    ).scalar() or Decimal("0.00")
    egresos = db.session.query(func.sum(CashMovement.amount)).filter(
        CashMovement.cash_session_id == session.id,
        CashMovement.movement_type == "egreso",
    ).scalar() or Decimal("0.00")

    expected = session.opening_amount + cash_payments + ingresos - egresos
    difference = declared - expected

    session.status = "cerrada"
    session.closed_by_id = current_user.id
    session.closed_at = datetime.utcnow()
    session.closing_amount_expected = expected
    session.closing_amount_declared = declared
    session.difference = difference
    session.notes = request.form.get("notes", "").strip()

    log_action(
        "close",
        "cash_session",
        f"Cierre caja #{session.id} esperado {expected} declarado {declared} diferencia {difference}",
    )
    db.session.commit()
    flash("Caja cerrada y arqueo registrado.", "success")
    return redirect(url_for("cash.index_cash"))
