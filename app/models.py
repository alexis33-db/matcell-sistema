from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="admin")
    is_active = db.Column(db.Boolean, default=True)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    return db.session.get(User, int(user_id))


class Client(db.Model):
    __tablename__ = "clients"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(140), nullable=False)
    document_number = db.Column(db.String(30), unique=True, nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120))
    address = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255))
    products = db.relationship("Product", back_populates="category", lazy=True)


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)
    part_code = db.Column(db.String(50), index=True)
    name = db.Column(db.String(140), nullable=False)
    description = db.Column(db.String(255))
    storage_location = db.Column(db.String(120), default="Bodega general")
    cost = db.Column(db.Numeric(10, 2), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    min_stock = db.Column(db.Integer, nullable=False, default=1)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    category = db.relationship("Category", back_populates="products")


class InventoryMovement(db.Model):
    __tablename__ = "inventory_movements"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    movement_type = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    reference = db.Column(db.String(60))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    product = db.relationship("Product", lazy=True)
    user = db.relationship("User", lazy=True)


class ServiceOrder(db.Model):
    __tablename__ = "service_orders"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=False)
    device_type = db.Column(db.String(80), nullable=False)
    brand_model = db.Column(db.String(120), nullable=False)
    imei = db.Column(db.String(30), index=True)
    device_code = db.Column(db.String(40), index=True)
    tracking_code = db.Column(db.String(30), unique=True, index=True)
    serial_number = db.Column(db.String(80))
    intake_location = db.Column(db.String(120), default="Mostrador")
    current_location = db.Column(db.String(120), default="Recepcion tecnica")
    accessory_notes = db.Column(db.String(255))
    failure_reported = db.Column(db.String(255), nullable=False)
    diagnosis = db.Column(db.String(255))
    status = db.Column(db.String(40), nullable=False, default="Recibido")
    labor_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    parts_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    estimated_delivery = db.Column(db.DateTime)
    delivered_at = db.Column(db.DateTime)

    client = db.relationship("Client", lazy=True)
    traces = db.relationship(
        "DeviceTrace", back_populates="service_order", cascade="all, delete-orphan"
    )


class DeviceTrace(db.Model):
    __tablename__ = "device_traces"

    id = db.Column(db.Integer, primary_key=True)
    service_order_id = db.Column(
        db.Integer, db.ForeignKey("service_orders.id"), nullable=False
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    service_order = db.relationship("ServiceOrder", back_populates="traces")
    user = db.relationship("User", lazy=True)


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(30), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=False)
    service_order_id = db.Column(db.Integer, db.ForeignKey("service_orders.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    issue_date = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime)
    subtotal = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    tax = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    total = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    amount_paid = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    balance = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    status = db.Column(db.String(25), nullable=False, default="Pendiente")
    notes = db.Column(db.String(255))

    client = db.relationship("Client", lazy=True)
    service_order = db.relationship("ServiceOrder", lazy=True)
    user = db.relationship("User", lazy=True)
    items = db.relationship(
        "InvoiceItem", back_populates="invoice", cascade="all, delete-orphan"
    )
    payments = db.relationship(
        "Payment", back_populates="invoice", cascade="all, delete-orphan"
    )

    def recalculate_totals(self) -> None:
        subtotal = sum((item.line_total for item in self.items), Decimal("0.00"))
        self.subtotal = subtotal
        self.tax = subtotal * Decimal("0.19")
        self.total = self.subtotal + self.tax
        self.balance = self.total - self.amount_paid
        self.update_status()

    def update_status(self) -> None:
        if self.balance <= 0:
            self.status = "Pagada"
            self.balance = Decimal("0.00")
        elif self.amount_paid > 0:
            self.status = "Parcial"
        else:
            self.status = "Pendiente"


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"))
    description = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    line_total = db.Column(db.Numeric(12, 2), nullable=False)

    invoice = db.relationship("Invoice", back_populates="items")
    product = db.relationship("Product", lazy=True)


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    cash_session_id = db.Column(db.Integer, db.ForeignKey("cash_sessions.id"))
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    method = db.Column(db.String(40), nullable=False)
    reference = db.Column(db.String(80))
    notes = db.Column(db.String(255))
    paid_at = db.Column(db.DateTime, default=datetime.utcnow)

    invoice = db.relationship("Invoice", back_populates="payments")
    user = db.relationship("User", lazy=True)
    cash_session = db.relationship("CashSession", lazy=True)


class CashSession(db.Model):
    __tablename__ = "cash_sessions"

    id = db.Column(db.Integer, primary_key=True)
    opened_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    opened_at = db.Column(db.DateTime, default=datetime.utcnow)
    opening_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="abierta")
    closed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    closed_at = db.Column(db.DateTime)
    closing_amount_expected = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    closing_amount_declared = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    difference = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    notes = db.Column(db.String(255))

    opened_by = db.relationship("User", foreign_keys=[opened_by_id], lazy=True)
    closed_by = db.relationship("User", foreign_keys=[closed_by_id], lazy=True)
    movements = db.relationship(
        "CashMovement", back_populates="cash_session", cascade="all, delete-orphan"
    )


class CashMovement(db.Model):
    __tablename__ = "cash_movements"

    id = db.Column(db.Integer, primary_key=True)
    cash_session_id = db.Column(
        db.Integer, db.ForeignKey("cash_sessions.id"), nullable=False
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    movement_type = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    concept = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cash_session = db.relationship("CashSession", back_populates="movements")
    user = db.relationship("User", lazy=True)


class CustomerNotification(db.Model):
    __tablename__ = "customer_notifications"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=False)
    service_order_id = db.Column(
        db.Integer, db.ForeignKey("service_orders.id"), nullable=False
    )
    title = db.Column(db.String(120), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    channel = db.Column(db.String(30), nullable=False, default="portal")
    delivered = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    client = db.relationship("Client", lazy=True)
    service_order = db.relationship("ServiceOrder", lazy=True)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    entity = db.Column(db.String(60), nullable=False)
    details = db.Column(db.String(255), nullable=False)
    ip_address = db.Column(db.String(64))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", lazy=True)


def seed_default_data() -> None:
    if not User.query.filter_by(email="admin@local.com").first():
        user = User(full_name="Administrador", email="admin@local.com", role="admin")
        user.set_password("Admin123*")
        db.session.add(user)

    if not User.query.filter_by(email="cajero@local.com").first():
        user = User(full_name="Cajero", email="cajero@local.com", role="cajero")
        user.set_password("Cajero123*")
        db.session.add(user)

    if not User.query.filter_by(email="tecnico@local.com").first():
        user = User(full_name="Tecnico", email="tecnico@local.com", role="tecnico")
        user.set_password("Tecnico123*")
        db.session.add(user)

    if not Category.query.first():
        db.session.add_all(
            [
                Category(name="Pantallas", description="Repuestos de pantalla"),
                Category(
                    name="Baterias", description="Baterias para celulares y laptops"
                ),
                Category(
                    name="Accesorios", description="Cargadores, cables y perifericos"
                ),
            ]
        )

    db.session.commit()
