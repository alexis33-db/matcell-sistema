from decimal import Decimal

from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func

from app import db
from app.models import Client, Invoice, Product, ServiceOrder
from app.security import role_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
@role_required("admin", "cajero", "tecnico")
def home():
    total_clients = Client.query.count()
    total_products = Product.query.count()
    low_stock = Product.query.filter(Product.stock <= Product.min_stock).count()
    open_services = ServiceOrder.query.filter(
        ServiceOrder.status != "Entregado"
    ).count()
    pending_delivery = ServiceOrder.query.filter(
        ServiceOrder.status == "Listo para entrega"
    ).count()

    monthly_sales = db.session.query(func.sum(Invoice.total)).filter(
        Invoice.status != "Anulada"
    ).scalar() or Decimal("0.00")
    pending_balance = db.session.query(func.sum(Invoice.balance)).filter(
        Invoice.balance > 0
    ).scalar() or Decimal("0.00")

    latest_invoices = Invoice.query.order_by(Invoice.issue_date.desc()).limit(5).all()
    latest_services = (
        ServiceOrder.query.order_by(ServiceOrder.created_at.desc()).limit(5).all()
    )

    return render_template(
        "dashboard/home.html",
        total_clients=total_clients,
        total_products=total_products,
        low_stock=low_stock,
        open_services=open_services,
        pending_delivery=pending_delivery,
        monthly_sales=monthly_sales,
        pending_balance=pending_balance,
        latest_invoices=latest_invoices,
        latest_services=latest_services,
    )
