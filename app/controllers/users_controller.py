from urllib.parse import quote_plus

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app import db
from app.audit import log_action
from app.models import Client, User
from app.security import role_required

users_bp = Blueprint("users", __name__, url_prefix="/usuarios")


@users_bp.route("/")
@login_required
@role_required("admin")
def list_users():
    users = User.query.order_by(User.full_name.asc()).all()
    clients = Client.query.order_by(Client.full_name.asc()).all()
    return render_template("users/index.html", users=users, clients=clients)


@users_bp.route("/nuevo", methods=["GET", "POST"])
@login_required
@role_required("admin")
def create_user():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "tecnico")
        password = request.form.get("password", "")

        if User.query.filter_by(email=email).first():
            flash("El correo ya existe.", "danger")
            return render_template("users/form.html", user=None)

        user = User(full_name=full_name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        log_action("create", "user", f"Usuario {email}")
        db.session.commit()
        flash("Usuario creado.", "success")
        return redirect(url_for("users.list_users"))

    return render_template("users/form.html", user=None)


@users_bp.route("/<int:user_id>/editar", methods=["GET", "POST"])
@login_required
@role_required("admin")
def edit_user(user_id: int):
    user = User.query.get_or_404(user_id)
    if request.method == "POST":
        user.full_name = request.form.get("full_name", "").strip()
        user.email = request.form.get("email", "").strip().lower()
        user.role = request.form.get("role", "tecnico")
        user.is_active = bool(request.form.get("is_active"))
        new_password = request.form.get("password", "").strip()
        if new_password:
            user.set_password(new_password)
        log_action("update", "user", f"Usuario {user.email}")
        db.session.commit()
        flash("Usuario actualizado.", "success")
        return redirect(url_for("users.list_users"))

    return render_template("users/form.html", user=user)


@users_bp.route("/whatsapp-cliente", methods=["POST"])
@login_required
@role_required("admin", "cajero", "tecnico")
def whatsapp_client():
    client_id = int(request.form.get("client_id", 0))
    message = request.form.get("message", "").strip()
    client = Client.query.get_or_404(client_id)

    phone = "".join(ch for ch in (client.phone or "") if ch.isdigit())
    if not phone:
        flash("El cliente no tiene numero valido.", "danger")
        return redirect(url_for("users.list_users"))

    text = (
        message or f"Hola {client.full_name}, te escribimos desde el servicio tecnico."
    )
    wa_url = f"https://wa.me/{phone}?text={quote_plus(text)}"
    return redirect(wa_url)
