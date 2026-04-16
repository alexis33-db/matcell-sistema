from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.audit import log_action
from app.models import Category, InventoryMovement, Product
from app.security import role_required

products_bp = Blueprint("products", __name__, url_prefix="/productos")


@products_bp.route("/")
@login_required
@role_required("admin", "cajero", "tecnico")
def list_products():
    products = Product.query.order_by(Product.name.asc()).all()
    movements = (
        InventoryMovement.query.order_by(InventoryMovement.created_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "products/index.html", products=products, movements=movements
    )


@products_bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@role_required("admin", "tecnico")
def create_product():
    categories = Category.query.order_by(Category.name.asc()).all()
    if request.method == "POST":
        sku = request.form.get("sku", "").strip().upper()
        part_code = request.form.get("part_code", "").strip().upper()
        if Product.query.filter_by(sku=sku).first():
            flash("El SKU ya existe.", "danger")
            return render_template(
                "products/form.html", product=None, categories=categories
            )

        if part_code and Product.query.filter_by(part_code=part_code).first():
            flash("El codigo de repuesto ya existe.", "danger")
            return render_template(
                "products/form.html", product=None, categories=categories
            )

        product = Product(
            category_id=int(request.form.get("category_id")),
            sku=sku,
            part_code=part_code,
            name=request.form.get("name", "").strip(),
            description=request.form.get("description", "").strip(),
            storage_location=request.form.get(
                "storage_location", "Bodega general"
            ).strip(),
            cost=float(request.form.get("cost", 0)),
            price=float(request.form.get("price", 0)),
            stock=int(request.form.get("stock", 0)),
            min_stock=int(request.form.get("min_stock", 1)),
        )
        db.session.add(product)
        db.session.flush()

        if product.stock > 0:
            movement = InventoryMovement(
                product_id=product.id,
                user_id=current_user.id,
                movement_type="entrada",
                quantity=product.stock,
                reason="Stock inicial",
                reference=f"PRD-{product.id}",
            )
            db.session.add(movement)

        log_action("create", "product", f"Producto {product.sku}")
        db.session.commit()
        flash("Producto creado correctamente.", "success")
        return redirect(url_for("products.list_products"))

    return render_template("products/form.html", product=None, categories=categories)


@products_bp.route("/<int:product_id>/editar", methods=["GET", "POST"])
@login_required
@role_required("admin", "tecnico")
def edit_product(product_id: int):
    product = Product.query.get_or_404(product_id)
    categories = Category.query.order_by(Category.name.asc()).all()

    if request.method == "POST":
        product.category_id = int(request.form.get("category_id"))
        product.part_code = request.form.get("part_code", "").strip().upper()
        product.name = request.form.get("name", "").strip()
        product.description = request.form.get("description", "").strip()
        product.storage_location = request.form.get("storage_location", "").strip()
        product.cost = float(request.form.get("cost", 0))
        product.price = float(request.form.get("price", 0))
        product.min_stock = int(request.form.get("min_stock", 1))
        log_action("update", "product", f"Producto {product.sku}")
        db.session.commit()
        flash("Producto actualizado.", "success")
        return redirect(url_for("products.list_products"))

    return render_template("products/form.html", product=product, categories=categories)


@products_bp.route("/<int:product_id>/movimiento", methods=["POST"])
@login_required
@role_required("admin", "tecnico")
def inventory_movement(product_id: int):
    product = Product.query.get_or_404(product_id)
    movement_type = request.form.get("movement_type", "entrada")
    quantity = int(request.form.get("quantity", 0))
    reason = request.form.get("reason", "Ajuste manual").strip()

    if quantity <= 0:
        flash("La cantidad debe ser mayor a cero.", "danger")
        return redirect(url_for("products.list_products"))

    if movement_type == "salida" and product.stock < quantity:
        flash("No hay stock suficiente para salida.", "danger")
        return redirect(url_for("products.list_products"))

    product.stock = (
        product.stock + quantity
        if movement_type == "entrada"
        else product.stock - quantity
    )

    movement = InventoryMovement(
        product_id=product.id,
        user_id=current_user.id,
        movement_type=movement_type,
        quantity=quantity,
        reason=reason,
        reference=request.form.get("reference", "AJUSTE").strip() or "AJUSTE",
    )
    db.session.add(movement)
    log_action("inventory", "product", f"{movement_type} {quantity} para {product.sku}")
    db.session.commit()
    flash("Movimiento de inventario registrado.", "success")
    return redirect(url_for("products.list_products"))


@products_bp.route("/<int:product_id>/etiqueta")
@login_required
@role_required("admin", "tecnico", "cajero")
def print_product_label(product_id: int):
    product = Product.query.get_or_404(product_id)
    return render_template("products/label.html", product=product)
